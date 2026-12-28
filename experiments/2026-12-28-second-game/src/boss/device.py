"""Checks of the learner on the device that trains (`main.py --device-check cuda`), which the speed test runs before anything else: a minibatch in parts, saving and loading, the schedules, and
the encoder's kernels at 12 channels. From 2026-12-24-long-run."""

from __future__ import annotations

import dataclasses
import os
import tempfile

import numpy as np
import torch
from gthrl import device as devices
from gthrun import entry, resume

from . import course, learner, model, progress, settings, start

BOMB = tuple(a & 2 > 0 for a in range(8))
ENVS, STEPS, PART = 4, 16, 16


def picture(device):
    """[H, W] of the pictures: the training's on the card, the made-up game's on the CPU, where they would take minutes."""
    return (settings.PROTOCOL if device.type == "cuda" else settings.TOY_PROTOCOL)["obs_size"]


class _Space:
    def __init__(self, shape=None, dtype=None, n=None):
        self.shape, self.dtype, self.n = shape, dtype, n

    def __eq__(self, other):
        return vars(self) == vars(other)


class _Game:
    """Frames, rewards and ends from a seed, whatever is played: no emulator is needed to compare two learners."""

    num_envs = ENVS // 2
    single_action_space = _Space(n=8)

    def __init__(self, hw, arm):
        self.single_observation_space = _Space((*hw, 3 * arm.held), np.uint8)

    def reset(self, *, seed):
        self.rng = np.random.default_rng(seed)
        return self._frames(), {}

    def _frames(self):
        return self.rng.integers(0, 255, (self.num_envs, *self.single_observation_space.shape), dtype=np.uint8)

    def step_async(self, actions):
        self.actions = actions

    def step_wait(self):
        reward, no = self.rng.normal(size=self.num_envs) + self.actions / 8, np.zeros(self.num_envs, dtype=bool)
        return self._frames(), reward, no, no, {}

    def close(self):
        pass


KEYS = ("iteration", "global_step", "lr", "ent_coef", "pg_loss", "v_loss", "entropy", "entropy_bomb", "entropy_move_shot", "approx_kl", "clipfrac", "grad_norm", "grad_policy", "grad_critic", "value_off", "truth", "reward_max")
FALL = 5
"""Iterations until the learning rate has fallen."""


def make(device, seed, log, *, arm=settings.TWO, changes=(), kernels=None, games=None, begin=None, **more):
    """``begin``: None, or what is done to the new network on the CPU, as `boss.trainer` does it: before it goes to the device, and with the seed set again after it."""
    from gthrl.overlap import EnvGroups

    entry.seed_all(seed)
    hw = picture(device)
    policy = model.make_policy((*hw, 3), (True,) * 8, "toy")
    if begin:
        begin(policy)
    policy = policy.to(device)
    if begin:
        entry.seed_all(seed)
    per = ENVS * STEPS * arm.every
    rates = lambda f: (course.value(f, (settings.RATE, settings.RATE_THEN, FALL * per), changes, "lr"), course.value(f, (settings.ENTROPY, settings.ENTROPY, per), changes, "entropy"))  # noqa: E731
    cfg = dataclasses.replace(settings.ppo_config(settings.FULL, arm), num_steps=STEPS, num_minibatches=2)
    how = {"at_once": PART, "norms_every": 2, "bomb": BOMB, **more}
    return learner.Learner(
        EnvGroups(games or [_Game(hw, arm), _Game(hw, arm)]), policy, cfg, every=arm.every, rates=rates, device=device, game_of_env=[0] * ENVS, total_steps=settings.CEILING, seed=seed, log=log, conv_tf32=False,
        encoder_kernels=kernels or settings.kernels(device.type), **how,
    )


def run(name, quick=False):
    """``quick``: one load per arm instead of two. Returns what was found; raises when a check fails."""
    device = devices.resolve(name)
    found = [in_parts(device), goes_on(device, quick), watched(device), each_alone(device), shared_goes_on(device), begins(device)]
    if device.type == "cuda":
        found.append(same_kernels(device))
    return "on %s: %s" % (device.type, "; ".join(found))


def whole(tr):
    return model.digest(tr.policy.state_dict())


def farthest(a, b):
    return max(float((p - q).detach().abs().max()) for p, q in zip(a.policy.parameters(), b.policy.parameters()))


def rollout(tr):
    """One iteration of play as the update reads it, nothing learned from it."""
    got = {}
    tr._update = lambda adv, ret: got.update(b=tr._batch(adv.clone(), ret.clone())) or {}
    try:
        tr.train(until_step=tr.batch_size)
    finally:
        del tr._update
    return got["b"]


def gradient(tr, b, mb):
    """Under the trainer's own TF32 setting, which it applies in `train` only: outside it torch allows TF32, and PyTorch's kernels then round to about 3 digits."""
    tr.policy.train()
    tr.optimizer.zero_grad()
    with devices.conv_tf32(tr.conv_tf32):
        parts = tr._gradient(b, mb)
    return torch.cat([p.grad.reshape(-1).double() for p in tr.policy.parameters()]), {k: float(v) for k, v in parts.items()}


def off(a, b):
    """The length of the difference as a share of ``b``'s."""
    return float((a - b).norm() / b.norm())


def flip(tensor):
    """Turns over the last bit of the last number."""
    with torch.no_grad():
        x = tensor.detach().reshape(-1)[-1:].cpu().numpy().copy()
        x.view(np.int32)[0] ^= 1
        tensor.reshape(-1)[-1:].copy_(torch.from_numpy(x))


def refused(f, words, kind=start.Refused):
    try:
        f()
    except kind as e:
        assert words in str(e), "refused for another reason: %s" % e
        return
    raise AssertionError("not refused: %s" % words)


def begins(device):
    """A learner that begins from another training's network has its weights bit for bit on the device that trains, and nothing else of it; its random numbers are those of a run from scratch; every other
    start is refused."""
    arm, hw = settings.FOUR, picture(device)
    games = lambda: [_Game(hw, arm), _Game(hw, arm)]  # noqa: E731
    random = lambda: model.digest_all([resume.rng_state(), devices.rng_state(device)])  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        old = make(device, 3, lambda row: None, arm=arm, games=games(), measure=False)
        old.train(until_step=2 * old.batch_size)
        pictures = np.random.default_rng(1).integers(0, 255, (settings.PICTURES + 3, *hw, 3), dtype=np.uint8)
        np.save(os.path.join(tmp, "probe.npy"), pictures)
        state, answers, _ = model.reference(old.policy, lambda: model.make_policy((*hw, 3), (True,) * 8, "toy"), model.probe_batch(pictures, 4), device)

        def file(name, weights=state, said=answers, holds="a"):
            path = os.path.join(tmp, name)
            resume.save_ckpt(path, {"policy": weights, "ref_logits": said, "snapshot_id": holds})
            return {"path": path, "sha256": progress.sha256(path), "snapshot_id": "a", "probe": os.path.join(tmp, "probe.npy")}

        net, digests = file("good.pt"), []
        rows, plain = [], make(device, 7, lambda row: None, arm=arm, games=games(), begin=lambda policy: None, measure=False)
        dice = random()
        tr = make(device, 7, rows.append, arm=arm, games=games(), begin=lambda policy: digests.append(start.load(policy, net)), measure=False)
        assert random() == dice, "the start took random numbers"
        (digest,) = digests
        assert start.wrong(tr, digest) == [] and digest == model.digest(state) == whole(old) != whole(plain) and len(start.wrong(plain, digest)) == 1, start.wrong(tr, digest)
        start.begin(tr, digest)
        # Faults, each noticed by itself: one bit of each layer, an optimizer with a past, counters that aren't 0, an optimizer over other weights.
        for p in tr.policy.parameters():
            flip(p)
            assert start.wrong(tr, digest) == ["its weights aren't the file's"], "a changed bit isn't noticed"
            flip(p)
        tr.global_step = 4
        assert len(start.wrong(tr, digest)) == 1
        tr.global_step, groups = 0, tr.optimizer.param_groups[0]["params"]
        tr.optimizer.param_groups[0]["params"] = groups[:-1]
        assert start.wrong(tr, digest) == ["its optimizer steps other weights"]
        tr.optimizer.param_groups[0]["params"] = groups
        assert start.wrong(tr, digest) == []
        warm = make(device, 7, lambda row: None, arm=arm, games=games(), measure=False)
        warm.train(until_step=warm.batch_size)
        warm.policy.load_state_dict(state)
        warm.iteration = warm.global_step = 0
        refused(lambda: start.begin(warm, digest), "its optimizer isn't empty")
        # It learns from there, at the first rate of the line.
        tr.train(until_step=2 * tr.batch_size)
        assert rows[0]["lr"] == settings.RATE and whole(tr) != digest and all(np.isfinite(r["entropy"]) for r in rows)
        # Files that aren't the one.
        fresh = lambda: model.make_policy((*hw, 3), (True,) * 8, "toy")  # noqa: E731
        load = lambda n: (lambda: start.load(fresh(), n))  # noqa: E731
        name = next(k for k in state if k.startswith("actors") and k.endswith("weight"))
        refused(load({**net, "sha256": "0" * 64}), "isn't the file that the plan names")
        refused(load({**net, "path": net["path"] + "x"}), "isn't there")
        refused(load(file("other.pt", holds="b")), "holds snapshot b")
        refused(load(file("less.pt", {k: v for k, v in state.items() if k != name})), "doesn't fit")
        refused(load(file("more.pt", {**state, "mean_return": torch.zeros(1)})), "doesn't fit")
        refused(load(file("answers.pt", {**state, name: state[name] + 1.0})), "logits differ", model.LoadCheckFailed)
        odd = fresh()
        odd.register_buffer("mean_return", torch.zeros(1), persistent=False)
        refused(lambda: start.load(odd, net), "more state than its weights")
    return "a start from another network has every bit of it, an empty optimizer and the random numbers of a run from scratch; 12 other starts are refused"


def in_parts(device):
    """A minibatch in two parts and in one piece: the same gradient and the same numbers in the log. Halves whose advantages were each normalised by themselves would be another step."""
    tr = make(device, 3, lambda row: None, measure=False)
    b = rollout(tr)
    mb = torch.randperm(tr.batch_size, device=device)[: 2 * PART]
    halves, said = gradient(tr, b, mb)
    tr.at_once = 2 * PART
    one, says = gradient(tr, b, mb)
    each = sum(gradient(tr, b, part)[0] for part in mb.split(PART)) / 2
    far = off(halves, one)
    assert far < 1e-4 < off(each, one) / 10, "two halves give another gradient: off by %g (each normalised by itself: %g)" % (far, off(each, one))
    assert said.keys() == says.keys() and all(abs(said[k] - says[k]) < 1e-4 * max(1, abs(says[k])) for k in says), (said, says)
    return "a minibatch in two halves has the gradient of one piece within %.1g of its length" % far


class _Loud(_Game):
    """A game whose rewards are 40 times as large."""

    def step_wait(self):
        obs, reward, *rest = super().step_wait()
        return obs, 40 * reward, *rest


PLAYS = [0, 0, 1, 1]


def two_games(device, seed, log, **more):
    arm = settings.FOUR
    return make(device, seed, log, arm=arm, games=[_Game(picture(device), arm), _Loud(picture(device), arm)], plays=PLAYS, **more)


def alone(tr, b, of):
    """The gradient of these decisions as a training of their game alone makes it, cut to the limit."""
    g = gradient(tr, b, of)[0]
    return g * min(1.0, tr.cfg.max_grad_norm / (float(g.norm()) + 1e-6))


def each_alone(device):
    """The step of a minibatch of two games is the mean of the two gradients that each game's half gives alone, each cut by itself: so a loud game doesn't drown the other, as it does in one gradient for
    both. Every decision is used once an epoch, as many of each game in every minibatch."""
    tr = two_games(device, 13, lambda row: None, measure=False)
    b = rollout(tr)
    seen = [mb for mb, _ in tr._minibatches()]
    game = torch.tensor(PLAYS, device=device).repeat(STEPS)
    assert sorted(torch.cat(seen).tolist()) == list(range(tr.batch_size)), "a decision is left out, or comes twice"
    assert all(torch.equal(game[mb], torch.arange(len(mb), device=device) * 2 // len(mb)) for mb in seen), "a minibatch isn't half of each game"
    mb = seen[0]
    halves = [alone(tr, b, of) for of in mb.chunk(2)]
    tr.policy.train()
    with devices.conv_tf32(tr.conv_tf32):
        parts, _ = tr._each_game(b, mb)
    got = torch.cat([p.grad.reshape(-1).double() for p in tr.policy.parameters()])
    far = off(got, sum(halves) / 2)
    angle = float(halves[0] @ halves[1] / halves[0].norm() / halves[1].norm())
    assert far < 1e-4 and abs(float(parts["grad_cos"]) - angle) < 1e-3, "the step isn't the mean of the games' own: off by %g; the angle %g, not %g" % (far, float(parts["grad_cos"]), angle)
    pooled = off(alone(tr, b, mb), sum(halves) / 2)
    assert pooled > 100 * max(far, 1e-6), "one gradient for both games would pass for this: off by %g" % pooled
    # The angles, against gradients worked out here on the same pieces.
    b_adv, b_ret = b["adv"].reshape(STEPS, ENVS), b["ret"].reshape(STEPS, ENVS)
    before = whole(tr)
    angles = tr._angles(b_adv, b_ret)
    n = min(tr.minibatch_size // 2, tr.at_once, STEPS)  # a piece is one environment here: of 2 a game, as many each
    pieces = [gradient(tr, b, torch.arange(0, STEPS, STEPS // n, device=device) * ENVS + env)[0] for env in range(ENVS)]
    cos = lambda i, j: float(pieces[i] @ pieces[j] / pieces[i].norm() / pieces[j].norm())  # noqa: E731
    want = {"all/0": cos(0, 1), "all/1": cos(2, 3), "all/cross": sum(cos(i, j) for i in (0, 1) for j in (2, 3)) / 4}
    assert whole(tr) == before and all(abs(angles[k] - v) < 1e-3 for k, v in want.items()) and all(abs(v) <= 1.001 for v in angles.values()), (angles, want)
    # Every practice game counts in both measures: a change in any one alone is seen.
    shares = [tr._shares(b_adv, b_ret, of) for of in tr.of_game]
    for env in range(ENVS):
        other = b_ret.clone()
        other[:, env] += 1
        now, own = [tr._shares(b_adv, other, of) for of in tr.of_game], PLAYS[env]
        assert now[own] != shares[own] and now[1 - own] == shares[1 - own] and tr._angles(b_adv, other)["critic/%d" % own] != angles["critic/%d" % own], "environment %d isn't measured, or in the other game" % env
    # One game's critic errors turned around: only the angle between the games turns with them.
    turned, second = b_ret.clone(), torch.tensor(PLAYS, device=device) == 1
    turned[:, second] = 2 * b["values"].reshape(STEPS, ENVS)[:, second] - b_ret[:, second]
    against = tr._angles(b_adv, turned)
    assert len(angles) == 3 * 7 and angles["critic/cross"] > 0.5 and against["critic/cross"] < -0.5 and min(against["critic/0"], against["critic/1"]) > 0.5, (angles, against)
    return "two games' step is the mean of each one's own within %.1g of its length (one gradient for both: %.2g)" % (far, pooled)


def shared_goes_on(device):
    """A run of two games, saved and loaded, goes on as the one that stayed; the games' own numbers are there and are the right game's; exchanged game numbers are noticed."""
    batch, stays, loaded = ENVS * STEPS, [], []
    with tempfile.TemporaryDirectory() as tmp:
        a = two_games(device, 7, stays.append)
        a.train(until_step=2 * batch)
        path = os.path.join(tmp, "a.pt")
        a.save(path)
        a.train(until_step=5 * batch)
        b = two_games(device, 7, loaded.append)
        b.load(path)
        b.train(until_step=5 * batch)
    far = farthest(a, b)
    assert far <= (0 if device.type == "cpu" else 1e-4), "after a load the weights differ by %g" % far
    loud = lambda rows: [r["each"][1]["adv_std"] / r["each"][0]["adv_std"] for r in rows]  # noqa: E731
    assert min(loud(stays)) > 5, "the loud game's numbers aren't its own: %s" % loud(stays)
    wrong = []
    make(device, 7, wrong.append, arm=settings.FOUR, games=[_Game(picture(device), settings.FOUR), _Loud(picture(device), settings.FOUR)], plays=[1, 1, 0, 0]).train(until_step=batch)
    assert max(loud(wrong)) < 0.2, "exchanged games weren't noticed: %s" % loud(wrong)
    assert all({"grad_norm", "grad_clipped", "entropy", "entropy_bomb", "v_loss", "value_off", "truth", "explained_variance"} <= set(x) for r in stays for x in r["each"]) and all("grad_policy" in x for x in stays[1]["each"]) and "angles" in stays[1]
    assert all(abs(sum(x["entropy"] for x in r["each"]) / 2 - r["entropy"]) < 1e-5 for r in stays), "the games' entropies don't add up"
    ends, logs = [], ([], [])  # both straight through: a second call of `train` begins the games anew
    for log, more in zip(logs, ({}, {"norms_every": 0, "bomb": None})):
        ends.append(two_games(device, 7, log.append, **more))
        ends[-1].train(until_step=5 * batch)
    assert farthest(*ends) <= (0 if device.type == "cpu" else 1e-4) and "angles" in logs[0][1] and "angles" not in logs[1][1], "measuring two games changed the weights by %g" % farthest(*ends)
    return "a loaded run of two games goes on %s" % ("bit for bit" if far == 0 else "within %.2g" % far)


def same_kernels(device):
    """The fused kernels against PyTorch's own at 12 channels, on one batch. Both are within 3e-6 of float64 in every layer once float64 takes their ReLU and pooling decisions; what is left here are single
    near-ties that fall the other way (about 4e-4 at most on nine batches of an RTX 3080)."""
    ours, theirs = (make(device, 5, lambda row: None, kernels=k, measure=False) for k in ("fused", "torch"))
    b = rollout(ours)
    mb = torch.arange(2 * PART, device=device)
    far = off(gradient(ours, b, mb)[0], gradient(theirs, b, mb)[0])
    assert far < 1e-3, "the fused kernels' gradient is off by %g" % far
    return "the fused kernels' gradient at 12 channels is PyTorch's within %.1g of its length" % far


def goes_on(device, quick):
    """A run is saved, loaded in a new learner and goes on, against the same run going on where it is, in both arms: while the learning rate falls, after it, and with a change of course that
    only the loaded one is told of, which must differ from its first frame on and not before.

    On the CPU to the bit. The card's kernels may round otherwise from one learner to the next, so there within 1e-4."""
    found = []
    with tempfile.TemporaryDirectory() as tmp:
        for arm in (settings.FOUR, settings.TWO):
            batch, per = ENVS * STEPS, ENVS * STEPS * arm.every
            for at in ((1,) if arm is settings.FOUR else (FALL + 1,)) if quick else (1, FALL + 1):
                path, stays, loaded = os.path.join(tmp, "%s-%d.pt" % (arm.name, at)), [], []
                a = make(device, 7, stays.append, arm=arm)
                a.train(until_step=at * batch)
                a.save(path)
                was = whole(a)
                a.train(until_step=(at + 3) * batch)
                b = make(device, 7, loaded.append, arm=arm)
                b.load(path)
                assert whole(b) == was, "a loaded learner has other weights"
                b.train(until_step=(at + 3) * batch)
                x, y = ([[r.get(k) for k in KEYS] for r in rows] for rows in (stays[at:], loaded))
                assert len(x) == len(y) == 3 and whole(b) != was
                same, far = x == y and whole(a) == whole(b), farthest(a, b)
                assert same or device.type != "cpu", "the loaded run isn't the one that went on (from iteration %d): %s, %s" % (at, x, y)
                assert far <= 1e-4 and all(p[:4] == q[:4] for p, q in zip(x, y)), "after a load the weights differ by %g" % far
                for r in stays + loaded:
                    want = 2.5e-4 - 1.5e-4 * min(1, (r["iteration"] - 1) / FALL)
                    assert abs(r["lr"] - want) < 1e-12 and r["ent_coef"] == 0.01, (r["iteration"], r["lr"], r["ent_coef"])
                found.append("bit for bit" if same else "within %.2g" % far)
            told = []
            c = make(device, 7, told.append, arm=arm, changes=[{"from": (at + 1) * per, "over": per, "lr": None, "entropy": 0.0025}])
            c.load(path)
            c.train(until_step=(at + 3) * batch)
            assert [r["ent_coef"] for r in told] == [0.01, 0.01, 0.0025] and [r["lr"] for r in told] == [r["lr"] for r in loaded], told
    return "a loaded run goes on as the one that stayed: %s; a change of course begins at its frame" % ", ".join(found)


def watched(device):
    """What is only measured changes nothing, and adds up."""
    batch, rows, ends = ENVS * STEPS, [], []
    for more in ({}, {"norms_every": 0, "bomb": None}):
        rows.append([])
        tr = make(device, 9, rows[-1].append, **more)
        tr.train(until_step=6 * batch)
        ends.append(tr)
    far = farthest(*ends)
    assert far <= (0 if device.type == "cpu" else 1e-4), "measuring changed the weights by %g" % far
    assert all(abs(r["entropy_bomb"] + r["entropy_move_shot"] - r["entropy"]) < 1e-5 for r in rows[0]), "the parts of the entropy don't add up"
    norms = [r for r in rows[0] if "grad_both" in r]
    assert [r["iteration"] for r in norms] == [2, 4, 6] and all(abs(r["grad_policy"] - r["grad_critic"]) <= r["grad_both"] * (1 + 1e-5) <= (r["grad_policy"] + r["grad_critic"]) * (1 + 1e-4) for r in norms), norms
    return "measuring the entropy's and the gradient's parts left the weights %s" % ("as they were, bit for bit" if far == 0 else "within %.2g" % far)

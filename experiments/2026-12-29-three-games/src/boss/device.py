"""Checks of the learner on the device that trains (`main.py --device-check cuda`), which the speed test runs before anything else: a minibatch in parts, saving and loading, the schedules, and
the encoder's kernels at 12 channels. From 2026-12-24-long-run."""

from __future__ import annotations

import contextlib
import dataclasses
import os
import tempfile

import numpy as np
import torch
from gthrl import device as devices
from gthrun import entry, resume

from . import course, learner, model, settings, teaching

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


def make(device, seed, log, *, arm=settings.TWO, changes=(), kernels=None, games=None, envs=ENVS, **more):
    from gthrl.overlap import EnvGroups

    entry.seed_all(seed)
    hw = picture(device)
    policy = model.make_policy((*hw, 3), (True,) * 8, "toy").to(device)
    per = envs * STEPS * arm.every
    rates = lambda f: (course.value(f, (settings.RATE, settings.RATE_THEN, FALL * per), changes, "lr"), course.value(f, (settings.ENTROPY, settings.ENTROPY, per), changes, "entropy"))  # noqa: E731
    cfg = dataclasses.replace(settings.ppo_config(settings.FULL, arm), num_steps=STEPS, num_minibatches=2)
    how = {"at_once": PART, "norms_every": 2, "bomb": BOMB, **more}
    return learner.Learner(
        EnvGroups(games or [_Game(hw, arm), _Game(hw, arm)]), policy, cfg, every=arm.every, rates=rates, device=device, game_of_env=[0] * envs, total_steps=settings.CEILING, seed=seed, log=log, conv_tf32=False,
        encoder_kernels=kernels or settings.kernels(device.type), **how,
    )


def run(name, quick=False):
    """``quick``: one load per arm instead of two. Returns what was found; raises when a check fails."""
    device = devices.resolve(name)
    found = [stored_teacher(device)]  # turns TF32 off by itself
    with devices.conv_tf32(False):  # as `Trainer.train` does for itself: what is worked out here beside it must round alike
        found += [in_parts(device), goes_on(device, quick), watched(device), each_alone(device), shared_goes_on(device), taught(device), taught_goes_on(device), sides(device), three_games(device)]
    if device.type == "cuda":
        with devices.conv_tf32(False):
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
    return torch.cat([p.grad.reshape(-1).cpu().double() for p in tr.policy.parameters()]), {k: float(v) for k, v in parts.items()}


def off(a, b):
    """The length of the difference as a share of ``b``'s."""
    return float((a - b).norm() / b.norm())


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
    got = torch.cat([p.grad.reshape(-1).cpu().double() for p in tr.policy.parameters()])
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


def three_games(device):
    """Three games, a third of every minibatch each, with parts as in the training: a minibatch isn't whole parts of `at_once`, a game's share is. The step is the mean of the three gradients that each gives alone, with its own teacher's pull; the
    angles of every pair are those of the gradients worked out here; and a loaded run goes on as the one that stayed."""
    arm, plays, hw = settings.FOUR, [0, 0, 1, 1, 2, 2], picture(device)
    teachers = [frozen(device, 101 + k, 1000) for k in range(3)]

    def fresh(seed, log=lambda row: None, **more):
        games = [_Game(hw, arm), _Loud(hw, arm), _Game(hw, arm)]
        return make(device, seed, log, arm=arm, games=games, envs=len(plays), plays=plays, at_once=2 * PART, teach={"policies": teachers, "weight": 1.0, "fade": 10**9, "floor": 0.25}, **more)

    tr = fresh(13, measure=False)
    assert tr.minibatch_size == 3 * PART and tr.minibatch_size % tr.at_once, "not the training's case"
    b = rollout(tr)
    adv, ret = (b[k].reshape(STEPS, len(plays)) for k in ("adv", "ret"))
    game = torch.tensor(plays, device=device).repeat(STEPS)
    seen = [mb for mb, _ in tr._minibatches()]
    assert sorted(torch.cat(seen).tolist()) == list(range(tr.batch_size)) and all(game[mb].tolist() == [0] * PART + [1] * PART + [2] * PART for mb in seen), "a minibatch isn't a third of each game"
    cos = lambda x, y: float(x @ y / x.norm() / y.norm())  # noqa: E731
    # Without the teachers' part, as the angles are measured.
    angles, before = tr._angles(adv, ret), whole(tr)
    n = min(tr.minibatch_size // 3, tr.at_once, STEPS)
    pieces = [gradient(tr, b, torch.arange(0, STEPS, STEPS // n, device=device) * len(plays) + env)[0] for env in range(len(plays))]
    want = {"all/%d-%d" % (i, j): sum(cos(pieces[2 * i + k], pieces[2 * j + m]) for k in (0, 1) for m in (0, 1)) / 4 for i, j in learner.pairs(3)}
    want.update({"all/cross": sum(want.values()) / 3, **{"all/%d" % g: cos(pieces[2 * g], pieces[2 * g + 1]) for g in range(3)}})
    assert len(angles) == 7 * 7 and all(abs(angles[k] - v) < 1e-3 for k, v in want.items()) and whole(tr) == before, (angles, want)
    # With it.
    (tr.tlogits, _), tr.pull = tr._taught(b["obs"]), 1.0
    for g, policy in enumerate(teachers):
        off_by = [float((tr.tlogits[game == g] - outputs(p, b["obs"][game == g])).abs().max()) for p in teachers]
        assert off_by[g] < 1e-3 < 1e-2 < min(off_by[:g] + off_by[g + 1 :]), "game %d didn't get its own teacher: %s" % (g, off_by)
    b, mb = tr._batch(adv, ret), seen[0]
    with tr._pulled():
        thirds = [alone(tr, b, of) for of in mb.chunk(3)]
    tr.policy.train()
    with devices.conv_tf32(tr.conv_tf32):
        parts, _ = tr._each_game(b, mb)
    got = torch.cat([p.grad.reshape(-1).cpu().double() for p in tr.policy.parameters()])
    far, spoilt = off(got, sum(thirds) / 3), off(got, (thirds[0] + thirds[1]) / 2)
    assert far < 1e-4 < 1e-2 < spoilt, "the step isn't the mean of the three: off by %g (of two of them: %g)" % (far, spoilt)
    # Half as many pictures at once, the way out if the card is too small: the same step, in twice as many pieces.
    tr.at_once, calls, loss = PART // 2, [], tr._loss
    tr._loss = lambda b, at, w: calls.append(len(at)) or loss(b, at, w)
    with devices.conv_tf32(tr.conv_tf32):
        tr._each_game(b, mb)
    halves = torch.cat([p.grad.reshape(-1).cpu().double() for p in tr.policy.parameters()])
    del tr._loss
    tr.at_once = 2 * PART
    assert calls == [PART // 2] * 6 and off(halves, got) < 1e-4, "half as many pictures at once: %s, off by %g" % (calls, off(halves, got))
    crossed = {"grad_cos_%d-%d" % (i, j): cos(thirds[i], thirds[j]) for i, j in learner.pairs(3)}
    assert all(abs(float(parts[k]) - v) < 1e-3 for k, v in crossed.items()) and abs(float(parts["grad_cos"]) - sum(crossed.values()) / 3) < 1e-3, (parts, crossed)
    batch, stays, loaded = tr.batch_size, [], []
    with tempfile.TemporaryDirectory() as tmp:
        a, path = fresh(7, stays.append), os.path.join(tmp, "a.pt")
        a.train(until_step=2 * batch)
        a.save(path)
        a.train(until_step=5 * batch)
        c = fresh(7, loaded.append)
        c.load(path)
        c.train(until_step=5 * batch)
    apart = farthest(a, c)
    assert apart <= (0 if device.type == "cpu" else 1e-4) and len(stays[1]["each"]) == 3 and set(stays[1]["angles"]) == set(angles), "after a load the weights differ by %g" % apart
    return "three games' step is the mean of each one's own within %.1g of its length, and a loaded run goes on %s" % (far, "bit for bit" if apart == 0 else "within %.2g" % apart)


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


def frozen(device, seed, sure=100, hw=None):
    """A teacher: an untrained network of its own, with outputs far enough from even to be told from another's. With ``sure`` 1000 it is also so far from a fresh student that
    the distance taken the wrong way round is another number. ``hw``: the picture's size, when it isn't the one for ``device``."""
    entry.seed_all(seed)
    policy = model.make_policy((*(hw or picture(device)), 3), (True,) * 8, "toy").to(device)
    with torch.no_grad():
        for p in policy.actors.parameters():
            p.mul_(sure)
    return policy.eval().requires_grad_(False)


def stored_teacher(device, hw=None):
    """A made-up stored agent loads as a teacher on ``device``, at the training's picture size there: its outputs are the stored ones within `teaching.DEVICE_TOL`. They are as
    large as the real teachers' (about 20): the rounding of TF32 would move weaker ones by less than the limit, and pass. ``hw``: another picture size than ``device``'s."""
    hw = hw or picture(device)
    made, hwc = frozen(torch.device("cpu"), 103, 10000, hw), (*hw, 3)
    pictures = np.random.default_rng(103).integers(0, 255, (settings.FULL.probe_n + settings.PICTURES - 1, *hwc), dtype=np.uint8)
    batch = model.probe_batch(pictures, settings.FULL.probe_n)
    with tempfile.TemporaryDirectory() as tmp:
        x = {"path": os.path.join(tmp, "a.pt"), "probe": os.path.join(tmp, "probe.npy"), "snapshot_id": "made up"}
        np.save(x["probe"], pictures)
        resume.save_ckpt(x["path"], {"policy": made.state_dict(), "ref_logits": model.logits(made, batch, torch.device("cpu")), "snapshot_id": x["snapshot_id"]})
        (policy,) = teaching.load({"toy": x}, ["toy"], hwc, (True,) * 8, device)
        with devices.conv_tf32(False):
            gap = float((model.logits(policy, batch, device) - model.logits(made, batch, torch.device("cpu"))).abs().max())
    assert float(model.logits(made, batch, torch.device("cpu")).abs().max()) > 10, "the made-up teacher is weaker than the real ones"
    return "a stored teacher's outputs are the stored ones within %.1g" % gap


def distance(teacher, student):
    """KL(teacher || student) of outputs, a mean, worked out here in float64."""
    t, s = (torch.log_softmax(x.cpu().double(), -1) for x in (teacher, student))
    return float((t.exp() * (t - s)).sum(-1).mean())


def outputs(policy, obs):
    with torch.no_grad():
        return policy(obs, policy.initial_state(len(obs), obs.device), torch.zeros(len(obs), device=obs.device), torch.zeros(len(obs), dtype=torch.long, device=obs.device))[0]


def taught(device):
    """Each picture gets its own game's teacher; the step is the mean of the games' own gradients, each with its teacher's part before its cut; a teacher that is the student pulls with nothing; what is
    measured of the reward's and the critic's part is as without teachers; and the weight is the line's at every iteration, down to none where there is no floor."""
    per, pair = ENVS * STEPS * settings.FOUR.every, [frozen(device, 101, 1000), frozen(device, 102, 1000)]
    how = lambda policies, weight=1.0, fade=4 * per: {"teach": {"policies": policies, "weight": weight, "fade": fade, "floor": 0.0}}  # noqa: E731
    tr = two_games(device, 13, lambda row: None, measure=False, **how(pair))
    b = rollout(tr)
    adv, ret = b["adv"].reshape(STEPS, ENVS), b["ret"].reshape(STEPS, ENVS)
    plain_shares = [tr._shares(adv, ret, of) for of in tr.of_game]
    (tr.tlogits, even), tr.pull = tr._taught(b["obs"]), 1.0
    game = torch.tensor(PLAYS, device=device).repeat(STEPS)
    for g, policy in enumerate(pair):
        own, other = (float((tr.tlogits[game == g] - outputs(p, b["obs"][game == g])).abs().max()) for p in (policy, pair[1 - g]))
        assert own < 1e-3 < 100 * own + 1e-2 < other, "game %d's pictures didn't get its own teacher: off by %g, the other by %g" % (g, own, other)
        want = distance(tr.tlogits[game == g], torch.zeros_like(tr.tlogits[game == g]))
        assert abs(float(even[g]) - want) < 1e-4 * max(1, want) and want > 1e-3, "even buttons are %g from teacher %d, not %g" % (want, g, float(even[g]))
    b = tr._batch(adv, ret)
    mb = next(iter(tr._minibatches()))[0]
    tr.policy.train()
    with devices.conv_tf32(tr.conv_tf32):
        parts, _ = tr._each_game(b, mb)
        got = torch.cat([p.grad.reshape(-1).cpu().double() for p in tr.policy.parameters()])
        want = []
        for g, of in enumerate(mb.chunk(2)):  # by hand: the reward's loss, and the distance to this game's own teacher
            far = distance(outputs(pair[g], b["obs"][of]), outputs(tr.policy, b["obs"][of]))
            back = distance(outputs(tr.policy, b["obs"][of]), outputs(pair[g], b["obs"][of]))
            # The other way round must lie ten times the match's tolerance away, so that a turned distance can't pass as this one. How far it lies depends on the pictures drawn, and the card draws others
            # than the processor: 1.6% there, 2.9% here.
            assert abs(float(parts["distill_kl_0", g]) - far) < 1e-3 * far and far > 0.05 and abs(back - far) > 0.01 * far, "game %d: a distance of %g, not %g (the other way round %g)" % (g, float(parts["distill_kl_0", g]), far, back)
            tr.optimizer.zero_grad()
            tr._gradient(b, of)
            zeros = torch.zeros(len(of), device=device)
            student, teacher = torch.log_softmax(tr.policy(b["obs"][of], None, zeros, zeros.long())[0], -1), torch.log_softmax(outputs(pair[g], b["obs"][of]), -1)
            (teacher.exp() * (teacher - student)).sum(-1).mean().backward()
            grad = torch.cat([p.grad.reshape(-1).cpu().double() for p in tr.policy.parameters()])
            want.append(grad * min(1.0, tr.cfg.max_grad_norm / (float(grad.norm()) + 1e-6)))
    far = off(got, sum(want) / 2)
    assert far < 1e-3, "the taught step isn't the mean of the games' own: off by %g" % far
    # Measured with the teachers there: the reward's and the critic's part as without, and the pull's own.
    shares = [tr._shares(adv, ret, of) for of in tr.of_game]
    tol = 0 if device.type == "cpu" else 1e-3
    assert all(abs(x[k] - v) <= tol * v for x, y in zip(shares, plain_shares) for k, v in y.items()) and all(x["grad_pull"] > 1e-4 for x in shares) and "grad_pull" not in plain_shares[0], (shares, plain_shares)
    was, tr._pulled = tr._pulled, contextlib.nullcontext  # the fault: the teachers' part always in the loss, so also in the policy's
    tr.teacher_weight = [tr.pull]
    try:
        wrong = [tr._shares(adv, ret, of) for of in tr.of_game]
    finally:
        tr._pulled, tr.teacher_weight = was, []
    assert all(abs(x["grad_policy"] - y["grad_policy"]) > 1e-2 * y["grad_policy"] and x["grad_pull"] == 0 for x, y in zip(wrong, plain_shares)), "a pull that is logged as the policy's isn't noticed: %s" % wrong
    # The student itself as the teacher of the first game only.
    tr.teach["policies"] = [tr.policy, pair[1]]
    tr.tlogits = tr._taught(b["obs"])[0]
    b, (first, second) = tr._batch(adv, ret), [tr._shares(adv, ret, of)["grad_pull"] for of in tr.of_game]
    tr.optimizer.zero_grad()
    none = float(tr._each_game(b, mb)[0]["distill_kl_0", 0])
    assert abs(none) < 1e-6 and first < 1e-4 * second, "a teacher that is the student pulls: distance %g, a gradient of %g beside %g" % (none, first, second)
    # The weight, iteration by iteration, and the distance that falls while the teachers pull, and not without them. The teachers are as sure as the real ones: with weak ones, or one much weaker than the
    # other, chance or the stronger teacher decides how far a network of a few steps is from them.
    ends, pair = {}, [frozen(device, 101, 10000), frozen(device, 102, 10000)]
    for name, weight in (("pulled", 1.0), ("not", 1e-9)):
        rows = []
        tr = two_games(device, 13, rows.append, **how(pair, weight))
        tr.train(until_step=6 * ENVS * STEPS)
        ends[name] = rows
        assert np.allclose([r["each"][0]["pull_weight"] / weight for r in rows], [1, 0.75, 0.5, 0.25, 0, 0]) and tr.tlogits is None, [r["each"][0]["pull_weight"] for r in rows]
        assert all((x["pull_distance"] is None) == (r["iteration"] > 4) and ("grad_pull" in x) == (r["iteration"] in (2, 4)) for r in rows for x in r["each"]), rows
    last = {name: [x["pull_distance"] for x in rows[3]["each"]] for name, rows in ends.items()}
    assert all(p < 0.98 * n for p, n in zip(last["pulled"], last["not"])), "the network doesn't follow its teachers: at distances of %s, and of %s without them" % (last["pulled"], last["not"])
    return "each picture has its own game's teacher; the taught step is by hand within %.1g; the student as its own teacher: a distance of %.1g" % (far, none)


def taught_goes_on(device):
    """A run saved while the teachers pull, and loaded, goes on as the one that stayed, from the falling line on to the floor, where the teachers go on pulling."""
    batch, per, rows = ENVS * STEPS, ENVS * STEPS * settings.FOUR.every, ([], [])
    how = lambda: {"teach": {"policies": [frozen(device, 101), frozen(device, 102)], "weight": 1.0, "fade": 4 * per, "floor": 0.375}}  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "a.pt")
        a = two_games(device, 7, rows[0].append, **how())
        a.train(until_step=2 * batch)
        a.save(path)
        a.train(until_step=6 * batch)
        b = two_games(device, 7, rows[1].append, **how())
        b.load(path)
        b.train(until_step=6 * batch)
    far = farthest(a, b)
    pulls = [[(x["pull_weight"], x["pull_distance"]) for r in y for x in r["each"]] for y in (rows[0][2:], rows[1])]
    assert [p[0] for p in pulls[0]] == [w for w in (0.5, 0.375, 0.375, 0.375) for _ in range(2)] and all(p[1] > 0 for y in pulls for p in y), "the pull doesn't stay at its floor: %s" % pulls
    assert far <= (0 if device.type == "cpu" else 1e-4) and [p[0] for p in pulls[0]] == [p[0] for p in pulls[1]] and (device.type != "cpu" or pulls[0] == pulls[1]), "after a load in the pull the weights differ by %g: %s" % (far, pulls)
    return "a loaded run goes on %s from the falling pull to its floor" % ("bit for bit" if far == 0 else "within %.2g" % far)


def sides(device):
    """This experiment's two sides, from one saved state: the same network, optimizer and random state while both pulls are equal, others after it; and the distance to the teachers, also logged when they no longer pull, is worked
    out right, and measuring it changes nothing. To the bit on the card too: the runs are compared so (`trainer.Run.compare`)."""
    batch, per = ENVS * STEPS, ENVS * STEPS * settings.FOUR.every
    pair = [frozen(device, 101, 1000), frozen(device, 102, 1000)]
    how = lambda ends: {"teach": {"policies": pair, "weight": 1.0, "fade": per, "floor": 0.25, "ends": ends}}  # noqa: E731
    everything = lambda tr: model.digest_all([tr.policy.state_dict(), tr.optimizer.state_dict(), resume.rng_state(), devices.rng_state(device)])  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "a.pt")
        first = two_games(device, 7, lambda row: None, **how(None))
        first.train(until_step=2 * batch)
        first.save(path)

        def on(ends, to, **more):
            rows = []
            tr = two_games(device, 7, rows.append, **how(ends), **more)
            tr.load(path)
            tr.train(until_step=to * batch)
            return tr, everything(tr), rows

        ends = (3 * per, 5 * per)  # the 5th iteration begins half way down, the 6th and 7th at the end
        (a, was, _), (b, now, _) = on(None, 4), on(ends, 4)
        assert was == now, "the sides differ while their pulls are equal: the weights by %g" % farthest(a, b)
        (a, was, kept), (b, now, gone) = on(None, 7), on(ends, 7)
        apart = farthest(a, b)
        assert [r["each"][1]["pull_weight"] for r in gone] == [0.25, 0.25, 0.125, 0, 0] and {r["each"][1]["pull_weight"] for r in kept} == {0.25} and was != now and apart > 1e-5, "the pull's end changes nothing: %g" % apart
        # Measured every second iteration, at the 4th with a pull and at the 6th without one; and not at all.
        assert [("teacher_distance" in r["each"][0], r["each"][0]["pull_distance"] is None) for r in gone] == [(False, False), (True, False), (False, False), (True, True), (False, True)], gone
        c, bare, rows = on(ends, 7, norms_every=0)
        assert bare == now, "measuring the distance changes the training: the weights by %g" % farthest(b, c)
        assert not any("teacher_distance" in x for r in rows for x in r["each"])
    # The distance itself, by hand, on the pictures of a rollout and the network that played it.
    tr = two_games(device, 13, lambda row: None, measure=False, **how((0, per)))
    b, game = rollout(tr), torch.tensor(PLAYS, device=device).repeat(STEPS)
    draws = lambda: model.digest_all([resume.rng_state(), devices.rng_state(device)])  # noqa: E731
    drawn = draws()
    with devices.conv_tf32(tr.conv_tf32):
        far, even = tr._from_teachers()
        assert draws() == drawn, "measuring the distance draws random numbers"
        want = [distance(outputs(pair[g], b["obs"][game == g]), outputs(tr.policy, b["obs"][game == g])) for g in (0, 1)]
    assert all(abs(x - y) < 1e-3 * y for x, y in zip(far, want)) and abs(want[0] - want[1]) > 0.01 * want[0] and all(x > 0 for x in even), (far, want)
    return "both sides are one, bit for bit, while their pulls are equal, and %.2g apart after; measuring the distance to the teachers changes no bit" % apart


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

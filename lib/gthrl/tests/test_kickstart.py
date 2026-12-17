"""gthrl.kickstart on small made-up recordings: what is learned from, the critic's targets, both
kinds of policy, batches, resuming and the held-out measure."""

import contextlib
import functools

import numpy as np
import pytest
import torch

from gthrl import demos, kickstart
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head

SKIP = 4
OBS = (36, 36)
NAMES = ["y", "lives"]
TERMS = ["stage_clear", "life_loss", "score"]
REWARD = functools.partial(kickstart.score_rise_rewards, score_rise=1.0, life_loss=-1.0, stage_bonus=1.0)


class FakeDemo(demos.Demo):
    """A `Demo` of arrays instead of files."""

    def __init__(self, entry, labels, frames):
        self.entry, self._labels, self.frames = entry, labels, frames

    def __len__(self):
        return len(self.frames)

    def observations(self, samples):
        return self.frames[samples]

    def close(self):
        pass


class FakeSet:
    """Recordings made by `recording`, all of one sitting unless they say otherwise."""

    def __init__(self, recordings):
        self.parts = {r["entry"]["id"]: r for r in recordings}
        self.manifest = {"protocol": {"frameskip": SKIP}, "ram_names": NAMES, "reward_terms": TERMS, "demo_game": {"ship_y": [32, 272]}}

    def recordings(self):
        return [r["entry"] for r in self.parts.values()]

    def open(self, entry):
        r = self.parts[entry["id"]]
        return FakeDemo(entry, r["labels"], r["frames"])


def recording(name, n, *, lost=(), episode=0, ends=False, start=False, sitting=0, seed=0, **changes):
    """``n`` steps of one episode, a ship lost on each of the steps ``lost``."""
    rng = np.random.default_rng(seed)
    terms = np.zeros((n, 3), np.int64)
    terms[list(lost), 1] = 1
    labels = {
        "episode_frame": 1 + SKIP * np.arange(n),
        "action": np.zeros(n, np.int16),
        "valid": np.ones(n, bool),
        "in_episode": np.ones(n, bool),
        "start": np.arange(n) == 0 if start else np.zeros(n, bool),
        "episode": np.full(n, episode),
        "terminated": (np.arange(n) == n - 1) & ends,
        "covers": np.full(n, SKIP),
        "scene": np.zeros(n, bool),
        "reward_terms": terms,
        "ram": np.stack([np.full(n, 200), np.full(n, 2)], axis=1),
    }
    for k, (at, value) in changes.items():
        if k == "y":
            labels["ram"][at, 0] = value
        else:
            labels[k][at] = value
    frames = rng.integers(0, 256, (n, *OBS, 1), dtype=np.uint8)
    return {"entry": {"id": name, "sitting": sitting, "frames": SKIP * n}, "labels": labels, "frames": frames}


def choose(*recordings, before=3, gamma=0.5, unknown=0.01):
    return kickstart.select(FakeSet(recordings), drop_before_loss=before, reward=REWARD, gamma=gamma, unknown_weight=unknown)


def dropped(entry):
    return np.flatnonzero(~entry["learn"]).tolist()


# --- What to learn from


def test_the_steps_before_a_loss_are_dropped():
    out = choose(recording("a", 20, lost=[10], start=True))
    assert dropped(out["a"]) == [8, 9, 10]
    assert dropped(choose(recording("a", 20, lost=[10], start=True), before=5)["a"]) == [6, 7, 8, 9, 10]


def test_a_loss_just_after_a_join_counts_back_into_the_recording_before():
    a, b = recording("a", 20, start=True), recording("b", 20, lost=[1, 12])
    out = choose(a, b)
    assert dropped(out["a"]) == [19] and dropped(out["b"]) == [0, 1, 10, 11, 12]
    # Not into another sitting's, whose frames say nothing about this one's.
    b["entry"]["sitting"] = 1
    out = choose(a, b)
    assert dropped(out["a"]) == [] and dropped(out["b"]) == [0, 1, 10, 11, 12]


def test_scenes_invalid_steps_and_a_ship_flying_in_are_dropped():
    out = choose(recording("a", 20, start=True, scene=([3, 4], True), valid=([6], False), y=([8, 9], 31), action=([6], -1)))
    assert dropped(out["a"]) == [3, 4, 6, 8, 9]


# --- The critic's targets


def test_rewards_are_score_rise_reward_s():
    terms = {"stage_clear": np.array([0, 0, 1, 1, 0]), "life_loss": np.array([0, 0, 0, 1, 1]), "score": np.array([0, 700, 100, 100, 0])}
    assert REWARD(terms).tolist() == [0.0, 1.0, 2.0, -1.0, -1.0]


def returns(rewards, *, covers=None, episode=None, end=True, unknown=0.01):
    n = len(rewards)
    episode = np.zeros(n, int) if episode is None else np.array(episode)
    last = np.array([i == n - 1 or episode[i + 1] != episode[i] for i in range(n)])
    r, known = kickstart.discounted_returns(np.array(rewards, float), np.array(covers or [4] * n), episode, last & end, gamma=0.5, frameskip=4, unknown_weight=unknown)
    return r.tolist(), known.tolist()


def test_returns_by_hand():
    assert returns([1, 0, -1, 2]) == ([1 - 0.25 + 0.25, 0 - 0.5 + 0.5, -1 + 1, 2.0], [True] * 4)
    # A step that covers two steps' frames discounts what follows twice.
    assert returns([1, 0, 4], covers=[8, 4, 4])[0] == [1 + 0.25 * 2, 2.0, 4.0]
    # Nothing crosses an episode's end; steps outside episodes have no target.
    assert returns([1, 1, 8, 8], episode=[0, 0, 1, 1]) == ([1.5, 1.0, 12.0, 8.0], [True] * 4)
    assert returns([1, 1, 8], episode=[0, 0, -1])[1] == [True, True, False]


def test_targets_are_left_out_where_a_recording_is_cut_off():
    # What came after the cut weighs 0.5 ** (steps to it): under 0.2 from the third-last back.
    assert returns([0] * 5, end=False, unknown=0.2)[1] == [True, True, True, False, False]
    out = choose(recording("a", 10, start=True), recording("b", 10, ends=True))
    assert out["a"]["known"].all() and out["b"]["known"].all()  # the episode goes on in b
    out = choose(recording("a", 10, start=True), recording("b", 10, ends=False))
    assert out["a"]["known"].all() and out["b"]["known"].tolist() == [True] * 4 + [False] * 6


# --- Batches


def test_shuffled_batches_go_through_every_sample_once_per_pass():
    samples = np.arange(100, 110)
    b = kickstart.ShuffledBatches(samples, 4, seed=1)
    got = np.concatenate([b.batch(u)[0] for u in range(5)])
    assert sorted(got[:10]) == sorted(got[10:]) == samples.tolist() and got[:10].tolist() != got[10:].tolist()
    # Any update on its own, as after a resume.
    assert [kickstart.ShuffledBatches(samples, 4, seed=1).batch(u)[0].tolist() for u in (4, 2)] == [got[16:20].tolist(), got[8:12].tolist()]
    with pytest.raises(ValueError, match="no steps"):
        kickstart.ShuffledBatches([], 4, seed=1)


def test_stream_batches_follow_the_runs():
    runs = [(0, 7), (7, 12), (20, 33)]
    b = kickstart.StreamBatches(runs, streams=2, length=3, seed=0, updates=20)
    samples, starts = (np.concatenate([b.batch(u)[i].reshape(3, 2) for u in range(20)]) for i in (0, 1))
    ends = {stop - 1 for _, stop in runs}
    for s in range(2):
        assert starts[0, s]
        for t in range(1, 60):
            if starts[t, s]:
                assert samples[t - 1, s] in ends and samples[t, s] in {begin for begin, _ in runs}
            else:
                assert samples[t, s] == samples[t - 1, s] + 1
    assert set(samples.ravel()) == {i for r in runs for i in range(*r)}


# --- Training


def teachable(name, n, seed, **kw):
    """The action is the top half's brightness: action 1 where it is bright."""
    r = recording(name, n, start=True, ends=True, seed=seed, **kw)
    bright = np.random.default_rng(seed + 100).integers(0, 2, n)
    r["frames"][:, : OBS[0] // 2] = (bright * 200 + 20)[:, None, None, None]
    r["labels"]["action"][:] = bright
    return r


def policy(device, recurrent, stack):
    torch.manual_seed(0)
    return ActorCritic(make_encoder("nature", in_channels=stack, obs_hw=OBS), recurrent_hidden=recurrent, heads=[Head.of("g", [a < 3 for a in range(144)])]).to(device)


CFG = kickstart.ImitationConfig(batch_size=32, sequence_length=8, max_grad_norm=0.5, adam_eps=1e-5)


def data(device, stack, recordings):
    s = FakeSet(recordings)
    selected = kickstart.select(s, drop_before_loss=3, reward=REWARD, gamma=0.5, unknown_weight=0.01)
    return kickstart.Steps(s, s.recordings(), selected, frame_stack=stack, device=device)


def imitation(device, recurrent, stack, steps, *, updates, log=lambda r: None):
    return kickstart.Imitation(policy(device, recurrent, stack), steps, CFG, updates=updates, learning_rate=lambda shown: 1e-3, seed=4, log=log)


GPU_NOISE = 1e-3
"""How far apart the weights of two identical short trainings may end on a GPU, whose kernels don't repeat
bit for bit: 1.2e-4 at most in 56 pairs on TheaterPC."""
KINDS = pytest.mark.parametrize("recurrent,stack", [(None, 4), (64, 1)], ids=["stack", "lstm"])


@KINDS
def test_both_networks_learn_and_the_held_out_measure_sees_it(device, recurrent, stack):
    steps = data(device, stack, [teachable("a", 90, 1, lost=[40]), teachable("b", 70, 2)])
    unseen = data(device, stack, [teachable("c", 60, 3, lost=[30])])
    steps.returns = steps.returns * 30 + 8  # about the Gunbird set's
    guess = kickstart.action_frequencies(steps, [a < 3 for a in range(144)])
    rows = []
    im = imitation(device, recurrent, stack, steps, updates=120, log=rows.append)
    before = kickstart.held_out(im.policy, unseen, guess, chunk=16, block=8)
    assert before["ce"] > before["ce_frequencies"] and before["steps"] == 57
    while not im.done:
        im.step()
    after = kickstart.held_out(im.policy, unseen, guess, chunk=16, block=8)
    assert after["ce"] < 0.5 * after["ce_frequencies"] and after["accuracy"] > 0.9
    assert rows[-1]["steps"] == im.steps == 120 * 32 and rows[-1]["v_loss"] < 0.2 * rows[0]["v_loss"]
    assert after["margin"] == pytest.approx(after["ce_frequencies"] - after["ce"]) and 0 < after["margin_interval"][0] < after["margin"] < after["margin_interval"][1]
    # The measure doesn't depend on how a run is cut into chunks: the core's state is carried.
    assert kickstart.held_out(im.policy, unseen, guess, chunk=7, block=8)["ce"] == pytest.approx(after["ce"], rel=1e-3)


@KINDS
def test_masked_steps_teach_nothing(device, recurrent, stack):
    """Other labels on the dropped steps change no loss; on a learned step they do."""
    def losses(at):
        steps = data(device, stack, [teachable("a", 64, 1, lost=[20, 40])])
        if at is not None:
            steps.action[at], steps.returns[at] = 2, 50.0
        im = imitation(device, recurrent, stack, steps, updates=2)
        samples, starts = np.arange(16, 48), (np.arange(32) == 0) if recurrent else None
        ce, v, _, _ = im.losses(samples, starts, None if im.state is None else im.policy.initial_state(1, device))
        return ce.item(), v.item()

    want = losses(None)
    assert losses(slice(18, 21)) == want  # the last three steps to a loss
    assert losses(21)[0] != want[0] and losses(21)[1] != want[1]


def test_the_carried_core_state_equals_one_long_pass(device):
    steps = data(device, 1, [teachable("a", 40, 1), teachable("b", 25, 2), teachable("c", 31, 3)])
    im = imitation(device, 16, 1, steps, updates=6)
    parts, state = [], im.state
    with torch.no_grad():
        for u in range(6):
            samples, starts = im.batches.batch(u)
            at = torch.from_numpy(samples).to(device)
            logits, _, state = im.policy(steps.stacked(at), state, torch.from_numpy(starts).to(device).float(), torch.zeros_like(at))
            parts.append(logits.reshape(8, 4, -1))
        carried = torch.cat(parts)
        for s in range(4):
            samples, starts = im.batches.samples[:, s], im.batches.starts[:, s]
            at = torch.from_numpy(samples.copy()).to(device)
            whole, _, _ = im.policy(steps.stacked(at), im.policy.initial_state(1, device), torch.from_numpy(starts.copy()).to(device).float(), torch.zeros_like(at))
            torch.testing.assert_close(carried[:, s], whole, atol=1e-4, rtol=1e-4)
    assert im.batches.starts[1:].any()


def test_stacks_are_the_trainer_s(device):
    """Across a start inside the recording, against `gthrl.ppo.FrameStack` fed step by step."""
    from gthrl.ppo import FrameStack

    r = recording("a", 12, start=True, ends=True)
    r["labels"]["start"][5] = True
    steps = data(device, 4, [recording("z", 3, start=True, episode=5), r])
    stack = FrameStack(1, 4, (*OBS, 1), torch.device(device))
    for i in range(12):
        obs = torch.from_numpy(r["frames"][i : i + 1]).permute(0, 3, 1, 2).to(device)
        want = stack.push(obs, torch.tensor([i in (0, 5)], device=device))
        assert torch.equal(steps.stacked(torch.tensor([3 + i], device=device)), want), i


@KINDS
def test_resume_goes_on_exactly(device, recurrent, stack, tmp_path):
    steps = data(device, stack, [teachable("a", 90, 1), teachable("b", 70, 2)])
    ck = str(tmp_path / "im.pt")
    a = imitation(device, recurrent, stack, steps, updates=12)
    while not a.done:
        a.step()
        if a.update == 5:
            a.save(ck)
    b = imitation(device, recurrent, stack, steps, updates=12)
    b.load(ck)
    assert b.update == 5 and b.steps == 160
    while not b.done:
        b.step()
    for x, y in zip(a.policy.parameters(), b.policy.parameters()):
        torch.testing.assert_close(x, y, atol=0 if device == "cpu" else GPU_NOISE, rtol=0)
    with pytest.raises(ValueError, match="another run"):
        imitation(device, recurrent, stack, steps, updates=13).load(ck)


def test_phase_1_keeps_its_tf32_setting(tmp_path):
    steps, ck, before = data("cpu", 1, [teachable("a", 90, 1)]), str(tmp_path / "im.pt"), torch.backends.cudnn.allow_tf32
    make = lambda: imitation("cpu", None, 1, steps, updates=2)  # noqa: E731
    for on in (False, True):
        a, b, seen = make(), make(), []
        losses = a.losses
        a.losses = lambda *x: seen.append(torch.backends.cudnn.allow_tf32) or losses(*x)  # noqa: B023
        assert a.conv_tf32 is False  # unless asked for
        a.conv_tf32, b.conv_tf32 = on, not on
        assert a.step()["conv_tf32"] == on and seen == [on] and torch.backends.cudnn.allow_tf32 == before
        a.save(ck)
        b.load(ck)
        assert b.conv_tf32 == on
    old = torch.load(ck, weights_only=False)
    del old["conv_tf32"]
    torch.save(old, ck)
    b = make()
    b.load(ck)
    assert b.conv_tf32


def test_phase_1_keeps_its_encoder_kernels(tmp_path, monkeypatch):
    steps, ck, used = data("cpu", 1, [teachable("a", 90, 1)]), str(tmp_path / "im.pt"), []

    class Stand:  # the kernels need CUDA (tests/test_fused.py)
        def __init__(self, encoder, obs_chw, device):
            assert tuple(obs_chw) == tuple(steps.stacked(torch.tensor([0])).shape[1:])

        def used(self):
            used.append(True)
            return contextlib.nullcontext()

    monkeypatch.setattr(kickstart.fused, "Fused", Stand)
    make = lambda: imitation("cpu", None, 1, steps, updates=2)  # noqa: E731
    for kernels, other in (("torch", "fused"), ("fused", "torch")):
        a, b = make(), make()
        assert a.encoder_kernels == "torch" and a.fused is None  # unless asked for
        a._use_kernels(kernels)
        b._use_kernels(other)
        assert a.step()["encoder_kernels"] == kernels and bool(used) == (kernels == "fused")
        a.save(ck)
        b.load(ck)
        assert b.encoder_kernels == kernels and (b.fused is None) == (kernels == "torch")
    old = torch.load(ck, weights_only=False)
    del old["encoder_kernels"]
    torch.save(old, ck)
    b.load(ck)
    assert b.encoder_kernels == "torch"


@KINDS
def test_returns_of_any_size_leave_the_imitation_alone(device, recurrent, stack):
    """Gunbird's returns reach 30, and the value loss's gradient in the encoder was a hundred times the
    imitation's and more. The critic now learns from them without moving anything but itself."""
    def trained(scale, cls=kickstart.Imitation):
        steps = data(device, stack, [teachable("a", 90, 1), teachable("b", 70, 2)])
        steps.returns *= scale
        steps.returns += 8.0 * (scale > 1)
        im = cls(policy(device, recurrent, stack), steps, CFG, updates=8, learning_rate=lambda shown: 1e-3, seed=4, log=lambda r: None)
        while not im.done:
            im.step()
        return {k: v.cpu() for k, v in im.policy.state_dict().items()}

    class Together(kickstart.Imitation):
        def step(self):
            self.optimizer.zero_grad()
            samples, starts = self.batches.batch(self.update)
            ce, v, state, _ = self.losses(samples, starts, self.state)
            (ce + 0.5 * v).backward()
            torch.nn.utils.clip_grad_norm_(self.policy.parameters(), self.cfg.max_grad_norm)
            self.optimizer.step()
            self.state = None if state is None else tuple(s.detach() for s in state)
            self.update += 1

    def moved(a, b, critics):
        return max(float((a[k] - b[k]).abs().max()) for k in a if k.startswith("critics.") == critics)

    small, large = trained(1.0), trained(30.0)
    leak = moved(trained(1.0, Together), trained(30.0, Together), critics=False)  # what it was
    assert leak > 0.01 and moved(small, large, critics=True) > 0.001
    # Exact on the CPU. On TheaterPC's GPU two identical runs differed by up to 1.2e-4, and so did these.
    assert moved(small, large, critics=False) <= (0 if device == "cpu" else GPU_NOISE) < leak / 10


def test_the_margin_s_interval_and_the_parts():
    # A series of 8-step blocks, all 1 or all -1: blocks, not steps, are what is independent.
    x = np.repeat(np.random.default_rng(0).choice([-1.0, 1.0], 64), 8)
    low, high = kickstart.block_interval(x, block=8)
    by_step = kickstart.block_interval(x, block=1)
    assert low < x.mean() < high and (high - low) > 2 * (by_step[1] - by_step[0])
    assert kickstart.block_interval(np.full(20, 0.3), block=64) == pytest.approx((0.3, 0.3))
    steps = data("cpu", 1, [recording("a", 10, start=True, action=([0, 1, 2], 1))])
    f = kickstart.action_frequencies(steps, [a < 3 for a in range(144)])
    p = policy("cpu", None, 1)
    got = kickstart.held_out(p, steps, f, chunk=4, block=4, parts={"same": np.arange(144), "low": (np.arange(144) > 0).astype(int)})
    assert got["parts"]["same"] == pytest.approx({"ce": got["ce"], "ce_frequencies": got["ce_frequencies"]}, rel=1e-5)
    assert got["parts"]["low"]["ce_frequencies"] == pytest.approx(-(7 * np.log(8 / 13) + 3 * np.log(5 / 13)) / 10)
    assert got["parts"]["low"]["ce"] < got["ce"]


@KINDS
def test_a_network_that_sees_nothing_and_the_best_constant_guess(device, recurrent, stack):
    steps = data(device, stack, [teachable("a", 90, 1), teachable("b", 70, 2)])
    unseen = data(device, stack, [teachable("c", 60, 3)])
    guess = kickstart.action_frequencies(steps, [a < 3 for a in range(144)])
    own = np.bincount(unseen.action_np[unseen.learn_np]) / unseen.learn_np.sum()
    frame = steps.obs[0].clone()
    hidden = steps.blind(frame)
    assert (hidden.stacked(torch.arange(5, device=steps.device)) == hidden.stacked(torch.zeros(5, dtype=torch.long, device=steps.device))).all()
    assert not (steps.obs == frame).all()  # the steps themselves are as they were
    networks = []
    for d in (steps, hidden):
        im = imitation(device, recurrent, stack, d, updates=120)
        while not im.done:
            im.step()
        networks.append(im.policy)
    sees, blind = networks
    look = functools.partial(kickstart.held_out, frequencies=guess, chunk=16, block=8, mean_return=float(steps.returns[steps.known].mean()))
    a, b = look(sees, unseen), look(blind, unseen.blind(frame))
    assert a["ce_constant"] == b["ce_constant"] == pytest.approx(-(own[own > 0] * np.log(own[own > 0])).sum())
    assert a["ce_constant"] <= a["ce_frequencies"] and a["ce"] < 0.6 * a["ce_constant"] and b["ce"] > 0.9 * b["ce_constant"]
    lead = kickstart.against_blind(sees, unseen, blind, unseen.blind(frame), chunk=16, block=8)
    assert lead["margin"] == pytest.approx(b["ce"] - a["ce"], abs=1e-5) and 0 < lead["interval"][0] < lead["margin"] < lead["interval"][1]
    assert kickstart.against_blind(blind, unseen.blind(frame), blind, unseen.blind(frame), chunk=16, block=8) == {"margin": 0.0, "interval": [0.0, 0.0]}
    returns = unseen.returns[unseen.learn & unseen.known].cpu().double().numpy()
    assert a["value_error_constant"] == pytest.approx(((returns - float(steps.returns[steps.known].mean())) ** 2).mean(), rel=1e-4)
    with torch.no_grad():  # a critic that always says the mean is as good as the constant
        for q in sees.critics.parameters():
            q.zero_()
        list(sees.critics.parameters())[-1].fill_(float(steps.returns[steps.known].mean()))
    c = look(sees, unseen)
    assert c["value_error"] == pytest.approx(c["value_error_constant"], rel=1e-4)


def test_the_core_s_layer_norm_bounds_what_the_lstm_reads():
    make = lambda norm: ActorCritic(make_encoder("impala", in_channels=1, obs_hw=OBS), recurrent_hidden=16, heads=[Head.of("g", [True] * 3)], core_norm=norm)  # noqa: E731
    x, zero = torch.randint(0, 256, (4, 1, *OBS), dtype=torch.uint8), torch.zeros(4)
    for norm in (False, True):
        torch.manual_seed(0)
        p = make(norm)
        before = p(x, p.initial_state(4, "cpu"), zero, zero.long())[0]
        with torch.no_grad():
            for q in p.encoder.head.parameters():
                q.mul_(1000)
        after = p(x, p.initial_state(4, "cpu"), zero, zero.long())[0]
        assert torch.allclose(before, after, atol=1e-4) == norm
    assert not any("core_norm" in k for k in make(False).state_dict())  # earlier checkpoints load
    with pytest.raises(ValueError, match="recurrent"):
        ActorCritic(make_encoder("impala", in_channels=1, obs_hw=OBS), recurrent_hidden=None, heads=[Head.of("g", [True] * 3)], core_norm=True)


def test_action_frequencies():
    r = recording("a", 10, start=True, action=([0, 1, 2], 1))
    steps = data("cpu", 1, [r])
    f = kickstart.action_frequencies(steps, [a < 3 for a in range(144)])
    np.testing.assert_allclose(f[:4], [8 / 13, 4 / 13, 1 / 13, 0])
    assert kickstart.held_out(policy("cpu", None, 1), steps, f, chunk=4, block=4)["ce_frequencies"] == pytest.approx(-(7 * np.log(8 / 13) + 3 * np.log(4 / 13)) / 10)
    with pytest.raises(ValueError, match="outside"):
        kickstart.action_frequencies(steps, [a == 0 for a in range(144)])

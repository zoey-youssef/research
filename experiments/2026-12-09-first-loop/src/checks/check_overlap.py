"""The speed work's invariants (plan.md, "Plan changes", 2026-12-10), on the test core:

1. Equality with the lockstep trainer. With a deterministic stub policy (its action a function
   of the observation and, for the recurrent stub, of a per-environment counter its state
   carries and a done resets), `overlap.OverlapTrainer` on two groups and lib/gthrl's lockstep
   `Trainer` on one vector env fill identical buffers over three rollouts: observations, frame
   stacks, actions, log-probs, values, rewards, dones, advantages, returns, the LSTM state, the
   finished games in the same order and the reward-term sums. The real policies sample with
   torch's RNG, once per group instead of once per step, so their actions can't be compared
   exactly (overlap.py's docstring); the stub is what makes equality testable.
2. On-policy, every transition once. With each arm's real policy, every buffer entry is written
   (sentinels before the rollout), and the update's first forward over the whole rollout (as
   `Trainer._update` makes it, the LSTM from the rollout's initial state) gives the stored
   log-probs and values back.
3. The evaluator's lower priority. A worker of the evaluator's pool runs below the trainer's
   priority, and a 2-game evaluation there gives the same games as at normal priority.

Each part is shown able to fail on a planted mutant (wrong group seeds, the LSTM state not
written back, no frame-stack restart at an episode's end, a group's observation stored from
the other group, a pool without the lower priority)."""

import os
import tempfile

KIND = "assertion"
WHAT = "on the test core, the overlapped rollout (2 groups, and 1) fills the same buffers, LSTM states, finished games and term sums as the lockstep Trainer over 3 rollouts with a deterministic stub policy (stack 4 and recurrent); with each arm's real policy every buffer entry is written and the update's forward returns the stored log-probs and values; the evaluator's pool workers run below normal priority (at the trainer's once set to normal) and play the same games as at normal priority; planted mutants (group seeds, LSTM state, stack restart, swapped observations, no lower priority) fail"

ROLLOUTS = 3
ON_POLICY_TOL = {"cpu": 1e-4, "cuda": 1e-3}
"""How far the update's forward may be from the rollout's: the same weights on a different batch
size (CUDA may pick other kernels, TF32 included). The planted mutants give gaps of order 1."""
STEPS = 32
ENVS = 4


def _stub_class():
    import torch
    from torch import nn

    class Stub(nn.Module):
        """A deterministic policy with exact integer arithmetic, per sample: its logits and
        value come from a weighted sum of the observation's bytes (and the recurrent counter),
        and it acts greedily, so its actions don't depend on the batch it is in."""

        def __init__(self, n_actions, recurrent):
            super().__init__()
            self.w = nn.Parameter(torch.zeros(1))
            self.n_actions = n_actions
            self.head_names = ["stub"]
            self.lstm = object() if recurrent else None

        @property
        def recurrent(self):
            return self.lstm is not None

        def initial_state(self, n, device):
            if self.lstm is None:
                return None
            z = torch.zeros(1, n, 1, dtype=torch.float64, device=device)
            return (z, z.clone())

        def forward(self, obs, state, done, game):
            x = obs.reshape(obs.shape[0], -1).to(torch.int64)
            weights = torch.arange(x.shape[1], device=x.device) % 7 + 1
            f = (x * weights).sum(1)
            if state is not None:
                h = state[0][0, :, 0] * (1.0 - done.to(torch.float64)) + 1.0
                state = (h.view(1, -1, 1), state[1] + 1.0)
                f = f + 13 * h.to(torch.int64)
            a = torch.arange(self.n_actions, device=x.device)
            logits = ((f.unsqueeze(1) + 31 * a) % 97).to(torch.float32)
            return logits, (f % 1000).to(torch.float32), state

        def act(self, obs, state, done, game, action=None):
            logits, values, state = self(obs, state, done, game)
            logp = torch.log_softmax(logits, -1)
            if action is None:
                action = logits.argmax(-1)
            return action, logp.gather(1, action.unsqueeze(1)).squeeze(1), torch.zeros_like(values), values, logits, state

    return Stub


def _mutants():
    import torch

    import overlap

    class GroupSeeds(overlap.OverlapTrainer):
        """Every group reset with the whole's first seeds."""

        def _reset_envs(self):
            groups = self.envs.groups
            real = [g.reset for g in groups]
            for g in groups:
                g.reset = lambda seed=None, _r=g.reset, **kw: _r(seed=self.seed * 1_000_003 + self.iteration * self.n, **kw)
            try:
                return super()._reset_envs()
            finally:
                for g, r in zip(groups, real):
                    g.reset = r

    class StaleState(overlap.OverlapTrainer):
        """The LSTM state isn't written back after a group acts."""

        def _act(self, g, step):
            keep = None if self.state is None else (self.state[0].clone(), self.state[1].clone())
            super()._act(g, step)
            if keep is not None:
                self.state[0].copy_(keep[0])
                self.state[1].copy_(keep[1])

    class NoRestart(overlap.OverlapTrainer):
        """The frame stack isn't refilled where an episode ends."""

        def _finish(self, g, step):
            stack = self.g_stack[g]
            push = stack.push
            stack.push = lambda obs, reset: push(obs, torch.zeros_like(reset))
            try:
                return super()._finish(g, step)
            finally:
                stack.push = push

    class Swapped(overlap.OverlapTrainer):
        """Group 0's buffer rows hold group 1's observations."""

        def _act(self, g, step):
            super()._act(g, step)
            if g == 0:
                self.obs[step, self.envs.slices[0]] = self.g_obs[1]

    return {"group seeds": GroupSeeds, "stale LSTM state": StaleState, "no stack restart": NoRestart, "swapped observations": Swapped}


def _config(frame_stack):
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    return PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": STEPS, "num_minibatches": 2, "gamma": 0.995, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": frame_stack})


def _collect(trainer, rollouts=ROLLOUTS):
    """Runs ``rollouts`` rollouts directly (no update) and returns what each filled."""
    import torch

    trainer.game_np = trainer.game.cpu().numpy()
    trainer._reset_envs()
    out = []
    for _ in range(rollouts):
        adv, ret, fin = trainer._rollout()
        out.append({
            "obs": trainer.obs.clone(), "actions": trainer.actions.clone(), "logprobs": trainer.logprobs.clone(), "values": trainer.values.clone(),
            "rewards": trainer.rewards.clone(), "dones": trainer.dones.clone(), "adv": adv.clone(), "ret": ret.clone(),
            "state": None if trainer.state is None else torch.cat([s.clone() for s in trainer.state]),
            "finished": fin, "terms": trainer.readouts.take_term_sums(), "global_step": trainer.global_step,
        })
    return out


def _differences(a, b):
    import torch

    bad = []
    for r, (x, y) in enumerate(zip(a, b)):
        for k in x:
            u, v = x[k], y[k]
            same = (u is None and v is None) if u is None or v is None else torch.equal(u, v) if isinstance(u, torch.Tensor) else u == v
            if not same:
                bad.append("rollout %d: %s" % (r, k))
    return bad


def _equality(spec, stub_cls, recurrent, trainer_cls, device="cpu", groups=2):
    """(differences between lockstep and ``trainer_cls`` on 2 groups, games finished)."""
    import games
    import overlap
    from gtharness.vecenv import ProcessVecEnv
    from gthrl.ppo import Trainer

    cfg = _config(1 if recurrent else 4)
    kw = dict(device=device, game_of_env=[0] * ENVS, teachers=[], total_steps=ROLLOUTS * ENVS * STEPS, seed=3, log=None)
    lock = ProcessVecEnv([games.factory(spec)] * ENVS, autoreset_mode="SameStep", copy=False, spin_wait=0.0)
    try:
        ref = _collect(Trainer(lock, stub_cls(lock.single_action_space.n, recurrent).to(device), cfg, **kw))
    finally:
        lock.close()
    grp = overlap.make_groups(games.factory(spec), ENVS, groups, 0.0)
    try:
        got = _collect(trainer_cls(grp, stub_cls(grp.single_action_space.n, recurrent).to(device), cfg, **kw))
    finally:
        grp.close()
    return _differences(ref, got), sum(len(r["finished"]) for r in ref)


def _on_policy(spec, arm, trainer_cls, device="cpu"):
    """The largest |update forward - stored| of log-probs and values, and the buffer entries
    left unwritten, after one rollout of ``arm``'s real policy on 2 groups."""
    import torch

    import games
    import model
    import overlap

    mask = tuple(bool(x) for x in games.action_mask(games.game_config(spec)))
    env = games.make_env(spec)
    obs_hwc = tuple(env.observation_space.shape)
    env.close()
    torch.manual_seed(5)
    policy = model.make_policy(arm, obs_hwc, mask, spec.game).to(device)
    cfg = _config(model.ARMS[arm]["frame_stack"])
    grp = overlap.make_groups(games.factory(spec), ENVS, 2, 0.0)
    try:
        tr = trainer_cls(grp, policy, cfg, device=device, game_of_env=[0] * ENVS, teachers=[], total_steps=ENVS * STEPS, seed=4, log=None)
        tr.game_np = tr.game.cpu().numpy()
        tr._reset_envs()
        for buf, fill in ((tr.obs, 0), (tr.actions, -1), (tr.logprobs, float("nan")), (tr.values, float("nan")), (tr.rewards, float("nan")), (tr.dones, float("nan"))):
            buf.fill_(fill)
        sentinel_obs = tr.obs.clone()
        policy.eval()
        tr._rollout()
    finally:
        grp.close()
    unwritten = int((tr.actions < 0).sum()) + sum(int(torch.isnan(b).sum()) for b in (tr.logprobs, tr.values, tr.rewards, tr.dones))
    # An observation row left all zeros where a real frame is never all zeros would show here.
    unwritten += int((tr.obs.reshape(STEPS, ENVS, -1) == sentinel_obs.reshape(STEPS, ENVS, -1)).all(-1).sum())
    b = lambda t: t.reshape(-1, *t.shape[2:])  # noqa: E731  the update's flattening
    state = None if not policy.recurrent else tr.initial_state
    with torch.no_grad():
        _, logp, _, value, _, _ = policy.act(b(tr.obs), state, b(tr.dones), tr.game.repeat(STEPS), b(tr.actions))
    gap = max(float((logp - b(tr.logprobs)).abs().max()), float((value - b(tr.values)).abs().max()))
    return gap, unwritten


def _priority_and_games(spec, smoke):
    """(the parent's and an evaluator pool worker's priority, a mutant pool worker's, whether
    the pool's 2-game evaluation equals the in-process one)."""
    import types

    import numpy as np
    import psutil
    from gthrun import resume

    import evaljob
    import games
    import model
    import pipeline
    from checks import _spawnprobe

    me = types.SimpleNamespace(ctx=types.SimpleNamespace(scale=pipeline.SMOKE), low_priority=True)
    mask = tuple(bool(x) for x in games.action_mask(games.game_config(spec)))
    env = games.make_env(spec)
    obs_hwc = tuple(env.observation_space.shape)
    env.close()
    arm = "nature-stack4"
    with tempfile.TemporaryDirectory() as d:
        probe = os.path.join(d, "probe.npy")
        np.save(probe, games.probe_frames(spec, mask, n=4, frame_stack_max=4, seed=12345))
        import torch

        torch.manual_seed(6)
        policy = model.make_policy(arm, obs_hwc, mask, spec.game)
        make_cpu = lambda: model.make_policy(arm, obs_hwc, mask, spec.game)  # noqa: E731
        batch = model.probe_batch(np.load(probe), 4, 4)
        state, ref, _ = model.reference(policy, make_cpu, batch, torch.device("cpu"))
        snap = os.path.join(d, "snap.pt")
        resume.save_ckpt(snap, {"policy": state, "ref_logits": ref, "snapshot_id": "check", "step": 0, "nominal": 0, "arm": arm})
        job = dict(kind="eval5", run="check", arm=arm, nominal_step=0, snapshot=snap, snapshot_id="check", obs_hwc=list(obs_hwc), mask=list(mask), spec=spec, probe=probe, seeds=(1000, 1001))
        here = evaljob.run(job)
        with pipeline.Evaluator._processes(me, 1) as pool:
            worker = pool.submit(_spawnprobe.priority).result(timeout=300)
            there = pool.submit(evaljob.run, job).result(timeout=600)
        me.low_priority = False  # after the pilot's evaluator rule chose normal priority
        with pipeline.Evaluator._processes(me, 1) as pool:
            normal = pool.submit(_spawnprobe.priority).result(timeout=300)
        import concurrent.futures as cf
        import multiprocessing

        with cf.ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as plain:  # the mutant: no initializer
            mutant = plain.submit(_spawnprobe.priority).result(timeout=300)
    strip = lambda r: [{k: v for k, v in g.items() if k != "recording"} for g in r["games"]]  # noqa: E731
    return _spawnprobe.priority(), worker, normal, mutant, strip(here) == strip(there) and here["summary"] == there["summary"]


def _lower(a, b):
    """Whether priority ``a`` is below ``b`` (POSIX: a higher niceness; Windows: a priority
    class lower in psutil's order)."""
    if os.name == "nt":
        import psutil

        rank = [psutil.IDLE_PRIORITY_CLASS, psutil.BELOW_NORMAL_PRIORITY_CLASS, psutil.NORMAL_PRIORITY_CLASS, psutil.ABOVE_NORMAL_PRIORITY_CLASS, psutil.HIGH_PRIORITY_CLASS, psutil.REALTIME_PRIORITY_CLASS]
        return rank.index(a) < rank.index(b)
    return a > b


def run(smoke):
    import games
    import overlap

    core = os.environ.get("FIRST_LOOP_TESTCORE")
    assert core, "FIRST_LOOP_TESTCORE is unset (run.sh sets it)"
    spec = games.EnvSpec.of(games.TESTCORE, games.SMOKE_PROTOCOL, core_path=core)
    stub = _stub_class()
    mut = _mutants()
    out = []

    import torch

    devices = ["cpu"] + (["cuda"] if torch.cuda.is_available() else [])  # the run's device too
    for device in devices:
        for recurrent in (False, True):
            diff, ended = _equality(spec, stub, recurrent, overlap.OverlapTrainer, device)
            assert not diff, "the overlapped rollout differs from the lockstep one (%s stub, %s): %s" % ("recurrent" if recurrent else "stack-4", device, diff[:6])
            assert ended > 0, "no game ended in the compared rollouts: the autoreset path went untested"
            out.append("%s stub on %s: equal over %d rollouts, %d games ended" % ("recurrent" if recurrent else "stack-4", device, ROLLOUTS, ended))
        # One group: the full run's setting when the pilot's evaluator rule picks it.
        for recurrent in (False, True):
            diff, _ = _equality(spec, stub, recurrent, overlap.OverlapTrainer, device, groups=1)
            assert not diff, "the 1-group rollout differs from the lockstep one (%s stub, %s): %s" % ("recurrent" if recurrent else "stack-4", device, diff[:6])
        out.append("1 group on %s: equal" % device)
    for name, recurrent in (("group seeds", False), ("stale LSTM state", True), ("no stack restart", False)):
        diff, _ = _equality(spec, stub, recurrent, mut[name])
        assert diff, "the equality test missed the planted mutant %r" % name

    import model

    for device in devices:
        tol = ON_POLICY_TOL[device]
        for arm in model.ARMS:
            gap, unwritten = _on_policy(spec, arm, overlap.OverlapTrainer, device)
            assert unwritten == 0, "%s on %s: %d buffer entries left unwritten by the overlapped rollout" % (arm, device, unwritten)
            assert gap < tol, "%s on %s: the update's forward differs from the rollout's log-probs/values by %.3g (tolerance %g)" % (arm, device, gap, tol)
    for name, arm in (("swapped observations", "impala-stack4"), ("stale LSTM state", "impala-lstm")):
        gap, _ = _on_policy(spec, arm, mut[name])
        assert gap >= ON_POLICY_TOL["cuda"], "the on-policy test missed the planted mutant %r (gap %.3g)" % (name, gap)
    out.append("every arm on-policy, every transition written (%s)" % ", ".join(devices))

    parent, worker, normal, mutant, same = _priority_and_games(spec, smoke)
    assert _lower(worker, parent), "the evaluator's pool worker runs at priority %r, not below the trainer's %r" % (worker, parent)
    assert normal == parent, "at normal priority the evaluator's pool worker runs at %r, not the trainer's %r" % (normal, parent)
    assert not _lower(mutant, parent), "the priority test can't tell a plain pool worker (%r) from the evaluator's (parent %r)" % (mutant, parent)
    assert same, "a 2-game evaluation at the evaluator's lower priority differs from one at normal priority"
    out.append("evaluator worker priority %r below %r (back at %r when set to normal), same games" % (worker, parent, normal))
    return "; ".join(out) + "; planted mutants fail"


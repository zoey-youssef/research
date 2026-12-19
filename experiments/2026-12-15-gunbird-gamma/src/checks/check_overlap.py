"""The overlapped rollout and the kickstart's pull with the run's own network and settings, on every device
this machine has (lib/gthrl's tests compare it with the lockstep trainer on stand-in policies)."""

import os

import games

KIND = "assertion"
WHAT = "with the network and a teacher of the same shape, on 2 environment groups, at both rollout lengths, with the updates' kernels of each device and the turns: the update's forward returns the rollout's stored log-probs and values, and the teacher's one long pass its stored logits; a trainer whose stored log-probs are another network's fails; saving and loading mid-fade gives the same weights, optimizer and pull"

TOL = {"cpu": 1e-4, "mps": 1e-3, "cuda": 1e-3}
"""The same weights on another batch size; the planted mistake gives gaps of order 0.01 and more."""


def trainer(spec, arm, device, cls, seed=4):
    import tempfile
    import uuid

    import torch
    from gthrl.overlap import make_groups
    from gthrl.ppo import LinearDecay, Teacher
    from gthrl.turns import Turns

    import model
    import settings

    sc = settings.SMOKE
    mask = tuple(bool(x) for x in games.action_mask(games.game_config(spec)))
    h, w = spec.settings["obs_size"]
    torch.manual_seed(5)
    make = lambda: model.make_policy((h, w, 1), mask, spec.game).to(device)  # noqa: E731
    policy, teacher = make(), make()
    envs = make_groups(games.factory(spec), sc.num_envs, 2, 0.0)
    tr = cls(envs, policy, settings.ppo_config(sc, arm), device=device, game_of_env=[0] * sc.num_envs, teachers=[Teacher(teacher, LinearDecay(0.5, 0, 8 * sc.batch(arm)), 1.0, {0: 0})], total_steps=sc.schedule_steps, seed=seed, log=lambda r: None, turns=Turns(os.path.join(tempfile.gettempdir(), "gunbird-gamma-check-%d-%s" % (os.getpid(), uuid.uuid4().hex)), max_turn_s=60, log=print), conv_tf32=False, encoder_kernels=settings.kernels(device))
    return tr, envs


def gaps(tr):
    """The largest difference of the update's and a long teacher pass's numbers from what the
    second of two rollouts stored."""
    import torch

    tr.game_np = tr.game.cpu().numpy()
    tr._reset_envs()
    tr.policy.eval()
    tr._rollout()
    start = None if tr.teacher_state[0] is None else tuple(s.clone() for s in tr.teacher_state[0])
    tr._rollout()
    flat = lambda t: t.reshape(-1, *t.shape[2:])  # noqa: E731
    game = tr.game.repeat(tr.cfg.num_steps)
    with torch.no_grad():
        _, logp, _, value, _, _ = tr.policy.act(flat(tr.obs), tr.initial_state if tr.policy.recurrent else None, flat(tr.dones), game, flat(tr.actions))
        logits, _, _ = tr.teachers[0].policy(flat(tr.obs), start, flat(tr.dones), game)
    allowed = logits > -1e8
    return max(float((logp - flat(tr.logprobs)).abs().max()), float((value - flat(tr.values)).abs().max()), float((logits - flat(tr.teacher_logits[0]))[allowed].abs().max()))


def run(smoke):
    import tempfile

    import torch
    from gthrl.device import available
    from gthrl.overlap import OverlapTrainer

    core = os.environ.get("GUNBIRD_GAMMA_TESTCORE")
    assert core, "GUNBIRD_GAMMA_TESTCORE is unset (run.sh sets it)"
    spec = games.EnvSpec.of(games.TESTCORE, dict(games.SMOKE_PROTOCOL, max_episode_frames=40), core_path=core)  # games end inside the rollouts

    class Other(OverlapTrainer):
        def _rollout(self):
            out = super()._rollout()
            with torch.no_grad():
                next(iter(self.policy.encoder.parameters())).add_(0.05)  # as if the update began before the rollout's end
            return out

    devices = ["cpu"] + (["cuda"] if "cuda" in map(str, available()) else [])
    for device in devices:
        for arm in ("C", "LR", "V"):
            tr, envs = trainer(spec, arm, device, OverlapTrainer)
            try:
                gap = gaps(tr)
                assert gap < TOL[device], "%s on %s: off by %.3g" % (arm, device, gap)
                with tempfile.TemporaryDirectory() as d:
                    ck = os.path.join(d, "ck.pt")
                    tr.train(until_step=3 * tr.batch_size, checkpoint_path=ck, checkpoint_every=1)
                    want = {k: v.clone() for k, v in tr.policy.state_dict().items()}, tr.optimizer.state_dict()["state"][0]["exp_avg"].clone(), tr.teachers[0].weight_at(tr.global_step)
                    tr.train(until_step=4 * tr.batch_size)
                    tr.load(ck)
                    got = tr.policy.state_dict(), tr.optimizer.state_dict()["state"][0]["exp_avg"], tr.teachers[0].weight_at(tr.global_step)
                    assert all(torch.equal(want[0][k], got[0][k]) for k in want[0]) and torch.equal(want[1], got[1]) and want[2] == got[2] and 0 < got[2] < 0.5, "%s on %s: a checkpoint didn't come back as it was" % (arm, device)
            finally:
                envs.close()
    tr, envs = trainer(spec, "C", "cpu", Other)
    try:
        assert gaps(tr) >= TOL["cuda"], "the other network wasn't found"
    finally:
        envs.close()
    return "3 arms and their teachers on %s; the planted other network found" % ", ".join(devices)

"""plan.md, "Plan changes": phase 1's check can fail. A network that never sees a frame must not pass it,
and one that learned from the frames must. Only the stack network is asked to pass: the LSTM learns
nothing here even with the frames, as in the pilot of phase 1, since its gates saturate."""

import dataclasses
import functools
import os
import tempfile

import games

KIND = "assertion"
WHAT = "phase 1's own training, picking and judging, both networks, on made-up recordings whose frames show the action and whose held-out action frequencies differ from the training ones: the stack network that sees passes; a blind one from another seed, judged against the blind control, fails; so does it when the judging recording's frequencies are the training ones"


def recording(n, shares, actions, hw, seed):
    """`gthrl.kickstart.Steps` of ``n`` steps in one run: an action held for 4 steps, drawn by
    ``shares``, and shown by which strip of the frame is bright."""
    import numpy as np
    import torch
    from gthrl import demos, kickstart

    rng = np.random.default_rng(seed)
    which = np.repeat(rng.choice(len(actions), -(-n // 4), p=shares), 4)[:n]
    obs = rng.integers(0, 40, (n, 1, *hw), dtype=np.uint8)
    for i, k in enumerate(which):
        obs[i, 0, :, 4 + 12 * k : 12 + 12 * k] = 255
    s = object.__new__(kickstart.Steps)
    s.device, s.n, s.runs = torch.device("cpu"), n, [(0, n)]
    s.obs, s.action_np, s.learn_np = torch.from_numpy(obs), np.asarray(actions)[which], np.ones(n, bool)
    s.action, s.learn, s.known = torch.from_numpy(s.action_np), torch.ones(n, dtype=torch.bool), torch.ones(n, dtype=torch.bool)
    s.returns = torch.from_numpy(rng.normal(8, 5, n)).float()
    s.index = None
    start = np.arange(n) == 0
    s.by_stack = functools.partial(demos.stack_indices, start, np.arange(n))
    return s


def run(smoke):
    if smoke:
        return "left to the full checks, which the full run starts with"
    import numpy as np
    import torch
    from gthrun import entry

    import context
    import settings
    import trainer

    core = os.environ.get("GUNBIRD_2X2_TESTCORE")
    assert core, "GUNBIRD_2X2_TESTCORE is unset (run.sh sets it)"
    said = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ctx = context.Context({
            "id": "check", "commit": "", "scale": "full", "spec": dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=core), "state": tmp, "progress": tmp,
            "device": "cpu", "phase1_slack": 0.0, "held_out": settings.HELD_OUT,
        })
        ctx.scale = dataclasses.replace(settings.FULL, imitation_batch=64, imitation_length=16, imitation_save_every=16, pretrain_steps=10_240)
        actions, hw = np.flatnonzero(ctx.mask)[:5], ctx.obs_hwc[:2]
        usual, other = [0.4, 0.3, 0.15, 0.1, 0.05], [0.1, 0.2, 0.2, 0.2, 0.3]
        for cell in ("stack-kick", "lstm-kick"):
            def network(seed, blind):
                r = trainer.Run(ctx, {"name": "%s-seed%d-%s" % (cell, seed, blind), "cell": cell, "seed": seed, "throwaway": False, "stop_steps": None, "pretrain_steps": None, "scheduler": None}, lambda line: None)
                r.check_stop = lambda save: None
                r.ppo = dataclasses.replace(r.ppo, learning_rate=1e-3)  # the made-up task is learned in fewer updates
                os.makedirs(r.rd)
                entry.seed_all(seed)
                policy = r.new_policy()
                data = [d.blind(frame) if blind else d for d in (train, pick)]
                r.learn(policy, *data)
                return policy

            train, pick, judge, usual_judge = (recording(n, p, actions, hw, i) for i, (n, p) in enumerate(((1500, usual), (400, other), (400, other), (400, usual))))
            stack = settings.ppo_config(ctx.scale, settings.CELLS[cell]["network"]).frame_stack
            for s in (train, pick, judge, usual_judge):
                s.index = torch.as_tensor(np.asarray(s.by_stack(stack)))
            frame = train.obs[0].clone()
            control = network(1, True)
            unseeing = network(2, True)
            cases = [("blind", unseeing, False, judge), ("blind, usual frequencies", unseeing, False, usual_judge)]
            if cell == "stack-kick":
                cases.append(("sees", network(1, False), True, judge))
            for name, policy, passes, where in cases:
                blind = name != "sees"
                got = trainer.judged(policy, control, train, where.blind(frame) if blind else where, where.blind(frame), ctx)
                assert got["passed"] == passes, "%s, %s: %s" % (cell, name, got)
                said.append("%s %s %+.3f" % (cell, name, got["held_out"]["ce_constant"] - got["held_out"]["ce"]))
    return "nats better than the best constant guess: " + ", ".join(said)

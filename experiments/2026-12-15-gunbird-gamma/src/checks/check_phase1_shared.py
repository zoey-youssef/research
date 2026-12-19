"""The five arms at gamma 0.995 of a seed start from the same network (plan.md, "Phase 1 is shared")."""

import json
import os
import tempfile

import games
import settings

KIND = "assertion"
WHAT = "two real phase 1s of one seed, trained by the trainers' own code on made-up recordings: every arm's starting policy and frozen teacher are, bit for bit, its phase 1's network, the same one for the five arms at 0.995 and another for GLR; the returns each critic learned are sums worked out step by step at its own gamma; a teacher changed under a started run is refused"


def returns_by_hand(reward, start, end, gamma):
    total, out = 0.0, [0.0] * (end - start)
    for t in reversed(range(start, end)):
        total = float(reward[t]) + gamma * total
        out[t - start] = total
    return out


def run(smoke):
    import functools

    import numpy as np
    import psutil
    import torch
    from gthrl import demos, kickstart
    from gthrun import resume

    import context
    import model
    import smoke as made
    import trainer

    core = os.environ.get("GUNBIRD_GAMMA_TESTCORE")
    assert core, "GUNBIRD_GAMMA_TESTCORE is unset (run.sh sets it)"
    spec = dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=core)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ctx = context.Context({
            "id": "check", "commit": "", "scale": "smoke", "spec": spec, "state": os.path.join(tmp, "state"), "progress": os.path.join(tmp, "progress"), "device": "cpu", "phase1_slack": 5.0, "hooks": {},
            "demos": os.path.join(tmp, "demos", "set"), "demos_sha256": made.make_demos(spec, os.path.join(tmp, "demos"), jobs=2), "held_out": made.HELD_OUT,
        })
        os.makedirs(ctx.state)
        np.save(ctx.path("probe.npy"), games.probe_frames(ctx.spec, ctx.mask, n=ctx.scale.probe_n, frame_stack_max=4, seed=12345))
        me = [os.getpid(), psutil.Process().create_time()]

        def job(arm):
            start = settings.run_name(settings.phase1_of(arm), 1) if arm in settings.ARMS else None
            return {"name": settings.run_name(arm, 1), "arm": arm, "seed": 1, "throwaway": False, "stop_steps": None, "pretrain_steps": None, "start": start, "checkpoint_every": 1, "kill_at": None, "gpu_cap_gb": None, "beside": [], "scheduler": me}

        class Looks(trainer.Run):
            def reinforce(self, policy, teachers):
                self.began = model.digest(policy.state_dict()), model.digest(teachers[0].policy.state_dict())

        def go(arm):
            r = Looks(ctx, job(arm), lambda line: None)
            os.makedirs(r.rd, exist_ok=True)
            r.go()
            return r

        for p in settings.PHASE1S:
            go(p)
        own = {}
        for p in settings.PHASE1S:
            with open(os.path.join(ctx.run_dir(settings.run_name(p, 1)), "phase1.json"), encoding="utf-8") as f:
                own[p] = json.load(f)["digest"]
        assert own["P995"] != own["P999"]
        for a in settings.ARMS:
            assert go(a).began == (own[settings.phase1_of(a)],) * 2, "%s doesn't start from its phase 1" % a
        assert {a for a in settings.ARMS if go(a).began[0] == own["P995"]} == {"C", "V", "L", "R", "LR"}

        # What the critics were taught.
        demoset, reward = demos.DemoSet(ctx.d["demos"]), functools.partial(kickstart.score_rise_rewards, **games.WEIGHTS)
        seen = {}
        for p in settings.PHASE1S:
            gamma = settings.ppo_config(ctx.scale, p).gamma
            kw = dict(drop_before_loss=settings.KICK["drop_before_loss"], reward=reward, unknown_weight=settings.KICK["unknown_weight"])
            chosen, unit = kickstart.select(demoset, gamma=gamma, **kw), kickstart.select(demoset, gamma=0.0, **kw)
            seen[p], n = [], 0
            for e in demoset.recordings():
                got, r, known = chosen[e["id"]]["returns"], unit[e["id"]]["returns"], chosen[e["id"]]["known"]
                for t in np.flatnonzero(known):
                    if t + 1 < len(got) and known[t + 1] and got[t] != r[t]:  # with gamma 0 a return is its step's reward
                        assert abs(got[t] - r[t] - gamma * got[t + 1]) < 1e-3, (p, e["id"], t)
                        n += 1
                seen[p].append(np.asarray(got))
            assert n > 10, "only %d steps to compare" % n
        assert any(np.abs(a - b).max() > 1e-3 for a, b in zip(*seen.values())), "the two gammas taught the same returns"

        path = os.path.join(ctx.run_dir("P995-seed1"), "teacher.pt")
        ck = resume.load_ckpt(path)
        w = next(v for v in ck["policy"].values() if v.is_floating_point()).view(-1)
        w[0] = torch.nextafter(w[0], torch.tensor(float("inf")))
        resume.save_ckpt(path, ck)
        try:
            go("L")
        except ValueError:
            pass
        else:
            raise AssertionError("a run went on from a changed phase 1")
    return "5 arms start from one network and GLR from another, %d later returns at each gamma; a moved weight refused" % n

"""The trial's pass marks (plan.md, "The trial"), read from what the runs logged up to `Scale.trial_steps`. The scheduler judges them itself once both runs are there, so nothing
waits for a person to look. Torch-free. Whether the alarms arrive is tested on the Mac, by hand."""

from __future__ import annotations

import os

import numpy as np

from . import control, progress, reward, settings, truth

NEAR = 1e-3
"""A game's logged return is a sum of 32-bit numbers."""


def wrong(e):
    """What is wrong with a finished game's pay, worked out again from its counts, or None."""
    n = lambda k: e["terms"].get(k, 0)  # noqa: E731
    want = sum(w * n(k) for k, w in reward.weights().items())
    if n("shut_paid"):
        return "%d steps still paid after the first boss was outlasted" % n("shut_paid")
    if abs(want - e["return"]) > NEAR * max(1.0, abs(want)):
        return "it was paid %.4f, not %.4f" % (e["return"], want)
    if n("first_wait") and n("stage"):
        return "it was paid %d stage bonuses after the first boss was outlasted" % n("stage")
    if n("first_kill") and not n("stage"):
        return "it was paid no stage bonus for its kill"
    if n("stage") and not n("first_kill"):
        return "it was paid a stage bonus without a kill of the first boss"
    if not n("first_wait") and (n("shut_scroll") or n("shut_stage") or n("shut_scored")):
        return "pay was held back though no boss was outlasted"
    return None


LISTED = 20


def paid(episodes):
    """The reward's mark for one run: {"ok", "why", ...}. The kill's points without the memory's sign, and the sign without the points where no outlasted boss explains it, don't miss
    the mark: they are counted, each by itself, and their games are listed."""
    bad, kills, outlasted, apart = [], 0, 0, {"points_without_sign": [], "sign_without_points": [], "outlasted_without_sign": []}
    for e in episodes:
        n, why = lambda k, t=e["terms"]: t.get(k, 0), wrong(e)
        kills += n("first_kill")
        outlasted += n("first_wait")
        sign = n("sign_alone") - (n("clears") - n("kills"))  # a boss that goes by itself has the sign and no points
        for key, k in (("points_without_sign", n("points_alone")), ("sign_without_points", max(sign, 0)), ("outlasted_without_sign", max(-sign, 0))):
            if k:
                apart[key].append([e["global_step"], k])
        if why:
            bad.append("a game at step %d: %s" % (e["global_step"], why))
    short = kills < settings.KILLS_LEAST or outlasted < settings.OUTLASTED_LEAST
    return {
        "ok": not bad and not short, "why": bad[:5] + (["untested: only %d kills and %d outlasted games" % (kills, outlasted)] if short else []), "games": len(episodes), "kills": kills, "outlasted": outlasted,
        **{key: {"times": sum(k for _, k in found), "games": len(found), "first_games_at_step": [at for at, _ in found[:LISTED]]} for key, found in apart.items()},
    }


def mean(rows, key):
    xs = [r[key] for r in rows if r.get(key) is not None]
    return float(np.mean(xs)) if xs else None


def between(rows, a, b):
    """The rows of the iterations that end after step ``a`` and up to ``b`` of the policy's training."""
    return [r for r in rows if a < r["step"] <= b]


def judged(ok, **more):
    return {"ok": bool(ok), **more}


def randomness(rows, scale):
    T = scale.trial_steps
    first, last, policy = [r for r in rows if r["critic_only"]], between(rows, T * 7 / 8, T), between(rows, 0, T)
    a, b, least, most = mean(first, "entropy_move_shot"), mean(last, "entropy_move_shot"), min(r["entropy_move_shot"] for r in policy), max(r["commonest_action"] for r in policy)
    return judged(a - b >= settings.FALLS_BY, at_first=a, at_last=b), judged(least >= settings.ENTROPY_LEAST and most <= settings.ACTION_MOST, least_entropy=least, commonest_action=most)


def critic(rows, scale):
    """[the mark in full games, which decides on the discount; the one in late games, which only finds a broken critic]."""
    T = scale.trial_steps
    sums, out = [r["truth"] for r in between(rows, T * 3 / 4, T)], []
    for kind, least in settings.CRITIC_LEAST.items():
        got = truth.score(sums, (kind,))
        out.append(judged(got is not None and got["explained"] >= least, least=least, chance=truth.chance(sums, (kind,)), **(got or {})))
    return out


def whole(rows, resumes, pauses):
    """No iteration is missing or twice, every start came back with what was saved, and none lost more than its own cause may cost: `trainer.Run.ended_by` notes it with every start.
    ``pauses``: how many pauses there were."""
    its, exact = [r["iteration"] for r in rows], [r["exact"] for r in resumes]
    lost = {cause: [r["lost"] for r in resumes if r["cause"] == cause] for cause in ("pause", "left", "kill")}
    most = {"pause": settings.LOST_BY_PAUSE, "left": settings.LOST_BY_PAUSE, "kill": settings.LOST_BY_KILL}
    gapless = its == list(range(1, len(its) + 1))
    return judged(
        gapless and all(x is not False for x in exact) and any(exact) and all(x <= most[c] for c, xs in lost.items() for x in xs) and lost["kill"] and lost["pause"] and pauses >= 1,
        iterations=len(its), gapless=gapless, starts=len(resumes), exact=exact, lost=lost, killed=len(lost["kill"]), pauses=pauses)


def timed(rows, times, on_card):
    """The share of the iterations with their times, the card's among them, and the run's own speed: its median."""
    have = {t["iteration"] for t in times if t.get("kind") == "iteration" and t.get("cpu") and (t.get("gpu") or not on_card)}
    its = {r["iteration"] for r in rows}
    share = len(have & its) / max(len(its), 1)
    return share, float(np.median([r["sps_recent"] for r in rows if not r["critic_only"]]))


def growth(xs, ys, to):
    """What the growth over steps ``xs`` leads to at step ``to``, counting only as much of it as is surely there: the lower end of the slope's one-sided 99.5% range over the means of
    `settings.GROWTH_PARTS` parts. Neighbouring looks resemble each other; the parts' means hardly do."""
    parts = settings.GROWTH_PARTS
    x, y = (np.array([p.mean() for p in np.array_split(np.asarray(v, dtype=float), parts)]) for v in (xs, ys))
    d = x - x.mean()
    slope = float((d * y).sum() / (d * d).sum())
    rest = y - y.mean() - slope * d
    sure = slope - settings.GROWTH_T * float(np.sqrt((rest**2).sum() / (parts - 2) / (d * d).sum()))
    return float(np.median(ys) + max(sure, 0.0) * (to - np.median(xs)))


def grown(looks, key, scale, steps_at, runs):
    """(the most of every look while something ran, where its growth leads at the run's end, how many looks that rests on). For the growth a look counts from a quarter of the trial on,
    with every run there and none started within `Scale.settle_s`: a trainer that has just begun hasn't filled its memory. ``steps_at(t)``: the step at a time."""
    seen = [x for x in looks if x.get(key) is not None and x["running"]]
    if not seen:
        return None, None, 0
    late = [(steps_at(x["t"]), x[key]) for x in seen if len(x["running"]) == runs and x["youngest_s"] is not None and x["youngest_s"] >= scale.settle_s]
    late = [(s, v) for s, v in late if s >= scale.trial_steps / 4]
    most, xs = max(x[key] for x in seen), sorted({s for s, _ in late})
    if len(late) < max(scale.looks_least, 2 * settings.GROWTH_PARTS) or len(xs) < 2 * settings.GROWTH_PARTS:
        return most, None, len(late)
    return most, growth([s for s, _ in late], [v for _, v in late], scale.length), len(late)


def judge(ctx):
    """{"passed", "runs": {run: {mark: ...}}, "memory", "speed"}, once every run is at `Scale.trial_steps`."""
    sc, on_card, out, speeds, clock = ctx.scale, ctx.d["device"] == "cuda", {}, [], []
    pauses = sum(r["what"] == "pause" for r in progress.read_jsonl(ctx.path(control.LOG)))
    for name in ctx.runs:
        rd = ctx.run_dir(name)
        read = lambda f, rd=rd: progress.read_jsonl(os.path.join(rd, f))  # noqa: E731
        rows = [r for r in read("curve.jsonl") if r["step"] <= sc.trial_steps]
        upto = rows[-1]["global_step"]
        resumes = [r for r in read("resumes.jsonl") if r["iteration"] <= rows[-1]["iteration"]]
        falls, holds = randomness(rows, sc)
        full, late = critic(rows, sc)
        share, sps = timed(rows, read("times.jsonl"), on_card)
        speeds.append(sps)
        out[name] = {"reward": paid([e for e in read("episodes.jsonl") if e["global_step"] <= upto]), "randomness falls": falls, "no collapse": holds, "critic": full, "critic at the boss": late, "pause and kill": whole(rows, resumes, pauses), "time log": judged(share >= settings.TIMED_LEAST, share=share)}
        clock.append(([r["t"] for r in rows], [r["step"] for r in rows]))
    steps_at = lambda t: min(float(np.interp(t, *c)) for c in clock)  # noqa: E731
    looks = progress.read_jsonl(ctx.path("memory.jsonl"))
    ram, card = (grown(looks, key, sc, steps_at, len(ctx.runs)) for key in ("private_gb", "gpu_gb"))
    under = lambda got, most: got[0] is not None and got[0] <= most and (got[1] <= most if got[1] is not None else not sc.looks_least)  # noqa: E731
    shared = {"memory": judged(under(ram, settings.RAM_CAP_GB) and (not on_card or under(card, settings.GPU_STOP_GB)), ram_gb=ram, card_gb=card), "speed": judged(sum(speeds) >= settings.SPS_LEAST, steps_per_s=sum(speeds))}
    return {"passed": all(m["ok"] for r in out.values() for m in r.values()) and all(m["ok"] for m in shared.values()), "at": sc.trial_steps, "runs": out, **shared}


def missed(found):
    """What wasn't met, in words."""
    if "error" in found:
        return ["not judged: " + found["error"]]
    return ["%s: %s" % (run, k) for run, r in found["runs"].items() for k, m in r.items() if not m["ok"]] + [k for k in ("memory", "speed") if not found[k]["ok"]]

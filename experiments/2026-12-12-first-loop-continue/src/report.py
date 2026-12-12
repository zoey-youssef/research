"""results.json's metrics and results.md's sections, made from the run's own state files
(`pipeline`'s layout), never from hand-copied numbers (plan.md, "What is measured")."""

from __future__ import annotations

import os
import statistics

import numpy as np
from gthrun import results as RES

import criteria
import games
import pipeline
import progress

BOOT_N, BOOT_SEED, LEVEL = 10_000, 0, 0.95


def boot_mean(xs):
    """The 95% percentile bootstrap interval of the mean over games (plan.md: 10,000 resamples,
    seed 0, the generator made fresh for each interval): (low, high, level)."""
    xs = np.asarray(xs, np.float64)
    idx = np.random.default_rng(BOOT_SEED).integers(0, len(xs), (BOOT_N, len(xs)))
    lo, hi = np.quantile(xs[idx].mean(1), [(1 - LEVEL) / 2, (1 + LEVEL) / 2])
    return float(lo), float(hi), LEVEL


def _num(v, nd=0):
    return "n/a" if v is None else format(v, ",.%df" % nd)


def _g(v, nd=3):
    return "n/a" if v is None else ("%." + str(nd) + "g") % v


def lives_per_10k(played):
    """Lives lost per 10,000 agent steps over whole games."""
    steps = sum(g["length"] for g in played)
    return 1e4 * sum(g["lives_lost"] or 0 for g in played) / steps if steps else None


def played_frames(played, frameskip):
    """The mean frames per game without the reset's boot and no-op frames."""
    return statistics.fmean(frameskip * g["length"] for g in played)


def game_numbers(played, frameskip):
    """plan.md's measures over a set of whole games."""
    return {
        "games": len(played),
        "score_mean": statistics.fmean(g["score"] for g in played),
        "frames_mean": statistics.fmean(g["frames"] for g in played),
        "played_frames_mean": played_frames(played, frameskip),
        "stage_mean": statistics.fmean(g["stage"] for g in played),
        "past_stage1_rate": statistics.fmean(float(g["stage"] >= 1) for g in played),
        "lives_lost_per_10k_steps": lives_per_10k(played),
    }


def bins(iterations, episodes, *, width, batch, frameskip, weights):
    """The training log by ``width`` steps (a million): a row belongs to the bin whose upper
    end is the first multiple of ``width`` at or past its step, as in first-loop's results.md."""
    out = []
    which = lambda r: -(-r["global_step"] // width)  # noqa: E731
    for k in range(1, max(map(which, iterations), default=0) + 1):
        it = [r for r in iterations if which(r) == k]
        eps = [e for e in episodes if which(e) == k]
        if not it:
            continue
        steps = batch * len(it)
        terms, shares = progress.weighted_terms(it, weights)
        counts = {t: sum(progress.step_terms(r)[t] for r in it) for t in progress.TERMS}
        shot, held = sum(r["shot_steps"] for r in it), sum(r["shot_held_steps"] for r in it)
        ev = [r["explained_variance"] for r in it if r["explained_variance"] == r["explained_variance"]]
        mean = lambda key: statistics.fmean(r[key] for r in it)  # noqa: E731
        out.append({
            "from": (k - 1) * width, "to": k * width, "steps": steps, "games": len(eps),
            **({m: v for m, v in game_numbers(eps, frameskip).items() if m not in ("games", "lives_lost_per_10k_steps")} if eps else dict.fromkeys(("score_mean", "frames_mean", "played_frames_mean", "stage_mean", "past_stage1_rate"))),
            "lives_lost_per_10k_steps": 1e4 * counts["life_loss"] / steps, "points_per_1k_steps": 1e3 * counts["score"] / steps,
            "entropy": mean("entropy"), "explained_variance": statistics.fmean(ev) if ev else None, "approx_kl": mean("approx_kl"), "clipfrac": mean("clipfrac"),
            "shot_share": shot / steps, "shot_held_share": held / shot if shot else None, "presses_per_1k_steps": 1e3 * (shot - held) / steps,
            **{"share_" + t: shares[t] for t in progress.TERMS},
        })
    return out


def pools_used(ctx):
    """The evaluator pool sizes this run's invocations used (`pipeline.note_pool`)."""
    return pipeline._json(ctx.path("eval_pool.json"))["used"]


def deviations(ctx):
    """A full run's deviations from plan.md that the run itself can see."""
    other = [n for n in pools_used(ctx) if n != pipeline.FULL.pool]
    if ctx.d["scale"] != "full" or not other:
        return []
    return ["the evaluator pool ran %s process(es) (--eval-pool), not the pilot's %d; the results don't depend on it (games are merged by seed), the wall clock does" % (", ".join(map(str, other)), pipeline.FULL.pool)]


def assemble(ctx):
    """(metrics, sections, extra) of a finished run for `Run.write`; ``extra`` is results.json's
    ``run_settings``, ``rule`` and ``training`` (the bins)."""
    sc, skip = ctx.scale, ctx.spec.frameskip
    name, rd = pipeline.run_name(*pipeline.RUN), ctx.run_dir(*pipeline.RUN)
    final = pipeline.valid_result(ctx, name, sc.total_steps, "final")
    if final is None:
        raise RuntimeError("%s has no valid final evaluation" % name)
    gate = pipeline._json(ctx.path("pilot", "gate.json"))
    rnd = pipeline._json(ctx.path("random.json"))
    start = pipeline._json(ctx.path("start-checks.json"))
    s = final["summary"]
    now, then, rand = (game_numbers(g, skip) for g in (final["games"], gate["games"], rnd["rows"]))
    out = criteria.outcome(s)
    n = s["games"]

    it = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
    eps = progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))
    table = bins(it, eps, width=sc.snap_every, batch=sc.num_envs * sc.num_steps, frameskip=skip, weights=games.GUNBIRD_WEIGHTS)
    at_start = next(b for b in table if b["to"] == sc.start_steps)
    last = table[-1]

    M = RES.metric
    metrics = {
        "score_mean": M(s["score_mean"], "points", n, boot_mean([g["score"] for g in final["games"]])),
        "frames_mean": M(s["frames_mean"], "frames", n, boot_mean([g["frames"] for g in final["games"]])),
        "past_stage1_rate": M(s["past_stage1_rate"], "1", n),
        "stage_mean": M(s["stage_mean"], "stages", n),
        "clear_rate": M(s["clear_rate"], "1", n),
        "lives_lost_per_10k_steps": M(now["lives_lost_per_10k_steps"], "lives", n),
        "played_frames_mean": M(now["played_frames_mean"], "frames", n),
    }
    for prefix, d in (("pilot_", then), ("random_", rand)):
        for k, unit in (("score_mean", "points"), ("frames_mean", "frames"), ("past_stage1_rate", "1"), ("stage_mean", "stages"), ("lives_lost_per_10k_steps", "lives"), ("played_frames_mean", "frames")):
            metrics[prefix + k] = M(d[k], unit, d["games"])
    own = [r for r in it if r["iteration"] > -(-sc.start_steps // (sc.num_envs * sc.num_steps))]  # after the pilot's last
    secs = sum(r["rollout_s"] + r["update_s"] for r in own)
    if secs > 0:
        metrics["training_sps"] = M(sc.num_envs * sc.num_steps * len(own) / secs, "steps/s", 1)

    at = lambda step: "%gM" % (step / 1e6) if step >= 1e5 else "%d" % step  # noqa: E731
    a, b = at(sc.start_steps), at(sc.total_steps)
    ci = lambda k: " [%s, %s]" % tuple(_num(metrics[k]["ci"][e]) for e in ("low", "high"))  # noqa: E731
    sections = [("Outcome", [
        "**%s.** The rule (plan.md, first match wins): %s." % (out.capitalize(), criteria.RULE),
        "",
        "The final evaluation at %d steps, %d games (seeds %d to %d): frames_mean %s, score_mean %s, past_stage1_rate %s. What follows by the plan: %s." % (
            final["step"], n, sc.full_seeds[0], sc.full_seeds[-1], _num(s["frames_mean"], 1), _num(s["score_mean"], 1), _g(s["past_stage1_rate"]), criteria.FOLLOWS[out]),
        "",
        "This is one run of one arm: the intervals below cover the luck of %d games with this checkpoint, not the luck of training. The learning rate fell to 0 at %s steps, so a curve that is flat near the end may be the schedule and not the method's limit." % (n, b),
    ])]
    rows = ["| Measure | Random play | At %s | At %s |" % (a, b), "|---|---|---|---|"]
    for label, k, nd in (("Score per game", "score_mean", 0), ("Frames per game", "frames_mean", 0), ("Frames per game without the reset's", "played_frames_mean", 0), ("Stages cleared, mean", "stage_mean", 2), ("Share of games past stage 1", "past_stage1_rate", 2), ("Lives lost per 10,000 steps", "lives_lost_per_10k_steps", 1)):
        rows.append("| %s | %s | %s | %s%s |" % (label, _num(rand[k], nd), _num(then[k], nd), _num(now[k], nd), ci(k) if k in ("score_mean", "frames_mean") else ""))
    for label, k, nd in (("Training games: score", "score_mean", 0), ("Training games: frames", "frames_mean", 0), ("Training games: stages cleared, mean", "stage_mean", 2), ("Training: lives lost per 10,000 steps", "lives_lost_per_10k_steps", 1)):
        rows.append("| %s | | %s | %s |" % (label, _num(at_start[k], nd), _num(last[k], nd)))
    sections.append(("At %s and at %s" % (a, b), rows + ["", "Evaluations: %d games at %s, %d at %s, %d random games; brackets are 95%% percentile bootstrap intervals over the games (%d resamples, seed %d). Training rows: the last %s steps before each point. Frames include the reset's boot and no-op frames unless the row says otherwise." % (then["games"], a, n, b, rand["games"], BOOT_N, BOOT_SEED, at(sc.snap_every))]))
    cols = (("score_mean", "score per game", 0), ("frames_mean", "frames per game", 0), ("stage_mean", "stages cleared, mean", 3), ("past_stage1_rate", "games past stage 1, share", 3), ("lives_lost_per_10k_steps", "lives lost per 10k steps", 1), ("points_per_1k_steps", "points per 1k steps", 0),
            ("entropy", "entropy", 2), ("explained_variance", "explained variance", 2), ("approx_kl", "approximate KL", 4), ("clipfrac", "clip fraction", 2), ("shot_share", "shot down, share of steps", 2), ("shot_held_share", "held share of shot steps", 2), ("presses_per_1k_steps", "presses per 1k steps", 0),
            ("share_life_loss", "life term's share of the reward", 3), ("share_score", "score term's share", 3), ("share_stage_clear", "stage term's share", 3))
    rows = ["| Steps | games | %s |" % " | ".join(c[1] for c in cols), "|---|---|%s" % ("---|" * len(cols))]
    for r in table:
        rows.append("| %s to %s | %d | %s |" % (at(r["from"]), at(r["to"]), r["games"], " | ".join(_num(r[k], nd) for k, _, nd in cols)))
    sections.append(("Training, by %s steps" % at(sc.snap_every), rows + ["", "Up to %s the rows are first-loop's pilot. A shot step is held when the step before it also had the shot down, and a press otherwise." % a]))
    rows = ["| Steps | 5-game score | 5-game frames | 5-game stages | clip: score | clip: frames | clip: stages |", "|---|---|---|---|---|---|---|"]
    for step, kinds in pipeline.boundaries(sc).items():
        e = pipeline.valid_result(ctx, name, step, "eval5") if "eval5" in kinds else None
        c = pipeline.valid_result(ctx, name, step, "clip")["games"][0]
        es = ["skipped"] * 3 if e and e.get("skipped") else ["(final)"] * 3 if e is None else [_num(e["summary"][k], nd) for k, nd in (("score_mean", 0), ("frames_mean", 0), ("stage_mean", 1))]
        rows.append("| %s | %s | %s | %s | %s |" % (at(step), " | ".join(es), _num(c["score"]), _num(c["frames"]), _num(c["stage"])))
    sections.append(("Evaluations during training", rows + ["", "Too few games to judge by: the training games above show the trend. The clips and recordings are under runs/ (ROM output, not committed)."]))
    sections.append(("Files", [
        "- start: first-loop's checkpoint, SHA-256 `%s`" % ctx.d["pilot_sha256"][name + "/checkpoint.pt"],
        "- end: `%s/checkpoint.pt` at step %d, SHA-256 `%s`" % (name, it[-1]["global_step"], progress.sha256(os.path.join(rd, "checkpoint.pt"))),
        "- start checks: %d random games and %d games at %s replayed, %d differences from first-loop; load check %s" % (start["random_games"], start["gate_games"], a, len(start["differences"]), _g(start["load_gap"])),
        "- machine: %s" % start["machine"],
    ]))
    extra = {"run_settings": {"eval_pool": pools_used(ctx), "eval_pool_plan": pipeline.FULL.pool}, "rule": {"outcome": out, "rule": criteria.RULE, "follows": criteria.FOLLOWS[out]}, "training": table}
    return metrics, sections, extra

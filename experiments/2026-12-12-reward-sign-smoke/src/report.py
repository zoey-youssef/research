"""results.json's metrics and results.md's sections, made from the run's own state files
(`stages`' layout), never from hand-copied numbers (plan.md, "What is measured")."""

from __future__ import annotations

import os
import statistics

import numpy as np
from gthrun import results as RES

import games
import pipeline
import progress
import rule
import stages

BOOT_N, BOOT_SEED, LEVEL = 10_000, 0, 0.95
PILOT_WEIGHTS = {"stage_clear": 1.0, "life_loss": -1.0, "score": 0.00001}
"""The pilot's reward, for its log's shares."""

MEASURES = (
    # name, unit, label, decimals, {"games": ...} -> (numerator, denominator) per game
    ("score_mean", "points", "Score per game", 0, lambda g: (g["score"], 1)),
    ("frames_mean", "frames", "Frames per game", 0, lambda g: (g["frames"], 1)),
    ("stage_mean", "stages", "Stages cleared per game", 2, lambda g: (g["stage"], 1)),
    ("past_stage1_rate", "1", "Share of games past stage 1", 2, lambda g: (float(g["stage"] >= 1), 1)),
    ("lives_lost_per_10k_steps", "lives", "Ships lost per 10,000 steps", 1, lambda g: (1e4 * g["lives_lost"], g["length"])),
    ("points_per_1k_steps", "points", "Points per 1,000 steps", 0, lambda g: (1e3 * g["score"], g["length"])),
    ("bomb_presses_mean", "presses", "Bomb presses per game (an upper bound on bombs used)", 1, lambda g: (g["bomb_presses"], 1)),
)
"""plan.md's measures, each a ratio of sums over games."""


def resampled(played, per_game):
    """(the measure over ``played``, its value in each of the `BOOT_N` resamples of the games)."""
    num, den = (np.asarray(x, np.float64) for x in zip(*map(per_game, played)))
    idx = np.random.default_rng(BOOT_SEED).integers(0, len(num), (BOOT_N, len(num)))
    return float(num.sum() / den.sum()), num[idx].sum(1) / den[idx].sum(1)


def interval(values):
    """The 95% percentile interval: (low, high, level)."""
    lo, hi = np.quantile(values, [(1 - LEVEL) / 2, (1 + LEVEL) / 2])
    return float(lo), float(hi), LEVEL


def difference(a, b, per_game):
    """(measure of the games ``a`` minus that of ``b``, its interval), the two sets resampled
    independently."""
    (va, ra), (vb, rb) = resampled(a, per_game), resampled(b, per_game)
    # The same generator drew both index tables, so equal-sized sets would be resampled in step.
    return va - vb, interval(ra - np.random.default_rng(BOOT_SEED + 1).permutation(rb))


def _num(v, nd=0):
    return "n/a" if v is None else format(v, ",.%df" % nd)


def _with_ci(v, ci, nd):
    return "%s [%s, %s]" % (_num(v, nd), _num(ci[0], nd), _num(ci[1], nd))


def at(step):
    return "%gM" % (step / 1e6) if step >= 1e5 else "%d" % step


def bins(iterations, episodes, *, width, end, batch, frameskip, weights):
    """The training log up to ``end`` by ``width`` steps. A row belongs to the bin whose upper
    end is the first multiple of ``width`` at or past its step; the rollout that passes ``end``
    belongs to the last one, and rows after it are left out."""
    stop = -(-end // batch) * batch
    out = []
    which = lambda r: -(-min(r["global_step"], end) // width)  # noqa: E731
    iterations, episodes = ([r for r in rows if r["global_step"] <= stop] for rows in (iterations, episodes))
    for k in range(1, -(-end // width) + 1):
        it = [r for r in iterations if which(r) == k]
        eps = [e for e in episodes if which(e) == k]
        if not it:
            continue
        steps = batch * len(it)
        _, shares = progress.weighted_terms(it, weights)
        counts = {t: sum(progress.step_terms(r)[t] for r in it) for t in progress.TERMS}
        shot, held = sum(r["shot_steps"] for r in it), sum(r["shot_held_steps"] for r in it)
        ev = [r["explained_variance"] for r in it if r["explained_variance"] == r["explained_variance"]]
        mean = lambda rows, key: statistics.fmean(r[key] for r in rows) if rows else None  # noqa: E731, B023
        out.append({
            "from": (k - 1) * width, "to": min(k * width, end), "steps": steps, "games": len(eps),
            "score_mean": mean(eps, "score"), "frames_mean": mean(eps, "frames"), "stage_mean": mean(eps, "stage"),
            "past_stage1_rate": statistics.fmean(float(e["stage"] >= 1) for e in eps) if eps else None,
            "lives_lost_per_10k_steps": 1e4 * counts["life_loss"] / steps, "points_per_1k_steps": 1e3 * counts["score"] / steps,
            "entropy": mean(it, "entropy"), "explained_variance": statistics.fmean(ev) if ev else None, "approx_kl": mean(it, "approx_kl"), "clipfrac": mean(it, "clipfrac"),
            "shot_share": shot / steps, "shot_held_share": held / shot if shot else None, "presses_per_1k_steps": 1e3 * (shot - held) / steps,
            "counts": counts, "shares": shares,
        })
    return out


def pools_used(ctx):
    """The evaluator pool sizes this run's invocations used (`pipeline.note_pool`)."""
    return pipeline._json(ctx.path("eval_pool.json"))["used"]


def deviations(ctx):
    """A full run's deviations from plan.md that the run itself can see."""
    planned = stages.SCALES["full"].pool
    other = [n for n in pools_used(ctx) if n != planned]
    if ctx.d["scale"] != "full" or not other:
        return []
    return ["the evaluator pool ran %s process(es) (--eval-pool), not the pilot's %d; the results don't depend on it (games are merged by seed), the wall clock does" % (", ".join(map(str, other)), planned)]


COLUMNS = (
    ("score_mean", "score per game", 0), ("frames_mean", "frames per game", 0), ("stage_mean", "stages cleared, mean", 3), ("past_stage1_rate", "games past stage 1, share", 3),
    ("lives_lost_per_10k_steps", "ships lost per 10k steps", 1), ("points_per_1k_steps", "points per 1k steps", 0),
    ("entropy", "entropy", 2), ("explained_variance", "explained variance", 2), ("approx_kl", "approximate KL", 4), ("clipfrac", "clip fraction", 2),
    ("shot_share", "shot down, share of steps", 2), ("shot_held_share", "held share of shot steps", 2), ("presses_per_1k_steps", "shot presses per 1k steps", 0),
)


def training_table(table, terms):
    """One run's bins as Markdown, with the count and share of each reward term."""
    head = ["Steps", "games"] + [c[1] for c in COLUMNS] + ["%s: count (share of the reward)" % label for _, label in terms]
    out = ["| %s |" % " | ".join(head), "|%s" % ("---|" * len(head))]
    for r in table:
        cells = ["%s to %s" % (at(r["from"]), at(r["to"])), str(r["games"])] + [_num(r[k], nd) for k, _, nd in COLUMNS]
        cells += ["%s (%s)" % (_num(r["counts"][t]), _num(r["shares"][t], 3)) for t, _ in terms]
        out.append("| %s |" % " | ".join(cells))
    return out


def assemble(ctx):
    """(metrics, sections, extra) of a finished run for `Run.write`; ``extra`` is results.json's
    ``run_settings``, ``rule`` and ``training`` (both runs' bins)."""
    sc, skip = ctx.scale, ctx.spec.frameskip
    name, rd = pipeline.run_name(*pipeline.RUN), ctx.run_dir(*pipeline.RUN)
    final = pipeline.valid_result(ctx, name, sc.stop_steps, "final")
    if final is None:
        raise RuntimeError("%s has no valid final evaluation" % name)
    checks = pipeline._json(ctx.path("baselines", "checks.json"))
    sets = {"": final["games"], "pilot_": pipeline._json(ctx.path("baselines", "pilot.json"))["games"], "random_": pipeline._json(ctx.path("baselines", "random.json"))["games"]}
    s, n = final["summary"], len(final["games"])
    out = rule.outcome(s)

    metrics, rows = {}, ["| Measure | Random play | The pilot at %s | This run at %s | Minus random | Minus the pilot |" % ((at(sc.stop_steps),) * 2), "|---|---|---|---|---|---|"]
    for key, unit, label, nd, per_game in MEASURES:
        cells = {}
        for prefix, played in sets.items():
            v, samples = resampled(played, per_game)
            ci = interval(samples)
            metrics[prefix + key] = RES.metric(v, unit, len(played), ci)
            cells[prefix] = _with_ci(v, ci, nd)
        for prefix in ("random_", "pilot_"):
            v, ci = difference(sets[""], sets[prefix], per_game)
            metrics["minus_%s%s" % (prefix, key)] = RES.metric(v, unit, n, ci)
            cells["minus_" + prefix] = _with_ci(v, ci, nd)
        rows.append("| %s | %s |" % (label, " | ".join(cells[c] for c in ("random_", "pilot_", "", "minus_random_", "minus_pilot_"))))
    for key in ("score_mean", "frames_mean", "past_stage1_rate"):
        if abs(metrics[key]["value"] - s[key]) > 1e-9 * max(1.0, abs(s[key])):
            raise RuntimeError("%s is %r here and %r in the evaluation's summary" % (key, metrics[key]["value"], s[key]))

    it = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
    logs = {"run": (rd, games.GUNBIRD_WEIGHTS), "pilot": (stages.pilot_path(ctx), PILOT_WEIGHTS)}
    tables = {
        k: bins(progress.read_jsonl(os.path.join(d, "curve.jsonl")), progress.read_jsonl(os.path.join(d, "episodes.jsonl")), width=sc.table_every, end=sc.stop_steps, batch=sc.batch, frameskip=skip, weights=w)
        for k, (d, w) in logs.items()
    }
    secs = sum(r["rollout_s"] + r["update_s"] for r in it)
    if secs > 0:
        metrics["training_sps"] = RES.metric(sc.batch * len(it) / secs, "steps/s", 1)

    sections = [
        ("Outcome", [
            "**%s.** The rule (plan.md, first match wins): %s." % (out.capitalize(), rule.RULE),
            "",
            "The final evaluation at step %d, %d games (seeds %d to %d): score_mean %s, frames_mean %s, past_stage1_rate %s. What follows by the plan: %s." % (
                final["step"], n, sc.full_seeds[0], sc.full_seeds[-1], _num(s["score_mean"], 1), _num(s["frames_mean"], 1), _num(s["past_stage1_rate"], 2), rule.FOLLOWS[out]),
            "",
            "This is one run at one seed. The intervals below cover the luck of the games played with one checkpoint, not the luck of training, so they don't show that one reward is better than the other.",
        ]),
        ("This run, the pilot and random play", rows + ["", "%d games each, one credit. Brackets are 95%% percentile bootstrap intervals over the games (%s resamples, seed %d). Frames include the reset's. A bomb press is the button going down in the inputs the game received, sticky actions included: a press with no bomb left, or during one, does nothing." % (n, _num(BOOT_N), BOOT_SEED)]),
        ("Training, this run", training_table(tables["run"], (("score_rise", "score rises"), ("life_loss", "ships lost"), ("stage_bonus", "stages")))),
        ("Training, the pilot", training_table(tables["pilot"], (("score", "points"), ("life_loss", "ships lost"), ("stage_clear", "stages"))) + ["", "A shot step is held when the step before it also had the shot down, and a press otherwise. The two runs' rewards have different units, so only the game's own numbers compare. Returns differ in scale too, which explained variance, KL and the clip fraction are there to show."]),
    ]
    rows = ["| Steps | 5-game score | 5-game frames | 5-game stages | clip: score | clip: frames | clip: stages |", "|---|---|---|---|---|---|---|"]
    for step, kinds in stages.boundaries(sc).items():
        e = pipeline.valid_result(ctx, name, step, "eval5") if "eval5" in kinds else None
        c = pipeline.valid_result(ctx, name, step, "clip")["games"][0]
        es = ["(final)"] * 3 if e is None else ["skipped"] * 3 if e.get("skipped") else [_num(e["summary"][k], nd) for k, nd in (("score_mean", 0), ("frames_mean", 0), ("stage_mean", 1))]
        rows.append("| %s | %s | %s | %s | %s |" % (at(step), " | ".join(es), _num(c["score"]), _num(c["frames"]), _num(c["stage"])))
    sections.append(("Evaluations during training", rows + ["", "Too few games to judge by. The clips and recordings are under runs/ (ROM output, not committed)."]))
    sections.append(("Files", [
        "- checkpoint: `%s/checkpoint.pt` at step %d, SHA-256 `%s`" % (name, it[-1]["global_step"], progress.sha256(os.path.join(rd, "checkpoint.pt"))),
        "- the pilot's snapshot: SHA-256 `%s`" % ctx.d["pilot_sha256"]["%s/snapshots/%d.pt" % (name, sc.stop_steps)],
        "- baselines: %d random games and %d of the pilot's; all %d + %d recorded ones the same; load check %.3g" % (checks["random_games"], checks["pilot_games"], checks["random_games"], checks["pilot_games_compared"], checks["load_gap"]),
        "- machine: %s" % checks["machine"],
    ]))
    extra = {"run_settings": {"eval_pool": pools_used(ctx), "eval_pool_plan": stages.SCALES["full"].pool}, "rule": {"outcome": out, "rule": rule.RULE, "follows": rule.FOLLOWS[out]}, "training": tables}
    return metrics, sections, extra

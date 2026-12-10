"""results.json's metrics and verdicts and results.md's sections, made from the run's own
state files (`pipeline`'s layout), never from hand-copied numbers (plan.md, "Outputs for later
experiments", "Pilot and stop rule")."""

from __future__ import annotations

import os
import statistics

from gthrun import results as RES

import criteria
import pipeline
import progress

PLACEHOLDER_UNIT = "placeholder (not run)"
UNITS = {"depth_u": "pairs", "history_u": "pairs", "nature_learned": "runs", "stack_learned": "runs", "lstm_learned": "runs"}


def _rolling(episodes, key, n=100):
    """(global_step, mean of ``key`` over the last ``n`` training games) after each game."""
    out, window = [], []
    for e in episodes:
        if e.get(key) is None:
            continue
        window = (window + [float(e[key])])[-n:]
        out.append((e["global_step"], sum(window) / len(window)))
    return out


def steps_to(episodes, key, fracs=(0.5, 0.8, 0.9)):
    """The first step at which the 100-game training mean of ``key`` reaches each fraction of
    its final value (None when the final value isn't positive)."""
    roll = _rolling(episodes, key)
    if not roll or roll[-1][1] <= 0:
        return {f: None for f in fracs}
    final = roll[-1][1]
    return {f: next(s for s, v in roll if v >= f * final) for f in fracs}


def _median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def _fmt(v, nd=3):
    if v is None:
        return "n/a"
    if isinstance(v, float):
        return ("%." + str(nd) + "g") % v
    return str(v)


def pipeline_projection():
    import pipeline

    return pipeline.PROJECTION


def diagnosis(ctx, arm, seed):
    """The stop path's report on a run: what its logs say about why it didn't learn."""
    rd = ctx.run_dir(arm, seed)
    it = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
    eps = progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))
    if not it:
        return ["- no training rows"]
    import games

    terms, shares = progress.weighted_terms(it, games.GUNBIRD_WEIGHTS)
    shot = sum(r.get("shot_steps", 0) for r in it)
    held = sum(r.get("shot_held_steps", 0) for r in it)
    steps_in_games = sum(e["length"] for e in eps)
    lost = sum(e.get("lives_lost") or 0 for e in eps)
    tail = it[-max(1, len(it) // 10):]
    L = ["- reward terms' shares of the return's magnitude over %d steps: %s" % (it[-1]["global_step"], ", ".join("%s %s (sum %s)" % (t, _fmt(shares[t]), _fmt(v)) for t, v in terms.items()))]
    L.append("- entropy: first %s, last tenth mean %s; explained variance: last tenth mean %s" % (_fmt(it[0]["entropy"]), _fmt(statistics.fmean(r["entropy"] for r in tail)), _fmt(statistics.fmean(r["explained_variance"] for r in tail if r["explained_variance"] == r["explained_variance"]) if any(r["explained_variance"] == r["explained_variance"] for r in tail) else None)))
    L.append("- shot: held on %s of the steps it was pressed (tapped on the rest), over %d shot steps" % (_fmt(held / shot if shot else None), shot))
    L.append("- lives lost per 10,000 steps: %s over %d training games" % (_fmt(1e4 * lost / steps_in_games if steps_in_games else None), len(eps)))
    clips = sorted(f for f in os.listdir(os.path.join(rd, "clips"))) if os.path.isdir(os.path.join(rd, "clips")) else []
    L.append("- clips (under runs/, not committed): %s" % (", ".join(clips) or "none"))
    ck = os.path.join(rd, "checkpoint.pt")
    if os.path.exists(ck):
        L.append("- checkpoint (under runs/): `%s`, SHA-256 `%s`" % (os.path.relpath(ck, ctx.state), progress.sha256(ck)))
    return L


def pools_used(ctx):
    """The evaluator pool sizes this run's invocations used (`pipeline.note_pool`)."""
    return pipeline._json(ctx.path("eval_pool.json"))["used"]


def run_settings(ctx):
    """results.json's ``run_settings``: the runtime settings that plan.md fixes but the
    command line can change (review 3, L2)."""
    return {"eval_pool": pools_used(ctx), "eval_pool_plan": pipeline.FULL.pool}


def deviations(ctx):
    """A full run's deviations from plan.md that the run itself can see: an evaluator pool
    other than plan.md's 8 processes (plan.md, "Budget"; the projection scales the gate's and
    the final evaluations' minutes to it)."""
    other = [n for n in pools_used(ctx) if n != pipeline.FULL.pool]
    if ctx.d["scale"] != "full" or not other:
        return []
    return ["the evaluator pool ran %s process(es) (--eval-pool), not plan.md's %d (\"Budget\": \"8 CPU processes\"); the results don't depend on it (games are merged by seed), the wall clock does" % (", ".join(map(str, other)), pipeline.FULL.pool)]


def assemble(ctx, outcome, claims):
    """(verdicts, metrics, sections, notes) for `Run.write`."""
    sc = ctx.scale
    m = pipeline._json(ctx.path("measure.json"))
    rnd = pipeline._json(ctx.path("random.json"))
    gate = pipeline._json(ctx.path("gate.json")) if os.path.exists(ctx.path("gate.json")) else None
    metrics = {
        "random_frames_mean": RES.metric(rnd["random_frames_mean"], "frames", rnd["games"]),
        "random_score_mean": RES.metric(rnd["random_score_mean"], "points", rnd["games"]),
        "pilot_gate_pass": RES.metric(1 if gate and gate["learned"] else 0, "1", 1),
    }
    for arm in criteria.ARMS:
        metrics["measured_sps_" + arm.replace("-", "_")] = RES.metric(m["sps"][arm], "steps/s", 1)
    sections = []
    notes = []
    if gate:
        g = gate["summary"]
        sections.append(("Pilot gate", [
            "The pilot (`impala-stack4` seed 1) at %d steps, %d games (seeds %d to %d): score_mean %s, frames_mean %s, stage_mean %s, clear_rate %s; random play: score_mean %s (SD %s), frames_mean %s. Learned: **%s**%s." % (
                sc.pilot_steps, g["games"], sc.full_seeds[0], sc.full_seeds[-1], _fmt(g["score_mean"]), _fmt(g["frames_mean"]), _fmt(g["stage_mean"]), _fmt(g["clear_rate"]),
                _fmt(rnd["random_score_mean"]), _fmt(rnd["random_score_sd"]), _fmt(rnd["random_frames_mean"]), "yes" if gate["learned"] else "no",
                " (the smoke overrode the decision to %s)" % gate["override"] if gate.get("override") else ""),
            "Largest load-check difference: %s." % _fmt(gate["load_gap"]),
        ]))
    pe_path = ctx.path("pilot-eval.json")
    if os.path.exists(pe_path):
        pe = pipeline._json(pe_path)
        sections.append(("Pilot evaluator", [
            "The evaluator over the pilot (plan.md, \"Plan changes\", 2026-12-10): 5-game evaluations at %d snapshots, %d done, %d skipped (backlog rule), %d unfinished at the gate; skip fraction %s (normal priority above %s). Clips done: %d." % (pe["eval5_snapshots"], pe["eval5_done"], pe["eval5_skipped"], pe["eval5_pending"], _fmt(pe["skip_fraction"]), criteria.EVAL5_SKIP_MAX, pe["clips_done"]),
            "Busy %s s of the pilot's %s s (fraction %s), %s games per busy minute; evaluation queue at each snapshot: %s (normal priority if it grows)." % (_fmt(pe["busy_s"], 5), _fmt(pe["wall_s"], 5), _fmt(pe["busy_fraction"]), _fmt(pe["games_per_busy_min"]), pe["backlog"]),
            "Projected busy fraction after the pilot: %s (2 environment groups at or above %s). Chosen: **%s** priority, **%d** environment group(s) after the pilot run%s." % (_fmt(pe["busy_fraction_full"]), criteria.GROUPS_BREAKEVEN, pe["priority"], pe["env_groups"], " (the smoke overrode them: %s)" % pe["override"] if pe.get("override") else ""),
        ]))
    sections.append(("Measure stage", [
        "- %s: %s steps/s at spin_wait %g (rollout %s s, update %s s over %d steps)" % (r["arm"], _fmt(r["sps"], 4), r["spin_wait"], _fmt(r["rollout_s"]), _fmt(r["update_s"]), r["steps"]) for r in m["rates"].values()
    ] + ["- chosen spin_wait %g; machine: %s" % (m["spin_wait"], m["machine"]), "- evaluator pool: %s (plan.md: %d)" % (", ".join(str(n) for n in pools_used(ctx)), pipeline.FULL.pool), "- projected wall clock %s min (%s) against the share %s min and the cap %s min: %s (blocked past the cap)" % (_fmt(m["projected_min"], 5), pipeline_projection(), m["share_min"], m.get("cap_min", "1.5x the share"), m["decision"])]))

    if outcome != "done":
        why = {"stopped": "the pilot gate stopped the run (it didn't learn)", "through-gate": "the run was told to stop after the pilot gate (the reproduction, route b)"}[outcome]
        for k, v in criteria.PLACEHOLDERS.items():
            metrics[k] = RES.metric(v, PLACEHOLDER_UNIT, 0)
        metrics["learned_runs"] = RES.metric(0, PLACEHOLDER_UNIT, 0)
        sections.insert(0, ("Criterion metrics", ["Not run: %s. `depth_u`, `history_u`, `nature_learned`, `stack_learned`, `lstm_learned` hold the plan's placeholders (4.5, 4.5, 0, 0, 0), not measurements." % why]))
        if outcome == "stopped":
            sections.append(("Pilot diagnosis", diagnosis(ctx, *pipeline.PILOT)))
        verdicts = {c: {"verdict": "inconclusive", "evidence": "%s; criterion metrics are placeholders" % why} for c in claims}
        return verdicts, metrics, sections, notes

    finals, table = {arm: [] for arm in criteria.ARMS}, []
    curves = {}
    for arm, seed in pipeline.order(sc):
        name = pipeline.run_name(arm, seed)
        r = pipeline.valid_result(ctx, name, sc.total_steps, "final")
        if r is None:
            raise RuntimeError("%s has no valid final evaluation" % name)
        s = r["summary"]
        finals[arm].append(s)
        rd = ctx.run_dir(arm, seed)
        ck = os.path.join(rd, "checkpoint.pt")
        it = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        eps = progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))
        curves[name] = (arm, it, eps)
        table.append((name, arm, seed, s, criteria.learned(s, rnd), progress.sha256(ck), criteria.key(s)))
    cm = criteria.criterion_metrics(finals, rnd)
    n_per = {arm: len(finals[arm]) for arm in criteria.ARMS}
    metrics["depth_u"] = RES.metric(cm["depth_u"], "pairs", n_per["impala-stack4"] * n_per["nature-stack4"])
    metrics["history_u"] = RES.metric(cm["history_u"], "pairs", n_per["impala-lstm"] * n_per["impala-stack4"])
    for k, arm in (("nature_learned", "nature-stack4"), ("stack_learned", "impala-stack4"), ("lstm_learned", "impala-lstm")):
        metrics[k] = RES.metric(cm[k], "runs", n_per[arm])
    metrics["learned_runs"] = RES.metric(cm["learned_runs"], "runs", sum(n_per.values()))
    for arm in criteria.ARMS:
        a = arm.replace("-", "_")
        for f in ("clear_rate", "stage_mean", "score_mean", "frames_mean", "past_stage1_rate"):
            vals = [s[f] for s in finals[arm]]
            metrics["%s_%s" % (a, f)] = RES.metric(statistics.fmean(vals), {"score_mean": "points", "frames_mean": "frames", "stage_mean": "stages"}.get(f, "1"), len(vals))
    verdicts = {}
    for c in claims:
        v = criteria.VERDICTS[c](cm)
        verdicts[c] = {"verdict": v, "evidence": "depth_u %s, history_u %s, learned nature/stack/lstm %d/%d/%d; criterion: %s" % (_fmt(cm["depth_u"]), _fmt(cm["history_u"]), cm["nature_learned"], cm["stack_learned"], cm["lstm_learned"], criteria.criterion_text(c))}
    rows = ["| Run | clear_rate | stage_mean | score_mean | frames_mean | past_stage1_rate | learned | final checkpoint SHA-256 |", "|---|---|---|---|---|---|---|---|"]
    for name, arm, seed, s, ln, sha, _ in table:
        rows.append("| %s | %s | %s | %s | %s | %s | %s | `%s` |" % (name, _fmt(s["clear_rate"]), _fmt(s["stage_mean"]), _fmt(s["score_mean"]), _fmt(s["frames_mean"]), _fmt(s["past_stage1_rate"]), "yes" if ln else "no", sha))
    expert = max(table, key=lambda t: t[6])
    sections.insert(0, ("Per-run final evaluation", rows + ["", "Gunbird expert (highest key): **%s**." % expert[0]]))
    sections.insert(1, ("Would-be verdicts", ["%s: would be `%s`, unreproduced (route (b): the reproduction runs through the pilot gate only, so the results are exploratory and the recorded verdict is `inconclusive`)." % (c, verdicts[c]["verdict"]) for c in claims]))
    speed = ["| Arm | stage_mean 50/80/90% (median step) | score_mean 50/80/90% (median step) | steps/s (training) | hours per 10M steps |", "|---|---|---|---|---|"]
    for arm in criteria.ARMS:
        runs = [(it, eps) for a, it, eps in curves.values() if a == arm]
        st = [steps_to(eps, "stage") for _, eps in runs]
        so = [steps_to(eps, "score") for _, eps in runs]
        sps = [it[-1]["global_step"] / it[-1]["wall_s"] for it, _ in runs if it and it[-1]["wall_s"] > 0]
        rate = statistics.fmean(sps) if sps else None
        speed.append("| %s | %s | %s | %s | %s |" % (arm, " / ".join(_fmt(_median([d[f] for d in st]), 4) for f in (0.5, 0.8, 0.9)), " / ".join(_fmt(_median([d[f] for d in so]), 4) for f in (0.5, 0.8, 0.9)), _fmt(rate, 4), _fmt(1e7 / rate / 3600 if rate else None)))
    sections.append(("Learning speed", speed))
    if cm["learned_runs"] == 0:
        sections.append(("Pilot diagnosis", ["No run learned (`learned_runs` 0): the stop rule's diagnosis of the pilot run."] + diagnosis(ctx, *pipeline.PILOT)))
    return verdicts, metrics, sections, notes

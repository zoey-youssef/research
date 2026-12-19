"""results.json's metrics, results.md's sections and games.csv, made from the run's own files
(`context`'s layout), never from hand-copied numbers."""

from __future__ import annotations

import csv
import math
import os
import subprocess

import numpy as np
from gthrun import results as RES

import context
import demo_set
import games
import measures
import progress
import rule
import settings
from scheduler import means

BOOT_N, BOOT_SEED, LEVEL = 10_000, 0, 0.95
PRIMARY = {"distance": "distance_mean", "boss_points": "boss_points"}
"""The rule's names of the deciding measures (`rule.MEASURES`) by `measures.of_run`'s."""
UNITS = {"distance": "frames", "boss_points": "points"}
MEASURES = (
    ("distance_mean", "frames", "Distance", 0), ("boss_points", "points", "Boss points", 0), ("ships_at_boss", "ships", "Ships at the boss", 2), ("first_ship_at_boss", "games", "Games whose first ship gets there", 0),
    ("clears", "games", "Stage 1 cleared", 0), ("boss_steps_later", "steps", "Steps a later ship lasts at the boss", 0), ("p_after_loss", "1", "Dropped Ps the next ship takes", 2), ("second_takes_p", "1", "Second ships at the boss that take a P", 2),
    ("power_at_boss", "levels", "Shot level as the boss enters", 2), ("boss_share_at_0", "1", "Boss steps at level 0", 2), ("bomb_delay", "steps", "Steps to a new ship's first bomb", 0), ("score_mean", "points", "Score", 0),
)
"""(`measures.of_run`'s name, unit, heading, decimals)."""
CSV_COLUMNS = ("player", "step", "evaluation", "seed", "distance", "ship1", "ship2", "ship3", "extra_ships", "bosses", "ships_at_first_boss", "score", "stages_cleared", "frames", "agent_steps", "lives_lost", "boss_wait", "boss_points", "power_at_boss", "boss_steps", "boss_steps_at_0", "ps_dropped", "ps_taken")


def interval(values):
    """(low, high, level): the 95% percentile bootstrap interval of the mean over games."""
    x = np.asarray(values, np.float64)
    m = x[np.random.default_rng(BOOT_SEED).integers(0, len(x), (BOOT_N, len(x)))].mean(1)
    lo, hi = np.quantile(m, [(1 - LEVEL) / 2, (1 + LEVEL) / 2])
    return float(lo), float(hi), LEVEL


def num(v, nd=0):
    return "n/a" if v is None else format(v, ",.%df" % nd)


def at(step):
    return "%gM" % (step / 1e6) if step >= 1e5 else "%d" % step


def table(head, rows):
    return ["| %s |" % " | ".join(head), "|%s" % ("---|" * len(head))] + ["| %s |" % " | ".join(str(c) for c in r) for r in rows]


def game_row(player, step, kind, g):
    m = g["measures"]
    ships = [*g["ships"][:3], " ".join(str(s) for s in g["ships"][3:])]  # extra: those an extend gave
    return [player, step, kind, g["seed"], round(g["distance"], 2), *ships, len(g["bosses"]), g["bosses"][0]["ships_left"] if g["bosses"] else "", g["score"], g["stage"], g["frames"], g["length"], g["lives_lost"], g["boss_wait"], m["boss_points"], "" if m["power_at_boss"] is None else m["power_at_boss"], m["boss_steps"], m["boss_steps_at_0"], sum(d["ps"] for d in m["dropped"]), sum(d["taken"] for d in m["dropped"])]


def finals(ctx, run, nominal):
    """The final games of ``run`` at ``nominal``; all of them, or the rule waits."""
    name = settings.run_name(*run)
    got = context.played(ctx.run_dir(name), nominal, "final", ctx.scale.final_seeds)
    if len(got) != len(ctx.scale.final_seeds):
        raise RuntimeError("%s: %d of %d final games at %d: the rule waits for all of them" % (name, len(got), len(ctx.scale.final_seeds), nominal))
    return [got[s] for s in ctx.scale.final_seeds]


def assemble(sched, out_dir):
    """(metrics, sections, extra) of a finished run for `Run.write`; writes games.csv and
    training.csv (the curves, a row per table step) to ``out_dir``."""
    ctx, sc = sched.ctx, sched.ctx.scale
    when = {"distance": sc.mid_steps, "boss_points": sc.stop_steps}  # where each measure decides
    played = {(r, b): finals(ctx, r, b) for r in ctx.runs for b in (sc.mid_steps, sc.stop_steps)}
    numbers = {k: measures.of_run(v) for k, v in played.items()}
    csv_rows = []
    for r in ctx.phase1s + ctx.runs:
        name = settings.run_name(*r)
        for nominal, kinds in settings.snapshots(sc, r[0]).items():
            for kind in kinds:
                seeds = settings.seeds_of(sc, kind)
                got = context.played(ctx.run_dir(name), nominal, kind, seeds)
                csv_rows += [game_row(name, nominal, kind, got[s]) for s in seeds]
    csv_rows += [game_row("random", "", "baseline", g) for g in sched.baseline_games("random")]

    metrics = {}
    for (r, b), x in numbers.items():
        for key, unit, *_ in MEASURES:
            if x[key] is not None:
                v = [g["distance"] if key == "distance_mean" else g["measures"]["boss_points"] for g in played[r, b]] if key in PRIMARY.values() else None
                metrics["%s.%s.%s" % (settings.run_name(*r), at(b), key)] = RES.metric(x[key], unit, len(played[r, b]), interval(v) if v else None)
    for arm in settings.ARMS:
        for b in (sc.mid_steps, sc.stop_steps):
            for key, unit, *_ in MEASURES:
                v = [numbers[(arm, s), b][key] for s in sc.seeds]
                if None not in v:
                    metrics["%s.%s.%s" % (arm, at(b), key)] = RES.metric(sum(v) / len(v), unit, len(v))
    values = {m: {a: [numbers[(a, s), when[m]][PRIMARY[m]] for s in sc.seeds] for a in settings.ARMS} for m in rule.MEASURES}
    found = rule.apply({a: [{m: values[m][a][i] for m in values} for i in range(len(sc.seeds))] for a in settings.ARMS})
    effects = {m: rule.effects(v) for m, v in values.items()}
    for name, v in rule.claim_metrics(effects["distance"]).items():  # the criteria's
        metrics[name] = RES.metric(v, "frames", len(ctx.runs))
    for m, e in effects.items():
        metrics["seed_spread.%s" % m] = RES.metric(e["spread"], UNITS[m], len(ctx.runs))
        metrics["seed_correlation.%s" % m] = RES.metric(e["seed_correlation"], "1", len(ctx.runs))
        for name, c in e["contrasts"].items():
            metrics["effect.%s.%s" % (name, m)] = RES.metric(c["estimate"], UNITS[m], len(ctx.runs), (c["lo"], c["hi"], LEVEL))

    sections = [
        ("Outcome", outcome(sc, found, effects, numbers, when)),
        ("The six arms against the control", against(sc, found, values, when)),
        ("What each setting does on its own", settings_alone(effects, when)),
        ("The measures by arm", by_arm(sc, numbers)),
        ("The measures by run", by_run(ctx, numbers)),
        ("Power-ups after a lost ship, by where it was lost", power_ups(sc, numbers)),
        ("During training", during(ctx)),
        ("The shared phase 1s", phase1(ctx)),
        ("The imitation set", imitation_set(ctx)),
        ("How it ran", how(sched)),
    ]
    write_csv(os.path.join(out_dir, "games.csv"), CSV_COLUMNS, csv_rows)
    write_training(ctx, os.path.join(out_dir, "training.csv"))
    extra = {
        "run_code": run_code(ctx), "rule": {"winner": found["winner"], "arms": found["arms"], "seeds": len(sc.seeds)}, "effects": effects, "shakedown": progress.read_json(ctx.path("shakedown.json")), "baselines": progress.read_json(ctx.path("baselines.json")),
        "imitation_set": manifest_record(ctx), "phase1": {settings.run_name(*p): progress.read_json(os.path.join(ctx.run_dir(settings.run_name(*p)), "phase1.json"))["digest"] for p in ctx.phase1s},
        "starts": {settings.run_name(*r): progress.read_json(os.path.join(ctx.run_dir(settings.run_name(*r)), "start.json")) for r in ctx.runs},
        "kernels": progress.read_json(os.path.join(ctx.run_dir(settings.run_name(*ctx.runs[0])), "done.json"))["kernels"],
    }
    return metrics, sections, extra


NAMES = {"distance": "distance", "boss_points": "boss points"}


def can_win(n):
    """Whether ``n`` runs against ``n`` can give a p the rule takes."""
    return 1 / math.comb(2 * n, n) <= rule.P_WIN


def outcome(sc, found, effects, numbers, when):
    n, arms = len(sc.seeds), found["arms"]
    separate = {a: v["separates"] for a, v in arms.items() if v["separates"]}
    clears = {}
    for (r, b), x in numbers.items():
        if x["clears"]:
            clears["%s at %s" % (settings.run_name(*r), at(b))] = x["clears"]
    late = sum(x["late_bosses"] for x in numbers.values())
    out = []
    if can_win(n):
        out += ["**%s.**" % ("`%s` wins" % found["winner"] if found["winner"] else "No arm wins")]
    else:
        out += ["**Interim read at %d seeds: %s.**" % (n, ("separating from the control: " + "; ".join("`%s` on %s" % (a, " and ".join(NAMES[m] for m in ms)) for a, ms in separate.items())) if separate else "no arm separates from the control"),
                "", "This isn't a win or a loss for any arm. The plan's rule can't name a winner at %d seeds, however large an effect is: the smallest p that %d runs against %d can give is %.2f, and it asks for %.3f." % (n, n, n, 1 / math.comb(2 * n, n), rule.P_WIN),
                "An arm separates on a measure when all its runs are above all the control's, its mean leads by the margin (50 frames, 2,000 points), and it isn't behind by more than the margin on the other. With no effect anywhere, at least one of the 5 arms does so about a quarter of the time. An arm that doesn't separate isn't shown to equal the control: a true gain of 2 seed spreads on one measure separates only 56% of the time at 3 seeds.",
                "If only some arms are extended because of this read, their first %d seeds were picked for being high, and that must be said then." % n]
    out += ["", "- Distance decides at %s, boss points at %s, each from %d games a run." % (at(when["distance"]), at(when["boss_points"]), len(sc.final_seeds)),
            "- The spread between seeds, pooled over the arms: %s frames of distance and %s boss points." % (num(effects["distance"]["spread"]), num(effects["boss_points"]["spread"])),
            "- Games that cleared stage 1: %s." % (", ".join("%d of `%s`" % (c, k) for k, c in clears.items()) if clears else "none"),
            "- Games whose first boss came late, so whose distance isn't comparable with the 2x2's: %d of %d." % (late, len(numbers) * len(sc.final_seeds))]
    return out


def against(sc, found, values, when):
    rows = []
    for a, v in found["arms"].items():
        for m in rule.MEASURES:
            x = v[m]
            rows.append(["`%s`" % a, "%s at %s" % (NAMES[m], at(when[m])), ", ".join(num(y) for y in values[m][a]), ", ".join(num(y) for y in values[m][rule.CONTROL]), signed(x["lead"]), num(x["standardised"], 2), "%.3f" % x["p"], "yes" if m in v["separates"] else "no", "yes" if m in v["wins"] else "no"])
    return table(["Arm", "Measure", "Its runs, by seed", "The control's", "Lead", "Lead / the control's spread", "p", "Separates", "Wins by the rule"], rows) + ["", "p is one-sided and exact, over every way to split the runs of the two arms."]


def signed(v, nd=0):
    return format(v, "+,.%df" % nd)


LABELS = {
    "lambda": "lambda 0.99 for 0.95, at 512 steps (`LR` - `R`)", "lambda_both": "lambda 0.99 for 0.95, at both lengths (`L`, `LR` - `C`, `R`)", "lambda_128": "lambda 0.99 for 0.95, at 128 steps (`L` - `C`)",
    "rollout": "512 steps for 128 (`R`, `LR` - `C`, `L`)", "gamma": "gamma 0.999 for 0.995 (`GLR` - `LR`)", "vclip": "no value clipping (`V` - `C`)", "interaction": "lambda's effect at 512 steps less that at 128",
}


def settings_alone(effects, when):
    rows = []
    for m, e in effects.items():
        for name, label in LABELS.items():
            c = e["contrasts"][name]
            rows.append([label, "%s at %s" % (NAMES[m], at(when[m])), signed(c["estimate"]), "%s to %s" % (signed(c["lo"]), signed(c["hi"])), "%s to %s" % (signed(c["paired_lo"]), signed(c["paired_hi"]))])
    d, b = effects["distance"], effects["boss_points"]
    return table(["Setting", "Measure", "Effect", "95% interval, runs unpaired", "95% interval, seeds as blocks"], rows) + [
        "", "The unpaired intervals (%d degrees of freedom) are the claims'. The arms of a seed share their phase 1 (`GLR` has its own), so the last column takes the seed out (%d degrees of freedom). The correlation between two runs of a seed is %.2f for distance and %.2f for boss points. These intervals aren't corrected for being many." % (d["df"], d["paired_df"], d["seed_correlation"], b["seed_correlation"]),
        "A rollout of 512 steps also makes an iteration four times as long (8,192 steps for 2,048), so its effect isn't the fragments' length alone."]


def by_arm(sc, numbers):
    rows = []
    for b in (sc.mid_steps, sc.stop_steps):
        for a in settings.ARMS:
            cells = []
            for key, _, _, nd in MEASURES:
                v = [numbers[(a, s), b][key] for s in sc.seeds]
                v = [x for x in v if x is not None]
                cells.append(num(sum(v) / len(v) if v else None, nd))
            rows.append(["`%s`" % a, at(b), *cells])
    return table(["Arm", "At", *(m[2] for m in MEASURES)], rows) + ["", "Means over the arm's runs. A step is 4 frames, 0.067 s. `P`s are power-ups; the shot's level runs from 0 to 3."]


def by_run(ctx, numbers):
    rows = []
    for b in (ctx.scale.mid_steps, ctx.scale.stop_steps):
        for r in ctx.runs:
            x = numbers[r, b]
            rows.append(["`%s`" % settings.run_name(*r), at(b), *(num(x[key], nd) for key, _, _, nd in MEASURES), "/".join(str(x["games_with_%d_at_boss" % n]) for n in (1, 2, 3))])
    return table(["Run", "At", *(m[2] for m in MEASURES), "Games with 1/2/3 ships at the boss"], rows)


def power_ups(sc, numbers):
    head = {"early": "before 1,200", "hard": "in the hard stretch, 1,200 to 1,599", "late": "from 1,600 to the boss", "boss": "at the boss"}
    rows = []
    for b in (sc.mid_steps, sc.stop_steps):
        for a in settings.ARMS:
            cells = []
            for p in measures.PLACES:
                taken, dropped = (sum(numbers[(a, s), b]["counts"][p][i] for s in sc.seeds) for i in (0, 1))
                cells.append("%d of %d" % (taken, dropped))
            rows.append(["`%s`" % a, at(b), *cells])
    return table(["Arm", "At", *(head[p] for p in measures.PLACES)], rows) + ["", "Power-ups that the next ship took, of those a lost ship dropped, over all the arm's games."]


def manifest_record(ctx):
    manifest = progress.read_json(os.path.join(ctx.d["demos"], "manifest.json"))
    if ctx.d["demos_sha256"] == demo_set.SHA256:
        return demo_set.record(manifest)
    return {"manifest_sha256": ctx.d["demos_sha256"], "held_out": ctx.d["held_out"], "kept": [{"id": r["id"], "session": "made up", "seconds": r["seconds"], "steps": r["steps"]} for r in manifest["recordings"]], "left_out": [], "boss_at_s": None}


def imitation_set(ctx):
    s = manifest_record(ctx)
    rows = [["`%s`" % r["id"], r["session"], "kept", "%.0f s, %s steps" % (r["seconds"], num(r["steps"])), "no ship lost, the boss at %s s" % s["boss_at_s"] if s["boss_at_s"] else ""] for r in s["kept"]]
    rows += [["`%s`" % r["id"], r["session"], "left out", r["why"], "a ship lost at %s s, never reached the boss" % r["first_ship_lost_s"] if r["first_ship_lost_s"] else ""] for r in s["left_out"]]
    return table(["Recording", "Session", "", "Why, or its size", "Opening"], rows) + ["", "Held out: `%s` picks the update of phase 1 to keep, `%s` judges it. The set's manifest has SHA-256 `%s`." % (s["held_out"]["pick"], s["held_out"]["judge"], s["manifest_sha256"])]


def write_csv(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns)
        w.writerows(rows)


def write_finished(sched, runs):
    """finished.md in the progress folder: the finished ``runs`` when the others don't go on. It
    draws no conclusion: the rule needs all of them. Returns its path."""
    ctx, rows = sched.ctx, []
    for r in runs:
        for b in (ctx.scale.mid_steps, ctx.scale.stop_steps):
            got = list(context.played(ctx.run_dir(settings.run_name(*r)), b, "final", ctx.scale.final_seeds).values())
            x = measures.of_run(got) if got else {}
            rows.append(["`%s`" % settings.run_name(*r), at(b), len(got), *(num(x.get(key), nd) for key, _, _, nd in MEASURES)])
    missing = ["`%s`" % settings.run_name(*r) for r in ctx.runs if r not in runs]
    path = os.path.join(ctx.progress, "finished.md")
    os.makedirs(ctx.progress, exist_ok=True)
    text = ["# Finished runs", "", *table(["Run", "At", "Final games", *(m[2] for m in MEASURES)], rows), "", "Not finished: %s. The plan's rule needs all the runs, so nothing is concluded here." % ", ".join(missing), ""]
    text += ["## Waiting for a decision", "", *("- `%s`: %s%s" % (n, why, "" if sched.failure(n) is None else " (`--release %s`)" % sched.release_name(n)) for n, why in sched.held().items()), "", "## Phase 1", "", *phase1(ctx)]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(text) + "\n")
    return path


def during(ctx):
    """The small evaluations' distance, a row per step and a column per run."""
    sc = ctx.scale
    names = [settings.run_name(*r) for r in ctx.runs]
    steps = range(sc.snap_every, sc.stop_steps, sc.snap_every)
    rows = []
    for b in steps:
        kind = "final" if b == sc.mid_steps else "eval"
        got = [context.played(ctx.run_dir(n), b, kind, settings.seeds_of(sc, kind)) for n in names]
        rows.append([at(b)] + [num(means(g.values())["distance_mean"] if g else None) for g in got])
    return table(["Steps"] + ["`%s`" % n for n in names], rows) + ["", "The mean distance of %d games in each place of the table, too few to judge by, and of the %d final games at %s." % (len(sc.eval_seeds), len(sc.final_seeds), at(sc.mid_steps))]


def phase1(ctx):
    sc, rows, critics, recorded = ctx.scale, [], [], None
    for p in ctx.phase1s:
        name = settings.run_name(*p)
        path = os.path.join(ctx.run_dir(name), "phase1.json")
        if not os.path.exists(path):
            continue
        x = progress.read_json(path)
        recorded, h, b, lead = x["recorded"], x["held_out"], x["blind"], x["against_blind"]
        played = context.played(ctx.run_dir(name), sc.pretrain_steps, "imitation", sc.imitation_seeds)
        m = means(played.values()) if len(played) == len(sc.imitation_seeds) else {}
        starts = [a for a in settings.ARMS if settings.phase1_of(a) == p[0]]
        rows.append(["`%s`" % name, ", ".join("`%s`" % a for a in starts), "%g" % x["gamma"], "passed" if x["passed"] else "**failed**", num(x["picked"]["update"]), num(h["ce"], 3), num(h["ce_constant"], 3), num(b["ce"], 3), "%.3f [%.3f, %.3f]" % (lead["margin"], *lead["interval"]), num(m.get("distance_mean")), num(m.get("score_mean"))])
        critics.append(["`%s`" % name, num(h["value_error"], 2), num(h["value_error_constant"], 2)] + ["%.3f / %.3f" % (h["parts"][k]["ce"], h["parts"][k]["ce_frequencies"]) for k in ("direction", "shot")])
    return table(["Phase 1", "Starts", "Gamma", "Check", "Best update", "Cross-entropy", "Best constant guess", "Blind control", "Network beats blind by", "Distance", "Score"], rows) + [
        "", "All on the judging recording (ending in `%s`), which neither trained nor picked anything; the update was picked on the one ending in `%s`. The best constant guess is that recording's own action frequencies. The blind control is the same network, trained from the same start on one unchanging frame. The check: the network beats the constant guess, by more than the control does, with the whole 95%% interval of its lead over the control (a bootstrap over blocks of %d steps) above 0. The games are the network's that had only imitated, %d each. %s of the recordings' %s valid steps could be learned from." % (
            ctx.d["held_out"]["judge"], ctx.d["held_out"]["pick"], settings.KICK["block"], len(sc.imitation_seeds), num(recorded["learned"]) if recorded else "n/a", num(recorded["valid"]) if recorded else "n/a"),
        "", "What phase 1 hands over: the critic's mean squared error beside that of always predicting the training recordings' mean return, and the cross-entropy of the direction and the shot alone beside guessing by the training recordings' frequencies.", "",
        *table(["Phase 1", "Critic's error", "A constant's error", "Direction", "Shot"], critics)]


def run_code(ctx, here=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))):
    """{run: {"commit", "inputs"}}: the code each run was trained by, from the commit its trainer
    was last started at. The runs needn't share one: an exploratory run's resume doesn't compare the code. ``here``: the experiment's
    folder, in a clone that has those commits."""
    known = {}

    def inputs(commit):
        git = lambda *a: subprocess.run(["git", "-C", here, "rev-parse", *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
        prefix = git("--show-prefix")
        return {**{p: git("--verify", "%s:%s%s" % (commit, prefix, p)) for p in ("src", "run.sh", "requirements.txt")}, "lib": {n: git("--verify", "%s:lib/%s" % (commit, n)) for n in ("gthrl", "gthrun")}}

    out = {}
    for r in ctx.runs:
        commit = progress.read_json(os.path.join(ctx.run_dir(settings.run_name(*r)), "job.json"))["ctx"]["commit"]
        if commit not in known:
            known[commit] = inputs(commit)
        out[settings.run_name(*r)] = {"commit": commit, "inputs": known[commit]}
    return out


def how(sched):
    ctx = sched.ctx
    m, par = progress.read_json(ctx.path("shakedown.json")), progress.read_json(ctx.path("parallel.json"))
    b = progress.read_json(ctx.path("baselines.json"))
    deaths = progress.read_jsonl(ctx.path("evaluator", "deaths.jsonl"))
    trainer_deaths = [(settings.run_name(*r), d) for r in ctx.phase1s + ctx.runs for d in progress.read_jsonl(os.path.join(ctx.run_dir(settings.run_name(*r)), "deaths.jsonl"))]
    released = [(settings.run_name(*r), x["why"]) for r in ctx.phase1s + ctx.runs for x in sched.releases(settings.run_name(*r))]
    gpu = lambda p: "" if p["gpu_gb"] is None else ", %.1f GB of GPU memory" % p["gpu_gb"]  # noqa: E731
    out = [
        "- Random play: %d games, all as recorded; the first boss entered at clock %s to %s." % (sum(b["games"].values()), b["first_boss_clock"][0], b["first_boss_clock"][1]),
        *("- Shake-down, %s: %s; %.1f GB of commit%s; waiting for a turn %s s a rollout." % (k, " and ".join("%s steps/s" % num(v) for v in p["sps"].values()), p["commit_gb"], gpu(p), " and ".join("%.2f" % v for v in p["turn_wait_s"].values())) for k, p in m["pairs"].items()),
        "- The shake-down projected %s minutes for the whole run." % num(m["projected_min"]),
        "- The runs ended %s at a time (%s)." % ({1: "one", 2: "two"}[par["parallel"]], par["why"]),
        "- Evaluation workers that died: %d. Trainers that died: %d." % (len(deaths), len(trainer_deaths)),
        *("- `%s` went on by the user's decision: %s." % x for x in released),
    ]
    out += ["  - %s: worker, exit code %s, task %s, memory %s" % (d["time"], d["exit_code"], d["task"], d["memory"]) for d in deaths[:20]]
    out += ["  - %s: %s, exit code %s, memory %s" % (d["utc"], n, d["exit_code"], d["memory"]) for n, d in trainer_deaths]
    code = run_code(ctx)
    for r in ctx.runs:
        done = progress.read_json(os.path.join(ctx.run_dir(settings.run_name(*r)), "done.json"))
        out.append("- `%s/checkpoint.pt`: step %d, SHA-256 `%s`, trained by the code at `%s`" % (settings.run_name(*r), done["step"], done["checkpoint_sha256"], code[settings.run_name(*r)]["commit"][:7]))
    return out


TRAINING_COLUMNS = ("run", "step", "sps", "score_mean", "stage_mean", "past_stage1_rate", "frames_mean", "entropy", "explained_variance", "distill_weight", "distill_kl", "eval_distance_mean")


def write_training(ctx, path):
    """training.csv: every run's log by ``table_every`` steps."""
    sc, out = ctx.scale, []
    for arm, seed in ctx.runs:
        name = settings.run_name(arm, seed)
        rd = ctx.run_dir(name)
        log = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        evals = {b: means(context.played(rd, b, "eval", sc.eval_seeds).values()) for b, kinds in settings.snapshots(sc, arm).items() if "eval" in kinds}
        by_step = {r["global_step"]: r for r in log}
        for r in progress.curve_rows(log, progress.read_jsonl(os.path.join(rd, "episodes.jsonl")), evals, every=sc.table_every, frameskip=ctx.spec.frameskip, weights=games.GUNBIRD_WEIGHTS, finished=True):
            row = dict(r, run=name, distill_weight=by_step[r["step"]].get("distill_weight_0"), distill_kl=by_step[r["step"]].get("distill_kl_0"))
            out.append(["" if row.get(c) is None else row[c] for c in TRAINING_COLUMNS])
    write_csv(path, TRAINING_COLUMNS, out)

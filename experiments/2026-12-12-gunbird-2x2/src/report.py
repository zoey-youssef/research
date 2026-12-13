"""results.json's metrics, results.md's sections and games.csv, made from the run's own files
(`context`'s layout), never from hand-copied numbers."""

from __future__ import annotations

import csv
import os
import subprocess

import numpy as np
from gthrun import results as RES

import context
import games
import progress
import rule
import settings
from scheduler import means

BOOT_N, BOOT_SEED, LEVEL = 10_000, 0, 0.95
MEASURES = (
    ("distance_mean", "frames", "Distance", 0, lambda g: g["distance"]),
    ("past_stage1_rate", "1", "Games past stage 1", 2, lambda g: float(g["stage"] >= 1)),
    ("score_mean", "points", "Score", 0, lambda g: g["score"]),
    ("boss_rate", "1", "Games that meet a boss", 2, lambda g: float(bool(g["bosses"]))),
    ("stage_mean", "stages", "Stages cleared", 2, lambda g: g["stage"]),
    ("frames_mean", "frames", "Frames", 0, lambda g: g["frames"]),
)
CSV_COLUMNS = ("player", "step", "evaluation", "seed", "distance", "ship1", "ship2", "ship3", "extra_ships", "bosses", "ships_at_first_boss", "score", "stages_cleared", "frames", "agent_steps", "lives_lost")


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
    ships = [*g["ships"][:3], " ".join(str(s) for s in g["ships"][3:])]  # extra: those an extend gave
    return [player, step, kind, g["seed"], round(g["distance"], 2), *ships, len(g["bosses"]), g["bosses"][0]["ships_left"] if g["bosses"] else "", g["score"], g["stage"], g["frames"], g["length"], g["lives_lost"]]


def first_boss_ships(played):
    left = [g["bosses"][0]["ships_left"] for g in played if g["bosses"]]
    return sum(left) / len(left) if left else None


def assemble(sched, out_dir):
    """(metrics, sections, extra) of a finished run for `Run.write`; writes games.csv and
    training.csv (the curves, a row per table step) to ``out_dir``."""
    ctx, sc = sched.ctx, sched.ctx.scale
    finals, csv_rows, runs = {}, [], {c: [] for c in settings.CELLS}
    for cell, seed in ctx.runs:
        name, rd = settings.run_name(cell, seed), ctx.run_dir(settings.run_name(cell, seed))
        for nominal, kinds in settings.snapshots(sc, cell).items():
            for kind in kinds:
                seeds = settings.seeds_of(sc, kind)
                got = context.played(rd, nominal, kind, seeds)
                if len(got) != len(seeds):
                    raise RuntimeError("%s: %d of %d %s games at %d: the rule waits for all of them" % (name, len(got), len(seeds), kind, nominal))
                csv_rows += [game_row(name, nominal, kind, got[s]) for s in seeds]
                if kind == "final":
                    finals[name] = [got[s] for s in seeds]
        runs[cell].append(means(finals[name]))
    base = {name: sched.baseline_games(name) for name in ctx.d["baselines"]}
    for name, played in base.items():
        csv_rows += [game_row(name, "", "baseline", g) for g in played]

    metrics = {}
    for name, played in {**finals, **base}.items():
        for key, unit, _, _, f in MEASURES:
            v = [f(g) for g in played]
            metrics["%s.%s" % (name, key)] = RES.metric(sum(v) / len(v), unit, len(v), interval(v))
    n_runs = len(sc.seeds)
    for cell, rs in runs.items():
        for key, unit, *_ in MEASURES:
            v = [metrics["%s.%s" % (settings.run_name(cell, s), key)]["value"] for s in sc.seeds]
            metrics["%s.%s" % (cell, key)] = RES.metric(sum(v) / len(v), unit, n_runs)
    choice = rule.choices({c: [r["distance_mean"] for r in rs] for c, rs in runs.items()})
    for key, (won, of, _) in choice.items():
        metrics[key] = RES.metric(won, "pairs", of)
    random_high = metrics["random.distance_mean"]["ci"]["high"]
    out = rule.outcome(runs, random_high)
    for key in ("distance_mean", "past_stage1_rate", "score_mean"):  # the best cell's, which the tolerances name
        metrics[key] = metrics["%s.%s" % (out["best"], key)]

    kick = {net: rule.reading(rule.wins(*[[r["distance_mean"] for r in runs[c]] for c in (net + "-kick", net)]), n_runs**2) for net in ("stack", "lstm")}
    opposite = set(kick.values()) >= {rule.CLEARLY_FARTHER, rule.CLEARLY_LESS}
    label = {"history_wins": "An LSTM instead of 4 stacked frames", "kickstart_wins": "The kickstart"}
    outcome = [
        "**%s.** %s" % (out["outcome"].capitalize(), {
            "no winner": "The best cell, `%s`, isn't above random play's interval (up to %s)." % (out["best"], num(random_high)),
            "winner": "`%s` beats `%s`, the second, in %g of their %d run pairs." % (out["best"], out["second"], out["wins"], out["of"]),
            "close": "`%s` beats `%s` in only %g of their %d run pairs. By the plan's tie-breakers the suggestion is `%s`." % (out["best"], out["second"], out["wins"], out["of"], out["suggested"]),
        }[out["outcome"]]),
        "By the plan: %s." % rule.FOLLOWS[out["outcome"]], "",
        *table(["Choice", "Run pairs won", "Reading"], [[label[k], "%g of %d" % (won, of), r] for k, (won, of, r) in choice.items()]), "",
        "The kickstarted cells differ in phase 1 too, not only in the network: `lstm-kick`'s is %s steps from a learning rate of %g, `stack-kick`'s %s from %g. So `lstm-kick` gets fewer steps of PPO and a shorter pull. That touches %d of the %d pairs behind the first reading, and as many behind the second. If the kickstart does better with one network than with the other, phase 1's length and rate may be why, not the network." % (
            *(x for c in ("lstm-kick", "stack-kick") for x in (num(sc.pretraining(settings.phase1_steps(sc, c))[1]), settings.phase1_rate(settings.ppo_config(sc, settings.CELLS[c]["network"]), c))), n_runs**2, choice["history_wins"][1]),
        "%d seeds show only large differences. The readings come from %d final games a run; each run is one sample of its cell." % (n_runs, len(sc.final_seeds)),
        "**The kickstart helps one network and hurts the other:** %s." % ", ".join("%s: %s" % kv for kv in kick.items()) if opposite else "The kickstart alone, by network: %s." % ", ".join("%s: %s" % kv for kv in kick.items()),
    ]
    heads = [m[2] for m in MEASURES]

    def cells_of(name):
        row = []
        for key, _, _, nd, _ in MEASURES:
            m = metrics["%s.%s" % (name, key)]
            row.append("%s [%s, %s]" % (num(m["value"], nd), num(m["ci"]["low"], nd), num(m["ci"]["high"], nd)) if "ci" in m else num(m["value"], nd))
        return row

    per_run = [[settings.run_name(c, s), *cells_of(settings.run_name(c, s)), num(first_boss_ships(finals[settings.run_name(c, s)]), 2)] for c in settings.CELLS for s in sc.seeds]
    sections = [
        ("Outcome", outcome),
        ("The four cells", table(["Cell", *heads], [["`%s`" % c, *cells_of(c)] for c in settings.CELLS]) + ["", "Means over the cell's runs."]),
        ("All runs and the baselines", table(["Player", *heads, "Ships left at the first boss"], per_run + [[b["label"], *cells_of(n), num(first_boss_ships(base[n]), 2)] for n, b in ctx.d["baselines"].items()]) + [
            "", "Brackets are 95%% bootstrap intervals over the games (%s resamples, seed %d): the luck of the games, not of training." % (num(BOOT_N), BOOT_SEED)]),
        ("During training", during(ctx)),
        ("The kickstart's phase 1", phase1(ctx)),
        ("How it ran", how(sched)),
    ]
    write_csv(os.path.join(out_dir, "games.csv"), CSV_COLUMNS, csv_rows)
    write_training(ctx, os.path.join(out_dir, "training.csv"))
    extra = {"run_code": run_code(ctx), "rule": {**out, "random_high": random_high, "choices": {k: {"wins": w, "of": of, "reading": r} for k, (w, of, r) in choice.items()}, "kickstart_by_network": kick}, "measure": progress.read_json(ctx.path("measure.json")), "baselines": progress.read_json(ctx.path("baselines.json")), "kernels": progress.read_json(os.path.join(ctx.run_dir(settings.run_name(*ctx.runs[0])), "done.json"))["kernels"]}
    return metrics, sections, extra


def write_csv(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns)
        w.writerows(rows)


def write_finished(sched, runs):
    """finished.md in the progress folder: the finished ``runs`` when the others don't go on. It
    draws no conclusion: the rule needs all 12. Returns its path."""
    ctx, rows = sched.ctx, []
    for cell, seed in runs:
        name = settings.run_name(cell, seed)
        games_ = list(context.played(ctx.run_dir(name), ctx.scale.stop_steps, "final", ctx.scale.final_seeds).values())
        rows.append(["`%s`" % name, len(games_), *(num(sum(map(f, games_)) / len(games_) if games_ else None, nd) for _, _, _, nd, f in MEASURES)])
    missing = ["`%s`" % settings.run_name(*r) for r in ctx.runs if r not in runs]
    path = os.path.join(ctx.progress, "finished.md")
    os.makedirs(ctx.progress, exist_ok=True)
    text = ["# Finished runs", "", *table(["Run", "Final games", *(m[2] for m in MEASURES)], rows), "", "Not trained: %s. The plan's rule needs all the runs, so nothing is concluded here." % ", ".join(missing), "", "## Phase 1", "", *phase1(ctx)]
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
        got = [context.played(ctx.run_dir(n), b, "eval", sc.eval_seeds) for n in names]
        rows.append([at(b)] + [num(means(g.values())["distance_mean"] if g else None) for g in got])
    return table(["Steps"] + ["`%s`" % n for n in names], rows) + ["", "The mean distance of %d games per cell of the table: too few to judge by." % len(sc.eval_seeds)]


def phase1(ctx):
    sc, rows, critics, recorded = ctx.scale, [], [], None
    for cell, seed in ctx.runs:
        name = settings.run_name(cell, seed)
        path = os.path.join(ctx.run_dir(name), "phase1.json")
        if not os.path.exists(path):
            continue
        p = progress.read_json(path)
        recorded, h, b, lead = p["recorded"], p["held_out"], p["blind"], p["against_blind"]
        played = context.played(ctx.run_dir(name), settings.phase1_steps(sc, cell), "imitation", sc.imitation_seeds)
        m = means(played.values()) if len(played) == len(sc.imitation_seeds) else {}
        length = p.get("length", settings.UNRECORDED_LENGTH)
        rows.append(["`%s`" % name, "passed" if p["passed"] else "**failed**", num(length["steps"]), "%g" % length["learning_rate"], num(p["picked"]["update"]), num(h["ce"], 3), num(h["ce_constant"], 3), num(b["ce"], 3), num(h["ce_constant"] - h["ce"], 3), num(h["ce_constant"] - b["ce"], 3), "%.3f [%.3f, %.3f]" % (lead["margin"], *lead["interval"])]
                    + [num(m.get("distance_mean")), num(m.get("score_mean")), num(m.get("past_stage1_rate"), 2)])
        critics.append(["`%s`" % name, num(h["value_error"], 2), num(h["value_error_constant"], 2)] + ["%.3f / %.3f" % (h["parts"][k]["ce"], h["parts"][k]["ce_frequencies"]) for k in ("direction", "shot")])
    return table(["Run", "Check", "Steps", "Learning rate at the start", "Best update", "Cross-entropy", "Best constant guess", "Blind control", "Network beats the constant by", "Blind beats the constant by", "Network beats blind by", "Distance", "Score", "Games past stage 1"], rows) + [
        "", "All on the judging recording (`%s`), which neither trained nor picked anything; the update was picked on `%s`. The best constant guess is that recording's own action frequencies. The blind control is the same network, trained from the same start on one unchanging frame. The check: the network beats the constant guess, by more than the control does, with the whole 95%% interval of its lead over the control (a bootstrap over blocks of %d steps) above 0. The games are the network's that had only imitated, %d each. %s of the recordings' %s valid steps could be learned from." % (
            ctx.d["held_out"]["judge"], ctx.d["held_out"]["pick"], settings.KICK["block"], len(sc.imitation_seeds), num(recorded["learned"]) if recorded else "n/a", num(recorded["valid"]) if recorded else "n/a"),
        "", "What phase 1 hands over: the critic's mean squared error beside that of always predicting the training recordings' mean return, and the cross-entropy of the direction and the shot alone beside guessing by the training recordings' frequencies.", "",
        *table(["Run", "Critic's error", "A constant's error", "Direction", "Shot"], critics)]


def run_code(ctx, here=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))):
    """{run: {"commit", "inputs"}}: the code each run was trained by, from the commit its trainer
    was last started at. The runs needn't share one: `settings.LONG_PHASE1` came after nine of
    them, and an exploratory run's resume doesn't compare the code. ``here``: the experiment's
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
    m, par = progress.read_json(ctx.path("measure.json")), progress.read_json(ctx.path("parallel.json"))
    b = progress.read_json(ctx.path("baselines.json"))
    deaths = progress.read_jsonl(ctx.path("evaluator", "deaths.jsonl"))
    trainer_deaths = [(settings.run_name(*r), d) for r in ctx.runs for d in progress.read_jsonl(os.path.join(ctx.run_dir(settings.run_name(*r)), "deaths.jsonl"))]
    out = [
        "- Baselines: %d games, all as recorded; the first boss entered at clock %s to %s." % (sum(b["games"].values()), b["first_boss_clock"][0], b["first_boss_clock"][1]),
        "- Alone: %s." % ", ".join("`%s` %s steps/s, %.1f GB of commit%s" % (c, num(v["sps"]), v["commit_gb"], "" if v["gpu_gb"] is None else ", %.1f GB of GPU memory" % v["gpu_gb"]) for c, v in m["alone"].items()),
        "- Together: %.1f GB of commit%s%s. Two at once: %s." % (m["together"]["commit_gb"], "" if m["together"]["gpu_gb"] is None else ", %.1f GB of GPU memory" % m["together"]["gpu_gb"], ", combined speed %.2f" % m["together"]["combined"] if "combined" in m["together"] else "", "no (%s)" % "; ".join(m["problems"]) if m["problems"] else "yes"),
        "- The runs ended %s at a time (%s)." % ({1: "one", 2: "two"}[par["parallel"]], par["why"]),
        "- Evaluation workers that died: %d. Trainers that died: %d." % (len(deaths), len(trainer_deaths)),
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
    for cell, seed in ctx.runs:
        name = settings.run_name(cell, seed)
        rd = ctx.run_dir(name)
        log = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        evals = {b: means(context.played(rd, b, "eval", sc.eval_seeds).values()) for b, kinds in settings.snapshots(sc, cell).items() if "eval" in kinds}
        by_step = {r["global_step"]: r for r in log}
        for r in progress.curve_rows(log, progress.read_jsonl(os.path.join(rd, "episodes.jsonl")), evals, every=sc.table_every, frameskip=ctx.spec.frameskip, weights=games.GUNBIRD_WEIGHTS, finished=True):
            row = dict(r, run=name, distill_weight=by_step[r["step"]].get("distill_weight_0"), distill_kl=by_step[r["step"]].get("distill_kl_0"))
            out.append(["" if row.get(c) is None else row[c] for c in TRAINING_COLUMNS])
    write_csv(path, TRAINING_COLUMNS, out)

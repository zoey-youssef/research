"""Adds the Reading, the deviations and the notes to the results.md the run wrote.

    python3 analysis/reading.py <the run's own results.md>

writes results.md beside plan.md. The run's own file is on TheaterPC, in the clone that ran:
D:\\research\\gunbird-gamma\\run-14de7fc-b\\experiments\\2026-12-15-gunbird-gamma\\results.md.

Every measured number in the text comes from results.json, games.csv, analysis/bridge.json, the 2x2's extend/bossfight.json or the run's results.md,
and the asserts hold the sentences to them. What isn't in those files (the first attempt that stopped, the core's
hash, the clips Zoey was sent, the 2x2's stack-kick figure) is from the run's launch logs, the 2x2's plan.md and the notes made during the run. Standard library only."""

from __future__ import annotations

import csv
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ARMS = ("C", "V", "L", "R", "LR", "GLR")
SEEDS = (1, 2, 3)
SETTINGS = {"C": (0.995, 0.95, 128), "V": (0.995, 0.95, 128), "L": (0.995, 0.99, 128), "R": (0.995, 0.95, 512), "LR": (0.995, 0.99, 512), "GLR": (0.999, 0.99, 512)}
STEP_S = 4 / 60  # an agent step is 4 frames


def sd(v):
    return statistics.stdev(v) if len(v) > 1 else 0.0


def fit(rows):
    """bossfight.py's steps minus boss_steps, per game, as a + b * (ships - 1): least squares, and the largest miss."""
    x = [r[0] - 1 for r in rows]
    y = [r[2] - r[1] for r in rows]
    mx, my = statistics.mean(x), statistics.mean(y)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sum((a - mx) ** 2 for a in x)
    a = my - b * mx
    return a, b, max(abs(c - a - b * d) for d, c in zip(x, y))


def per_game(games, a, b):
    """{run: {step: [(ships at the boss, steps a ship plays there, the same on the 25M write-up's scale)]}}."""
    out = {}
    for g in games:
        if g["evaluation"] != "final" or not g["ships_at_first_boss"]:
            continue
        n, s = int(g["ships_at_first_boss"]), int(g["boss_steps"])
        out.setdefault(g["player"], {}).setdefault(int(g["step"]), []).append((n, s / n, (s + a + b * (n - 1)) / n))
    return out


def main(raw):
    with open(raw, encoding="utf-8") as f:
        text = f.read()
    res = json.load(open(os.path.join(EXP, "results.json")))
    games = list(csv.DictReader(open(os.path.join(EXP, "games.csv"), encoding="utf-8")))
    bridge = json.load(open(os.path.join(HERE, "bridge.json")))["rows"]
    met = res["metrics"]
    cuts = ("\n## The six arms against the control\n", "\n## Deviations from the plan\n\n- none\n", "\n## Notes\n\n- none\n")
    assert all(text.count(c) == 1 for c in cuts), "not the run's own results.md"
    assert res["exploratory"] and all(v["verdict"] == "inconclusive" for v in res["verdicts"].values())

    val = lambda run, at, k: met["%s.%s.%s" % (run, at, k)]["value"]  # noqa: E731
    runs = lambda arm: ["%s-seed%d" % (arm, s) for s in SEEDS]  # noqa: E731
    dist = {a: [val(r, "10M", "distance_mean") for r in runs(a)] for a in ARMS}
    boss = {a: [val(r, "20M", "boss_points") for r in runs(a)] for a in ARMS}
    ships = {a: [val(r, "20M", "ships_at_boss") for r in runs(a)] for a in ARMS}
    d20 = {a: [val(r, "20M", "distance_mean") for r in runs(a)] for a in ARMS}
    first = {a: [val(r, "20M", "first_ship_at_boss") for r in runs(a)] for a in ARMS}

    a0, b0, miss = fit(bridge)
    bridge_ours = statistics.mean(r[1] / r[0] for r in bridge)
    bridge_theirs = statistics.mean(r[2] / r[0] for r in bridge)
    assert round(bridge_theirs, 1) == 255.8, "the 25M write-up's 10M figure"
    pg = per_game(games, a0, b0)
    assert all(len(pg[r][s]) == 100 for a in ARMS for r in runs(a) for s in (20_000_000,)), "every final game at 20M met the boss"
    plays = {a: [statistics.mean(x[1] for x in pg[r][20_000_000]) for r in runs(a)] for a in ARMS}
    scaled = {a: [statistics.mean(x[2] for x in pg[r][20_000_000]) for r in runs(a)] for a in ARMS}
    at20 = {a: [[x[:2] for x in pg[r][20_000_000]] for r in runs(a)] for a in ARMS}
    by_n = lambda a, n: [s for g in at20[a] for k, s in g if k == n]  # noqa: E731
    three = {a: [[s for k, s in g if k == 3] for g in at20[a]] for a in ARMS}
    c10 = statistics.mean(statistics.mean(x[2] for x in pg[r][10_000_000]) for r in runs("C"))

    def with_mix(a):
        """The control's steps a ship if it had arm a's mix of games with 1, 2 and 3 ships at the boss."""
        return sum(len(by_n(a, n)) * statistics.mean(by_n("C", n)) for n in (1, 2, 3)) / sum(len(g) for g in at20[a])

    def share(d, groups):
        """The part of the variance between the 18 runs that lies between the groups."""
        v = [x for g in groups for x in g]
        assert len(v) == 18 and sorted(v) == sorted(x for a in ARMS for x in d[a])
        c = statistics.mean(v)
        return 100 * sum(len(g) * (statistics.mean(g) - c) ** 2 for g in groups) / sum((x - c) ** 2 for x in v)

    two = lambda d: [[x for a in ARMS for r, x in zip(runs(a), d[a]) if (r in low) == w] for w in (True, False)]  # noqa: E731
    arms = lambda d: [d[a] for a in ARMS]  # noqa: E731
    # The phase 1 critics' errors against always guessing the mean, in per cent, from the run's own table.
    handed = text.split("| Phase 1 | Critic's error |")[1].split("\n\n")[0].splitlines()[2:]
    critic = {c[1].strip(" `"): 100 * (float(c[2]) / float(c[3]) - 1) for c in (r.split("|") for r in handed)}
    c995, c999 = ([critic["%s-seed%d" % (g, i)] for i in SEEDS] for g in ("P995", "P999"))
    fights = json.load(open(os.path.join(EXP, "..", "2026-12-12-gunbird-2x2", "extend", "bossfight.json")))["games"]
    lstm = {k: [x["ships_at_boss"] for x in fights[k] if x["ships_at_boss"]] for k in ("10000000", "20000000")}
    lstm_steps = {k: statistics.mean(sum(x) / len(x) for x in v) for k, v in lstm.items()}

    # The sentences' facts, held to the data.
    m = statistics.mean
    assert max(boss["L"]) < min(boss["C"]) and m(boss["C"]) - m(boss["L"]) > 3_000
    assert all(f <= 15 for f in first["L"]) and all(f >= 78 for f in first["C"])
    assert d20["V"][0] < d20["C"][0] and d20["V"][1] > d20["C"][1] and d20["V"][2] < d20["C"][2] and boss["V"][2] < boss["C"][2] and boss["V"][0] < boss["C"][0] and boss["V"][1] > boss["C"][1]
    assert all(abs(d20["R"][i] - d20["C"][i]) < 40 for i in (0, 1)) and d20["C"][2] - d20["R"][2] > 200
    low = sorted(r for a in ARMS for r, f in zip(runs(a), first[a]) if f <= 24)
    high = sorted(r for a in ARMS for r, f in zip(runs(a), first[a]) if f >= 60)
    assert len(low) + len(high) == 18, "every run in one of the two groups"
    by_run = {r: (f, s) for a in ARMS for r, f, s in zip(runs(a), first[a], ships[a])}
    hf, lf = [by_run[r][0] for r in high], [by_run[r][0] for r in low]
    gap = m(by_run[r][1] for r in high), m(by_run[r][1] for r in low)
    assert {r.split("-")[0] for r in low} == {"L", "V", "R", "GLR"} and all("L-seed%d" % i in low for i in SEEDS)
    extra = {a: m(plays[a]) - m(plays["C"]) for a in ("V", "L")}
    mixed = {a: with_mix(a) - m(plays["C"]) for a in ("V", "L")}
    assert all(0 < mixed[a] < extra[a] / 2 for a in extra)
    assert boss["R"][1] - boss["C"][1] > 2_000 and abs(boss["R"][0] - boss["C"][0]) < 100 and boss["R"][2] < boss["C"][2]
    assert dist["R"][0] > dist["C"][0] and dist["R"][1] > dist["C"][1] and abs(dist["R"][2] - dist["C"][2]) < 10
    assert dist["V"][0] < dist["C"][0] and dist["V"][1] > dist["C"][1] and dist["V"][2] > dist["C"][2]
    assert min(m(x) for x in three["GLR"]) > max(m(x) for x in three["C"])
    assert c999[0] < 0 and c999[1] < 0 < c999[2] and max(c995) < -15
    assert [round(lstm_steps[k], 1) for k in ("10000000", "20000000")] == [255.8, 266.4]
    for q in ("-6,662 to -991", "-3,038 to +2,633", "-6 to +255", "-386 to +7,634", "-4,020 to -10"):
        assert q in text, q

    def row(a):
        g, lam, n = SETTINGS[a]
        f = lambda v, d=0: ("{:,.%df} ± {:,.%df}" % (d, d)).format(m(v), sd(v))  # noqa: E731
        return "| `%s` | %s | %s | %s | %s | %s | %s | %s |" % (a, f(dist[a]), f(boss[a]), f(ships[a], 2), f(first[a]), f(plays[a]), "%.0f (%d)" % (m(by_n(a, 2)), len(by_n(a, 2))) + " | " + "%.0f (%d)" % (m(by_n(a, 3)), len(by_n(a, 3))), f(scaled[a]))

    def horizon(g, lam):
        return 1 / (1 - g * lam)

    hz = {a: horizon(*SETTINGS[a][:2]) for a in ARMS}
    lines = [
        "",
        "## Reading",
        "",
        "For Zoey, before the replan. Each number is the mean of an arm's 3 runs ± the standard deviation between them",
        "(the seed spread), each run's number coming from its 100 final games.",
        "",
        "### What is settled, and what isn't",
        "",
        "- **No setting wins at 3 seeds, and none could.** The plan's rule needs a p of 0.025 or less, and the smallest 3 runs",
        "  against 3 can give is 0.05. The interim question was whether an arm *separates*: all 3 of its runs above all 3",
        "  of the control's on a measure, ahead by the margin (50 frames of distance, 2,000 boss points) and not behind",
        "  by more than the margin on the other. **None does.** With no real effect anywhere, at least one of the five arms",
        "  would separate by chance 23% to 26% of the time (plan.md, \"The interim read\"), so a separation would only have",
        "  been a reason to look further. The five arms aren't independent tries: for each seed, `C`, `V`, `L`, `R` and `LR`",
        "  start from the same imitation network (`GLR` from its own, at gamma 0.999, trained on the same data), so a seed",
        "  whose start is good or bad lifts or lowers them together. Here two runs of a seed correlate weakly (%.2f for"
        % next(float(x) for x in [text.split("The correlation between two runs of a seed is ")[1].split(" ")[0]]),
        "  distance, %s for boss points), so that matters little in this sample." % text.split("for distance and ")[1].split(" ")[0],
        "- **Not settled:** whether any setting helps. Not separating isn't being equal: a true gain of 2 seed spreads",
        "  on one measure separates only 56% of the time at 3 seeds, and on both measures 80%.",
        "- **The one consistent difference is a loss: `L`** (lambda 0.99 at 128 steps). All 3 of its runs score fewer",
        "  boss points than all 3 of the control's: {:,.0f} ± {:,.0f} against {:,.0f} ± {:,.0f}. Its first ship reaches the".format(m(boss["L"]), sd(boss["L"]), m(boss["C"]), sd(boss["C"])),
        "  boss in {} of 100 games per run, against {} for the control. The rule only names winners, and the interval for".format(", ".join("%.0f" % x for x in first["L"]), ", ".join("%.0f" % x for x in first["C"])),
        "  lambda at 128 steps (-6,662 to -991 boss points) isn't corrected for being one of 14, so this is the strongest",
        "  pattern, not a proven harm. At 512 steps lambda 0.99 makes no clear difference (`LR` against `R`: -203 boss",
        "  points, -3,038 to +2,633). Over both lengths its interval also excludes 0 (-4,020 to -10 boss points), which is",
        "  mostly `L` again.",
        "- **`V` and `R` against the control, seed by seed:**",
        "",
        "  | Measure | Seed | `C` | `V` | `R` |",
        "  |---|---|---|---|---|",
        *["  | %s | %d | %s |" % (name, i + 1, " | ".join("{:,.0f}".format(d[a][i]) for a in ("C", "V", "R"))) for name, d in (("distance at 10M", dist), ("distance at 20M", d20), ("boss points at 20M", boss)) for i in range(3)],
        "",
        "  At 20M `V` is behind on seed 1, ahead on seed 2 and behind on seed 3, on both measures. At 10M, where the plan",
        "  judges distance, it is behind on seed 1 and ahead on seeds 2 and 3.",
        "  At 20M `R` is within {:.0f} frames of the control on seeds 1 and 2; its boss points are level on seed 1 and {:,.0f}".format(max(abs(d20["R"][i] - d20["C"][i]) for i in (0, 1)), boss["R"][1] - boss["C"][1]),
        "  higher on seed 2, more than the 2,000 margin; on seed 3 it is behind on both. At 10M it led by {:.0f} and {:.0f} frames".format(dist["R"][0] - dist["C"][0], dist["R"][1] - dist["C"][1]),
        "  on seeds 1 and 2 and was level on seed 3.",
        "- **At 20M the runs fall into two groups.** In {} runs the first ship reaches the boss in {:.0f} to {:.0f} of 100 games and".format(len(high), min(hf), max(hf)),
        "  about {:.1f} ships arrive; in the other {} it does in {:.0f} or fewer and about {:.1f} arrive. The second group is".format(gap[0], len(low), max(lf), gap[1]),
        "  {}.".format(", ".join("`%s`" % r for r in low)),
        "  This only describes the runs: the groups are made from how far the first ship gets, which is nearly distance",
        "  itself, so they hold {:.0f}% of the variance between runs in distance at 20M almost by construction. On the plan's".format(share(d20, two(d20))),
        "  own measures it is {:.0f}% (distance at 10M) and {:.0f}% (boss points at 20M, where the arms alone hold {:.0f}%).".format(share(dist, two(dist)), share(boss, two(boss)), share(boss, arms(boss))),
        "  All 3 `L` runs are in the second group and no `C` or `LR` run is, so the setting may be what decides the group.",
        "  Three seeds can't tell that from luck.",
        "- **`GLR` tests two things at once:** gamma 0.999, and a critic that starts little better than a constant. After phase 1",
        "  its error is {:.0f}% and {:.0f}% below always guessing the mean return on seeds 1 and 2, and {:.0f}% above it on seed 3;".format(-c999[0], -c999[1], c999[2]),
        "  at gamma 0.995 it is {:.0f}% to {:.0f}% below. So a weak `GLR` isn't a verdict on gamma 0.999 alone, which matters when".format(-max(c995), -min(c995)),
        "  choosing whether to give it seeds 4 to 6.",
        "- **Longer rollouts may help distance** (512 steps for 128: +124 frames, 95% interval -6 to +255), and lambda's",
        "  effect may differ with the length (+3,624 boss points, -386 to +7,634). Both intervals include 0: hints at most.",
        "",
        "### The arms",
        "",
        "| Arm | gamma, lambda, steps | Horizon 1/(1 - gamma lambda) | Distance at 10M | Boss points at 20M | Ships at the boss, 20M | Games whose first ship gets there | Steps a ship plays at the boss, 20M | The same, games with 2 ships there (games) | Games with 3 ships there (games) | Steps a ship lasts at the boss (25M write-up's scale) |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for a in ARMS:
        g, lam, n = SETTINGS[a]
        cells = row(a).split(" | ")
        lines.append(" | ".join([cells[0], "%g, %g, %d" % (g, lam, n), "%.0f steps (%.1f s)" % (hz[a], hz[a] * STEP_S)] + cells[1:]))
    lines += [
        "",
        "Mean ± the seed spread over 3 runs; the 2- and 3-ship columns pool an arm's games over its seeds.",
        "",
        "**Agent steps a ship lasts at the boss** (Zoey's ask, after she saw `C-seed1` at 19M dodge aimed bullets much",
        "better; added after the plan, informational only, not part of the rule). Per game, the steps the ships play at",
        "the first boss divided by the ships that reached it, averaged over the run's 100 final games.",
        "",
        "- **`V` ({:.0f}) and `L` ({:.0f}) last longer than the control ({:.0f}), and fewer ships explains only part of it.** A ship".format(m(plays["V"]), m(plays["L"]), m(plays["C"])),
        "  lasts longer in games where fewer arrive. Giving the control each arm's own mix of 1-, 2- and 3-ship games would",
        "  add about {:.0f} of `V`'s {:.0f} extra steps and {:.0f} of `L`'s {:.0f}. That rests on the control's {} games with 2 ships.".format(mixed["V"], extra["V"], mixed["L"], extra["L"], len(by_n("C", 2))),
        "- In games with 2 ships there, `V` plays {:.0f} steps a ship and `L` {:.0f}, against {:.0f}. In games with 3, `V` plays {:.0f}".format(m(by_n("V", 2)), m(by_n("L", 2)), m(by_n("C", 2)), m(by_n("V", 3))),
        "  and `L` {:.0f} (only {} games), against {:.0f}. Neither column is a fair test by itself: how a run plays decides which of".format(m(by_n("L", 3)), len(by_n("L", 3)), m(by_n("C", 3))),
        "  its games reach the boss with 2 ships or 3.",
        "- `GLR` is higher in games with 3 ships on every seed: {} against the control's {}".format(", ".join("%.0f" % m(x) for x in three["GLR"]), ", ".join("%.0f" % m(x) for x in three["C"])),
        "  (`GLR`'s seed 2 has only {} such games). It is one of many comparisons made after seeing the results, so a hint.".format(len(three["GLR"][1])),
        "",
        "The 25M write-up counted the same thing with the wait for the next ship included; this run's measures don't.",
        "On the same 100 games (the 2x2's `lstm-kick` seed 3 at 10M, measured again by this run's code) the one gives",
        "{:.1f} steps a ship and the other {:.1f}. Per game the difference is {:.1f} + {:.1f} steps for each ship after the".format(bridge_ours, bridge_theirs, a0, b0),
        "first, never off by more than {:.1f} (analysis/bridge.json), and the last column adds it. The fit is to that one LSTM".format(miss),
        "run's games at 10M; that it holds for these arms is an assumption.",
        "",
        "Against the 2x2's older runs, on that scale:",
        "",
        "- **At 10M there is almost no gain over the same network.** The control lasts {:.0f} steps a ship at 10M; the 2x2's".format(c10),
        "  `stack-kick` seed 2, one run, lasted 268 (2x2 plan.md, 2026-12-16). No 2x2 `stack-kick` run went on to 20M, so whether the",
        "  control's {:.0f} at 20M beats the older recipe there isn't known.".format(m(scaled["C"])),
        "- `lstm-kick` seed 3 lasted {:.0f} at 10M and {:.0f} at 20M. It is one run, picked by hand as the best of 12, against a mean".format(lstm_steps["10000000"], lstm_steps["20000000"]),
        "  of 3 here. About as many ships arrived at 20M ({:.2f} a game, {:.2f} here), so the ship count isn't the cause.".format(m(len(x) for x in lstm["20000000"]), m(ships["C"])),
        "- The imitation set and the learning rate's schedule differ from both, and the network from `lstm-kick`, so none of",
        "  this says anything about gamma or lambda.",
        "",
        "### What the settings mean in time",
        "",
        "A step is 4 frames, {:.3f} s. 1/(1 - gamma lambda) is the time constant over which an advantage gathers later".format(STEP_S),
        "rewards: they fade by a factor e over that many steps, they aren't cut off there (schulman2016generalized#C6",
        "says the same of gamma alone). The control's {:.0f} steps ({:.1f} s) become {:.0f} ({:.1f} s) with lambda 0.99, and".format(hz["C"], hz["C"] * STEP_S, hz["L"], hz["L"] * STEP_S),
        "{:.0f} ({:.1f} s) with gamma 0.999 as well. A rollout of 128 steps is 8.5 s, one of 512 is 34 s.".format(hz["GLR"], hz["GLR"] * STEP_S),
        "",
        "No claim in the knowledge base settles gamma, lambda or the rollout length for a pixel game: the sweeps behind",
        "them are on simulated robots, and the closest pixel-game results are on Montezuma's Revenge with an exploration",
        "bonus (kb/questions/ppo-settings-pixel-games.md). So these numbers are the only evidence we have for Gunbird.",
        "",
        "### What this costs and what doesn't count",
        "",
        "- `L` trained at 491 steps a second beside `R`'s 977 in the shake-down. The two take turns on the card by whole",
        "  updates, and an update of `R` covers four times the steps of one of `L`. That is a speed artefact, not a result:",
        "  every run trains for the same 20M steps.",
        "- Eight evaluation workers died (exit code 3) and their games were played again: every run has its 100 final games",
        "  at 10M and at 20M. No trainer died.",
        "- The run took {:.1f} h, against the plan's 63 h expected and 73 h limit.".format(res["wall_clock_s"] / 3600),
        "",
    ]
    reading = "\n".join(lines)
    text = text.replace(cuts[0], reading + cuts[0])
    text = text.replace(cuts[1], "\n## Deviations from the plan\n\n" + "\n".join([
        "- **A first attempt stopped at its own gate.** It ran on the harness's older FBNeo build (of 2026-12-05) by a mistake",
        "  in the launch script, and its shake-down projected 4,487 min, over the plan's 4,380 (73 h). It stopped before any",
        "  phase 1 began, after 31 min, which count against the budget. With the Supervisor's go-ahead the run started again",
        "  in a fresh clone of the same commit on the core the harness pins; its random play matched the recordings in",
        "  100 of 100 games, and its shake-down projected 3,850 min. Nothing of the first attempt is in these results.",
        "- **A measure added after the plan:** the steps a ship plays at the boss (Reading). It is informational and",
        "  changes no verdict; it uses only the final games' stored numbers, with no new runs and no change to src/.",
        "- results.json marks the research commit dirty. The launch script refused to start unless src/, run.sh,",
        "  requirements.txt, lib/ and plan.md were clean, the run's own record says clean at its start (`invocations`), and",
        "  the `inputs` fingerprint equals this commit's. The mark was made at the end, when the run had just written",
        "  games.csv and training.csv, which git didn't know yet. The run was exploratory (plan.md), so its verdicts are `inconclusive` with",
        "  the criterion's outcome in the evidence.",
    ]) + "\n")
    text = text.replace(cuts[2], "\n## Notes\n\n" + "\n".join([
        "- **Core:** FBNeo at commit 432bf59d2172bcc34c871f487d2edd0619061002 (the harness's cores.lock),",
        "  fbneo_libretro.dll SHA-256 e57638a138b16d4730735ac4a7dc4ab00e5fbe5d3798f7fc572f936c221c2747, checked by the",
        "  launch script at every start.",
        "- **Budget:** {:.0f} min of the run plus 31 of the stopped attempt, {:.0f} of the plan's 4,860.".format(res["wall_clock_s"] / 60, res["wall_clock_s"] / 60 + 31),
        "- Zoey was sent a clip of each arm's seed-1 run at 19M. The clips are the game's own output and stay out of the repo.",
        "- `analysis/reading.py` wrote the Reading, these notes and the deviations onto the run's own results.md;",
        "  `analysis/bridge.py` wrote `analysis/bridge.json`.",
    ]) + "\n")
    with open(os.path.join(EXP, "results.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print("results.md written")


if __name__ == "__main__":
    main(sys.argv[1])

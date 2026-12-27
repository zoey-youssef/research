"""The reading at 40M frames: results.json and results.md, from games.csv, training.json and fights.json here. Standard library only.

    python3 analysis/reading.py                                       writes both anew
    python3 analysis/reading.py collect <test games folder> <trained folder> <the look's results.json> <Gunbird's trained folder>
                                                                      first makes games.csv and training.json

The reading is `boss.reading.late`'s, the function that spoke it as the games were played. It stands outside `src/`, so the code that trained and played stays as reviewed. fights.json is from fights.py, places.json from places.py, powerups.json from powerups.py."""

import csv
import datetime
import glob
import json
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
from boss import reading as R  # noqa: E402

FILES = {k: os.path.join(HERE, "analysis", k) for k in ("games.csv", "training.json", "fights.json", "places.json", "powerups.json")}
RUNS, MARKS, EVERY = {"four-seed1": "Agent 1", "four-seed2": "Agent 2"}, ("10M", "20M", "40M"), 4
FPS, DRAWS, M = 59.82, 4000, 1_000_000
COMMIT, GPU = "a70fc787a9a36db54979e92395b7684917d843ac", "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"
TERMS = ("minis_reached", "minis_passed", "bosses_reached", "clears", "ships_before", "ships_at", "frames_mini", "bombs_used", "got_p", "scroll_again")
COLUMNS = ("run", "mark", "seed", "return", "score", "distance", "frames", "truncated", *TERMS)
SHARED = ("grad_policy", "grad_critic", "approx_kl", "entropy_move_shot", "entropy_bomb", "grad_clipped")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def feed(trained, run):
    with open(os.path.join(trained, "runs", run, "feed.jsonl"), encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def bins(rows, width, upto=40 * M):
    """The rows of a feed in steps of ``width`` frames: [(the step's end, its rows)]."""
    return [(e, [r for r in rows if e - width < r["frames"] <= e]) for e in range(width, upto + 1, width)]


def pull(rows):
    """Means of what the log says of the update; the ratio is the critic's length over the policy's, a mean over the rows."""
    return {**{k: round(st.mean(r[k] for r in rows if r.get(k) is not None), 5) for k in SHARED}, "ratio": round(st.mean(r["grad_critic"] / r["grad_policy"] for r in rows if r.get("grad_policy")), 3)}


def whole(rows):
    """The pull from 8M to 40M frames: means, and the single log rows' range. ``rmse``: the root of the critic's mean loss."""
    rows = [r for r in rows if 8 * M < r["frames"] <= 40 * M]
    ratios = [r["grad_critic"] / r["grad_policy"] for r in rows]
    return {**{k: round(st.mean(r[k] for r in rows), 4) for k in ("grad_both", "grad_norm", "grad_policy", "grad_critic", "grad_clipped")}, "rmse": round(st.mean(r["v_loss"] for r in rows) ** 0.5, 4), "rows": len(rows), "rows_under_1": sum(x < 1 for x in ratios), "lowest": round(min(ratios), 3), "highest": round(max(ratios), 3)}


def curve(rows):
    """What the training games that ended in these rows show, and the critic's share of the returns explained."""
    n = sum(r["games"]["games"] for r in rows)
    add = lambda k: sum(r["games"]["terms"].get(k, 0) for r in rows)  # noqa: E731
    play, lost = sum(r["counted"]["frames_before"] + r["counted"]["frames_at"] + r["counted"]["frames_after"] for r in rows), sum(r["counted"]["lost"] for r in rows)
    return {"games": n, "return": round(sum(r["games"]["return"] for r in rows) / n, 2), "score": round(sum(r["games"]["score"] for r in rows) / n), "distance": round(add("scroll") / n), "ships_per_min": round(lost / (play / FPS / 60), 3), "explained": round(st.mean(r["explained_variance"] for r in rows), 4)}


def collect(games, trained, look, gunbird):
    table = []
    for run in RUNS:
        for mark in MARKS:
            files = sorted(glob.glob(os.path.join(games, "games", "%s-%s" % (run, mark), "*.json")))
            if len(files) != 100:
                raise SystemExit("%s-%s has %d games" % (run, mark, len(files)))
            for g in map(load, files):
                table.append([run, mark, g["seed"], round(g["return"], 3), g["score"], g["distance"], g["frames"], int(g["truncated"]), *(g["terms"][k] for k in TERMS)])
    with open(FILES["games.csv"], "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(table)
    status, looked = load(os.path.join(trained, "status.json")), load(look)
    out = {k: looked[k] for k in ("schema", "experiment", "env")}
    about = load(os.path.join(games, "measured", "four-seed1-40M.json"))["about"]
    out.update(inputs=about["inputs"], worked_min=status["worked_min"], ended=round(status["t"]), look={k: looked[k] for k in ("metrics", "commits", "inputs")})
    with open(os.path.join(os.path.dirname(look), "results.md"), encoding="utf-8") as f:
        out["checks"] = [x.rstrip("\n") for x in f if x.startswith("- checks.")]
    out["measured"] = {}
    for run in RUNS:
        for mark in MARKS:
            s = load(os.path.join(games, "measured", "%s-%s.json" % (run, mark)))
            out["measured"]["%s, %s" % (run, mark)] = {"ships_per_min": s["ships_per_min"], "reached_mini": s["reached_mini"], "past_mini": s["past_mini"], "reached_boss": s["reached_boss"], "past_stage1": s["past_stage1"], "share_mini": s["share_mini"], "truncated": s["truncated"], "games": s["games"], "distance": s["distance"], "lost_at": s["strength"]["lost_at"], "level_before": s["strength"]["level_before"], "first_kept_s": s["strength"]["bombs"]["first_kept_s"]}
    out["last_returns"] = {run: R.returned(feed(trained, run), 40_001_536) for run in RUNS}
    out["curves"] = {run: {str(e // M): curve(r) for e, r in bins(feed(trained, run), 4 * M)} for run in RUNS}
    out["pull"] = {"%s, %s" % (game, name): {str(e // M): pull(r) for e, r in bins(feed(folder, run), 4 * M)} for game, folder in (("Gunhed", trained), ("Gunbird", gunbird)) for run, name in RUNS.items()}
    out["pull_8_to_40M"] = {"%s, %s" % (game, name): whole(feed(folder, run)) for game, folder in (("Gunhed", trained), ("Gunbird", gunbird)) for run, name in RUNS.items()}
    out["late_returns"] = {run: {str(e // M): [round(sum(r["games"]["return"] for r in rows) / sum(r["games"]["games"] for r in rows), 2), sum(r["games"]["games"] for r in rows)] for e, rows in bins(feed(trained, run), 2 * M) if e > 24 * M} for run in RUNS}
    with open(FILES["training.json"], "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1) + "\n")


def rate(rows):
    return sum(r["ships_before"] + r["ships_at"] for r in rows) / (sum(r["frames"] for r in rows) / FPS / 60)


def ranges(rows, of, rng):
    """95% of the values over redrawn games."""
    xs = sorted(of([rows[rng.randrange(len(rows))] for _ in rows]) for _ in range(DRAWS))
    return xs[int(0.025 * DRAWS)], xs[int(0.975 * DRAWS) - 1]


def corrected(found):
    """The power-ups of the test games, counted anew after this page was first written."""
    L = ["## Correction: the power-ups", "",
         "Found on 27 December 2026, after the results. The count of power-ups that appeared in the test games was about twice too high. No mark, no other number here or on the live page and nothing in the training used it.", "",
         "- **Where it stood:** in the notes on the test games, and on the live page as \"Power-ups taken\" (the graph's share and the table). This page didn't state it.",
         "- **Why:** the reader took only the low byte of each item's place. One that crossed the picture's 255th pixel, or left below, began again as a new one.",
         "- **How it was counted anew:** all 600 games were played again from their stored decisions and ended as stored. The old way of reading gives the old numbers exactly; the right way gives these ([powerups.py](analysis/powerups.py)).", "",
         "| Test games | Appeared: before | Appeared: now | Taken: before | Taken: now | Share taken: before | Share taken: now |", "|---|---|---|---|---|---|---|"]
    for q in RUNS:
        for m in MARKS:
            a, b = (found["%s-%s" % (q, m)][k] for k in ("stored", "corrected"))
            L.append("| %s, %s | %s | %s | %d | %d | %.0f%% | %.0f%% |" % (RUNS[q], m, *(format(x["ps"]["before"]["appeared"], ",") for x in (a, b)), *(x["ps"]["before"]["taken"] for x in (a, b)), *(100 * x["share_taken"] for x in (a, b))))
    return [*L, "", "Counted: items for the shot that appeared before the first mini-boss. \"Taken\" stays rough: an item that goes while the ship is within 24 pixels counts.", ""]


def page(sets, m, t, fights, places, res):
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    v = lambda k, q, mark="40M": m["%s[%s, %s]" % (k, RUNS[q].lower(), mark)]["value"]  # noqa: E731
    fmt = lambda x: "%.4g" % x if isinstance(x, float) else str(x)  # noqa: E731
    big = "{:,.0f}".format

    def band(k, q, mark, f):
        x = m["%s[%s, %s]" % (k, RUNS[q].lower(), mark)]
        return "%s (%s to %s)" % (f(x["value"]), f(x["ci"]["low"]), f(x["ci"]["high"]))

    one, two = "{:.1f}".format, "{:.2f}".format
    last = [t["last_returns"][q]["return"] for q in RUNS]
    every, a, b = [f for x in fights.values() for f in x], *(fights[q] for q in RUNS)
    corner = [f for f in every if f["last"][0] >= 224 and f["last"][1] >= 240]
    left = sorted(f["seconds"] for f in every if f["last"][0] < 224)
    quick = [f for f in every if f["seconds"] <= 2.6]
    curves, pulls, all_of = t["curves"], t["pull"], t["pull_8_to_40M"]
    spread = {q: st.stdev(r["return"] for r in sets[q, "40M"]) for q in RUNS}
    share = lambda q, k, of: "%.0f%%" % (100 * places[q][k] / places[q][of])  # noqa: E731
    lost_in = {q: sum(f in corner for f in x) for q, x in fights.items()}
    late2 = [x for x, _ in t["late_returns"]["four-seed2"].values()][-4:]
    assert all(7 < abs(y - x) < 9 for x, y in zip(late2, late2[1:])), "agent 2's last steps swing by about 8"
    assert all((places[q]["fights"], places[q]["fights_lost_in_corner"]) == (len(fights[q]), lost_in[q]) for q in RUNS), "the stored steps and the replayed games agree on the fights"
    games2 = lambda k, g: [all_of["%s, %s" % (g, n)][k] for n in RUNS.values()]  # noqa: E731
    errors, lengths = (st.mean(games2(k, "Gunhed")) / st.mean(games2(k, "Gunbird")) for k in ("rmse", "grad_critic"))
    # The words below hold for these numbers only: whoever changes the numbers has to read them again.
    assert all(v("past_mini_boss", q, k) == 0 == v("reached_area1_boss", q, k) for q in RUNS for k in MARKS) and not any(f["passed"] for f in every)
    assert all(v(k, q) < R.STILL[n] for q in RUNS for k, n in (("test_return", "return"), ("score", "score"), ("new_ground", "distance"))) and all(v("ships_per_min", q) > R.STILL["ships"] for q in RUNS)
    assert all(m["%s[%s, 40M]" % (k, n.lower())]["ci"]["low"] > m["%s[%s, 20M]" % (k, n.lower())]["ci"]["high"] for n in RUNS.values() for k in ("test_return", "score", "new_ground")), "both improve from 20M to 40M by more than luck in the games"
    assert all(f["bombs"] == 0 for f in every) and len(corner) + len(left) == len(every)
    assert all(pulls["Gunhed, " + n][k]["ratio"] > 1.8 for n in RUNS.values() for k in pulls["Gunhed, " + n]) and all(x["ratio"] < 1 for n in RUNS.values() for k, x in pulls["Gunbird, " + n].items() if int(k) >= 8)
    L = ["# gunhed-color - does the Gunbird color setup, unchanged but for one reward rule, learn a second shooter from scratch?: results", "",
        "**At 40M frames the plan's reading is: learns, but doesn't get past the mini-boss. Both agents play clearly better than random play. Neither passed the first mini-boss in any of 100 test games, and both are still behind a ship that never moves and only shoots.**", "",
        "Experiment `%s`, two agents (seeds 1 and 2), trained on 2026-12-26 and 27 at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by `analysis/reading.py` from [games.csv](analysis/games.csv), [training.json](analysis/training.json), [fights.json](analysis/fights.json) and [places.json](analysis/places.json)." % (res["experiment"], res["commits"][0]["sha"][:12]), "",
        "## Reading at 40M frames", "",
        "100 test games per agent, on the same 100 seeds. Ranges are 95%, for luck in the games alone.", "",
        row("Player", "At the mini-boss", "Past it", "At Area 1's boss", "Return", "Score", "New ground", "Ships lost a minute"), "|---|---|---|---|---|---|---|---|"]
    L += [row(RUNS[q], v("reached_mini_boss", q), v("past_mini_boss", q), v("reached_area1_boss", q), band("test_return", q, "40M", one), band("score", q, "40M", big), band("new_ground", q, "40M", big), band("ships_per_min", q, "40M", two)) for q in RUNS]
    r = R.RANDOMS[EVERY]
    L += [row("Random play", 5, 0, 0, r["return"], big(r["score"]), big(r["distance"]), "%.2f" % r["ships"]), row("Never moves, holds the shot (\"the still ship\")", 74, 0, 0, R.STILL["return"], big(R.STILL["score"]), big(R.STILL["distance"]), "%.2f" % R.STILL["ships"]), "",
        "New ground is how many frames the stage scrolled onto places not reached before in that game. The last two players are the plan's, measured before the training.", "",
        "- **Past the mini-boss: 0 and 0 of 100.** The mark was 10 in both agents. With 0 of 100, an agent's true share is most likely under 4%.",
        "- **Learns: yes, both.** The mark was a mean return of %d over the training games of about the last 2M frames. They have %.1f (%d games) and %.1f (%d games); random play has %.1f." % (R.LEARNS[EVERY], last[0], t["last_returns"]["four-seed1"]["games"], last[1], t["last_returns"]["four-seed2"]["games"], r["return"]),
        "- **But the bar was low.** The still ship is ahead of both agents on return, score, new ground and ships lost. So nothing here shows that they play better than holding the shot would.",
        "- **No hiding.** The agents spent %.1f%% and %.1f%% of their play at the mini-boss, and no game was cut off at 10 minutes." % tuple(100 * v("play_at_mini_boss", q) for q in RUNS),
        "- **Area 1's boss** was never reached.", "",
        "### What the plan expected", "",
        "- About 75% that both agents learn: **they did.**", "- About 10% that both get past the mini-boss often enough: **neither got past it once.**", "- That they get stuck at the mini-boss: **only partly right.** Most games end before it. It was reached in %d and %d of 100 games." % tuple(v("reached_mini_boss", q) for q in RUNS),
        "- That they might hide there: **no sign of it.**", "",
        "## On the way: 10M, 20M and 40M", "",
        row("Agent", "Frames", "At the mini-boss", "Return", "Score", "New ground", "Where ships are lost", "Ships lost a minute", "Bombs a game", "Shot level"), "|---|---|---|---|---|---|---|---|---|---|"]
    L += [row(RUNS[q], k, v("reached_mini_boss", q, k), band("test_return", q, k, one), band("score", q, k, big), band("new_ground", q, k, big), big(v("lost_at", q, k)), band("ships_per_min", q, k, two), one(v("bombs", q, k)), two(v("shot_level_before_the_mini_boss", q, k))) for q in RUNS for k in MARKS]
    L += ["", "- **Where ships are lost** is the mean place of a game's lost ships, on the same scale as new ground. The shot level goes from 0 to 6, before the mini-boss.",
        "- **At 20M the pair went on,** because the agents' new ground (%s and %s) reached the stop's mark of %s." % (*(big(v("new_ground", q, "20M")) for q in RUNS), big(R.RANDOM[EVERY])),
        "- **Agent 1 fell back between 10M and 20M** (return %.1f to %.1f)." % (v("test_return", "four-seed1", "10M"), v("test_return", "four-seed1", "20M")),
        "- **Both improved strongly from 20M to 40M,** on return, score and new ground by more than luck in the games explains.", "",
        "## The learning curves", "", "Means over the training games that ended in each stretch of 4M frames.", "",
        row("Up to", *("%s: %s" % (n, k) for n in RUNS.values() for k in ("return", "score", "new ground", "ships lost a minute", "critic"))), "|---" * 11 + "|"]
    L += [row(k + "M", *(f(curves[q][k][c]) for q in RUNS for c, f in (("return", one), ("score", big), ("distance", big), ("ships_per_min", two), ("explained", lambda x: "%.1f%%" % (100 * x))))) for k in curves["four-seed1"]]
    L += ["", "- **Critic** is the share of the returns that the agent's own estimate explains.",
        "- **Both rose strongly until about 34M to 36M frames.** From there to 40M the change is within luck.", "",
        "### The last 16M frames, and a longer run", "", "The training return in steps of 2M frames. The ranges are 95% for luck in the games, taken from the spread of the agent's 100 test games at 40M.", "",
        row("Up to", *(k + "M" for k in t["late_returns"]["four-seed1"])), "|---" * 9 + "|"]
    L += [row(RUNS[q], *("%.1f ± %.1f" % (x, 1.96 * spread[q] / n**0.5) for x, n in t["late_returns"][q].values())) for q in RUNS]
    L += ["", "- **What can be read:** both agents earn clearly more at the end than at 26M frames. Most of that gain came before 34M to 36M.",
        "- **What can't:** whether they were still learning at the end. Between the last two stretches of 4M frames the return went from %.1f to %.1f and from %.1f to %.1f. Each of these numbers can be off by up to %.1f by luck. Agent 2's numbers in the table also swing by about 8 from one step to the next, more than luck in the games explains, so the agent itself goes up and down. A curve that has gone flat fits as well as one that still rises." % (*(curves[q][k]["return"] for q in RUNS for k in ("36", "40")), max(1.96 * spread[q] / curves[q][k]["games"] ** 0.5 for q in RUNS for k in ("36", "40"))),
        "- **So these curves are no argument for a longer run, and none against it.** They don't say how much it would bring, or whether it would get past the mini-boss.", "",
        "## How ships are lost at the mini-boss", "",
        "Looked at after the results were known; no mark reads it. The %d and %d games that got there hold %d and %d fights. Each was played again from its stored decisions and ended as stored ([fights.py](analysis/fights.py))." % (len({f["seed"] for f in a}), len({f["seed"] for f in b}), len(a), len(b)), "",
        "- **Every fight ends with a lost ship, usually very soon.** The median is %.1f and %.1f seconds. In %d of %d it took at most 2.6 seconds; the longest lasted %.0f." % (st.median(f["seconds"] for f in a), st.median(f["seconds"] for f in b), len(quick), len(every), max(f["seconds"] for f in every)),
        "- **Most are lost in the bottom right corner:** %d of %d and %d of %d. The corner is about the last 64 pixels at the right and the last 60 at the bottom of the 256x240 picture; what counts is the ship's last place alive." % tuple(x for q in RUNS for x in (lost_in[q], len(fights[q]))),
        "- **For Agent 1 that is a habit of the whole game, not an answer to the mini-boss.** It spends %s of all its play in that corner, and loses %s of its other ships there. Agent 2 spends %s there and loses %s of its other ships there, so for Agent 2 the corner is more common at the mini-boss than elsewhere." % tuple(share(q, *k) for q in RUNS for k in (("play_corner", "play"), ("lost_elsewhere_corner", "lost_elsewhere"))),
        "- **Most were in the corner already as the fight began:** %d of %d and %d of %d." % tuple(places[q][k] for q in RUNS for k in ("fights_begun_in_corner", "fights")),
        "- **By eye only, from pictures of 28 of the fights:** the mini-boss hangs left of the corner, many of the shots pass beside it, some hit it, and its bullets come at the ship. No shot or bullet was counted.",
        "- **No ship had a bomb left as the fight began,** in all %d. In all their play at 40M, a new ship's first bomb was gone after %.1f and %.1f seconds (median)." % (len(every), *(t["measured"]["%s, 40M" % q]["first_kept_s"] for q in RUNS)),
        "- **The %d ships lost elsewhere** lasted %s seconds. That is too few to say that the corner is the reason." % (len(left), ", ".join("%.1f" % x for x in left[:-1]) + " and %.1f" % left[-1]), "",
        "## A lead, seen after the fact: the critic's pull is long in Gunhed", "",
        "**This wasn't in the plan and was found by looking at the finished runs. It is an idea to test, not a result.** Policy and critic share most of one network. The log has the length of each one's pull on all weights (its gradient), each side's own last layer included. The critic's part includes its weight of 0.5, the policy's the randomness bonus. Gunbird's runs are the two 4-frame agents of `2026-12-25-color-timing`, with the same settings, up to 40M frames.", "",
        row("Up to", *("%s: %s" % (k, x) for k in ("Gunhed, Agent 1", "Gunhed, Agent 2", "Gunbird, Agent 1", "Gunbird, Agent 2") for x in ("critic / policy", "KL", "entropy"))), "|---" * 13 + "|"]
    L += [row(k + "M", *(f(pulls[n][k][c]) for n in pulls for c, f in (("ratio", two), ("approx_kl", "{:.4f}".format), ("entropy_move_shot", two)))) for k in pulls["Gunhed, Agent 1"]]
    span = lambda g, c, ks: "%s to %s" % tuple((two if c != "approx_kl" else "{:.4f}".format)(f(pulls["%s, %s" % (g, n)][k][c] for n in RUNS.values() for k in ks)) for f in (min, max))  # noqa: E731
    late = [str(k) for k in range(8, 41, 4)]
    x2 = pulls["Gunhed, Agent 2"]
    L += ["", "- **Critic / policy** is how many times as long the critic's pull is, a mean over each stretch of 4M frames. **KL** is how much an update changes the policy. **Entropy** is the randomness of move and shot; 2.89 is pure chance.",
        "- **For it:** in the stretches from 4M frames on, the critic's pull is on average %s times as long as the policy's in Gunhed, and %s times in Gunbird. Single log rows vary more: from 8M on they go from %.2f to %.1f in Gunhed, and %d of %d are under 1. Gunhed's updates also change the policy less (KL %s against %s), and at 40M its agents are still more random (entropy %.2f and %.2f against %.2f and %.2f)." % (span("Gunhed", "ratio", late), span("Gunbird", "ratio", late), min(games2("lowest", "Gunhed")), max(games2("highest", "Gunhed")), sum(games2("rows_under_1", "Gunhed")), sum(games2("rows", "Gunhed")), span("Gunhed", "approx_kl", late), span("Gunbird", "approx_kl", late), *(pulls["%s, %s" % (g, n)]["40"]["entropy_move_shot"] for g in ("Gunhed", "Gunbird") for n in RUNS.values())),
        "- **The likeliest reason is the size of the critic's errors.** They are about %.1f times as large in Gunhed as in Gunbird (%.2f and %.2f against %.2f and %.2f, from 8M to 40M), and the critic's pull is about %.1f times as long. The policy's side is scaled to a fixed size, the critic's isn't. So larger rewards alone can make this picture, also in Agent 2, whose ratio grew as its return grew." % (errors, *games2("rmse", "Gunhed"), *games2("rmse", "Gunbird"), lengths),
        "- **Measured before the limit on the gradient.** Both parts share one limit of 0.5, which cut %.0f%% and %.0f%% of the update's steps in Gunhed and %.0f%% and %.0f%% in Gunbird. Under one limit, a long critic part leaves less room for the policy's part." % tuple(100 * x for g in ("Gunhed", "Gunbird") for x in games2("grad_clipped", g)),
        "- **Measured before each update, with the old weights, on at most 512 decisions.** During the update the whole gradient is shorter: %.1f and %.1f on average in Gunhed, against %.1f and %.1f in this measurement (Gunbird: %.1f and %.1f against %.1f and %.1f). So the ratio probably isn't as high through the update. Its split there isn't logged." % tuple(x for g in ("Gunhed", "Gunbird") for k in ("grad_norm", "grad_both") for x in games2(k, g)),
        "- **It doesn't stop learning:** both agents improved strongly from 20M to 40M frames. In Agent 2 the ratio even grew, from %.1f (16M to 20M) to %.1f (36M to 40M), while its training return rose from %.0f to %.0f. That doesn't show that it costs nothing: slower learning would still rise." % (x2["20"]["ratio"], x2["40"]["ratio"], curves["four-seed2"]["20"]["return"], curves["four-seed2"]["40"]["return"]),
        "- **What it can't show:** cause. It compares two games, not two settings, with two agents each. The optimizer (Adam) also rescales every step, so a longer gradient isn't simply a larger step.",
        "- **A test** on Gunhed would compare today's setup with scaled returns, and with another weight for the critic. That needs a plan of its own.", "",
        "## What this can't say", "",
        "- **Two agents are a lead, not a finding.** The ranges cover luck in the test games, not luck in the training; the two agents differ clearly (new ground %s and %s)." % tuple(big(v("new_ground", q)) for q in RUNS),
        "- Whether Gunhed is learned better or worse than Gunbird, or whether any setting is a good one.", "- What more than 40M frames would bring.", "- Whether the agents look at the game: playing without looking wasn't run. The plan keeps it for curves that stop near the still ship's 7,297 frames of new ground, and the agents' new ground is well below it. Whether the curves have stopped can't be told.", "",
        "## Verdicts", "", "| Claim | Verdict | Evidence |", "|---|---|---|", "", "No claim is under test.", "", "## Metrics", "", "| Metric | Value | Unit | n | CI |", "|---|---|---|---|---|"]
    for k, x in m.items():
        L.append("| %s | %s | %s | %d | %s |" % (k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at 0.95" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"])) if "ci" in x else ""))
    L += ["", "## Checks", "", *t["checks"],
        "- **On real games** (`--stage look`, before the training): 0 differences to `power-habit`'s pay in stored Gunbird games, and 0 steps paid on covered ground in Gunhed. It ran at research `%s`, one commit before the training's; the two differ in an import of the smoke test only." % t["look"]["commits"][0]["sha"][:8],
        "- **games.csv against the games' own summaries:** `analysis/reading.py` stops if the counts or the ships lost a minute differ.", "",
        "## Deviations from the plan", "",
        "- **Two lines of plan.md changed after the approval,** neither read by a mark: the place of the lost ships joined the graph of new ground, and the PC was noted to have the game's file.",
        "- **Three parts of this page aren't in the plan** and were added after the results: the fights at the mini-boss with the time spent in the corner, the return in steps of 2M frames, and the critic's pull with Gunbird's logs beside it.",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Tolerances\"). `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.", "", "## Figures", "", "- none", "",
        *corrected(load(FILES["powerups.json"])),
        "## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "```", "",
        "That writes this page and results.json again from the numbers kept beside it, in seconds. The training isn't repeated. The checks on real games are `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, 3 to 5 minutes on the Mac, with the plan's tolerances: `gunbird_reward_differences` 0 and `pay_on_covered_ground` 0.", "",
        "## Notes", "",
        "- **Time:** %.1f hours of training for the pair; the PC smoke and the speed test took about 12 minutes before it. The plan expected 3.1 hours. No downloads for the training or the test games." % (t["worked_min"] / 60),
        "- **Worth trying next,** each with a plan of its own: scaled returns and the critic's weight, as above; and what keeps Agent 1 in the corner. A longer run would answer whether the agents go on learning, which these curves leave open.", ""]
    return "\n".join(L)


def main():
    with open(FILES["games.csv"], encoding="utf-8") as f:
        table = [{k: v if k in ("run", "mark") else float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    t, fights, places, rng, metrics = load(FILES["training.json"]), load(FILES["fights.json"]), load(FILES["places.json"]), random.Random(0), {}
    sets = {(q, m): [r for r in table if (r["run"], r["mark"]) == (q, m)] for q in RUNS for m in MARKS}

    def metric(name, value, unit, n, ci=None):
        metrics[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": 0.95}} if ci else {})}

    for (q, m), g in sets.items():
        key, s = "[%s, %s]" % (RUNS[q].lower(), m), t["measured"]["%s, %s" % (q, m)]
        mean = lambda k: lambda x: st.mean(r[k] for r in x)  # noqa: E731
        count = lambda k: sum(r[k] > 0 for r in g)  # noqa: E731
        if (count("minis_reached"), count("minis_passed"), count("bosses_reached"), count("truncated")) != (s["reached_mini"], s["past_mini"], s["reached_boss"], s["truncated"]) or abs(rate(g) - s["ships_per_min"]) > 0.002:
            raise SystemExit("%s: the table and the games' own summary differ" % key)
        metric("past_mini_boss" + key, s["past_mini"], "games", 100)
        metric("reached_mini_boss" + key, s["reached_mini"], "games", 100)
        metric("reached_area1_boss" + key, s["reached_boss"], "games", 100)
        metric("past_area1_boss" + key, s["past_stage1"], "games", 100)
        metric("test_return" + key, mean("return")(g), "reward of a game", 100, ranges(g, mean("return"), rng))
        metric("score" + key, mean("score")(g), "points a game", 100, ranges(g, mean("score"), rng))
        metric("new_ground" + key, mean("distance")(g), "frames of scrolling a game", 100, ranges(g, mean("distance"), rng))
        metric("lost_at" + key, s["lost_at"], "mean place of a game's lost ships, frames of new ground", 100)
        metric("ships_per_min" + key, rate(g), "lost ships a minute of play", 100, ranges(g, rate, rng))
        metric("bombs" + key, mean("bombs_used")(g), "a game", 100)
        metric("shot_level_before_the_mini_boss" + key, s["level_before"], "0 to 6", 100)
        metric("play_at_mini_boss" + key, s["share_mini"], "share of the play", 100)
        metric("cut_off" + key, s["truncated"], "games", 100)
    for q, x in t["last_returns"].items():
        metric("training_return_last_2M[%s]" % RUNS[q].lower(), x["return"], "reward of a training game", x["games"])
    for q, x in fights.items():
        metric("fights_at_mini_boss[%s, 40M]" % RUNS[q].lower(), len(x), "fights", len(x))
        metric("fight_seconds_median[%s, 40M]" % RUNS[q].lower(), st.median(f["seconds"] for f in x), "s until the ship is lost", len(x))
    for k in ("gunbird_reward_differences", "pay_on_covered_ground"):
        metrics[k] = t["look"]["metrics"][k]
    late = R.late([{**t["measured"]["%s, 40M" % q]} for q in RUNS], [t["last_returns"][q]["return"] for q in RUNS], EVERY)
    if late["reading"] != R.LEARNS_ONLY or any(late["hides"]):
        raise SystemExit("the text below is for another reading: %s" % late)
    start = t["ended"] - 60 * t["worked_min"]
    iso = datetime.datetime.fromtimestamp(start, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    res = {"schema": 1, "experiment": t["experiment"], "date": "2026-12-27", "commits": [{"repo": "research", "sha": COMMIT, "dirty": False}, next(c for c in t["look"]["commits"] if c["repo"] != "research")], "inputs": t["inputs"], "exploratory": True, "tests": [], "verdicts": {}, "metrics": metrics, "seeds": [1, 2], "wall_clock_s": round(60 * t["worked_min"], 1), "env": {**t["env"], "gpu": GPU}, "invocations": [{"start": iso, "wall_s": round(60 * t["worked_min"], 1), "sha": COMMIT, "dirty": False}], "reading": {"at": "40M", **late}}
    text = page(sets, metrics, t, fights, places, res)
    for name, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", text)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(x)
    print(late)


if __name__ == "__main__":
    if sys.argv[1:2] == ["collect"]:
        collect(*sys.argv[2:6])
    main()

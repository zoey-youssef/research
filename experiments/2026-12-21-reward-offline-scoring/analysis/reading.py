"""The figures in results.md's hand-written Reading, from the arrays a full run leaves in
runs/<id>/. Outside the plan's rules; it replays and refits nothing.

    runs/<id>/.venv/bin/python -I -B experiments/<id>/analysis/reading.py [--recordings]

--recordings: also writes recordings.csv, the stored recordings the run read, each with the
SHA-256 over its files' names and contents."""

import collections
import csv
import hashlib
import json
import os
import sys

import numpy as np

EXP = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
REPO = os.path.dirname(os.path.dirname(EXP))
RUN = os.path.join(REPO, "runs", os.path.basename(EXP))
sys.path[:0] = [os.path.join(EXP, "src"), os.path.join(REPO, "lib")]

from scoring import analysis, bonus, candidates, predict, rank, sets, steps  # noqa: E402


def load(name):
    with open(os.path.join(RUN, name), encoding="utf-8") as f:
        return json.load(f)


def arrays(path):
    with np.load(path, allow_pickle=False) as z:
        return {n: z[n] for n in z.files}


def ranked(chosen):
    """The run's whole credits, as `scoring.experiment` hands them to the analysis."""
    data, learnt = os.path.join(RUN, "data"), {}
    for j in load("fit.json")["jobs"]:
        learnt[j["id"]] = arrays(j["out"] + ".npz")
    known, out = {g["id"]: g for g in chosen.plays + chosen.recordings}, []
    for j in load("replay.json")["jobs"]:
        g = known[j["id"]]
        table = steps.Table.load(os.path.join(data, j["id"] + ".npz"))
        found = steps.credits(table, chosen.game.ships)
        if g["kind"] == "early" or not found or not found[0].whole:
            continue
        frozen = arrays(os.path.join(data, j["id"] + ".bonus.npz"))
        out.append({**g, "table": table, "credit": found[0], "clock": steps.clock(table), "frozen": frozen, "bonus": {n: learnt[n].get(j["id"], v) for n, v in frozen.items()}})
    return out


def rewards(r, name):
    return [sum(p.values()) for p in r.terms(name)]


def at_the_boss(r, name):
    """Each boss game's return from the boss's entrance on."""
    reward = rewards(r, name)
    return np.array([candidates.discounted(reward[i], k, analysis.GAMMA) for i, k, _ in r.boss])


def ranking(r):
    won = np.array([w for *_, w in r.boss])
    kinds = np.array([r.kind[i] for i, *_ in r.boss])
    print("boss games: %d won, all by %s; lost by %s" % (won.sum(), sorted(set(kinds[won])), dict(collections.Counter(kinds[~won].tolist()))))
    took = [int(np.flatnonzero(np.diff(r.games[i]["table"]["stage"]) > 0)[0]) + 1 - r.games[i]["credit"].first - k for i, k, w in r.boss if w]
    print("steps from the boss's entrance to the win: %d to %d" % (min(took), max(took)))
    r.weights["only lost ships"] = {"lost": -1.0}
    for name in ("only lost ships", "first", "alive"):
        m = r.measure(name)
        print("%s: disc_agent %.3f, agree_boss %.3f" % (name, m["disc_agent"]["value"], m["agree_boss"]["value"]))
    for name in ("out-0.1", "out+sign-0.01"):
        parts, gaps = r.terms(name), {}
        for t in parts[0]:
            v = np.array([candidates.discounted(parts[i][t], k, analysis.GAMMA) for i, k, _ in r.boss])
            gaps[t] = (v[won].mean(), v[~won].mean())
        gap = sum(a - b for a, b in gaps.values())
        print("%s, winners less losers %.4f: %s" % (name, gap, "; ".join("%s %.4f and %.4f (%.0f%%)" % (t, a, b, 100 * (a - b) / gap) for t, (a, b) in gaps.items())))
    human = kinds == "human"
    for name in ("out-0.1", "out-0.5", "out+sign-0.01", "out+sound", "out+rnd", "alive"):
        v = at_the_boss(r, name)
        top, bottom = rank.chance_larger(np.zeros((won & human).sum(), int), v[won & human], np.zeros((~won & human).sum(), int), v[~won & human], 1)
        print("%s, her wins against her own losses: %.2f of %d pairs" % (name, top.sum() / bottom.sum(), bottom.sum()))
    players = np.isin(r.kind, ("agent", "random"))
    off = np.array([abs(f["reach"] - 2320) > 14 for f in r.far]) & players
    print("agent and random games ending more than 14 frames from the boss's clock: %d of %d (%s)" % (off.sum(), players.sum(), dict(collections.Counter(r.kind[off].tolist()))))


def gap_draws(r):
    """`boss_gap` over bootstrap draws of the games, winners and losers drawn apart."""
    groups = np.zeros(len(r.games))
    for i, _, w in r.boss:
        groups[i] = 1 + w
    drawn = rank.draws(groups, analysis.rng())
    owner, fought, won = (np.array(x) for x in ([a[0] for a in r.at], [b[0] for b in r.boss], [b[2] for b in r.boss]))
    mean = lambda w, v: (w @ v) / w.sum(1)  # noqa: E731
    for name in ("out-0", "out+sign-0.05", "out+sign-0.01", "out-0.1"):
        reward, v = rewards(r, name), at_the_boss(r, name)
        later = np.array([candidates.discounted(reward[i], k, analysis.GAMMA) for i, k, *_ in r.at])
        spread = np.sqrt(mean(drawn[:, owner], later**2) - mean(drawn[:, owner], later) ** 2)
        gap = (mean(drawn[:, fought] * won, v) - mean(drawn[:, fought] * ~won, v)) / spread
        print("boss_gap of %s: %.3f to %.3f, below 0.1 in %.0f%% of draws" % (name, *np.quantile(gap, (0.025, 0.975)), 100 * (gap < 0.1).mean()))


def resources(r):
    """Each arm against the games in which only the ships were set to one."""
    got = {}
    for j in load("change.json")["jobs"]:
        got.setdefault((j["stage"], j["arm"]), {})[(j["start"], j["seed"])] = load("done/change/%s.json" % j["id"])["progress"]
    for stage in ("s1", "s2"):
        base = got[stage, "lives-low"]
        for arm in ("power-high", "power-low", "bombs-high", "bombs-low"):
            mine = got[stage, arm]
            e = predict.effect([mine[k] for k in base], [base[k] for k in base], [k[0] for k in base], analysis.rng())
            print("%s %s less one ship and nothing else set: %.0f (%.0f to %.0f); the same progress in %d of %d" % (stage, arm, e["value"], *e["ci"][:2], sum(mine[k] == base[k] for k in base), len(base)))
    high = np.array(list(got["s1", "lives-high"].values()))
    print("s1 lives-high: %d of %d games get 1,700 frames or more, at most %d" % ((high >= 1700).sum(), len(high), high.max()))
    held = {n: collections.Counter() for n in ("power", "bombs")}
    for g in r.games:
        if g["group"] == "4000000":
            t = steps.place(g["clock"], g["credit"], r.game.change_clock)
            for n in held:
                held[n][int(g["table"][n][t])] += 1
    print("the 4M snapshot's own games at the clock of the change:", {n: dict(c) for n, c in held.items()})


def sound(r):
    human = [g for g in r.games if g["kind"] == "human"]
    big = bonus.big_scores([(g["table"], g["credit"], r.game.seen_stages) for g in human])
    kinds = [bonus.step_kinds(g["table"], g["credit"], r.game, big) for g in human]
    credit = np.concatenate([np.full(len(k), i) for i, k in enumerate(kinds)])
    kinds, boss = np.concatenate(kinds), np.concatenate([g["table"]["boss"] for g in human]) > 0

    def over(a, b):
        out = []
        for name in sorted(n for n in human[0]["frozen"] if n.startswith("sound-")):
            v = np.concatenate([g["frozen"][name] for g in human])
            top, bottom = rank.chance_larger(credit[a], v[a], credit[b], v[b], len(human))
            out.append(top.sum() / bottom.sum())
        return np.mean(out)

    new, bomb = kinds == "new", kinds == "bomb"
    print("sound bonus: bomb over plain %.3f; new over bomb without a boss up %.3f, with one %.3f" % (over(bomb, kinds == "plain"), over(new & ~boss, bomb), over(new & boss, bomb)))


def recordings(chosen):
    kinds = {g["id"]: g["kind"] for g in chosen.recordings}
    with open(os.path.join(EXP, "recordings.csv"), "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["kind", "recording", "sha256"])
        for j in load("replay.json")["jobs"]:
            if j["id"] not in kinds:
                continue
            h = hashlib.sha256()
            for name in sorted(os.listdir(j["path"])):
                with open(os.path.join(j["path"], name), "rb") as g:
                    h.update(("%s %s\n" % (name, hashlib.sha256(g.read()).hexdigest())).encode())
            out.writerow([kinds[j["id"]], os.path.basename(j["path"]), h.hexdigest()])


def main():
    chosen = sets.gunbird(os.path.join(RUN, "recordings"))
    if "--recordings" in sys.argv:
        recordings(chosen)
    r = analysis.Ranking(ranked(chosen), chosen.game)
    ranking(r)
    gap_draws(r)
    resources(r)
    sound(r)


if __name__ == "__main__":
    main()

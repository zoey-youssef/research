"""plan.md's metrics, from the arrays `scoring.experiment` gathers. Every bootstrap has its own
generator with the same seed, so a metric doesn't depend on which others were computed."""

from __future__ import annotations

import csv

import numpy as np

from . import bonus, candidates, predict, rank, rules, steps

SEED = 0
GAMMA, OTHER_GAMMA = 0.995, 0.999
WHOLE_BY, LATER_BY = "reach", "distance"
"""plan.md, "Plan changes": which progress judges a whole credit, and which the return from a place."""
SHARES = ("agree_agent", "agree_cross", "disc_agent", "agree_boss")


def rng():
    return np.random.default_rng(SEED)


def mean_bonus(game, kind, totals, which):
    """The mean over the networks' seeds, each scaled to the same total over the agent games."""
    names = sorted(n for n in game[which] if n.startswith(kind + "-"))
    return np.mean([game[which][n] / totals[n] for n in names], axis=0) if names else None


class Ranking:
    """Every candidate on the ranked games. ``which``: "bonus" (each step's bonus before the
    network learnt it) or "frozen"."""

    def __init__(self, games, game, *, which="bonus"):
        self.games, self.game = games, game
        self.kind = np.array([g["kind"] for g in games])
        self.group = np.array([g["group"] for g in games])
        agent = [g for g in games if g["kind"] == "agent"]
        totals = {n: sum(g[which][n][g["credit"].first + 1 : g["credit"].last + 1].sum() for g in agent) for n in agent[0][which]}
        self.counts = []
        for g in games:
            extra = {k: mean_bonus(g, k, totals, which) for k in ("rnd", "sound")}
            self.counts.append(candidates.counts(g["table"], g["credit"], g["clock"], health=game.health, bonuses={k: v for k, v in extra.items() if v is not None}))
        self.weights = candidates.weights()
        mine = [c for c, k in zip(self.counts, self.kind) if k == "agent"]
        for name in ("rnd", "sound"):
            if name in self.counts[0]:
                self.weights["out+" + name][name] = candidates.bonus_weight(name, self.weights[candidates.BASE], mine)
        self.far = [steps.progress(g["table"], g["credit"], g["clock"]) for g in games]
        self._places()
        self._bosses()

    def _places(self):
        """The same-place items: (game, step, group of place and ships left, progress to come)."""
        self.at = []
        for i, g in enumerate(self.games):
            if g["kind"] == "human":
                continue
            for p, clock in enumerate(self.game.places):
                t = steps.place(g["clock"], g["credit"], clock)
                if t is not None:
                    self.at.append((i, t - g["credit"].first, 100 * p + int(g["table"]["lives"][t]), steps.progress(g["table"], g["credit"], g["clock"], t)))

    def _bosses(self):
        """The games that meet the first boss with every ship: (game, step, whether it is beaten)."""
        self.boss = []
        for i, g in enumerate(self.games):
            t = steps.first_boss(g["table"], g["credit"])
            if t is not None and g["table"]["lives"][t] == self.game.ships:
                stage = g["table"]["stage"]
                self.boss.append((i, t - g["credit"].first, bool(stage[g["credit"].last] > stage[t])))

    def terms(self, name):
        got = [candidates.terms(self.weights[name], c) for c in self.counts]
        return None if any(t is None for t in got) else got

    def measure(self, name, *, whole_by=WHOLE_BY, later_by=LATER_BY, gamma=GAMMA):
        """A candidate's metrics, or None when it can't be scored. ``whole_by`` and ``later_by``: the
        progress that whole credits and returns from a place are compared with."""
        parts = self.terms(name)
        if parts is None:
            return None
        reward = [sum(p.values()) for p in parts]
        whole = np.array([r.sum() for r in reward])
        far = np.array([f[whole_by] for f in self.far])
        players = np.isin(self.kind, ("agent", "random"))
        agent, human = self.kind == "agent", self.kind == "human"
        n, tie = len(self.games), self.game.tie
        side = np.where(human, 1, 0)
        out = {
            "agree_agent": rank.agreement(far, whole, tie=tie, groups=side, rng=rng(), allowed=players[:, None] & players[None]),
            "agree_cross": rank.agreement(far, whole, tie=tie, groups=side, rng=rng(), allowed=rank.across(agent, human)),
        }
        owner = np.array([a[0] for a in self.at])
        place = np.array([a[2] for a in self.at])
        come = np.array([a[3][later_by] for a in self.at])
        later = np.array([candidates.discounted(reward[i], k, gamma) for i, k, _, _ in self.at])
        out["disc_agent"] = rank.agreement(come, later, tie=tie, groups=np.zeros(n), rng=rng(), allowed=place[:, None] == place[None], owner=owner)
        i = np.array([b[0] for b in self.boss], dtype=int)
        won = np.array([b[2] for b in self.boss], dtype=bool)
        fought = np.array([candidates.discounted(reward[j], k, gamma) for j, k, _ in self.boss])
        out["agree_boss"], out["boss_gap"] = None, None
        if won.any() and (~won).any():
            groups = np.zeros(n)
            groups[i[won]] = 1
            groups[i[~won]] = 2
            out["agree_boss"] = rank.agreement(won.astype(float), fought, tie=0, groups=groups, rng=rng(), allowed=rank.across(won, ~won), owner=i)
            out["boss_gap"] = gap(fought[won].mean() - fought[~won].mean(), later.std())
        mine = [p for p, a in zip(parts, agent) if a]
        size = sum(candidates.size(p) for p in mine)
        out["loss_share"] = sum(float(np.abs(p[t]).sum()) for p in mine for t in candidates.LOSS_TERMS if t in p) / size
        return out

    def beside(self, name):
        """What is reported outside the rule: pairs within one snapshot, and of two human games."""
        parts = self.terms(name)
        if parts is None:
            return None
        whole = np.array([sum(v.sum() for v in p.values()) for p in parts])
        far = np.array([f[WHOLE_BY] for f in self.far])
        agent, human = self.kind == "agent", self.kind == "human"
        groups, tie = np.where(human, 1, 0), self.game.tie
        return {
            "within_snapshot": rank.agreement(far, whole, tie=tie, groups=groups, rng=rng(), allowed=(self.group[:, None] == self.group[None]) & agent[:, None] & agent[None]),
            "human_pairs": rank.agreement(far, whole, tie=tie, groups=groups, rng=rng(), allowed=human[:, None] & human[None]),
        }

    def worst(self, name):
        """The worst pairs of `agree_agent` and `agree_cross`: each game's progress, and each
        term's share of the gap."""
        parts = self.terms(name)
        if parts is None:
            return []
        sums = [{k: float(v.sum()) for k, v in p.items()} for p in parts]
        whole = [sum(s.values()) for s in sums]
        far = [f[WHOLE_BY] for f in self.far]
        human = self.kind == "human"
        allowed = ~(human[:, None] & human[None]) & ~(rank.across(self.kind == "random", human))
        out = []
        for i, j, d in rank.worst(far, whole, self.game.tie, allowed):
            out.append({"ahead": self.games[i]["id"], "behind": self.games[j]["id"], WHOLE_BY: [far[i], far[j]], "return": [whole[i], whole[j]], "gap": d, "terms": {k: (sums[j][k] - sums[i][k]) / d for k in sums[i]}})
        return out

    def boss_losers(self):
        """The human games that lose to the first boss, to be read one by one."""
        return [self.games[i]["id"] for i, _, won in self.boss if not won and self.games[i]["kind"] == "human"]


def gap(difference, spread):
    """``difference`` in standard deviations; 0 when nothing varies and nothing differs."""
    if spread > 0:
        return float(difference / spread)
    return 0.0 if difference == 0 else float(np.sign(difference)) * 1e6


def judged(ranking, **how):
    """{candidate: {"metrics", "outcome", "unclear", "few" (metrics with too few pairs)}}."""
    out = {}
    for name in ranking.weights:
        m = ranking.measure(name, **how)
        if m is None:
            out[name] = {"metrics": None, "outcome": rules.NOT_SCORED, "unclear": [], "few": []}
            continue
        outcome, unclear, few = rules.ranking(m)
        out[name] = {"metrics": m, "outcome": outcome, "unclear": unclear, "few": few}
    return out


# --- B ---------------------------------------------------------------------------------------


def bonuses(games, game):
    """{"rnd": {...}, "sound": {...}}: new over bomb, and each kind's share of the bonus and of
    the time, on the human credits with frozen networks. Missing without sound."""
    human = [g for g in games if g["kind"] == "human"]
    big = bonus.big_scores([(g["table"], g["credit"], game.seen_stages) for g in human])
    kinds = [bonus.step_kinds(g["table"], g["credit"], game, big) for g in human]
    credit = np.concatenate([np.full(len(k), i) for i, k in enumerate(kinds)])
    kinds = np.concatenate(kinds)
    out = {}
    for name in ("rnd", "sound"):
        seeds = sorted(n for n in human[0]["frozen"] if n.startswith(name + "-"))
        if not seeds:
            continue
        w = rank.draws(np.zeros(len(human)), rng())
        w = np.concatenate([np.ones((1, len(human))), w])
        per_seed, shares = [], []
        for s in seeds:
            v = np.concatenate([g["frozen"][s] for g in human])
            row = {}
            for other in ("bomb", "explosion", "music", "plain"):
                a, b = kinds == "new", kinds == other
                row[other] = rank.ratio_draws(*rank.chance_larger(credit[a], v[a], credit[b], v[b], len(human)), w)
            per_seed.append(row)
            inside = kinds != ""
            shares.append({k: float(v[kinds == k].sum() / v[inside].sum()) for k in bonus.KINDS})
        out[name] = {
            "over": {o: _mean_of_seeds([r[o] for r in per_seed], int((kinds == "new").sum())) for o in per_seed[0]},
            "seeds": {s: float(r["bomb"][0]) for s, r in zip(seeds, per_seed)},
            "bonus_share": {k: float(np.mean([s[k] for s in shares])) for k in bonus.KINDS},
            "time_share": {k: float((kinds == k).sum() / (kinds != "").sum()) for k in bonus.KINDS},
        }
    return {"by": out, "big": big, "steps": {k: int((kinds == k).sum()) for k in bonus.KINDS}}


def _mean_of_seeds(values, n):
    v = np.mean(values, axis=0)
    if not np.isfinite(v[0]):
        return None
    return {"value": float(v[0]), "ci": rank.interval(v[1:]), "n": n}


# --- C ---------------------------------------------------------------------------------------


def resources(run):
    """The held-out predictions and the savestate effects."""
    game = run.game
    human = [(g["table"], g["credit"]) for g in run.games if g["kind"] == "human" and g["credit"] is not None]
    rows = predict.rows_of(human, game)
    folds = list(predict.folds(rows))
    out = {
        **_added("predicts", rows, folds, game),
        "errors": {"known": predict.errors(rows, predict.predictable(rows, folds), rng()), "unknown": predict.errors(rows, predict.unknown(rows, folds), rng())},
    }

    early = []
    for t in steps.join([g["table"] for g in run.games if g["kind"] == "early"]):
        early += [(t, c) for c in steps.credits(t, game.ships) if c.ended]
    both = predict.rows_of(human + early, game)
    out.update(_held_out("early", both, np.flatnonzero(both.credit < len(human)), np.flatnonzero(both.credit >= len(human)), game))

    agent = [g for g in run.games if g["kind"] == "agent" and "seed" in g]
    mine = predict.rows_of([(g["table"], g["credit"]) for g in agent], game)
    odd = np.array([g["seed"] % 2 for g in agent])[mine.credit]
    out.update(_held_out("agent", mine, np.flatnonzero(odd == 0), np.flatnonzero(odd == 1), game))

    return {**out, **effects(run.changed, game)}


GONE_LIMIT = 0.1


def gone_too_often(changed):
    """(how many set values weren't there a step later, over all arms; {(stage, arm): what was
    wrong} of the arms with more than `GONE_LIMIT` of them, and at least two). There the game puts
    the value back, so the arm tests nothing."""
    total, failed = 0, {}
    for arm in sorted({(c["stage"], c["arm"]) for c in changed}):
        mine = [c for c in changed if (c["stage"], c["arm"]) == arm and c["changed"]]
        gone = sum(not c["kept"] for c in mine)
        total += gone
        if gone > max(1, GONE_LIMIT * len(mine)):
            failed[arm] = "the value was gone a step later in %d of %d games" % (gone, len(mine))
    return total, failed


def effects(changed, game):
    """The savestate games: each resource's effect per stage, high less low over pairs of games
    with one start and seed, or None where an arm failed; and what each arm gave."""
    gone, failed = gone_too_often(changed)
    by = {}
    for c in changed:
        if c["changed"]:
            by.setdefault((c["stage"], c["arm"]), {})[(c["start"], c["seed"])] = c["progress"]
    out = {}
    for name, _ in game.resources:
        for stage in ("s1", "s2"):
            high, low = by.get((stage, name + "-high"), {}), by.get((stage, name + "-low"), {})
            keys = sorted(set(high) & set(low))
            if not keys:
                failed.setdefault((stage, name + "-high"), "no game with a partner in the other arm")
            bad = any((stage, "%s-%s" % (name, side)) in failed for side in ("high", "low"))
            out["%s_effect_%s" % (name, stage)] = None if bad else predict.effect([high[k] for k in keys], [low[k] for k in keys], [k[0] for k in keys], rng())
    return {
        "effects": out, "gone_a_step_later": gone, "failed_arms": {"%s %s" % k: why for k, why in sorted(failed.items())},
        "arms": {"%s %s" % k: {"mean": float(np.mean(list(v.values()))), "n": len(v)} for k, v in sorted(by.items())},
        "never_changed": sum(not c["changed"] for c in changed),
    }


KNOWN = "_known_places"
"""Ends the name of a prediction without the held-out rows at places no fitted credit reached."""


def _added(name, rows, splits, game):
    """A test of question C over every held-out row, as the plan has it, and beside it the one
    without the rows at places no fitted credit reached."""
    return {name: predict.added(rows, splits, game, rng()), name + KNOWN: predict.added(rows, splits, game, rng(), known_only=True)}


def _held_out(name, rows, train, test, game):
    if not len(train) or not len(test):
        return {name: None, name + KNOWN: None}
    return _added(name, rows, [(train, test)], game)


# --- Outside the rule --------------------------------------------------------------------------


def from_totals(path, *, tie, most=None):
    """Whole-credit agreement of the rewards that totals are enough for, over another set of games
    (columns: distance, ship1.., score, stages_cleared, agent_steps, lives_lost). Its clock also
    counts frames in which the stage stands still, so this is only a check beside the rule."""
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))[:most]
    col = lambda n: np.array([float(r[n]) for r in rows])  # noqa: E731
    ships = [c for c in rows[0] if c.startswith("ship") and c[4:].isdigit()]
    reach = np.array([max(float(r[c]) for c in ships if r[c]) for r in rows])
    whole = {"step": col("agent_steps"), "points": col("score"), "stage": col("stages_cleared"), "lost": col("lives_lost"), "over": np.ones(len(rows)), "scroll": reach}
    out = {}
    for name, w in candidates.weights().items():
        if any(k not in whole for k in w):
            continue
        r = sum(v * whole[k] for k, v in w.items())
        out[name] = {by: _agreement(far, r, tie) for by, far in (("reach", reach), ("distance", col("distance")))}
    return {"games": len(rows), "agreement": out}


def _agreement(far, r, tie):
    """`rank.agreement`'s value alone, in blocks: these are too many games for one array."""
    right = counted = 0.0
    for i in range(0, len(far), 500):
        dp, dr = far[i : i + 500, None] - far[None], r[i : i + 500, None] - r[None]
        use = np.abs(dp) > tie
        same = np.abs(dr) <= 1e-9 * np.maximum(1.0, np.abs(r)[None])
        right += float(np.where(same, 0.5, np.sign(dr) == np.sign(dp))[use].sum())
        counted += float(use.sum())
    return right / counted if counted else None

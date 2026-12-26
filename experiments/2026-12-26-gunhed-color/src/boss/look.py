"""What must hold on the real game before any training (plan.md, "Checks before any training"; `run.sh --stage look`, on the Mac): the control's settings play and pay as the colour runs' code does, the
points are paid as the reviewed offline term says, and a new ship is given a level in the training's environment alone. An emulator to a process, so the two codes run one after the other."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

import terms
from scoring import steps

from . import env, play, reward, settings, shots, strength, trace

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLOUR = os.path.normpath(os.path.join(SRC, "..", "..", "2026-12-25-color-timing", "src"))


def beside(spec, *what, src=(SRC, COLOUR)):
    """[what `beside.py` found with this code, with the colour runs']."""
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for k, s in enumerate(src):
            path = os.path.join(tmp, "%d.json" % k)
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", os.path.join(SRC, "beside.py"), s, json.dumps(spec), path, *what], check=True, timeout=1800)
            with open(path, encoding="utf-8") as f:
                out.append(json.load(f))
    return out


def differs(ours, theirs, at=""):
    """[where ``ours`` isn't what ``theirs`` says]: a count that only this code has is no difference."""
    if isinstance(theirs, dict) and isinstance(ours, dict):
        return [x for k in theirs for x in (differs(ours[k], theirs[k], "%s/%s" % (at, k)) if k in ours else ["%s/%s is missing" % (at, k)])]
    if isinstance(theirs, list) and isinstance(ours, list) and len(ours) == len(theirs):
        return [x for k, (a, b) in enumerate(zip(ours, theirs)) for x in differs(a, b, "%s/%d" % (at, k))]
    return [] if ours == theirs or ours != ours and theirs != theirs else ["%s: %s, not %s" % (at, str(ours)[:60], str(theirs)[:60])]


class Kept(env.Training):
    """The training's environment, which keeps what the offline term needs."""

    def begin(self, row, word):
        super().begin(row, word)
        self.rows, self.took, self.scored, self.today, self.gave = [row], [0], [], [], []

    def counted(self, row, word, frames):
        before = dict(self.terms)
        super().counted(row, word, frames)
        new = lambda k: self.terms.get(k, 0) - before.get(k, 0)  # noqa: E731
        self.rows.append(row)
        self.took.append(frames)
        self.scored.append(new(env.BY_POINTS))
        self.today.append(new("scored-steps"))
        if new(shots.NEW):
            self.gave.append((len(self.rows) - 1, next((g for g in settings.GIVEN if new(shots.GIVEN % g)), 0)))


def kept(spec, arm, given=None):
    a = settings.ARMS[arm]
    from . import pay

    return Kept(env.base(spec), spec.about, a, reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES), a.given if given is None else given)


def random_game(e, can, rng, seed, most):
    """One game of random buttons, a button held for 4 frames: the pay of each unit of 4 frames."""
    e.reset(seed=seed)
    paid, over = [], False
    while len(paid) < most and not over:
        a, got = int(rng.choice(can)), 0.0
        for _ in range(settings.UNIT // (e.held * settings.PIECE)):
            if not over:
                _, r, terminated, truncated, _ = e.step(a)
                got, over = got + r, terminated or truncated
        paid.append(got)
    return paid


def points(spec, arm, seeds, most):
    """{"steps", "scoring", "different", "farthest", "today_paid"}: the points arm's pay in played games against `terms.streams` over the same games' whole tables, and the pay for everything else against
    the control's weights."""
    e, can, out = kept(spec, arm), np.flatnonzero(env.allowed(spec)), {"steps": 0, "scoring": 0, "different": 0, "farthest": 0.0}
    weight = {k: w for k, w in reward.weights().items() if k != "scored-steps"}
    try:
        for seed in seeds:
            rng, totals = np.random.default_rng(seed), []
            count = e.counter.step
            e.counter.step = lambda *a, _f=count, _t=totals: (_t.append(_f(*a)), _t[-1])[1]
            paid = np.array(random_game(e, can, rng, seed, most))
            e.counter.step = count
            table = steps.Table(spec.about.columns, e.rows, e.took, [0] * len(e.rows), e.rows[0])
            c = steps.Credit(0, len(table) - 1, not table["lives"][-1], True)
            want = terms.streams(terms.paid_points(table, c), terms.stops_of(table, c, spec.about.fps), settings.POINTS_M, settings.POINTS_M)[terms.LOG]
            rest = np.array([reward.pay(weight, x) for x in totals])
            off = np.abs(paid - rest - want)
            logged = np.abs(np.array(e.scored) - 1000 * want)
            out["steps"] += len(want)
            out["scoring"] += int((want > 0).sum())
            out["different"] += int(((off > 1e-9) | (logged > 0.5 + 1e-6)).sum())
            out["farthest"] = max(out["farthest"], float(off.max()))
    finally:
        e.close()
    return out


def levels(spec, arm, seeds, most, given=None):
    """{"ships", "given": [how many of each level from 0], "wrong": how many ships didn't have their level after it was given}. A P in the same 4 frames would raise it by one."""
    e, can, out = kept(spec, arm, given), np.flatnonzero(env.allowed(spec)), {"ships": 0, "given": [0] * 4, "wrong": 0}
    power, lives = (spec.about.columns.index(k) for k in ("power", "lives"))
    try:
        for seed in seeds:
            random_game(e, can, np.random.default_rng(seed), seed, most)
            for at, level in e.gave:
                out["ships"] += 1
                out["given"][level] += 1
                same = at + 1 < len(e.rows) and e.rows[at + 1][lives] == e.rows[at][lives]  # the ship isn't lost in the next 4 frames
                if same and level and e.rows[at + 1][power] not in (level, min(3, level + 1)):
                    out["wrong"] += 1
    finally:
        e.close()
    return out


def test_game(spec, arm, seeds, most):
    """{"new": the later ships that began, "not_0": those with a level at the end of their first 4 frames, which a P on the spot can give, "writes": how often a level was written, "given": how many ships
    were logged as given one} in the test games' environment, `play.Watched` as `play.play` makes it, whatever the arm."""
    from . import pay

    e = play.Watched(env.base(spec), spec.about, settings.ARMS[arm], reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES), trace=trace.Trace(spec.game), values=[0.0] * 8)
    can, counts = np.flatnonzero(env.allowed(spec)), {"new": 0, "not_0": 0, "writes": 0}
    write = shots.write

    def counted(*a):
        counts["writes"] += 1
        write(*a)

    shots.write = counted
    power, state, lives = (spec.about.columns.index(k) for k in ("power", "state", "lives"))
    try:
        for seed in seeds:
            random_game(e, can, np.random.default_rng(seed), seed, most)
            for was, now in zip([None, *e.rows], e.rows):
                if now[state] == shots.PLAYS and now[lives] and (was is None or was[state] != shots.PLAYS and was[lives] == now[lives]):
                    counts["new"] += 1
                    counts["not_0"] += now[power] > 0
        given = sum(k.startswith("ship_") and ":given" in k or k.startswith("life_") or k == shots.NEW for k in e.total)
    finally:
        shots.write = write
        e.close()
    return {**counts, "given": given}


def run(spec, *, games=6, most=4000, log=print):
    """{"passed", "why", the numbers}."""
    why = []
    if not np.array_equal(env.holds(spec, settings.BOMB_SLOT), np.arange(len(env.allowed(spec))) & strength.BOMB > 0):
        why.append("the bomb isn't where `strength.BOMB` says")
    where = {"game": spec.game, "data_dir": spec.data_dir, "rom_dir": spec.rom_dir}
    ours, theirs = beside({**where, "seeds": list(range(games)), "most": 2 * most})
    control = differs(ours, theirs)
    every = [g for a in theirs.values() for g in a["games"]]
    log("the control's settings against the colour runs' code: %d games, %d decisions, %d differences %s" % (len(every), sum(g["decisions"] for g in every), len(control), control[:3]))
    if control or not sum(g["over"] for g in every) or not any(g["paid"] > 0 for g in every):
        why.append("the control doesn't play and pay as in the colour runs: %s" % (control[:3] or "no game ended or paid"))
    paid = {arm: points(spec, arm, range(10, 10 + games), most) for arm in ("points4", "points2")}
    log("the points against the offline term: %s" % paid)
    if any(x["different"] or x["scoring"] < 100 for x in paid.values()):
        why.append("the points aren't paid as offline, or hardly any were: %s" % paid)
    gave = {arm: levels(spec, arm, range(20, 20 + 3 * games), most) for arm in ("levels4", "levels2")}
    never = {arm: levels(spec, arm, range(20, 22), most) for arm in ("four", "two", "points4", "free2")}
    tests = {arm: test_game(spec, arm, range(20, 20 + games), most) for arm in ("levels4", "levels2")}
    log("levels given in training: %s; in the other arms: %s; in the test games: %s" % (gave, never, tests))
    if any(x["wrong"] or not all(x["given"]) for x in gave.values()):
        why.append("a level wasn't given, or didn't stay: %s" % gave)
    if any(x["ships"] for x in never.values()) or any(x["writes"] or x["given"] or not x["new"] for x in tests.values()):
        why.append("a ship got a level where none is given: %s, %s" % (never, tests))
    return {"passed": not why, "why": why, "control": {"differences": len(control), "games": len(every), "decisions": sum(g["decisions"] for g in every)}, "points": paid, "levels": gave, "tests": tests}

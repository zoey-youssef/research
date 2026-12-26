"""The fair test without bombs, added after the results (plan.md, "Added after the results"): the agent chooses as always, its move and shot are kept, and only the bomb button is let go before the game gets it.

Outside `src/`, so that results.json stays bound to the code that made it. It uses that code unchanged.

    python analysis/let_go.py check                 the checks that need no emulator
    python analysis/let_go.py smoke  <folders>      playing, stopping, going on and the report, with stand-ins for the games
    python analysis/let_go.py trial  <folders>      three games that must equal stored ones, and two of the test
    python analysis/let_go.py play   <folders>      the games; a second call goes on. Exit code 3: the time for games is over, the whole rounds are reported
    python analysis/let_go.py report <folders>      let_go.json from what was played

Folders: --work (the run's runs/<id>), --data-dir, --rom-dir, --snapshots, --start-agents, --probe, as in run.sh."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "..", "..", "lib")]
import gymnasium as gym  # noqa: E402
import numpy as np  # noqa: E402
from survival import count  # noqa: E402
from survival import game as G  # noqa: E402
from survival import run as R  # noqa: E402

FIRST = [(R.NO_BOMB, m) for m in ("start", "60M", "80M")] + [(R.TWO_NO_BOMB, m) for m in ("60M", "80M")]
THEN = [(R.NO_BOMB, "40M"), (R.TWO_NO_BOMB, "40M"), (R.TWO_NO_BOMB, "start")]
"""Sets, as (kind, mark). The starting agents' full games come first too: the plan's mark for measurement 1 compares with them."""
MINUTES = 86
"""Of games, over all calls: what the plan's 180 had left."""
SMALL = [c for c in G.COLUMNS if c != "bomb"]


def code_id():
    """SHA-256 of this file. Kept in every game, so that games of two versions can't be mixed unseen (added after the first 1,600 games, which don't have it; they are 7d14d9cb's)."""
    with open(os.path.realpath(__file__), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def released(config):
    """(per flat action the same move and buttons without the bomb, the RetroPad bit of the bomb)."""
    bit = 1 << config.slots.index("bomb")
    code = {config.decode(a): a for a in range(config.n_actions)}
    return np.array([code[d, b & ~bit] for d, b in map(config.decode, range(config.n_actions))])


class LetGo(gym.Wrapper):
    """Gives the game the ``to`` of each action. Keeps per step what was chosen, what was given, and the RetroPad mask that the harness then held (`RetroEnv._run`; it repeats only what was given before)."""

    def __init__(self, env, to):
        super().__init__(env)
        self.to, self.chosen, self.given, self.pads, self._seen = to, [], [], [], []
        e = env.unwrapped
        run = e._run

        def spy(buttons, *rest):
            self._seen.append(int(buttons))
            return run(buttons, *rest)

        e._run = spy

    def step(self, action):
        self._seen.clear()
        given = int(self.to[int(action)])
        out = self.env.step(given)
        if len(self._seen) != 1:
            raise AssertionError("a step held %d masks" % len(self._seen))
        self.chosen.append(int(action))
        self.given.append(given)
        self.pads.append(self._seen[0])
        return out


def play(policy, env, seed, to, *, bombs=True, state=None):
    """`game.play` through `LetGo`. ``rows`` say what the game got; ``chosen``, ``given`` and ``pads`` are per step."""
    e = LetGo(env, to)
    got = G.play(policy, e, seed, bombs=bombs, state=state)
    out = {**got, "chosen": np.array(e.chosen, np.int16), "given": np.array(e.given, np.int16), "pads": np.array(e.pads, np.int32)}
    _, shot, bomb = G.buttons()
    out["rows"] = got["rows"].copy()
    out["rows"][1:, count.C["bomb"]] = bomb[out["given"]]
    if (got["rows"][1:, count.C["shot"]] != shot[out["given"]]).any():
        raise AssertionError("the shot isn't the one chosen")
    return out


def work_on(job):
    """As `run.work_on`, with the button let go."""
    from gthrl import envs

    t0 = time.time()
    if not R._loaded:
        os.nice(max(0, 10 - os.nice(0)))
    if job["snapshot"] not in R._loaded:
        R._loaded[job["snapshot"]] = G.policy_of(job["snapshot"], G.buttons()[0], job["probe"])
    policy, sid = R._loaded[job["snapshot"]]
    state = None
    if job["start"]:
        with open(job["start"], "rb") as f:
            state = f.read()
        if hashlib.sha256(state).hexdigest() != job["sha256"]:
            raise ValueError("%s isn't the start that was cut" % job["start"])
    to = released(envs.game_config("gunbird"))
    if job.get("keep"):  # the trial's control: the wrapper, but every button stays
        to = np.arange(len(to))
    env = G.make_env(job["data"], job["roms"])
    try:
        got = play(policy, env, job["seed"], to, bombs=job.get("draw_bombs", True), state=state)
    finally:
        env.close()
    os.makedirs(os.path.dirname(job["out"]), exist_ok=True)
    np.savez_compressed(job["out"] + ".tmp.npz", **got, snapshot=sid, seconds=time.time() - t0, code=code_id())
    os.replace(job["out"] + ".tmp.npz", job["out"])
    return time.time() - t0


# The checks on a game.


def same_but_the_bomb(chosen, given, pads, joypad, decode, slots):
    """Raises unless every given action has the chosen one's move and other buttons and no bomb, and the harness held just that: worked out from its own table ``joypad`` of masks per action."""
    bit = 1 << slots.index("bomb")
    pad_bomb = int(joypad[next(a for a in range(len(joypad)) if decode(a) == (0, bit))])
    for t, (c, g, p) in enumerate(zip(chosen, given, pads)):
        (d, b), (d2, b2) = decode(int(c)), decode(int(g))
        if d2 != d or b2 & bit or b2 != b & ~bit:
            raise AssertionError("step %d: chosen %s, given %s" % (t, (d, b), (d2, b2)))
        if int(p) != int(joypad[int(c)]) & ~pad_bomb or int(p) & pad_bomb:
            raise AssertionError("step %d: the game got the buttons %#x for %#x" % (t, p, int(joypad[int(c)])))


def alike_until_a_bomb(g, normal):
    """Raises unless the game equals the ``normal`` one of its seed up to the first step on which the agent chose a bomb (all of it if it never did), and chose the same there. Returns that step, or None."""
    bomb = G.buttons()[2][g["chosen"]]
    k = int(np.flatnonzero(bomb)[0]) if bomb.any() else None
    a, b, cols = g["rows"], normal["rows"], [count.C[c] for c in SMALL]
    if k is None:
        if a.shape != b.shape or (a != b).any() or int(g["end"]) != int(normal["end"]):
            raise AssertionError("no bomb was chosen, and yet it isn't the normal game")
        return None
    if str(g["begin"]) != str(normal["begin"]) or len(b) <= k + 1 or (a[: k + 1][:, cols] != b[: k + 1][:, cols]).any() or b[1 : k + 1, count.C["bomb"]].any():
        raise AssertionError("it differs from the normal game before the first bomb is chosen, on step %d" % k)
    if b[k + 1, count.C["bomb"]] != 1 or b[k + 1, count.C["shot"]] != a[k + 1, count.C["shot"]]:
        raise AssertionError("on step %d the normal game chose otherwise" % k)
    return k


class Look:
    """Every game as soon as it is finished; a fault stops the run."""

    def __init__(self, work, joypad, config):
        self.work, self.joypad, self.config, self.seen, self.first, self.codes = work, joypad, config, {}, {}, set()

    def all(self, todo):
        for j in todo:
            if j["out"] not in self.seen and os.path.exists(j["out"]):
                self(j)

    def __call__(self, job):
        with np.load(job["out"]) as z:
            g = {k: z[k] for k in z.files}
        if g["truncated"] or len(g["chosen"]) != len(g["rows"]) - 1:
            raise AssertionError("%s was cut off" % job["out"])
        self.codes.add(str(g["code"]) if "code" in g else "not kept")
        if len(self.codes) > 1:
            raise AssertionError("games of different versions of this file: %s" % sorted(self.codes))
        same_but_the_bomb(g["chosen"], g["given"], g["pads"], self.joypad, self.config.decode, self.config.slots)
        touched, with_power = R.no_bomb_dropped([g])
        if with_power:
            raise AssertionError("%s: a bomb went that no touch explains" % job["out"])
        with np.load(R.path_of(self.work, R.FULL if job["kind"] == R.NO_BOMB else R.TWO, job["agent"], job["mark"], job["number"])) as z:
            normal = {k: z[k] for k in ("rows", "begin", "end", "snapshot")}
        if str(normal["snapshot"]) != str(g["snapshot"]):
            raise AssertionError("%s: another snapshot" % job["out"])
        self.first[job["out"]] = alike_until_a_bomb(g, normal)
        self.seen[job["out"]] = touched


# Without the emulator.


def check():
    """Raises if the change doesn't do what it says, or if the checks above don't notice a fault."""
    from gthrl import envs

    config = envs.game_config("gunbird")
    allowed, shot, bomb = G.buttons()
    to = released(config)
    assert not bomb[to].any() and (shot[to] == shot).all() and allowed[to[allowed]].all() and (to[~bomb] == np.flatnonzero(~bomb)).all()
    assert [config.decode(int(a))[0] for a in to] == [config.decode(a)[0] for a in range(config.n_actions)] and len({config.decode(int(a))[0] for a in to[allowed & bomb]}) == 9
    joypad = [int(m) for m in config.joypad_table()]
    pad_bomb = joypad[2]

    class Inner(gym.Env):
        def __init__(self):
            self.held = []

        def _run(self, buttons, frames, sticky):
            self.held.append(buttons)

        def step(self, action):
            self._run(joypad[action], 4, 0.25)
            return None, 0.0, False, False, {}

    rng = np.random.default_rng(0)
    actions = rng.choice(np.flatnonzero(allowed), 500)
    inner = Inner()
    e = LetGo(inner, to)
    for a in actions:
        e.step(a)
    assert e.chosen == actions.tolist() and e.pads == inner.held and pad_bomb and not any(h & pad_bomb for h in inner.held)
    judge = lambda c, g, p: same_but_the_bomb(c, g, p, joypad, config.decode, config.slots)  # noqa: E731
    judge(e.chosen, e.given, e.pads)

    def refused(f):
        try:
            f()
        except AssertionError:
            return True
        return False

    k = int(np.flatnonzero(bomb[actions])[0])
    swap = lambda x, v: [*x[:k], v, *x[k + 1 :]]  # noqa: E731
    d, b = config.decode(int(actions[k]))
    code = {config.decode(a): a for a in range(config.n_actions)}
    other = code[(d + 1) % 9, b & ~2]
    assert refused(lambda: judge(e.chosen, swap(e.given, e.chosen[k]), e.pads))  # the bomb stayed
    assert refused(lambda: judge(e.chosen, swap(e.given, other), e.pads))  # another move
    assert refused(lambda: judge(e.chosen, swap(e.given, code[d, (b & ~2) ^ 1]), e.pads))  # another shot
    assert refused(lambda: judge(e.chosen, e.given, swap(e.pads, joypad[e.chosen[k]])))  # the game got the bomb all the same
    # Games: the same until the first bomb.
    n = 60
    rows = rng.integers(0, 50, (n + 1, len(G.COLUMNS)))
    plain = rng.choice(np.flatnonzero(allowed & ~bomb), n)
    rows[1:, count.C["shot"]], rows[:, count.C["bomb"]] = shot[plain], 0
    normal = {"rows": rows, "begin": "x", "end": 9}
    never = {"rows": rows.copy(), "begin": "x", "end": 9, "chosen": plain}
    assert alike_until_a_bomb(never, normal) is None
    off = rows.copy()
    off[40, count.C["x"]] += 1
    assert refused(lambda: alike_until_a_bomb({**never, "rows": off}, normal))
    chosen = plain.copy()
    chosen[30] = plain[30] | 2
    with_bomb = rows.copy()
    with_bomb[31, count.C["bomb"]] = 1
    assert alike_until_a_bomb({**never, "rows": off, "chosen": chosen}, {**normal, "rows": with_bomb}) == 30
    early = rows.copy()
    early[20, count.C["x"]] += 1
    assert refused(lambda: alike_until_a_bomb({**never, "rows": early, "chosen": chosen}, {**normal, "rows": with_bomb}))
    assert refused(lambda: alike_until_a_bomb({**never, "chosen": chosen}, normal))  # the normal game pressed no bomb there
    print("checks: the same move and shot, no bomb given, and planted faults are refused")


# The games.


def jobs(args, sets):
    with open(os.path.join(args.work, "starts", "starts.json"), encoding="utf-8") as f:
        starts = json.load(f)
    out = [j for j in R.jobs(args, args.work, sorted({m for _, m in sets}), starts) if (j["kind"], j["mark"]) in sets]
    for j in out:
        j["out"] = R.path_of(os.path.join(args.work, "let-go"), j["kind"], j["agent"], j["mark"], j["number"])
    return out


def looker(args):
    from gthrl import envs

    config = envs.game_config("gunbird")
    return Look(args.work, [int(m) for m in config.joypad_table()], config)


def log(text):
    print(time.strftime("%H:%M:%S ") + text, flush=True)


def trial(args):
    """Every button kept through the wrapper: the stored game with bombs. A policy that never draws a bomb: the stored game with those actions left out. Then two games of the test."""
    look, where = looker(args), os.path.join(args.work, "let-go", "trial")
    base = {(j["kind"], j["agent"], j["mark"], j["number"]): j for j in jobs(args, FIRST)}
    pick = lambda kind, agent, **more: {**base[kind, agent, "60M", 0], **more}  # noqa: E731
    for name, job, against in (
        ("kept", pick(R.NO_BOMB, "C-seed1", keep=True), R.FULL),
        ("never", pick(R.NO_BOMB, "GLR-seed3", draw_bombs=False), R.NO_BOMB),
        ("never-two", pick(R.TWO_NO_BOMB, "C-seed1", draw_bombs=False), R.TWO_NO_BOMB),
    ):
        job["out"] = os.path.join(where, name + ".npz")
        work_on(job)
        with np.load(job["out"]) as a, np.load(R.path_of(args.work, against, job["agent"], "60M", 0)) as b:
            if a["rows"].shape != b["rows"].shape or (a["rows"] != b["rows"]).any() or int(a["end"]) != int(b["end"]):
                raise AssertionError("%s: not the stored game" % name)
        log("%s: equals the stored game" % name)
    for kind in (R.NO_BOMB, R.TWO_NO_BOMB):
        job = pick(kind, "C-seed1", out=os.path.join(where, "let-go-%s.npz" % kind))
        work_on(job)
        look(job)
        log("%s with the button let go: checked, first bomb chosen on step %s" % (kind, look.first[job["out"]]))


def clean():
    top = subprocess.run(["git", "-C", HERE, "status", "--porcelain", "--", HERE, os.path.join(HERE, "..", "src"), ":(exclude)" + os.path.join(HERE, "let_go.json")], capture_output=True, text=True, check=True).stdout
    if top.strip():
        raise SystemExit("commit first: " + top)


def play_all(args, do=work_on, minutes=MINUTES):
    look, work = looker(args), os.path.join(args.work, "let-go")
    try:
        for sets in (FIRST, THEN):
            todo = jobs(args, sets)
            look.all(todo)
            R.play_all(todo, work, log, args.workers, do=do, most=minutes, look=look)
    except R.OutOfTime as e:
        log("stopped as it should: %s" % e)
        return 3
    return 0


def stand_in(job):
    """For the smoke, instead of a game: the stored normal game with other bomb columns, as if letting go of the button had changed nothing else."""
    from gthrl import envs

    config = envs.game_config("gunbird")
    kind = {R.NO_BOMB: R.FULL, R.TWO_NO_BOMB: R.TWO}[job["kind"]]
    with np.load(R.path_of(job["smoke_from"], kind, job["agent"], job["mark"], job["number"])) as z:
        g = {k: z[k] for k in z.files}
    rows, code = g["rows"].copy(), {config.decode(a): a for a in range(config.n_actions)}
    chosen = np.array([code[0, int(s) | int(b) << 1] for s, b in rows[1:, [count.C["shot"], count.C["bomb"]]]])
    given = released(config)[chosen]
    first = np.flatnonzero(rows[:, count.C["bomb"]])
    if len(first):
        rows[first[0] :, count.C["bombs"]] = rows[first[0] - 1, count.C["bombs"]]
    rows[:, count.C["bomb"]] = 0
    os.makedirs(os.path.dirname(job["out"]), exist_ok=True)
    np.savez_compressed(job["out"], **{**g, "rows": rows}, chosen=chosen, given=given, pads=np.array(config.joypad_table())[given])
    return 0.0


def smoke(args):
    """Playing, the stop at the time limit, going on and the report, with `stand_in`s and `R.ROUND` games of each set."""
    import tempfile

    global jobs
    all_jobs, R.GAMES = jobs, R.ROUND
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("games", "starts"):
            os.symlink(os.path.join(args.work, name), os.path.join(tmp, name))
        source, args.work, args.to = args.work, tmp, os.path.join(tmp, "let_go.json")
        jobs = lambda *a: [{**j, "smoke_from": source} for j in all_jobs(*a)]  # noqa: E731
        assert play_all(args, stand_in, minutes=0) == 3
        report(args)
        with open(args.to, encoding="utf-8") as f:
            got = json.load(f)
        assert not got["games"] and got["readings"]["C-seed1 60M"].startswith("none: 0 games"), got
        assert play_all(args, stand_in) == 0
        report(args)
        with open(args.to, encoding="utf-8") as f:
            got = json.load(f)
        assert set(got["readings"]) == {"%s %s" % (a, m) for a in R.AGENTS for m in ("40M", "60M", "80M")}, got["readings"]
        for who in got["readings"]:  # nothing changed but the bombs, so with and without are the same
            assert got["compared"][who]["games past the boss, with bombs less without"] == [0.0, 0.0, 0.0] and got["readings"][who]["1. bombs"] == "Doesn't need bombs", got["compared"][who]
        spoilt = jobs(args, FIRST)[0]["out"]
        with np.load(spoilt) as z:
            g = {k: z[k] for k in z.files}
        g["rows"][3, count.C["x"]] += 1
        np.savez_compressed(spoilt, **g)
        try:
            report(args)
        except AssertionError:
            pass
        else:
            raise SystemExit("a spoilt game wasn't noticed")
    print("smoke: ok")


# The numbers.


def numbers(x):
    return [float(x[0]), *count.bounds(x)]


def of_set(work, kind, agent, mark, n, w):
    """A set's first ``n`` games: rates and shares [draws], and plain facts."""
    games = R.load(work, kind, agent, mark, n)
    full = kind in (R.FULL, R.NO_BOMB)
    facts = [(count.full_game if full else count.stage_two)(g["rows"]) for g in games]
    out = {"two": count.rate([f["two"] for f in facts], w)}
    if full:
        out.update({k: count.rate([f[k] for f in facts], w) for k in ("way", "boss")}, past=count.share([f["past"] for f in facts], w))
        plain = {"reach_boss": sum(f["at_boss"] for f in facts), "past": sum(f["past"] for f in facts), "lost_no_ship_at_boss_and_past": sum(f["past"] and not f["boss"]["lost"] for f in facts)}
    else:
        out.update(two_way=count.rate([f["two_way"] for f in facts], w), to_boss=count.share([f["boss"] for f in facts], w))
        plain = {"reach_its_boss": sum(f["boss"] for f in facts)}
    plain["touched"] = sum(f["touched"] for f in facts)
    if "chosen" in games[0]:
        bomb = G.buttons()[2]
        pressed = np.concatenate([bomb[g["chosen"]] for g in games])
        hand = np.concatenate([g["rows"][:-1, count.C["bombs"]] for g in games])
        plain.update(steps_the_agent_held_the_bomb=float(pressed.mean()), steps_with_a_bomb_in_hand=float((hand > 0).mean()))
    return out, plain


def report(args):
    look, own = looker(args), os.path.join(args.work, "let-go")
    done = {}
    for sets in (FIRST, THEN):
        todo = jobs(args, sets)
        look.all(todo)
        n = R.whole(todo)
        if n:
            done.update({s: n for s in sets})
    out = {"games": {}, "readings": {}, "compared": {}}
    draws = {}
    for agent in R.AGENTS:
        for (kind, mark), n in done.items():
            w = count.draws(n)
            usual = R.FULL if kind == R.NO_BOMB else R.TWO
            for name, work, k in (("with bombs", args.work, usual), ("bomb actions left out", args.work, kind), ("button let go", own, kind)):
                d, plain = of_set(work, k, agent, mark, n, w)
                draws[agent, mark, usual, name] = d
                out["games"]["%s %s, %s, %s" % (agent, mark, usual, name)] = {"n": n, **plain, **{a: numbers(b) for a, b in d.items()}}
        for mark in ("40M", "60M", "80M"):
            if (R.NO_BOMB, mark) not in done or (R.NO_BOMB, "start") not in done or done[R.NO_BOMB, mark] != done[R.NO_BOMB, "start"]:
                out["readings"]["%s %s" % (agent, mark)] = "none: %d games against the starting agent's %d" % (done.get((R.NO_BOMB, mark), 0), done.get((R.NO_BOMB, "start"), 0))
                continue
            get = lambda kind, name, m=mark: draws[agent, m, kind, name]  # noqa: B023, E731
            free, start = get(R.FULL, "button let go"), get(R.FULL, "button let go", "start")
            here = {"1. bombs": count.without_bombs(get(R.FULL, "with bombs")["past"], free["past"], free["boss"], start["boss"])}
            both = {"games past the boss, with bombs less without": numbers(get(R.FULL, "with bombs")["past"] - free["past"]), "ships per minute at the boss, without over with": numbers(count.ratio(free["boss"], get(R.FULL, "with bombs")["boss"])), "ships per minute at the boss, over the starting agent's, both without": numbers(count.ratio(free["boss"], start["boss"]))}
            if (R.TWO_NO_BOMB, mark) in done:
                two = get(R.TWO, "button let go")
                here["3. stage 2"] = count.why_two(two["two"], free["way"], get(R.FULL, "with bombs")["two"], get(R.TWO, "with bombs")["two"])
                both.update({"ships per minute, stage 2 over stage 1's way, both without": numbers(count.ratio(two["two"], free["way"])), "ships per minute in stage 2 from equal starts, without over with": numbers(count.ratio(two["two"], get(R.TWO, "with bombs")["two"]))})
            out["readings"]["%s %s" % (agent, mark)], out["compared"]["%s %s" % (agent, mark)] = here, both
    firsts = list(look.first.values())
    git = lambda *a: subprocess.run(["git", "-C", HERE, *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    out["checks"] = {"games checked": len(firsts), "steps on which the game got a bomb": 0, "games in which the agent never chose a bomb": sum(f is None for f in firsts), "bombs taken by touching an enemy": sum(look.seen.values()), "minutes of games": R.spent(own)}
    out["code"] = {"of the games": sorted(look.codes), "of the report": code_id(), "commit at the report": git("rev-parse", "HEAD")}
    with open(args.to, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    log("written: %s, readings %s" % (os.path.basename(args.to), json.dumps(out["readings"])))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("do", choices=("check", "smoke", "trial", "play", "report"))
    for name in ("work", "data-dir", "rom-dir", "snapshots", "start-agents", "probe"):
        p.add_argument("--" + name)
    p.add_argument("--workers", type=int, default=R.WORKERS)
    p.add_argument("--to", default=os.path.join(HERE, "let_go.json"))
    args = p.parse_args()
    if args.do == "check":
        return check()
    if args.do == "smoke":
        check()
        return smoke(args)
    if args.do == "trial":
        check()
        return trial(args)
    if args.do == "report":
        return report(args)
    clean()
    check()
    return play_all(args)


if __name__ == "__main__":
    sys.exit(main())

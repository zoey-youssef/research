"""Do they still know Gunbird? (plan.md, "Before the training"): on the Mac's processor, without training. The eight networks that learnt Gunbird and then Strikers 1945 play Gunbird as they are; beside them
play the eight Gunbird networks they came from, and random play. All under training's rules, in training's own environment, one game a job, by `boss.zero.one`. Each finished game is a row of ``games.jsonl``,
so a test that was cut off goes on with the games that are left. It stops nothing and changes no mark of the training."""

from __future__ import annotations

import math
import os
import random
import time

from scoring import game as G

from . import marks, progress, start, zero

GAME = "gunbird"
GAMES, RANDOM_TIMES = 100, 4
"""Games a network, and how many times as many for random play."""
HALF = 0.5
"""With so much of the old skill left, or more, the page says `KNOWS`; under it, `PLAYS_ONE`."""
KNOWS, PLAYS_ONE, UNREAD = "knows two games", "has learnt two games and plays one", "can't be read: the networks they came from don't beat random play"
FOUND = "known.json"
RESAMPLES, RANGE = 2000, 0.95
LEARNT_BOTH, ALONE = "gunbird, then s1945", "s1945 alone"
_PROBE = "5af6b4f3aa9096cafe93944aed0cd5e2fd8576340b8a4e6b23b0f9deec64d8ee"


def _net(seed, file, snapshot_id, sha256, sort=LEARNT_BOTH):
    return start.Net("2026-12-31-family-psikyo", "four-seed%d" % seed, sort, file, snapshot_id, sha256, _PROBE)


TWO = {
    "A1": _net(11, "20M-75070bf3.pt", "75070bf35bf94ab6b379e5a59c9c15c9", "16a08da39bcf019a5b76406a7700e3d2b22c00d053d07f2afdb3a121ec51664c"),
    "B2": _net(12, "20M-8eaee2ec.pt", "8eaee2ecce9d48409a01fd8f58b80a1a", "a08dcdf41834af9aff15876ee8fbef4f006617b36d697ad0255c3917fc0d09a1"),
    "C1": _net(13, "20M-531e587c.pt", "531e587c95ad40f5adb8f42c54150a93", "ca685cafad71cbe7f2eb38b3408bbff6d7b2e2af5facd7d4668f04887a96aa3a"),
    "D2": _net(14, "20M-c0d1d60a.pt", "c0d1d60abdc34a63a108ca899e050ffb", "3b7c307ad8cbc6239b3653bac6ea084c45a1db6cb84d44c5ac57cceb51708d36"),
    "A2": _net(15, "20M-f80463c0.pt", "f80463c0403e479e90d650fb8aef24d2", "a916ab6dd9b38d63ec2dd828805462ab6a42335a44193078a190208cbbbb5a4a"),
    "B1": _net(16, "20M-04a6ea36.pt", "04a6ea363e4642379c3ff83eee6b55fa", "65250bda341335a98cf604ccada912764b2fff83db5e2f46ab291130a6b5cfd7"),
    "C2": _net(17, "20M-0d2a9fb6.pt", "0d2a9fb6deb8463b8422b5ca1d81b02e", "1f15c570a7880a045983f08e4467a9372f52c0980cde526c4432ce60a0ee3d4c"),
    "D1": _net(18, "20M-1f16ea1d.pt", "1f16ea1d9f924efba6df23ab8eef3d26", "2154c1fa889d7358912adf0b4d37bf1fce8e513cfb572d00c5f792c8c954bb5b"),
}
"""{the network it came from (`boss.start.SOURCES`): the same network after 20M frames of Strikers 1945}, with the SHA-256 that plan.md's P8 is about."""
NEVER = {
    21: _net(21, "20M-22246e2b.pt", "22246e2be5db4448b87e3dbc2128bc19", "7f79014008a2724b3a52b5db70d1bf3607989d7ac71ea6d1138f1380f56f2124", ALONE),
    22: _net(22, "20M-48569fcb.pt", "48569fcbad8d418ebd14c935ab84d5ea", "8ffac63251f6a0c35ac4dfc34995dd0e5c2cd18cb22650504d3d16847b4685bc", ALONE),
    23: _net(23, "20M-94efafb4.pt", "94efafb42d5549188d7f6e68be137a58", "7a80b3bcefb038855ed044e094fc0fee1feb0e7d3dd294917c285684b07388ec", ALONE),
    24: _net(24, "20M-af7c4b71.pt", "af7c4b71f2524aa6b8328fe4427f1422", "4d00fca2976dada254aa077a5502f95f696dd0c5ffc9e71b1b367eb77d0c3f6f", ALONE),
    25: _net(25, "20M-8f36d218.pt", "8f36d218cae148f99c52ee4edb9305c3", "396a7c673f52907f2b1fbe62a13b21fc7817a5eb8e15cffbfa968d1d54dbd973", ALONE),
    26: _net(26, "20M-b3f2b8d5.pt", "b3f2b8d5eb9d456a940a82b548a51ef4", "ea497b81bebc7fde15e8472b34613214e605023add5375111352831b572ff892", ALONE),
    27: _net(27, "20M-961c5ef8.pt", "961c5ef87f6e46f29b0b6162d277eeae", "d306dba491bc3483dee86c7e0691549d2a1c6029e6fb607f587b22c22a00f811", ALONE),
    28: _net(28, "20M-dcec3d8b.pt", "dcec3d8be63f4d4bb62fbc26fdb82f57", "2a2e3956600142a55b08d3c2e9327e502480aaca6c524d055456894d36b6c8e1", ALONE),
}
"""{its seed: a network that learnt Strikers 1945 alone for 20M frames and never played Gunbird}. Not in the plan: asked for on 2027-01-01 while the test ran, before any of its numbers was read. They have no
part in the plan's reading; they show what of a Gunbird score Strikers 1945 alone gives."""


def two(key):
    """The player's name, and the folder's, of the network that ``key`` became."""
    return "two-" + key


def never(seed):
    return "never-%d" % seed


def players():
    """[(name, kind, which stored network it needs)]"""
    return [(two(k), "source", two(k)) for k in TWO] + [(k, "source", k) for k in TWO] + [("random", "random", None)] + [(never(s), "source", never(s)) for s in NEVER]


def games_of(kind, games=GAMES):
    return games * (RANDOM_TIMES if kind == "random" else 1)


def nets(folder):
    """{a player's network: `start.given`'s dict}: every file is there and the one that is named, or `start.Refused`."""
    named = {**start.SOURCES, **{two(k): n for k, n in TWO.items()}, **{never(s): n for s, n in NEVER.items()}}
    return {need: start.given(folder, need, named) for _, _, need in players() if need}


def left(theirs, parents, rand):
    """How much of the old skill is left: random play's ships lost a minute minus theirs, over random play's minus their parents'. None when the parents don't beat random play."""
    return (rand - theirs) / (rand - parents) if rand - parents > 1e-9 * rand else None


def mean(numbers):
    """Of several networks' ships lost a minute: by logarithms, as every mean of this experiment is."""
    return math.exp(marks.mean([math.log(x) for x in numbers]))


def reading(theirs, parents, rand):
    """{"left", "said", "two", "parents", "random", "each": {key: what is left of that one}} of {key: number} of the eight networks, {key: number} of those they came from, and random play's number."""
    keys = sorted(TWO)
    if sorted(theirs) != keys or sorted(parents) != keys or not rand or any(not x for x in (*theirs.values(), *parents.values())):
        raise ValueError("it is read off the eight networks', their eight parents' and random play's numbers, each above 0")
    a, b = mean(theirs.values()), mean(parents.values())
    share = left(a, b, rand)
    said = UNREAD if share is None else KNOWS if share >= HALF else PLAYS_ONE
    return {"left": share, "said": said, "two": a, "parents": b, "random": rand, "each": {k: left(theirs[k], parents[k], rand) for k in keys}}


def beside(theirs, parents, strangers, rand):
    """What the plan's reading doesn't have, of four means (random play's number last): {"never": the networks' mean that never played Gunbird, "never_left": where they stand on the same scale, 0 random play and
    1 the parents, "two_under_never": 1 minus the two-game networks' mean over theirs, "beyond": how much of what the parents have over such networks is left, 0 none of it and 1 all, None when the parents don't
    beat them}."""
    return {"never": strangers, "never_left": left(strangers, parents, rand), "two_under_never": 1 - theirs / strangers, "beyond": left(theirs, parents, strangers)}


def ranges(by, fps, resamples=RESAMPLES, seed=0):
    """{"left": [low, high] at `RANGE`, "half": in how many of the resamples it is `HALF` or more, "resamples", and [low, high] of `beside`'s "never_left", "two_under_never" and "beyond"}, by drawing again with replacement: the eight pairs of a network and its parent, each one's
    games, random play's games, and the networks that never played Gunbird with theirs."""
    rng, keys = random.Random(seed), list(TWO)

    def again(name):
        return zero.number(rng.choices(by[name], k=len(by[name])), fps)

    got, more = [], {"never_left": [], "two_under_never": [], "beyond": []}
    for _ in range(resamples):
        drawn = rng.choices(keys, k=len(keys))
        theirs, parents, rand = [again(two(k)) for k in drawn], [again(k) for k in drawn], again("random")
        strangers = [again(never(s)) for s in rng.choices(list(NEVER), k=len(NEVER))]
        if None in theirs or None in parents or None in strangers or rand is None:
            continue
        share = left(mean(theirs), mean(parents), rand)
        if share is not None:
            got.append(share)
            for k, x in beside(mean(theirs), mean(parents), mean(strangers), rand).items():
                if k in more and x is not None:
                    more[k].append(x)
    n = len(got)

    def ends(xs):
        xs, last = sorted(xs), len(xs) - 1
        return [xs[int((1 - RANGE) / 2 * last)], xs[int((1 + RANGE) / 2 * last)]] if xs else None

    return {"resamples": n, "left": ends(got), "half": sum(1 for x in got if x >= HALF) / n if n else None, **{k: ends(xs) for k, xs in more.items()}}


def found(rows, games=GAMES, fps=None, resamples=RESAMPLES):
    """What the test found, of all its games' rows. Raises unless every player has all its games, once."""
    fps, by = fps or G.GAMES[GAME].fps, {}
    for r in sorted(rows, key=lambda r: (r["player"], r["game"])):  # the ranges' draws mustn't hang on the order in which the games ended
        by.setdefault(r["player"], []).append(r)
    for name, kind, _ in players():
        if sorted(r["game"] for r in by.get(name, [])) != list(range(games_of(kind, games))):
            raise ValueError("%s has %d of its %d games" % (name, len(by.get(name, [])), games_of(kind, games)))
    table = {name: zero.summary(by[name], fps) for name, _, _ in players()}
    number = lambda name: table[name]["number"]  # noqa: E731
    read = reading({k: number(two(k)) for k in TWO}, {k: number(k) for k in TWO}, number("random"))
    strangers = [number(never(s)) for s in NEVER]
    if any(not x for x in strangers):
        raise ValueError("a network that never played Gunbird has no number")
    return {"games": games, "random_games": games_of("random", games), "players": table, "reading": read, "beside": beside(read["two"], read["parents"], mean(strangers), read["random"]),
            "ranges": ranges(by, fps, resamples), "past_stage_1": sum(1 for r in rows if r["reached"] > 0), "cut_off": sum(1 for r in rows if r["truncated"]),
            "groups": {word: {"seconds": sum(r["all_frames"] for r in of) / fps / len(of), "score": sum(r["score"] for r in of) / len(of)}
                       for word, names in GROUPS.items() for of in [[r for name in names() for r in by[name]]]}, "play_s": round(sum(r["seconds"] for r in rows), 1)}


def run(folder, spec, stored, *, games=GAMES, processes=2, resamples=RESAMPLES, log=print):
    """Plays what is left of the test into ``folder`` and returns `found`'s. ``stored``: `nets`'s, or made-up ones."""
    import multiprocessing

    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, zero.LOG)
    rows = progress.read_jsonl(path) if os.path.exists(path) else []
    done, t0 = {(r["player"], r["game"]) for r in rows}, time.time()
    # Game by game over all players, so that a test that is cut off has about as many games of each.
    jobs = [{"player": name, "kind": kind, "needs": need, "game": g, "games": games, "spec": spec, "sources": None, "net": stored.get(need), "odds": None}
            for g in range(games_of("random", games)) for name, kind, need in players() if g < games_of(kind, games) and (name, g) not in done]
    with multiprocessing.get_context("spawn").Pool(processes) as pool:
        for k, row in enumerate(pool.imap_unordered(zero.one, jobs), 1):
            progress.append(path, row)
            rows.append(row)
            if k % 50 == 0 or k == len(jobs):
                log("the Gunbird test: %d of %d games, %.0f s so far" % (k, len(jobs), time.time() - t0))
    return found(rows, games, spec.about.fps, resamples)


GROUPS = {"parents": lambda: list(TWO), "two": lambda: [two(k) for k in TWO], "never": lambda: [never(s) for s in NEVER], "random": lambda: ["random"]}
"""{a group: its players' names}, for what a game lasts and scores."""
COLUMNS = ("player", "game", "seed", "ships", "frames", "all_frames", "decisions", "undirected", "shot_anew", "score", "reached", "truncated", "seconds")
"""What is stored of a game: all of its row but how often each action came, and the player's kind, which `players` has."""
STORED = "games.csv"


def pack(rows):
    """The games as text, a line each, by player and game: what lies in src/stored/."""
    order = {name: i for i, (name, _, _) in enumerate(players())}
    lines = [",".join(COLUMNS)] + [",".join(str(int(r[c]) if c == "truncated" else r[c]) for c in COLUMNS) for r in sorted(rows, key=lambda r: (order[r["player"]], r["game"]))]
    return "\n".join(lines) + "\n"


def unpack(text):
    head, *lines = text.splitlines()
    if tuple(head.split(",")) != COLUMNS:
        raise ValueError("these aren't the test's games: %s" % head)
    kinds = {name: kind for name, kind, _ in players()}
    as_it_was = {"player": str, "seconds": float, "truncated": lambda x: bool(int(x))}
    rows = [{c: as_it_was.get(c, int)(x) for c, x in zip(COLUMNS, line.split(","), strict=True)} for line in lines]
    return [{**r, "kind": kinds[r["player"]]} for r in rows]


def made_up(games=4):
    """Games for the smoke, of every player: the two-game networks and those that never played Gunbird lose about 4 ships a minute, the others 3 and random play 5."""
    rng, rows = random.Random(0), []
    for name, kind, _ in players():
        for g in range(games_of(kind, games)):
            ships = {"random": 5}.get(name, 4 if name.startswith(("two-", "never-")) else 3) + rng.choice((-1, 0, 1))
            rows.append({"player": name, "kind": kind, "game": g, "seed": g, "ships": ships, "frames": 3600, "all_frames": 3600, "decisions": 900, "undirected": 90, "shot_anew": 200, "score": 1000, "reached": 0,
                         "truncated": False, "seconds": 1.0})
    return rows


def headline(got):
    """What the test found, in one paragraph: the two-game networks beside those that never played Gunbird, which is what tells old skill from what Strikers 1945 gives by itself."""
    low_high, share = got["ranges"]["beyond"], got["beside"]["beyond"]
    untested = "How fast they would learn it again wasn't tested."
    if share is None or low_high is None:
        return "Whether any Gunbird skill is left can't be read: the networks that learnt Gunbird don't play it better than networks that never did. " + untested
    low, high = low_high
    if low > 0:
        return "Some Gunbird skill is left in how they play: %.0f%% of what networks that learnt Gunbird have over networks that never played it (95%% range %.0f to %.0f%%). %s" % (100 * share, 100 * low, 100 * high, untested)
    if high <= 0:
        return "No Gunbird skill can be seen in how they play: they play it worse than networks that never played it. " + untested
    return "No Gunbird skill can be seen in how they play, as little as in networks that never played it. Up to about %.0f%% of the old skill could be missed. %s" % (100 * high, untested)


def page(got):
    """(the page's first paragraphs, [(heading, lines)]) of `found`'s."""
    r, b, u, t, g = got["reading"], got["beside"], got["ranges"], got["players"], got["groups"]
    if r["left"] is None:
        return ["The networks they came from don't beat random play, so nothing can be read."], []
    pct = lambda x: "%.0f%%" % (100 * x)  # noqa: E731
    ship = lambda name: "%.2f" % t[name]["number"]  # noqa: E731
    line = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    total = sum(p["games"] for p in t.values())
    first = [
        "The test: do networks that learnt Gunbird and then Strikers 1945 still know Gunbird? " + headline(got),
        "They lose %.2f ships a minute in Gunbird, networks that never played it %.2f, the networks they came from %.2f and random play %.2f. Against the networks that never played it that is %.1f%% fewer, 95%% range %.1f to %.1f%% (below 0 is more)."
        % (r["two"], b["never"], r["parents"], r["random"], round(100 * b["two_under_never"], 1) + 0.0, 100 * u["two_under_never"][0], 100 * u["two_under_never"][1]),
        "The plan's own number is %s (95%% range %s to %s), on a scale from random play at 0 to the networks they came from at 100%%; its rule says: %s. Networks that never played Gunbird stand at %s (%s to %s) on that scale, so the %s isn't shown to be Gunbird skill."
        % (pct(r["left"]), pct(u["left"][0]), pct(u["left"][1]), r["said"], pct(b["never_left"]), pct(u["never_left"][0]), pct(u["never_left"][1]), pct(r["left"])),
        "The experiment ended after this test, so the question in the title has no answer here.",
    ]
    rows = ["Ships lost a minute in stage 1 of Gunbird; lower is better. %d games a network and %d of random play, untrained, under training's rules." % (got["games"], got["random_games"]), "",
            line("Network", "After Gunbird", "The same, after 20M frames of Strikers 1945", "Between random play (0) and before (100%)"), line(*["---"] * 4)]
    rows += [line("%s (%s)" % (k, start.KINDS[start.kind(k)]), ship(k), ship(two(k)), pct(r["each"][k])) for k in sorted(TWO)]
    alone = {s: left(t[never(s)]["number"], r["parents"], r["random"]) for s in NEVER}
    rows += [line("**Mean**", "**%.2f**" % r["parents"], "**%.2f**" % r["two"], "**%s**" % pct(r["left"])), line("Random play", ship("random"), "", ""), "",
             "- **The last column isn't skill kept.** It is random play's number minus the network's, over random play's minus that of the network it came from. Networks that never played Gunbird stand at %s to %s on it, each against the mean of the eight before."
             % (pct(min(alone.values())), pct(max(alone.values()))),
             "- **The means** are of logarithms; each network counts once.",
             "- **The ranges** draw the networks, every network's games and random play's again, %d times. The plan's number was half or more in %s of them." % (u["resamples"], pct(u["half"]))]
    never_rows = ["Eight networks that learnt Strikers 1945 alone for 20M frames, %d games each." % got["games"], "",
                  line("Network's seed", *NEVER, "**Mean**"), line(*["---"] * (len(NEVER) + 2)), line("Ships lost a minute", *(ship(never(s)) for s in NEVER), "**%.2f**" % b["never"])]
    words = {"parents": "After Gunbird", "two": "The same, after Strikers 1945", "never": "Never played Gunbird", "random": "Random play"}
    ends = ("All %s games ended in stage 1, with the last ship lost." % format(total, ",") if not got["past_stage_1"] and not got["cut_off"] else
            "Of %s games %d got past stage 1 and %d were cut off at the time limit." % (format(total, ","), got["past_stage_1"], got["cut_off"]))
    narrow = [ends + " No game shows what a network would still know of later stages." * (not got["past_stage_1"]), "",
              "So the number says how long the ships last in stage 1, and no more. The score, which no rule here uses, stands beside it:", "",
              line("Networks", "Seconds a game", "Points a game"), line(*["---"] * 3), *(line(words[k], "%.0f" % g[k]["seconds"], format(round(g[k]["score"]), ",")) for k in words)]
    return first, [("Before and after Strikers 1945", rows), ("Networks that never played Gunbird", never_rows), ("What the measure sees", narrow)]

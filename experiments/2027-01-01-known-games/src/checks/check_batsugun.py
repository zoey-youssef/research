"""What the code has new for Batsugun Special Version, without the emulator: the agent's shot presses the game's third button, our entry reads made-up memory right, and the counts that this game needs otherwise."""

KIND = "hand-worked, planted fault"
WHAT = "the third button in place of the shot in every action and nothing else, with the other games' 36 actions; the entry on made-up memory of a fight, a new round, CONTINUE? and the demo; a boss counts as beaten up to 20 s before its stage ends; a new ship's bombs are no item; made-up games paid by the training and by the rule worked out a second time"


def memory(**at):
    """Made-up work RAM: {name: 16-bit word}, by the harness's games/batsugunsp/README.md."""
    where = {"lives": 0x139A, "bombs": 0x1414, "round": 0x13A8, "area": 0x13AA, "mode": 0x11FC, "fight": 0x5286, "place": 0x13A0, "score": 0x1096}
    m = bytearray(1 << 16)
    for k, v in at.items():
        if k in ("place", "score"):  # a 68k long: the high word first
            m[where[k] : where[k] + 4] = (v >> 16).to_bytes(2, "little") + (v & 0xFFFF).to_bytes(2, "little")
        else:
            m[where[k] : where[k] + 2] = v.to_bytes(2, "little")
    return bytes(m)


def buttons():
    from boss import env, settings
    from gthrl import envs

    ours, others = env.Spec.of("batsugunsp", settings.PROTOCOL), [env.Spec.of(g, settings.PROTOCOL) for g in settings.GAMES if g != "batsugunsp"]  # Strikers 1945 among the others: its 36 actions are Gunbird's
    config, to, can = envs.game_config(ours.game), env.fires(ours), env.allowed(ours)
    shot, bomb, third = (1 << config.slots.index(k) for k in (settings.SHOT_SLOT, settings.BOMB_SLOT, "aux1"))

    def wrong(to):
        out = []
        for a in range(config.n_actions):
            (way, pressed), (way_, gave) = config.decode(a), config.decode(to[a])
            if can[a] and (way_ != way or gave & bomb != pressed & bomb or bool(gave & third) != bool(pressed & shot) or gave & ~(bomb | third)):
                out.append(a)
        return out

    assert sum(can) == 36 and not wrong(to) and wrong(list(range(config.n_actions))) == [a for a in range(config.n_actions) if can[a] and config.decode(a)[1] & shot], "the shot isn't the third button"
    env.alike([ours, *others])  # raises when an action has another number or meaning
    assert [env.directions(s) for s in others] == [env.directions(ours)] * len(others)


def entry():
    from scoring import game as G

    g = G.BATSUGUN
    row = lambda **k: dict(zip(g.columns, g.read(memory(**k))))  # noqa: E731
    way = row(lives=3, bombs=2, area=1, mode=7, place=0x12_3456, score=0x0005_2780)
    assert way == {"lives": 3, "stage": 1, "playing": 1, "boss": 0, "score": 52_780, "bombs": 2, "scroll": 0x12_3456, "power": 0}, way
    fight = row(lives=1, bombs=0, area=2, mode=7, fight=1, place=77, score=0x9999_9990)
    assert (fight["boss"], fight["scroll"], fight["score"], fight["stage"]) == (1, 0, 99_999_990, 2), fight
    assert [row(lives=1, mode=7, round=r, area=a)["stage"] for r, a in ((0, 4), (1, 1), (1, 4), (2, 2), (3, 3), (3, 4), (3, 5))] == [4, 5, 8, 9, 12, 13, 14], "the rounds' stages don't follow each other"
    demo = row(lives=3, bombs=3, area=1, mode=4, fight=1, place=99, score=0x1000)
    assert (demo["playing"], demo["stage"], demo["boss"], demo["scroll"], demo["score"]) == (0, 0, 0, 0, 0), demo


def counts():
    from boss import env, pay, reward, settings
    from boss.meters import Meters
    from scoring import game as G

    g = G.BATSUGUN
    base = {"lives": 3, "stage": 0, "playing": 1, "boss": 1, "score": 0, "bombs": 3, "scroll": 0, "power": 0}
    row = lambda **k: [{**base, **k}[c] for c in g.columns]  # noqa: E731

    def beaten(points, seconds, game=g):
        """Whether a boss that paid ``points`` so long before the clear counts as beaten."""
        c = reward.Counter(game, getattr(pay, settings.RULES))
        c.begin(row(), 0)
        c.step(row(score=points), 0, 4)
        n = int(seconds * g.fps / 4) - 1
        for _ in range(n):
            c.step(row(score=points, boss=0), 0, 4)
        return c.step(row(score=points, boss=0, stage=1), 0, 4)["kills"]

    assert [beaten(20_000, 16.7), beaten(20_000, 19.9), beaten(20_000, 20.5), beaten(19_990, 10)] == [1, 1, 0, 0]
    import dataclasses

    assert not beaten(20_000, 16.7, dataclasses.replace(g, kill_s=None)), "the other games' limit would do as well"

    spec, got = env.Spec.of("toy", settings.TOY_PROTOCOL), []
    shot, bomb = env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT)
    for refills in (True, False):
        m = Meters(dataclasses.replace(g, refills=refills), shot, bomb)
        m.begin(row(bombs=0))
        out = [m.step(row(**k), 4)["got_b"] for k in (dict(lives=2, bombs=0), dict(lives=2, bombs=3), dict(lives=2, bombs=3), dict(lives=2, bombs=4), dict(lives=1, bombs=3), dict(lives=1, bombs=4))]
        got.append(out)
    # The ship is lost, its successor's three bombs come a step later; then a found one; then a ship lost with four left, and a bomb found on the next step, which passes for the ship's own.
    assert got == [[0, 0, 0, 1, 0, 0], [0, 3, 0, 1, 0, 1]], got


def rule(n):
    """Made-up games through the training's rule and through `look.by_the_rule`, which works it out from the rows alone: the same pay for every step. Fights of over 100 hits, ships lost anywhere, stages that end with
    and without a kill, a position that stands still outside a fight, and CONTINUE?."""
    import numpy as np
    from boss import look, pay, reward, settings
    from scoring import game as G

    g, weights, sums, wrong = G.BATSUGUN, reward.weights(), dict.fromkeys(look.PAYS, 0), 0
    most = 0
    for seed in range(n):
        rng, now, rows = np.random.default_rng(seed), {"lives": 3, "stage": 0, "playing": 1, "boss": 0, "score": 0, "bombs": 3, "scroll": 0, "power": 0}, []
        while now["lives"] and len(rows) < 3000:
            for kind, long in (("way", rng.integers(20, 200)), ("stands", rng.integers(1, 40)), ("way", rng.integers(1, 60)), ("boss", rng.integers(20, 300)), ("after", rng.integers(0, 60))):
                for _ in range(long):
                    now["boss"], now["playing"] = int(kind == "boss"), int(rng.random() > 0.002)
                    now["scroll"] = 0 if kind != "way" or not now["playing"] else 1000 + len(rows)
                    now["score"] += 10 * int(rng.random() < 0.6)
                    now["lives"] -= int(now["lives"] > 0 and rng.random() < 0.002)
                    rows.append([now[c] for c in g.columns])
                    if not now["lives"]:
                        break
                if not now["lives"]:
                    break
            now["stage"] += now["lives"] > 0
        took = [0] + [4] * (len(rows) - 1)
        c, counts = reward.Counter(g, getattr(pay, settings.RULES)), []
        c.begin(rows[0], 0)
        for r in rows[1:]:
            counts.append(c.step(r, 0, 4))
        paid = [reward.pay(weights, x) for x in counts]
        found = look.paid_right(g, rows, took, counts, paid)
        assert not found["different"] and not found["for_nothing"], (seed, found)
        most = max(most, found["most"])
        wrong += look.paid_right(g, rows, took, counts, [*paid[:-1], paid[-1] + 0.1])["different"]
        sums = {k: v + int(look.by_the_rule(g, rows, took)[k].sum()) for k, v in sums.items()}
    assert most == 100 and wrong == n and all(sums.values()), (most, wrong, sums)
    return sums


def run(smoke):
    buttons()
    entry()
    counts()
    return "%d made-up games paid as the rule says: %s" % (40, rule(40))

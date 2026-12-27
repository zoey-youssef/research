"""What is logged beside the reward (`boss.meters`), and the reward's pay, on made-up games worked out by hand."""

KIND = "hand-worked"
WHAT = "presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it"

ROW = dict(lives=3, stage=0, boss=0, playing=1, score=0, power=0, bombs=2, state=17, power_time=0)
SHOT, BOMB = (False, True, False, True), (False, False, True, True)


def line(about, scroll=0, **k):
    at = {**ROW, **k}
    return [at.get(n, scroll if n.startswith("scroll") else 0) for n in about.columns]


def total(rows):
    out = {}
    for r in rows:
        for k, v in r.items():
            out[k] = out.get(k, 0) + v
    return out


def run(smoke):
    from boss import meters, pay, reward, settings
    from scoring import game as G

    about = G.GUNBIRD
    m = meters.Meters(about, SHOT, BOMB)
    m.begin(line(about))
    script = [  # (the unit's two decisions, the row after it)
        ((1, 1), {}), ((0, 1), {}), ((1, 0), {}),  # held is one press; let go and pressed again is another
        ((2, 0), dict(bombs=1)),  # used
        ((0, 0), dict(bombs=2)), ((0, 0), dict(bombs=2, power=1)),  # a B, then a P
        *[((0, 0), dict(bombs=2, power=1))] * 12,
        ((0, 0), dict(bombs=1, power=1)),  # knocked off: the bomb button is too long ago
        ((0, 0), dict(bombs=2, power=0, lives=2)),  # a lost ship: its new stock isn't a B
        ((1, 0), dict(bombs=2, boss=1, lives=2)), ((1, 0), dict(bombs=2, power=3, power_time=10, boss=1, lives=2)), ((0, 0), dict(bombs=2, power=3, power_time=900, boss=1, lives=2)),
        ((0, 0), dict(bombs=2, power=0, boss=1, lives=1)),
        ((0, 0), dict(bombs=2, playing=0, lives=1)), ((1, 0), dict(bombs=2, playing=0, lives=1)),  # a scene: nothing counts
        ((0, 0), dict(bombs=2, stage=1, lives=1)), ((1, 0), dict(bombs=2, stage=1, lives=1)), ((0, 0), dict(bombs=2, stage=1, lives=0)),
    ]
    rows = []
    for chosen, now in script:
        for a in chosen:
            m.decided(a)
        rows.append(m.step(line(about, **now), 4))
    got = total(rows)
    want = dict(presses_before=2, presses_at=2, presses_after=1, frames_before=20 * 4, frames_at=5 * 4, frames_after=2 * 4, ships_before=1, ships_at=1, ships_after=1, frames_stage1=25 * 4, frames_stage2=2 * 4, ships_stage1=2, ships_stage2=1, bombs_used=1, bombs_fell=2, got_b=1, got_p=1 + 3 + 1, bosses_reached=1, frames_boss=4 * 4)
    assert {k: v for k, v in got.items() if v} == want, (got, want)
    # The reward: 100 frames of scroll, a score, the boss, which leaves alive, a clear, then scroll and score in stage 2, a lost ship, game over.
    c = reward.Counter(about, getattr(pay, settings.RULES))
    c.begin(line(about), 0)
    rows = [line(about, scroll=k + 1) for k in range(25)] + [line(about, scroll=25, score=100), line(about, scroll=25, boss=1, score=100), line(about, scroll=25, playing=0, score=100), line(about, scroll=0, stage=1, score=100)]
    rows += [line(about, scroll=k + 1, stage=1, score=100) for k in range(25)] + [line(about, scroll=25, stage=1, score=300), line(about, scroll=25, stage=1, score=300, lives=2), line(about, scroll=25, stage=1, score=300, lives=1), line(about, scroll=25, stage=1, score=300, lives=0)]
    count = total([c.step(r, 0, 4) for r in rows])
    w = reward.weights()
    parts = {k: round(w[k] * count[k], 6) for k in w}
    moved = count["scroll"]
    assert 200 <= moved <= 208 and abs(parts["scroll"] - moved / 100) < 1e-9 and parts["stage"] == 10 and parts["lost"] == -3 and parts["over"] == -5, (count, parts)
    assert count["scored-steps"] == 2 and abs(w["scored-steps"] - 0.1) < 1e-9 and count["first_wait"] == 1 and count["kills"] == 0, (count, w)
    # A game that sets a ship back: the mini-boss is reached once and passed once, the way back to it is still "at" it, and the area's boss is another fight.
    about = G.TOY_BACK
    row = lambda place, **k: line(about, place=1_000_000 + place, **k)  # noqa: E731
    m = meters.Meters(about, SHOT, BOMB)
    m.begin(row(0))
    script = [row(400), row(480, boss=1), row(480, boss=1), row(480, boss=1, lives=2), row(0, lives=2), row(480, boss=1, lives=2), row(484, lives=2), row(960, boss=1, lives=2), row(960, boss=1, lives=2), row(0, lives=1), row(480, boss=1, lives=1), row(500, lives=1)]
    got = total(m.step(r, 4) for r in script)
    want = dict(minis_reached=1, minis_passed=1, bosses_reached=1, frames_mini=5 * 4, frames_boss=2 * 4, frames_before=4, frames_at=5 * 4, frames_after=6 * 4, ships_at=1, ships_after=1, frames_stage1=12 * 4, ships_stage1=2)
    assert {k: v for k, v in got.items() if v} == want, (got, want)
    # One that reaches the mini-boss with each of its ships and never gets past it, and the fault that counts every arrival as a pass.
    lost = lambda how: total(how(m, r) for r in [row(400), row(480, boss=1), row(480, boss=1), row(480, boss=1, lives=2), row(0, lives=2), row(480, boss=1, lives=2), row(0, lives=1), row(480, boss=1, lives=1), row(480, lives=0)])  # noqa: E731
    for how, passed in ((lambda m, r: m.step(r, 4), 0), (lambda m, r: (lambda out: {**out, "minis_passed": out["minis_reached"]})(m.step(r, 4)), 1)):
        m = meters.Meters(about, SHOT, BOMB)
        m.begin(row(0))
        got = lost(how)
        assert (got["minis_reached"], got["minis_passed"]) == (1, passed) and got["ships_at"] == 3, got
    m = meters.Meters(G.GUNHED, SHOT, BOMB)
    m.begin([{"lives": 3, "playing": 1, "respawns": 1}.get(n, 0) for n in G.GUNHED.columns])
    got = total(m.step([{"lives": 2, "playing": 1, "respawns": k}.get(n, 0) for n in G.GUNHED.columns], 4) for k in (1, 1, 0, 0))
    assert got["in_place"] == 1 and got["ships_before"] == 1, got
    return "a game of %d units and one of %d" % (len(script), len(rows))

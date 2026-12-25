"""Phases, rates and ranges by hand, and the players' two kinds of choice."""

import numpy as np

KIND = "hand-worked, reference"
WHAT = "ships lost and minutes of a written-out game fall in the right part of it, a bomb pressed, one taken by touching an enemy and one that goes with a ship are told apart; rates and their ranges; every reading of the plan comes out for numbers made for it; without bombs no bomb is ever drawn and the other actions keep their proportions; changed ships, bombs and power change nothing else in a savestate, and unequal starts are refused"


def run(smoke):
    import torch
    from survival import count, game, run as R

    n = 100
    c = {k: np.zeros(n, int) for k in count.C}
    c["frames"][1:], c["playing"][:], c["state"][:], c["lives"][:], c["bombs"][:], c["y"][:] = 4, 1, 17, 3, 3, 100
    c["boss"][20:60], c["stage"][60:], c["playing"][55:60] = 1, 1, 0
    c["lives"][10:] -= 1  # before the boss
    c["lives"][70:] -= 1  # in stage 2, and its bombs go back to 2
    c["bomb"][29], c["bombs"][30:] = 1, 2
    c["bombs"][40:] = 1  # touched
    c["bombs"][70:] = 2
    rows = np.stack([c[k] for k in count.C], 1)
    g = count.full_game(rows)
    minute = 4 / game.FPS / 60
    assert [g[p]["lost"] for p in ("way", "boss", "two")] == [1, 0, 1] and np.allclose([g[p]["minutes"] for p in ("way", "boss", "two")], [20 * minute, 35 * minute, 39 * minute])
    assert (g["dropped"], g["dropped_at_boss"], g["touched"], g["past"], g["clean"], g["ships_left"], g["bombs_left"]) == (1, 1, 1, True, False, 2, 1)
    assert np.isclose(g["first_lost"], 10 * 4 / game.FPS)
    c["bomb"][29], c["bombs"][30:40] = 0, 3
    assert count.full_game(np.stack([c[k] for k in count.C], 1))["clean"]
    late = rows[60:]
    two = count.stage_two(late)
    assert two["two"]["lost"] == 1 and not two["boss"] and not two["over"] and np.isclose(two["first_lost"], 10 * 4 / game.FPS)

    w = np.array([[1.0, 1], [2, 0], [0, 2]])
    assert count.rate([{"lost": 2, "minutes": 1.0}, {"lost": 0, "minutes": 3.0}], w).tolist() == [0.5, 2.0, 0.0]
    x = np.random.default_rng(0).poisson(2.0, 100)
    low, high = count.bounds(count.rate([{"lost": k, "minutes": 1.0} for k in x], count.draws(100)))
    half = 1.96 * x.std() / 10
    assert abs(low - (x.mean() - half)) < 0.06 and abs(high - (x.mean() + half)) < 0.06
    v = lambda a: np.concatenate([[a], np.linspace(0.9 * a, 1.1 * a, 200)])  # noqa: E731
    assert [count.without_bombs(v(0.7), v(b), v(r), v(3.0)) for b, r in ((0.6, 1.0), (0.6, 2.0), (0.5, 1.0), (0.3, 1.0))] == ["Doesn't need bombs", "Partly", "Partly", "Carried by bombs"]
    assert [count.why_two(*map(v, x)) for x in ((3, 1, 1, 1), (1, 1, 3, 1), (1, 1, 1, 1))] == ["Stage 2 itself", "What it arrives with", "Neither shown"]
    assert count.median([None, 3.0, None], 99) is None and count.median([None, 3.0, 5.0], 99) == 5.0

    logits, bomb = torch.randn(4, 12), np.arange(12) % 3 == 0
    p, q = (game.choices(logits, bomb, b) for b in (True, False))
    assert (q[:, bomb] == 0).all() and (p[:, bomb] > 0).all() and torch.allclose(q[:, ~bomb], p[:, ~bomb] / p[:, ~bomb].sum(1, keepdim=True), atol=1e-6)

    ram = bytes(np.random.default_rng(1).integers(0, 256, 1 << 17, dtype=np.uint8))
    state, new = game.with_values(b"head" + ram + b"tail", ram, game.NEW_GAME)
    assert {k: v for k, v in game.read(new).items() if k in game.NEW_GAME} == {"lives": 3, "bombs": 2, "power": 0} and state == b"head" + new + b"tail"
    assert {i for i, (a, b) in enumerate(zip(ram, new)) if a != b} <= {0x328, 0x32C, 0x32E, 0x31C, 0x31D}

    first = np.zeros((1, len(count.C)), int)
    first[0, [count.C["lives"], count.C["bombs"]]] = 3, 2
    a, b = ({"begin": k, "rows": first} for k in "ab")
    assert R.equal_starts({"one": [a, b], "two": [a, b]}) == 2
    poor = first.copy()
    poor[0, count.C["bombs"]] = 1
    for bad in ({"one": [a], "two": [b]}, {"one": [{"begin": "a", "rows": poor}]}):
        try:
            R.equal_starts(bad)
        except AssertionError:
            continue
        raise AssertionError("unequal starts passed")
    return "%d draws" % count.DRAWS

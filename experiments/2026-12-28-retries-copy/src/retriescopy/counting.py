"""What a game's counters and buttons say, decision by decision, and what games say together."""

from __future__ import annotations

import numpy as np

from . import setup

setup.use_frozen()

from boss import env, meters, settings  # noqa: E402

PARTS = meters.PARTS
LEAST_MIN = 1.0
"""Minutes with a ship in play that each side needs at a place for the place to count."""
PLACE_S, PLACE_PX = 10, 200
"""A place: 10 seconds of Gunbird's stage 1, which scrolls by itself; 200 pixels of Gunhed's way."""


def tell(spec, game, acts, masks, rows, bit):
    """A dict of arrays, one entry a decision. ``bit``: `shot_bit`. The stretch and the lost ships follow `boss.meters` (a decision belongs to where it began, a part to where it ended, as there)."""
    about = spec.about
    n = len(acts)
    col = {c: i for i, c in enumerate(about.columns)}
    rows = np.asarray(rows)
    was, now = rows[:-1], rows[1:]
    m = meters.Meters(about, env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT))
    m.begin(rows[0].tolist())
    part, presses = np.empty(n, np.int8), np.zeros(n, np.int64)
    frames = np.full(n, 4, np.int64)
    frames[-1] = len(masks) - 4 * (n - 1)
    lost = np.zeros(n, np.int64)
    for k in range(n):
        m.decided(int(acts[k]))
        out = m.step(now[k].tolist(), int(frames[k]))
        part[k] = m.part
        presses[k] = sum(out["presses_" + p] for p in PARTS)
        lost[k] = sum(out["ships_" + p] for p in PARTS)
    alive = (was[:, col["playing"]] > 0) & (was[:, col["lives"]] > 0)
    held = env.holds(spec, settings.SHOT_SLOT)[np.asarray(acts, np.int64)]
    down = np.add.reduceat((np.asarray(masks) & bit > 0).astype(np.int64), np.arange(0, len(masks), 4))
    inside = was[:, col["stage"]] == 0 if game == "gunbird" else part == 0
    if game == "gunbird":
        place = (np.cumsum(frames) - frames) // round(PLACE_S * about.fps)
    else:
        place = was[:, col["place"]] // PLACE_PX
    points = np.maximum(0, now[:, col["score"]] - was[:, col["score"]])
    return {"inside": inside, "alive": alive, "frames": frames, "points": points, "ships": lost, "presses": presses, "held": held, "down": down, "place": place}


def shot_bit(spec):
    """The shot's bit in the frames' buttons: held by every action that holds it, and by no other. Opens and closes an emulator of its own."""
    from gthrl import envs

    config = envs.game_config(spec.game)
    e = env.base(spec)
    try:
        pad = np.array([int(b) for b in e.unwrapped._joypad])
    finally:
        e.close()
    holds = env.holds(spec, settings.SHOT_SLOT)
    bits = [1 << i for i in range(16) if np.array_equal(pad & (1 << i) > 0, holds)]
    if len(bits) != 1 or len(pad) != config.n_actions:
        raise RuntimeError("the shot's button isn't one bit: %s" % bits)
    return bits[0]


def summary(t, fps, inside=True):
    """Sums of one game (`tell`), on its stretch or over all of it."""
    w = t["inside"] if inside else np.ones(len(t["frames"]), bool)
    a = w & t["alive"]
    return {
        "minutes": float(t["frames"][a].sum() / fps / 60), "ships": int(t["ships"][w].sum()), "points": int(t["points"][w].sum()), "points_alive": int(t["points"][a].sum()),
        "decisions": int(a.sum()), "held": int(t["held"][a].sum()), "frames": int(t["frames"][a].sum()), "down": int(t["down"][a].sum()), "presses": int(t["presses"][a].sum()),
    }


def by_place(t, fps):
    """{place: [minutes with a ship in play, points]} of one game (`tell`) on its stretch."""
    out = {}
    w = t["inside"]
    for p in np.unique(t["place"][w]):
        at = w & (t["place"] == p)
        out[int(p)] = [float(t["frames"][at & t["alive"]].sum() / fps / 60), int(t["points"][at].sum())]
    return out


def same_places(retry, plain, least=LEAST_MIN, n=4000, seed=3):
    """What the retry side's games earn on the stretch over what the plain side earns in the same time at the same places. ``retry``, ``plain``: a `by_place` dict a game. Only places count where each side
    has at least ``least`` minutes with a ship in play. The range redraws whole games on both sides, at the same places."""
    names = sorted({int(p) for g in retry + plain for p in g})
    sheet = lambda games: np.array([[g.get(p, g.get(str(p), (0.0, 0))) for p in names] for g in games], float)  # [game, place, (minutes, points)]
    r, q = sheet(retry), sheet(plain)
    use = (r.sum(0)[:, 0] >= least) & (q.sum(0)[:, 0] >= least)
    if not use.any():
        raise ValueError("no place where both sides have %g minutes" % least)

    def times(a, b):
        """[..., place, 2] sums."""
        with np.errstate(divide="ignore", invalid="ignore"):
            due = np.where(b[..., 0] > 0, a[..., 0] * b[..., 1] / b[..., 0], np.nan)
            return a[..., 1].sum(-1) / due.sum(-1)

    rng = np.random.default_rng(seed)
    drawn = lambda x: np.einsum("dg,gpv->dpv", rng.multinomial(len(x), np.full(len(x), 1 / len(x)), size=n).astype(float), x[:, use])
    v = times(drawn(r), drawn(q))
    total = r.sum(0)[:, 0]
    return {
        "times": float(times(r.sum(0)[use], q.sum(0)[use])), "range": [float(x) for x in np.percentile(v[np.isfinite(v)], [2.5, 97.5])],
        "minutes_counted": float(total[use].sum() / total.sum()), "places": int(use.sum()), "places_left_out": [p for p, u in zip(names, use) if not u],
    }


RATES = {
    "points_per_min": ("points", "minutes"), "points_alive_per_min": ("points_alive", "minutes"), "ships_per_min": ("ships", "minutes"), "shot_held_share": ("held", "decisions"), "shot_down_share": ("down", "frames"),
    "presses_per_min": ("presses", "minutes"),
}


def rates(games):
    """`RATES` over games together."""
    s = {k: sum(g[k] for g in games) for k in games[0]}
    return {name: s[a] / s[b] if s[b] else float("nan") for name, (a, b) in RATES.items()}


def ratio_range(a, b, name, n=4000, seed=1):
    """The 95% range of rate ``name`` of games ``a`` over games ``b``, whole games redrawn on both sides."""
    top, low = RATES[name]
    rng = np.random.default_rng(seed)

    def drawn(games):
        x = np.array([[g[top], g[low]] for g in games], float)[rng.integers(len(games), size=(n, len(games)))].sum(1)
        return x[:, 0] / x[:, 1]

    with np.errstate(divide="ignore", invalid="ignore"):
        q = drawn(a) / drawn(b)
    return [float(v) for v in np.percentile(q[np.isfinite(q)], [2.5, 97.5])]

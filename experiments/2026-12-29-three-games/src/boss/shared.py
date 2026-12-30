"""What the readings of two games share: each game's ships lost a minute in the training's own logs, the plan's early stop (`stops`), and whose agents teach (`TEACHERS`). The plan's marks are `boss.marks`'. Standard library only."""

from __future__ import annotations

from . import progress

M = 1_000_000
STEP = 2 * M
FPS = {"gunbird": 59.29, "gunhed": 59.82}
"""Pictures a second, as `scoring.game` has them."""
PARTS = ("before", "at", "after")
OF = {"gunbird": "stage1_ships_per_min", "gunhed": "ships_per_min"}
"""What a game is read by."""


def stretches(feed, fps, step=STEP):
    """[{"to": the frames at its end, "ships": lost a minute of play, "return": a game's, "games"}] of the whole stretches of a run's feed.jsonl of one game (`progress.of_game`)."""
    out, line = [], feed[1]["frames"] - feed[0]["frames"] if len(feed) > 1 else 0
    for k in range(1, (feed[-1]["frames"] + line) // step + 1 if line else 1):
        rows = [r for r in feed if (k - 1) * step < r["frames"] <= k * step]
        add = lambda what, rows=rows: sum(r["counted"].get(what + p, 0) for r in rows for p in PARTS)  # noqa: E731
        n, frames = sum(r["games"]["games"] for r in rows), add("frames_")
        if frames:
            out.append({"to": k * step, "ships": add("ships_") / (frames / fps / 60), "return": sum(r["games"]["return"] for r in rows) / n if n else None, "games": n})
    return out


STOPS = {"game": "gunhed", "ships": 1.25, "over": M}
"""The early stop, when both agents that let go have come to one of `Scale.stops`, all of them at least so far behind the end of their pull: both lose at least so many ships a minute of this game in training, over so many of its frames before that mark."""


def stops(feeds, at, game, ships, over):
    """The early stop: None while a log isn't whole up to ``at``, else {"stop", "lost", "why"}. ``feeds``: the rows of each agent's feed.jsonl; ``at`` and ``over`` in frames of ``game``."""
    lost = []
    for feed in feeds:
        rows = progress.of_game(feed, game)
        line = rows[1]["frames"] - rows[0]["frames"] if len(rows) > 1 else 0
        mine = [r for r in rows if at - over <= r["frames"] - line and r["frames"] <= at]  # whole lines: none that began before
        add = lambda what, mine=mine: sum(r["counted"].get(what + p, 0) for r in mine for p in PARTS)  # noqa: E731
        if not mine or mine[-1]["frames"] + line <= at or not add("frames_"):
            return None
        lost.append(add("ships_") / (add("frames_") / FPS.get(game, 60) / 60))
    m = lambda f: "%gM" % (f / M)  # noqa: E731
    return {"stop": min(lost) >= ships, "lost": lost, "why": "in training from %s to %s frames of %s the agents lost %s ships a minute; it stops if both lose %.2f or more" % (m(at - over), m(at), game, " and ".join("%.2f" % x for x in lost), ships)}


TEACHERS = {
    "four-seed1": {"gunbird": "4c02ed137af00cff8f3fa8a105fa58edc26589e0ee2bb6c32412ca6b0da38f18", "gunhed": "db366b2819cf9ceac7c0757643a062e36d35e58ff4e4d2e47cb7b310f3934119"},
    "four-seed2": {"gunbird": "287034dd4b9be4ba86038beed1e794faa6c3645b11a8be2eface4ccceac3d04c", "gunhed": "504cceef1e4112213285fc7634fdde0e73a0d62b43ab520f1b98533794623033"},
}
"""{a stored run: {game: the SHA-256 of its teacher's file}}. Whoever goes on from it has the same."""
SAME = "same.json"
"""In a run's folder: whether its network is the other side's, number by number, where the pulls are still equal."""

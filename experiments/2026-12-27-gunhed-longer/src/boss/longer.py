"""This experiment's reading (plan.md, "Are they still learning?"): each agent's training log late against early. Standard library only; it stops nothing."""

from __future__ import annotations

M = 1_000_000
EARLY, LATE = (32 * M, 40 * M), (72 * M, 80 * M)
SHIPS, RETURN = (0.95, 1.05), (1.15, 0.85)
"""(clearly better, clearly worse), as times the early value: ships lost a minute, and the return of a game."""
LEARNING, FLAT, SPLIT = "still learning", "flat", "split"
SLACK = 1e-9
FPS = 59.82
PARTS = ("before", "at", "after")


def stretch(feed, since, to):
    """{"ships": lost a minute of play, "return": a game's, "games"} over the rows of a feed.jsonl in (since, to]. Raises ValueError when the log doesn't reach over all of it."""
    step = feed[1]["frames"] - feed[0]["frames"] if len(feed) > 1 else 0
    if not step or feed[0]["frames"] - step > since or feed[-1]["frames"] < to - step:
        raise ValueError("the log doesn't hold %d to %d" % (since, to))
    rows = [r for r in feed if since < r["frames"] <= to]
    add = lambda k: sum(r["counted"].get(k + p, 0) for r in rows for p in PARTS)  # noqa: E731
    n = sum(r["games"]["games"] for r in rows)
    if not n or not add("frames_"):
        raise ValueError("no game ended, or none was played")
    return {"ships": add("ships_") / (add("frames_") / FPS / 60), "return": sum(r["games"]["return"] for r in rows) / n, "games": n}


def read(ships, returns):
    """The reading from each agent's two ratios, late over early."""
    if len(ships) != 2 or len(returns) != 2:
        raise ValueError("two agents are needed")
    fewer, more = [x <= SHIPS[0] + SLACK for x in ships], [x >= RETURN[0] - SLACK for x in returns]
    lost, less = any(x >= SHIPS[1] - SLACK for x in ships), any(x <= RETURN[1] + SLACK for x in returns)
    if all(fewer) and not less or all(more) and not lost:
        return LEARNING
    return SPLIT if any(fewer + more) else FLAT


def compare(feeds, early=EARLY, late=LATE):
    """{"early", "late": each agent's `stretch`, "ships", "return": the ratios, "reading"} of the two agents' logs."""
    was, now = [stretch(f, *early) for f in feeds], [stretch(f, *late) for f in feeds]
    ratio = lambda k: [b[k] / a[k] for a, b in zip(was, now)]  # noqa: E731
    return {"early": was, "late": now, "ships": ratio("ships"), "return": ratio("return"), "reading": read(ratio("ships"), ratio("return"))}

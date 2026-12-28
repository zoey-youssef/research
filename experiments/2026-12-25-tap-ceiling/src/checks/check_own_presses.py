KIND, WHAT = "replay", "a recorded win's own buttons, fed through this experiment's player, kill the boss on the recording's frame, and without the shot they don't"


def run(smoke):
    import player
    import wins

    h = wins.harness()
    found = wins.cut_all(h, 1 if smoke else None)
    core = h.core()
    try:
        for name, w in found.items():
            got = player.fight(core, w["state"], (), own=w["masks"], give_back=False)
            if (got["how"], got["killed_at"]) != ("killed", w["kill"]):
                raise ValueError("%s: %s at %s, not a kill at %d" % (name, got["how"], got["killed_at"], w["kill"]))
        got = player.fight(core, w["state"], (), own=w["masks"] & ~player.SHOT, give_back=False)
        if got["how"] == "killed":
            raise ValueError("a win's buttons without the shot kill too")
    finally:
        core.close()
    return "%d wins, every kill on its frame, %.0f to %.0f s after the boss enters; without the shot: %s" % (len(found), min(w["kill"] for w in found.values()) / player.GAME.fps, max(w["kill"] for w in found.values()) / player.GAME.fps, got["how"])

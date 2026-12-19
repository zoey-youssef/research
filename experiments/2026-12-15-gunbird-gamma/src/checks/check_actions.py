"""From 2026-12-12-first-loop-continue. The action mask keeps one action per direction, shot and
bomb combination."""

import games

KIND = "exhaustive"
WHAT = "Gunbird's mask keeps exactly 36 of the 144 flat actions, one per direction x shot x bomb combination, none twice"


def run(smoke):
    from gthrl import envs as genvs

    config = genvs.game_config(games.GUNBIRD)
    mask = list(games.action_mask(config))
    if config.n_actions != 144 or len(mask) != 144:
        raise AssertionError("Gunbird has %d actions, mask %d" % (config.n_actions, len(mask)))
    shot = config.slots.index("shot")
    bomb = config.slots.index("bomb")

    def combo(a):
        direction, buttons = config.decode(a)
        return (direction, bool(buttons >> shot & 1), bool(buttons >> bomb & 1))

    every = {combo(a) for a in range(144)}
    kept = [combo(a) for a in range(144) if mask[a]]
    if len(kept) != 36 or len(set(kept)) != 36 or set(kept) != every:
        raise AssertionError("kept %d actions, %d distinct, of %d combinations" % (len(kept), len(set(kept)), len(every)))
    return "144 actions enumerated, 36 kept, each of the 36 combinations once"

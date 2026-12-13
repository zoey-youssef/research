"""plan.md, "Correctness checks": bomb presses counted from recorded test-core games."""

import os
import tempfile

KIND = "assertion"
WHAT = "on recorded test-core games with scripted actions a tap is 1 press, a hold 1, two taps 2, none 0; with sticky actions, which repeat or drop a tap, the count agrees with the lives the core took for each frame of bomb; the bomb's button is not the shot's, and Gunbird's is a"


def run(smoke):
    from gthrl import envs as genvs

    import bombs
    import games

    core = os.environ.get("FIRST_LOOP_TESTCORE")
    assert core, "FIRST_LOOP_TESTCORE is unset (run.sh sets it)"
    spec = lambda sticky: games.EnvSpec.of(games.TESTCORE, dict(games.SMOKE_PROTOCOL, sticky_prob=sticky, noop_max=0, frameskip=1, maxpool=False), core_path=core)  # noqa: E731
    config = games.game_config(spec(0.0))
    neutral = config.decode(0)[0]
    bomb, shot = (config.encode(neutral, 1 << config.slots.index(s)) for s in (games.BOMB_SLOT, games.SHOT_SLOT))
    assert bombs.button(config) == 1 << 10, "the test core's bomb (l) is bit %#x" % bombs.button(config)  # RETRO_DEVICE_ID_JOYPAD_L
    gunbird = genvs.game_config(games.GUNBIRD)
    assert bombs.button(gunbird) == 1 << 8 and bombs.button(gunbird, "shot") == 1 << 0  # A and B
    for held, want in (([], 0), ([0, 0], 0), ([1], 1), ([1, 1, 0, 1], 2), ([0, 1, 1, 0, 0, 1, 0], 2)):
        assert bombs.presses(held) == want, held

    def play(d, actions, sticky, seed=0):
        """One recorded game of ``actions``, a frame each: whether the bomb was held on each
        frame by what the game did (the test core takes a life for each such frame), and the
        presses counted from the recording."""
        env = games.make_env(spec(sticky), record=games.record_to(d, "scripted", "check_bombs"))
        held = []
        try:
            env.reset(seed=seed)
            lives = games.TESTCORE_LIVES
            for a in actions:
                _, _, terminated, truncated, info = env.step(a)
                held.append(info["ram"]["lives"] < lives)
                lives = info["ram"]["lives"]
                if terminated or truncated:
                    break
        finally:
            env.close()
        game = {"recording": str(env.unwrapped.recordings[-1])}
        bombs.add([game], config)
        return held, game["bomb_presses"]

    both = config.encode(neutral, 1 << config.slots.index(games.BOMB_SLOT) | 1 << config.slots.index(games.SHOT_SLOT))
    with tempfile.TemporaryDirectory() as d:
        for name, actions, want in (("no bomb", [0, shot, 0], 0), ("a tap", [0, bomb, 0], 1), ("a hold", [0, bomb, bomb, 0], 1), ("two taps", [bomb, 0, bomb, 0], 2), ("a tap while shooting", [shot, both, shot], 1)):
            held, got = play(d, actions, 0.0)
            assert got == want and held == [a in (bomb, both) for a in actions], "%s: %d presses, not %d (%s)" % (name, got, want, held)
        stretched = ignored = 0
        for seed in range(20):
            held, got = play(d, [0, bomb, 0, 0, bomb, 0, 0, 0], 0.4, seed)
            assert got == sum(b and not a for a, b in zip([False] + held, held)), (seed, got, held)
            stretched += sum(held) > got  # a tap the sticky action repeated: still one press
            ignored += got < 2  # a tap that never reached the game
    assert stretched and ignored, "no sticky game repeated a press (%d) or dropped one (%d)" % (stretched, ignored)
    return "5 scripted games; 20 sticky games agree with the lives the core took (%d with a repeated press, %d with a dropped one); Gunbird's bomb is a" % (stretched, ignored)

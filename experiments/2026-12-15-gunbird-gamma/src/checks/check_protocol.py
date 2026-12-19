"""Training and every evaluation play under one settings object, plan.md's, on one credit."""

import pickle

import games

KIND = "assertion"
WHAT = "PROTOCOL holds plan.md's values; training's environments and every evaluation's come from the same EnvSpec; Gunbird's get exactly PROTOCOL with one credit, the evaluation's inside ScrollClock with Gunbird's boss byte and scroll words (plan.md's check_clock) and the reader of the boss measures, never StageClock; training's with neither"

PLAN = {"frameskip": 4, "sticky_prob": 0.25, "noop_max": 30, "obs_size": (160, 112), "grayscale": True, "credits": 1, "max_episode_frames": 288_000}
"""plan.md's values by hand: PROTOCOL must hold them."""


def run(smoke):
    from gthrl import distance
    from gthrl import envs as genvs

    import measures

    for k, v in PLAN.items():
        assert games.PROTOCOL[k] == v, (k, games.PROTOCOL[k], v)
    differ = {k for k in games.PROTOCOL if games.PROTOCOL[k] != games.SMOKE_PROTOCOL[k]}
    assert differ == {"obs_size", "max_episode_frames"}, differ
    spec = games.EnvSpec.of(games.GUNBIRD, games.PROTOCOL, data_dir="/data", rom_dir="/roms")
    assert spec.settings == games.PROTOCOL and pickle.loads(pickle.dumps(spec)) == spec
    made, clocks = [], []

    def retro_env(game_id, data_dir, rom_dir, **kw):  # no ROM needed
        made.append(dict(kw, game_id=game_id))
        return "env"

    def stage_clock(env, **kw):
        raise AssertionError("the evaluation uses StageClock")

    real = genvs.retro_env, distance.StageClock, distance.ScrollClock, measures.Watch
    genvs.retro_env, distance.StageClock, distance.ScrollClock = retro_env, stage_clock, lambda env, **kw: clocks.append(kw) or ("clock", env)
    measures.Watch = lambda env, read: ("watch", env, read)
    try:
        assert games.factory(spec)() == "env" and clocks == []
        assert all(games.evaluation_env(spec, record=r) == ("watch", ("clock", "env"), measures.read_gunbird) for r in (None, "r"))
    finally:
        genvs.retro_env, distance.StageClock, distance.ScrollClock, measures.Watch = real
    assert clocks == [{"boss": 0x27D, "ships": 3, "scroll": distance.SCROLLS["gunbird"]}] * 2, clocks
    for m in made:
        assert {k: m[k] for k in games.PROTOCOL} == games.PROTOCOL and m["fire_on_reset"] is False and m["game_id"] == "gunbird", m
    assert [m["record"] for m in made] == [None, None, "r"]
    return "%d settings the same in training and evaluation, one credit, ScrollClock with the boss byte 0x27d" % len(games.PROTOCOL)

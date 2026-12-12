"""plan.md, "Correctness checks": training and evaluation environments come from one
settings object, with one credit."""

import pickle
import types

import games

KIND = "assertion"
WHAT = "PROTOCOL holds plan.md's values; training's vector env and every evaluation job make their environments from the same EnvSpec through games.factory; Gunbird's env gets plan.md's settings with credits=1"


PLAN = {
    "frameskip": 4, "sticky_prob": 0.25, "noop_max": 30, "obs_size": (160, 112), "credits": 1,
    "max_episode_frames": 288_000,
}
"""plan.md, "Game, observation and actions", by hand: PROTOCOL must hold these values."""


def run(smoke):
    import pipeline
    from gthrl import envs as genvs

    for k, v in PLAN.items():
        got = games.PROTOCOL.get(k)
        if (tuple(got) if isinstance(got, (list, tuple)) else got) != v:
            raise AssertionError("PROTOCOL[%r] is %r, plan.md says %r" % (k, got, v))
    if games.PROTOCOL["credits"] != 1 or games.SMOKE_PROTOCOL["credits"] != 1:
        raise AssertionError("credits must be 1")
    diff = {k for k in games.PROTOCOL if games.PROTOCOL[k] != games.SMOKE_PROTOCOL[k]}
    if diff != {"obs_size", "max_episode_frames"}:
        raise AssertionError("the smoke's protocol differs in %s" % sorted(diff))
    spec = games.EnvSpec.of(games.GUNBIRD, games.PROTOCOL, data_dir="/data", rom_dir="/roms")
    if spec.settings != {k: tuple(v) if isinstance(v, (list, tuple)) else v for k, v in games.PROTOCOL.items()}:
        raise AssertionError("the spec's settings aren't PROTOCOL")
    if pickle.loads(pickle.dumps(spec)) != spec:
        raise AssertionError("the spec doesn't survive pickling")
    # An evaluation job carries the run's own spec object.
    ctx = types.SimpleNamespace(scale=pipeline.FULL, spec=spec, mask=(True,) * 144, d={"obs_hwc": [160, 112, 1]}, run_dir=lambda a, s: "/x", path=lambda *p: "/x/probe.npy")
    for kind in ("eval5", "gate", "final", "clip"):
        job = pipeline.make_job(ctx, "impala-stack4", 1, 1_000_000, kind, "id")
        if job["spec"] is not spec:
            raise AssertionError("the %s job has another spec" % kind)
    # Gunbird's env is made with exactly PROTOCOL (no ROM needed: retro_env is intercepted).
    seen = {}

    def fake(game_id, data_dir, rom_dir, **kw):
        seen.update(kw, game_id=game_id)
        return "env"

    real = genvs.retro_env
    genvs.retro_env = fake
    try:
        if games.factory(spec)() != "env" or games.factory(spec)(record="r") != "env":
            raise AssertionError("the factory didn't make the env")
    finally:
        genvs.retro_env = real
    for k, v in games.PROTOCOL.items():
        if seen[k] != (tuple(v) if isinstance(v, (list, tuple)) else v):
            raise AssertionError("retro_env got %s=%r, not %r" % (k, seen[k], v))
    if seen["credits"] != 1 or seen.get("fire_on_reset") is not False:
        raise AssertionError("credits %r, fire_on_reset %r" % (seen["credits"], seen.get("fire_on_reset")))
    return "4 evaluation kinds share the training spec; retro_env got plan.md's %d settings, credits=1" % len(games.PROTOCOL)

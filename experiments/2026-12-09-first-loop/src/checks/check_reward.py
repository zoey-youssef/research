"""plan.md, "Correctness checks": the reward is plan.md's table over the harness's own term
counters."""

import os

from hypothesis import given, settings
from hypothesis import strategies as st

import games

KIND = "Hypothesis"
WHAT = "on random pairs of RAM readings the reward is 1.0 * stages - 1.0 * losses + 0.00001 * points from the harness's term counters; Gunbird's [reward] table is plan.md's; a test-core game's rewards are its weighted terms"


def run(smoke):
    from gtharness import rewards
    from gthrl import envs as genvs

    config = genvs.game_config(games.GUNBIRD)
    reward = games.reward_of(config)  # raises unless the table is plan.md's
    if reward.weights != {"stage_clear": 1.0, "life_loss": -1.0, "score": 0.00001}:
        raise AssertionError("Gunbird's weights are %r" % reward.weights)
    names = list(reward.required_ram)
    ram = st.fixed_dictionaries({n: st.integers(0, 99_999_999 if n == "score" else 9) for n in names})
    n = [0]

    @settings(derandomize=True, max_examples=300 if not smoke else 100, database=None, deadline=None)
    @given(ram, ram)
    def prop(prev, cur):
        want = 1.0 * rewards.stages_cleared(prev, cur) - 1.0 * rewards.lost_a_life(prev, cur) + 0.00001 * rewards.points_gained(prev, cur)
        got = reward(prev, cur)
        assert abs(got - want) <= 1e-12 * max(1.0, abs(want)), (prev, cur, got, want)
        n[0] += 1

    prop()
    out = "%d RAM pairs over %s" % (n[0], ", ".join(names))
    core = os.environ.get("FIRST_LOOP_TESTCORE")
    if core:
        steps = env_rewards(core)
        out += "; %d test-core steps' rewards equal their weighted terms" % steps
    elif not smoke:
        raise AssertionError("FIRST_LOOP_TESTCORE isn't set (run.sh sets it)")
    return out


def env_rewards(core):
    """Plays the test core with random actions; each step's reward must be its terms, weighted."""
    import numpy as np

    spec = games.EnvSpec.of(games.TESTCORE, games.SMOKE_PROTOCOL, core_path=core)
    env = games.make_env(spec)
    w = games.GUNBIRD_WEIGHTS
    rng = np.random.default_rng(0)
    steps = 0
    try:
        env.reset(seed=0)
        for _ in range(300):
            _, r, term, trunc, info = env.step(int(rng.integers(env.action_space.n)))
            want = sum(w[k] * v for k, v in info["reward_terms"].items())
            assert abs(r - want) <= 1e-12, (r, info["reward_terms"])
            steps += 1
            if term or trunc:
                env.reset()
    finally:
        env.close()
    return steps

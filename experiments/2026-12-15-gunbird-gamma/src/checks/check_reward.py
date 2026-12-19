"""From 2026-12-12-reward-sign-smoke. The reward is plan.md's rule, over the harness's own counts,
in the environments the run makes."""

import itertools
import os

from hypothesis import given, settings
from hypothesis import strategies as st

import games

KIND = "table, Hypothesis"
WHAT = "the 8 combinations of a score rise, a lost ship and a stage clear as worked by hand, and +1 for 200 and for 10,000 points; on random pairs of RAM readings the reward is the table's rule over the harness's counts; a test-core game's rewards are the rule's and its weighted terms, with a step that scores and loses a ship; versions that add the terms up or pay by size fail"

TABLE = {
    # (points, a ship lost, a stage cleared): reward
    (0, False, False): 0, (200, False, False): 1, (10_000, False, False): 1,
    (0, False, True): 1, (200, False, True): 2,
    (0, True, False): -1, (200, True, False): -1, (0, True, True): -1, (200, True, True): -1,
}


def table_errors(reward, names):
    """The table's rows ``reward`` gets wrong."""
    before = {"score": 500, "lives": 3, "stage": 1, "playing": 1, "game_over": 0}  # a loss counts only while playing
    assert set(before) == set(names), "the reward reads %s" % sorted(names)
    out = []
    for (points, lost, stage), want in TABLE.items():
        after = dict(before, score=500 + points, lives=3 - lost, stage=1 + stage)
        if reward(before, after) != want:
            out.append((points, lost, stage))
    return out


def rule(rises, lost, stages):
    return -1.0 if lost else float(rises > 0) + stages


def run(smoke):
    from gtharness import rewards
    from gthrl import envs as genvs
    from gthrl.rewards import ScoreRiseReward

    assert {(p > 0, lost, s) for p, lost, s in TABLE} == set(itertools.product([False, True], repeat=3))
    config = genvs.game_config(games.GUNBIRD)
    reward = games.reward_of(config)
    names = list(reward.required_ram)
    assert table_errors(reward, names) == [], table_errors(reward, names)

    class Summed(ScoreRiseReward):
        def terms(self, previous, current):
            t = super().terms(previous, current)
            return {**t, "score_rise": int(t["score"] > 0), "stage_bonus": t["stage_clear"]}

    class BySize(ScoreRiseReward):
        def terms(self, previous, current):
            t = super().terms(previous, current)
            return {**t, "score_rise": t["score_rise"] * t["score"] / 200}

    summed = table_errors(Summed(config, **games.WEIGHTS), names)
    assert summed == [(200, True, False), (0, True, True), (200, True, True)], summed
    by_size = table_errors(BySize(config, **games.WEIGHTS), names)
    assert by_size == [(10_000, False, False)], by_size

    ram = st.fixed_dictionaries({n: st.integers(0, 99_999_999 if n == "score" else 9) for n in names})
    seen = set()
    n = [0]

    @settings(derandomize=True, max_examples=100 if smoke else 300, database=None, deadline=None)
    @given(ram, ram)
    def prop(prev, cur):
        points, lost, stages = rewards.points_gained(prev, cur), rewards.lost_a_life(prev, cur), rewards.stages_cleared(prev, cur)
        assert reward(prev, cur) == rule(points, lost, stages), (prev, cur, reward(prev, cur))
        seen.add((points > 0, bool(lost)))
        n[0] += 1

    prop()
    assert (True, True) in seen, "no example both scored and lost a ship"
    core = os.environ.get("GUNBIRD_GAMMA_TESTCORE")
    assert core, "GUNBIRD_GAMMA_TESTCORE is unset (run.sh sets it)"
    return "%d rows; %d RAM pairs over %s; %s; both planted mistakes found" % (len(TABLE), n[0], ", ".join(names), played(core))


def played(core):
    """Plays the test core through `games.make_env` with random actions."""
    import numpy as np

    env = games.make_env(games.EnvSpec.of(games.TESTCORE, games.SMOKE_PROTOCOL, core_path=core))
    rng = np.random.default_rng(0)
    steps = both = 0
    try:
        env.reset(seed=0)
        for _ in range(600):
            _, r, term, trunc, info = env.step(int(rng.integers(env.action_space.n)))
            t = info["reward_terms"]
            assert r == rule(t["score"], t["life_loss"], t["stage_clear"]), (r, t)
            assert r == sum(games.GUNBIRD_WEIGHTS[k] * v for k, v in t.items()), (r, t)
            both += t["score"] > 0 and t["life_loss"] > 0
            steps += 1
            if term or trunc:
                env.reset()
    finally:
        env.close()
    assert both, "no step both scored and lost a ship"
    return "%d test-core steps, %d of them with a score rise and a lost ship" % (steps, both)

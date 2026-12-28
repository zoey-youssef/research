"""The arms are the plan's 2x2, and nothing else differs between them."""

import dataclasses

KIND = "assertion"
WHAT = "`whole` and `bomb` each differ from `neither` in one setting, `both` in the two, and nothing else knows an arm; the learner's settings, the lengths, the order of the runs and the games are plan.md's; the shake-down is a scaled copy of the full run"


def run(smoke):
    from boss import reward, settings
    from gthrl.ppo import CLEANRL_ATARI_PPO

    A = settings
    assert [f.name for f in dataclasses.fields(A.Arm)] == ["whole", "bomb"] and {k: (a.whole, a.bomb) for k, a in A.ARMS.items()} == {"neither": (False, False), "whole": (True, False), "bomb": (False, True), "both": (True, True)}
    assert reward.weights() == {"scroll": 0.01, "stage": 10.0, "over": -5.0, "lost": -1.0, "scored-steps": 0.1}, reward.weights()
    cfg = dataclasses.asdict(settings.ppo_config(settings.FULL))
    want = {**CLEANRL_ATARI_PPO, "num_steps": 128, "num_minibatches": 4, "learning_rate": 1.25e-4, "gamma": 0.995, "gae_lambda": 0.95, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4}
    assert all(cfg[k] == v for k, v in want.items()), cfg
    f = settings.FULL
    assert (f.num_envs, f.stop_steps, f.schedule_steps, f.critic_steps, f.pull_end, f.late_from, f.window_games) == (16, 2_000_896, 10_000_384, 500_000, 1_500_000, 1_500_000, 20) and f.stop_steps % f.batch == f.schedule_steps % f.batch == 0
    assert f.final_seeds == tuple(range(1000, 1040)) and (f.fixed_levels, f.fixed_each, f.reach_each, A.REACH_PARTS) == ((3, 4, 5, 7), 263, 100, (70, 80, 90)) and A.PULL == 0.5
    assert (f.early_at, f.early_kills_from, f.early_presses_from, f.early_stops) == (1_000_000, 750_000, 900_000, True)
    assert A.runs(f) == [("whole", 1), ("bomb", 1), ("both", 1), ("whole", 2), ("bomb", 2), ("both", 2)] and sum(A.OLD_REACH.values()) == 58
    s = A.SHAKE
    assert A.runs(s) == [("both", 1), ("bomb", 2)] and s.stop_steps % s.batch == 0 and not s.early_stops
    ahead = f.stop_steps / s.stop_steps
    assert all(abs(getattr(f, k) / getattr(s, k) / ahead - 1) < 0.01 for k in ("schedule_steps", "critic_steps", "pull_end", "late_from", "early_at", "early_kills_from", "early_presses_from")) and s.kill_at * s.batch > s.critic_steps
    assert [A.agent_of(p) for p in (1, 2)] == ["C-seed1", "LR-seed1"] == list(A.BOMB_SHIFT) == list(A.STORED) == list(A.LEAST_KILLS)
    return "4 arms, 2 settings; %d settings of the learner" % len(want)

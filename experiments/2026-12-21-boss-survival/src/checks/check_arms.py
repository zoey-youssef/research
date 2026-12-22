"""The two arms of a pair differ in `hold` and in nothing else."""

import dataclasses

from checks import training

KIND = "assertion"
WHAT = "the arms' rewards differ in `hold`'s two terms only; every other setting is one for all runs; the learner's are the gamma run's control but for what plan.md changes"


def run(smoke):
    if training.skips():
        return training.SKIPPED
    from boss import reward, settings
    from gthrl.ppo import CLEANRL_ATARI_PPO

    a, b = (reward.weights(arm) for arm in (settings.CONTROL, settings.CANDIDATE))
    assert {k: b[k] for k in a} == a and {k: v for k, v in b.items() if k not in a} == {"hold:still": 0.01, "hold:rest": 0.01}, (a, b)
    assert a == {"scroll": 0.01, "stage": 10.0, "over": -5.0, "lost": -1.0, "scored-steps": 0.1}, a
    cfg = dataclasses.asdict(settings.ppo_config(settings.FULL))
    want = {**CLEANRL_ATARI_PPO, "num_steps": 128, "num_minibatches": 4, "learning_rate": 1.25e-4, "gamma": 0.995, "gae_lambda": 0.95, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4}
    assert all(cfg[k] == v for k, v in want.items()), cfg
    f = settings.FULL
    assert (f.pairs, f.num_envs, f.total_steps, f.critic_steps, f.pull_end, f.window_games) == (6, 16, 10_000_384, 500_000, 1_500_000, 20) and f.total_steps % f.batch == 0
    assert f.final_seeds == tuple(range(1000, 1100)) and len(settings.games_of(f, "held")) == 60 and settings.PULL == 0.5
    runs = settings.runs(f)
    assert len(runs) == 12 and all(runs[i][1] == runs[i + 1][1] and {runs[i][0], runs[i + 1][0]} == set(settings.ARMS) for i in range(0, 12, 2))
    assert len({settings.agent_of(p) for p in range(1, 7)}) == 6 and [settings.agent_of(p)[0] for p in range(1, 7)] == list("CLCLCL")
    return "5 shared terms, 2 of `hold`; %d settings of the learner" % len(want)

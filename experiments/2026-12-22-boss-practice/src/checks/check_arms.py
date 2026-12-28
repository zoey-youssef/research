"""Each arm differs from `later` in its one setting and in nothing else."""

import dataclasses

KIND = "assertion"
WHAT = "`later+kill` differs from `later` in one weight, `later+pull` in where the pull applies, and nothing else has an arm's name in it; the learner's settings are the gamma run's control but for what plan.md changes; the runs' order, with and without `later+kill`"


def run(smoke):
    from boss import reward, settings
    from gthrl.ppo import CLEANRL_ATARI_PPO

    later, kill, pulled = (settings.ARMS[a] for a in (settings.CONTROL, settings.KILL, settings.PULLED))
    assert dataclasses.replace(kill, reward=later.reward) == later != kill and dataclasses.replace(pulled, pull=later.pull) == later != pulled
    assert [f.name for f in dataclasses.fields(settings.Arm)] == ["reward", "pull"] and (later.pull, pulled.pull) == (settings.WAY, settings.STAGE)
    a, b = reward.weights(settings.CONTROL), reward.weights(settings.KILL)
    assert a == {"scroll": 0.01, "stage": 10.0, "over": -5.0, "lost": -1.0, "scored-steps": 0.1} == reward.weights(settings.PULLED) and b == {**a, "unkilled": -10.0}, (a, b)
    cfg = dataclasses.asdict(settings.ppo_config(settings.FULL))
    want = {**CLEANRL_ATARI_PPO, "num_steps": 128, "num_minibatches": 4, "learning_rate": 1.25e-4, "gamma": 0.995, "gae_lambda": 0.95, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4}
    assert all(cfg[k] == v for k, v in want.items()), cfg
    f = settings.FULL
    assert (f.num_envs, f.stop_steps, f.schedule_steps, f.critic_steps, f.pull_end, f.late_from, f.window_games) == (16, 2_000_896, 10_000_384, 500_000, 1_500_000, 1_500_000, 20) and f.stop_steps % f.batch == f.schedule_steps % f.batch == 0
    assert f.final_seeds == tuple(range(1000, 1040)) and (f.fixed_levels, f.fixed_each, f.window_each) == ((3, 4, 5, 7), 263, 100) and settings.PULL == 0.5
    order = [("later", 1), ("later+kill", 1), ("later+pull", 1), ("later+pull", 2), ("later", 2), ("later+kill", 2)]
    assert settings.runs(f) == order and settings.runs(f, ["later+kill"]) == [r for r in order if r[0] != "later+kill"]
    s = settings.SHAKE
    assert settings.runs(s) == [("later+kill", 1), ("later+pull", 1)] and settings.runs(s, ["later+kill"]) == [("later", 1), ("later+pull", 1)] and s.stop_steps % s.batch == 0
    ahead = f.stop_steps / s.stop_steps
    assert all(abs(getattr(f, k) / getattr(s, k) / ahead - 1) < 0.01 for k in ("schedule_steps", "critic_steps", "pull_end", "late_from")) and s.kill_at * s.batch > s.critic_steps
    assert [settings.agent_of(p) for p in (1, 2)] == ["C-seed1", "LR-seed1"] and settings.REFERENCES == ["unchanged-C-seed1", "unchanged-LR-seed1"]
    return "3 arms, 2 settings; %d settings of the learner" % len(want)

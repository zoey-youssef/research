"""The full run is plan.md's, and the shake-down is a short piece of it."""

import dataclasses

KIND = "assertion"
WHAT = "the learner's settings, the lengths, the snapshots on the way, the runs and the games are plan.md's; the shake-down goes on from the same checkpoints with the same settings"


def run(smoke):
    from boss import report, reward, settings
    from gthrl.ppo import CLEANRL_ATARI_PPO

    A = settings
    assert reward.weights() == {"scroll": 0.01, "stage": 10.0, "over": -5.0, "lost": -1.0, "scored-steps": 0.1}, reward.weights()
    cfg = dataclasses.asdict(settings.ppo_config(settings.FULL))
    want = {**CLEANRL_ATARI_PPO, "num_steps": 128, "num_minibatches": 4, "learning_rate": 1.25e-4, "gamma": 0.995, "gae_lambda": 0.95, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4}
    assert all(cfg[k] == v for k, v in want.items()), cfg
    f, s = A.FULL, A.SHAKE
    assert (f.num_envs, f.stop_steps, f.schedule_steps, f.hold_from, f.critic_steps, f.pull_end) == (16, 6_000_640, 10_000_384, 2_000_896, 500_000, 1_500_000)
    assert f.stop_steps - f.batch < 6_000_000 <= f.stop_steps and all(x % f.batch == 0 for x in (f.stop_steps, f.schedule_steps, f.hold_from, s.stop_steps))
    assert f.marks == (("3M", 3_000_000), ("4M", 4_000_000), ("5M", 5_000_000)) and [-(-at // f.batch) * f.batch for _, at in f.marks] == [3_000_320, 4_001_792, 5_001_216]
    assert f.final_seeds == tuple(range(1000, 1040)) and (f.fixed_levels, f.fixed_each, f.reach_each, A.REACH_PARTS) == ((3, 4, 5, 7), 263, 100, (70, 80, 90))
    assert A.runs(f) == A.runs(s) == [("whole", 1), ("whole", 2)] and [A.run_name(*r) for r in A.runs(f)] == list(A.STORED) == list(A.KNOWN_REACH) and A.ARMS["whole"] == A.Arm(True, False)
    free = ("stop_steps", "marks", "final_seeds", "checkpoint_every", "kill_at")
    assert all(getattr(f, x.name) == getattr(s, x.name) for x in dataclasses.fields(f) if x.name not in free)
    kill = s.kill_at * s.batch
    assert s.stop_steps == s.hold_from + 120 * s.batch and s.marks[1][1] < kill < s.marks[2][1] and s.kill_at % s.checkpoint_every and [m for m, _ in s.marks] == [m for m, _ in f.marks]
    assert [A.agent_of(p) for p in (1, 2)] == ["C-seed1", "LR-seed1"] == list(A.LEAST_KILLS) == list(A.LEAST_REACH) == list(A.START_REACH)
    spans = report.spans(f)
    assert len(spans) == 12 and spans[0] == (0, 500_000) and spans[4] == (2_000_000, 2_500_000) and spans[-1] == (5_500_000, f.stop_steps)
    return "%d settings of the learner; 3 snapshots on the way; 12 spans" % len(want)

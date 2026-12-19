"""The 18 runs differ only in seed and in their arm's settings (plan.md, the table at the top), and everything
else is the 2x2's `stack-kick` apart from the plan's changes."""

import dataclasses
import importlib.util
import os

KIND = "assertion"
WHAT = "the settings every trainer builds (PPO, schedule, phase 1, environments, evaluations, kickstart) equal the 2x2's stack-kick, read from its own frozen code, except the changes plan.md names for every arm, and differ between the arms only in gamma, lambda, the rollout with its minibatches and value clipping; an altered arm is found"

ARMS = {  # plan.md's table by hand: gamma, lambda, steps, minibatches, value clipping
    "C": (0.995, 0.95, 128, 4, True), "L": (0.995, 0.99, 128, 4, True), "R": (0.995, 0.95, 512, 16, True),
    "LR": (0.995, 0.99, 512, 16, True), "GLR": (0.999, 0.99, 512, 16, True), "V": (0.995, 0.95, 128, 4, False),
}
KEYS = ("ppo.gamma", "ppo.gae_lambda", "ppo.num_steps", "ppo.num_minibatches", "ppo.clip_vloss")


def built(settings, scale, arm):
    out = {"ppo." + k: v for k, v in dataclasses.asdict(settings.ppo_config(scale, arm)).items()}
    out.update({"kick." + k: v for k, v in settings.KICK.items()}, schedule=scale.schedule_steps, envs=scale.num_envs, groups=scale.env_groups, phase1=scale.pretraining(scale.pretrain_steps), fade_end=scale.fade_end)
    out.update({"at %d" % b: [(k, settings.seeds_of(scale, k)) for k in kinds] for b, kinds in settings.snapshots(scale, arm).items()})
    return out


def differing(a, b):
    return {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}


def run(smoke):
    import games
    import settings

    full = settings.FULL
    arms = {a: built(settings, full, a) for a in settings.ARMS}
    assert {a: tuple(v[k] for k in KEYS) for a, v in arms.items()} == ARMS, arms
    for a, v in arms.items():
        assert differing(arms["C"], v) <= set(KEYS), (a, differing(arms["C"], v))
        assert v["ppo.num_steps"] * 16 // v["ppo.num_minibatches"] == 512, a
    assert differing(arms["C"], dict(arms["V"], **{"ppo.ent_coef": 0.02})) - set(KEYS) == {"ppo.ent_coef"}, "an altered arm wasn't found"

    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "..", "..", "2026-12-12-gunbird-2x2", "src", "settings.py")
    spec = importlib.util.spec_from_file_location("settings_2x2", path)
    old = importlib.util.module_from_spec(spec)
    import sys

    sys.modules["settings_2x2"] = old  # dataclasses look their module up
    spec.loader.exec_module(old)
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    was = PPOConfig(**{**CLEANRL_ATARI_PPO, "gamma": old.ppo_config.__globals__["KICK"] and 0.995, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4})
    assert dataclasses.asdict(was) == dataclasses.asdict(settings.ppo_config(full, "C")), "the control's PPO isn't the 2x2's"
    assert old.KICK == settings.KICK and (old.FULL.num_envs, old.FULL.env_groups, old.FULL.pretrain_steps, old.FULL.fade_end) == (full.num_envs, full.env_groups, full.pretrain_steps, full.fade_end)
    assert old.FULL.pretraining(500_000)[1:] == full.pretraining(500_000) == (499_712, 1952), full.pretraining(500_000)
    assert (old.FULL.eval_seeds, old.FULL.imitation_seeds, old.FULL.final_seeds, old.FULL.clip_seed) == (full.eval_seeds, full.imitation_seeds, full.final_seeds, full.clip_seed)
    assert (old.FULL.imitation_batch, old.FULL.imitation_length, old.FULL.imitation_save_every) == (full.imitation_batch, full.imitation_length, full.imitation_save_every)
    path = os.path.join(os.path.dirname(path), "games.py")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    block = text[text.index("PROTOCOL = dict(") : text.index("\n)\n", text.index("PROTOCOL = dict(")) + 3]
    scope = {}
    exec(block, scope)  # noqa: S102  the frozen archive's own settings
    assert scope["PROTOCOL"] == games.PROTOCOL, "the environments aren't the 2x2's"
    snaps = settings.snapshots(full, "C")
    assert list(snaps) == [n * 1_000_000 for n in range(1, 21)] and snaps[10_000_000] == ("final", "clip") and snaps[20_000_000] == ("record", "final"), snaps
    assert settings.snapshots(full, "P995") == {500_000: ("imitation",)} and full.clip_seed not in full.final_seeds
    for a in settings.ARMS:
        assert full.schedule_steps % full.batch(a) == 0 and 0 <= full.schedule_steps - full.stop_steps < full.longest, a
        assert settings.checkpoint_every(full, a) * full.batch(a) == 204_800, a
    assert {settings.phase1_of(a) for a in ("C", "L", "R", "LR", "V")} == {"P995"} and settings.phase1_of("GLR") == "P999"
    assert (settings.BUDGET_MIN, settings.SHAKEDOWN_MIN, settings.GPU_STOP_GB, full.seeds) == (4860, 4380, 8.5, (1, 2, 3))
    return "%d settings an arm, the five named ones differ; the control is the 2x2's stack-kick with the plan's changes; an altered arm found" % len(arms["C"])

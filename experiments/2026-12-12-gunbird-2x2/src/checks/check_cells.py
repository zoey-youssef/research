"""The four cells differ only where plan.md's first table says."""

import dataclasses

KIND = "assertion"
WHAT = "the settings every trainer builds (network, PPO, schedule, environments, evaluations) are equal across the four cells except the encoder's input, the recurrent core, the kickstart and lstm-kick's longer phase 1, and equal plan.md's values; an altered cell is found"


def built(settings, scale, cell):
    """Everything a run of ``cell`` is made from, flat."""
    import model

    c = settings.CELLS[cell]
    out = {"ppo." + k: v for k, v in dataclasses.asdict(settings.ppo_config(scale, c["network"])).items()}
    out.update({"network." + k: v for k, v in model.NETWORKS[c["network"]].items()})
    out.update(kick=c["kick"], schedule=scale.schedule_steps, end=scale.total, envs=scale.num_envs)
    if c["kick"]:
        out.update({"phase 1 " + k: v for k, v in settings.phase1_length(scale, settings.ppo_config(scale, c["network"]), cell).items()})
    out.update({"evaluations at %d" % b: [(k, settings.seeds_of(scale, k)) for k in kinds] for b, kinds in settings.snapshots(scale, cell).items()})
    return out


def differing(a, b):
    return {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}


def run(smoke):
    import settings

    full = settings.FULL
    cells = {c: built(settings, full, c) for c in settings.CELLS}
    history = {"ppo.frame_stack", "network.frame_stack", "network.recurrent"}
    length = {"phase 1 steps", "phase 1 learning_rate"}
    kick = {"kick", "evaluations at 500000"} | length
    long = {"evaluations at 1000000", "evaluations at 1500000"}  # its phase 1 is still going at 1M
    for a, b, want in (("stack", "lstm", history), ("stack-kick", "lstm-kick", history | length | long | {"evaluations at 500000"}), ("stack", "stack-kick", kick), ("lstm", "lstm-kick", {"kick"} | length | long)):
        assert differing(cells[a], cells[b]) == want, (a, b, differing(cells[a], cells[b]))
    plan = {
        "ppo.num_steps": 128, "ppo.num_minibatches": 4, "ppo.update_epochs": 4, "ppo.learning_rate": 2.5e-4, "ppo.gamma": 0.995, "ppo.gae_lambda": 0.95, "ppo.clip_coef": 0.1, "ppo.ent_coef": 0.01,
        "ppo.life_loss_ends_episode": False, "ppo.reward_clip": None, "network.encoder": "impala", "envs": 16, "schedule": 25_000_000,
    }
    for c, got in cells.items():
        assert {k: got[k] for k in plan} == plan, (c, {k: got[k] for k in plan})
        assert (got["network.frame_stack"], got["network.recurrent"]) == ((4, None) if c.startswith("stack") else (1, 256)), c
    k = settings.KICK
    assert (k["drop_before_loss"], k["batch_size"], k["sequence_length"], k["weight"], k["temperature"], full.pretrain_steps, full.long_pretrain_steps, full.fade_end) == (30, 256, 64, 0.5, 1.0, 500_000, 1_500_000, 2_500_000)
    assert settings.BARS == {"commit_gb": 25.0, "gpu_gb": 8.5, "combined_speed": 1.15} and settings.BUDGET_MIN == 5760
    assert full.final_seeds == tuple(range(1000, 1100)) and full.eval_seeds == tuple(range(1000, 1010)) and full.imitation_seeds == tuple(range(1000, 1030)) and full.clip_seed == 7 not in full.final_seeds
    assert settings.two_at_once(25.0, 8.5, 1.15) == [] and settings.two_at_once(25.0, None, 1.15) == []
    assert [len(settings.two_at_once(*x)) for x in ((25.1, 8.5, 1.15), (25.0, 8.6, 1.15), (25.0, 8.5, 1.14), (26, 9, 1))] == [1, 1, 1, 3]
    altered = dict(cells["lstm"], **{"ppo.ent_coef": 0.02})
    assert differing(cells["stack"], altered) != history, "an altered cell wasn't found"
    return "%d settings a cell, 4 comparisons, %d of plan.md's values; an altered one found" % (len(cells["stack"]), len(plan))

"""Which steps are pulled toward the starting agent in each arm, and that a pull of 0 leaves no trace of the arm."""

import numpy as np

from scoring import game as G

KIND = "hand-worked, identity"
WHAT = "`later` and `later+kill` pull the steps of stage 1 while the stage moves without a boss, `later+pull` every step in play there; none is pulled in stage 2 or out of play; with the pull at 0 two learners that would pull opposite steps stay the same bit for bit, and at 0.5 they don't"

CASES = (  # the row's fields, whether the stage moved, pulled on the way, pulled on the whole stage
    ({}, True, 1, 1), ({}, False, 0, 1), ({"boss": 1}, True, 0, 1), ({"boss": 1}, False, 0, 1), ({"stage": 1}, True, 0, 0), ({"stage": 1, "boss": 1}, False, 0, 0), ({"playing": 0}, True, 0, 0), ({"playing": 0, "boss": 1}, False, 0, 0),
)


def whole_games(arm):
    """`info["pull"]` over whole games against the game's own memory: {(stage from 0, pulled): steps}."""
    from boss import env, reward, settings

    e = env.make_training(env.Spec.of("toy", settings.TOY_PROTOCOL), arm, None)
    names, first = G.TOY.columns, None
    seen = {(s, p): 0 for s in (0, 1) for p in (0, 1)}
    try:
        e.reset(seed=0)
        first = dict(zip(names, e.row()))
        for fields, moved, way, stage in CASES:
            e.counter.row = {**first, **fields}
            assert e.pulled(moved) == (stage if arm == settings.PULLED else way), (arm, fields, moved)
        core = e.unwrapped._core
        for seed in range(12):
            rng = np.random.default_rng(seed)
            _, info = e.reset(seed=seed)
            assert info["pull"] == 1 and info["reward_terms"] == {}
            over, total, terms, was = False, 0.0, {}, core["scroll"]
            while not over:
                core["lives"] = max(core["lives"], 2) if rng.random() < 0.95 else core["lives"]  # far enough to see stage 2
                _, r, over, cut, info = e.step(int(rng.integers(8)) | 1)
                over, total = over or cut, total + r
                terms = {k: terms.get(k, 0) + v for k, v in info["reward_terms"].items()}
                want = int(core["stage"] == 0 and core["playing"] == 1 and (arm == settings.PULLED or bool(not core["boss"] and core["scroll"] != was)))
                assert info["pull"] == want, (arm, core["stage"], core["boss"], info["pull"])
                seen[min(1, core["stage"]), want] += 1
                was = core["scroll"]
            assert np.isclose(total, reward.pay(reward.weights(arm), terms)) and terms["late"] == 0
    finally:
        e.close()
    assert seen[0, 1] > 100 and seen[1, 0] > 100 and seen[1, 1] == 0, seen
    return seen


def without_a_trace():
    import torch
    from boss import device, model, settings

    batch, out = device.ENVS * device.STEPS, {}
    for pull in (0.0, settings.PULL):
        for flip in (False, True):
            tr = device.make(torch.device("cpu"), 5, lambda row: None, pull=pull, flip=flip)
            tr.train(until_step=4 * batch)
            out[pull, flip] = model.digest(tr.policy.state_dict())
    assert out[0.0, False] == out[0.0, True] and out[settings.PULL, False] != out[settings.PULL, True]


def run(smoke):
    from boss import settings

    seen = {arm: whole_games(arm) for arm in settings.ARMS}
    way, whole = seen[settings.CONTROL][0, 1], seen[settings.PULLED][0, 1]
    assert seen[settings.CONTROL] == seen[settings.KILL] and whole > way
    without_a_trace()
    return "of the same 12 games' steps in stage 1 %d are pulled on the way and %d on the whole stage; none of %d in stage 2" % (way, whole, seen[settings.PULLED][1, 0])

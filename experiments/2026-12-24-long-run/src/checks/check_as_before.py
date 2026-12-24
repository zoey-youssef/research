"""With every change switched off, the program is 2026-12-24-boss-longer's."""

import importlib.util
import os
import sys
import tempfile

import numpy as np

KIND = "identity"
WHAT = "without the schedules the learner has the weights of boss-longer's learner after 8 iterations, bit for bit; under its rules for the bosses the practice games, their pay and the pull's steps are its own, step by step; the settings that aren't meant to change haven't; the test games start from the same places with the same seeds"

OLD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "2026-12-24-boss-longer", "src"))


def old(name):
    """A module of boss-longer's `boss`, under another name. What it takes from `hold` and `scoring` is a copy here."""
    if "old_boss" not in sys.modules:
        spec = importlib.util.spec_from_file_location("old_boss", os.path.join(OLD, "boss", "__init__.py"), submodule_search_locations=[os.path.join(OLD, "boss")])
        sys.modules["old_boss"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules["old_boss"])
    return importlib.import_module("old_boss." + name)


COPIES = ("cut.py", "form.py", "progress.py")
"""What of `boss` is a plain copy, beside all of `hold` and `scoring`."""
ADDED = ("model.py", "tasks.py")
"""What has functions beside boss-longer's, all of which are as they were."""


def copies():
    here, n = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), 0
    for folder in ("hold", "scoring", "boss"):
        for f in sorted(os.listdir(os.path.join(OLD, folder))):
            if f.endswith(".py") and (folder != "boss" or f in COPIES):
                a, b = (open(os.path.join(x, folder, f), encoding="utf-8").read() for x in (here, OLD))
                assert a == b, "%s/%s isn't boss-longer's" % (folder, f)
                n += 1
            elif folder == "boss" and f in ADDED:
                a, b = (open(os.path.join(x, folder, f), encoding="utf-8").read() for x in (here, OLD))
                gone = [part for part in b.strip().split("\n\n\n") if part.strip() not in a]
                assert not gone, "%s/%s changed: %s" % (folder, f, gone)
                n += 1
    return n


def learners():
    import torch
    from boss import device, model

    out, was = [], old("settings")
    for module in (None, old("learner")):
        tr = device.make(torch.device("cpu"), 6, lambda row: None, plain=True, cfg=was.ppo_config(was.FULL), **({} if module is None else {"learner": module}))
        tr.train(until_step=8 * device.ENVS * device.STEPS)
        out.append(model.digest(tr.policy.state_dict()))
    assert out[0] == out[1], out
    now = device.make(torch.device("cpu"), 6, lambda row: None)
    now.train(until_step=8 * device.ENVS * device.STEPS)
    assert model.digest(now.policy.state_dict()) != out[0]


def games():
    from boss import env, pay, progress, settings, smoke, starts

    was, steps, differ = old("env"), 0, 0
    with tempfile.TemporaryDirectory() as d:
        points, path = smoke.make_starts(d), os.path.join(d, "level.json")
        window = starts.Windows(points, 3)
        window.release()
        late, spec = (points.folder, path), env.Spec.of("toy", settings.TOY_PROTOCOL)
        progress.write_json(path, window.state())
        three = [env.make_training(spec, late, pay.BEFORE), was.make_training(was.Spec.of("toy", settings.TOY_PROTOCOL), late), env.make_training(spec, late)]
        try:
            for seed in range(40):
                rng, over = np.random.default_rng(seed), False
                a, b, c = (e.reset(seed=seed) for e in three)
                assert np.array_equal(a[0], b[0]) and a[1]["pull"] == b[1]["pull"]
                while not over:
                    action = int(rng.integers(8)) | 1
                    a, b, c = (e.step(action) for e in three)
                    x, y = a[4]["reward_terms"], b[4]["reward_terms"]
                    assert np.array_equal(a[0], b[0]) and a[1:4] == b[1:4] and a[4]["pull"] == b[4]["pull"] and {k: x[k] for k in y} == y, (x, y)
                    assert np.array_equal(a[0], c[0]) and a[2:4] == c[2:4]  # the new rules change the pay alone
                    over, steps, differ = a[2] or a[3], steps + 1, differ + (a[1] != c[1])
        finally:
            for e in three:
                e.close()
    assert differ > 0
    return steps, differ


def same_settings():
    from boss import reward
    from boss import settings as new

    was = old("settings")
    names = ("GAE_LAMBDA", "REWARD", "REWARD_SCALE", "PULL", "PROTOCOL", "STARTS_SHA256", "FORM_SHA256", "WINDOW_NEAR_S", "WINDOW_FAR_S", "WINDOW_STEP_S", "START_EVERY_S", "BEFORE_BOSS_S", "HELD_OUT", "KILLS_TO_MOVE", "REACH_PARTS", "BOMB_DEAD", "SHIP_DEAD")
    for name in names:
        assert getattr(new, name) == getattr(was, name), name
    (one, two), (first, second) = was.AGENTS.items(), new.AGENTS.items()
    assert one == first and two[0] != second[0] == "GLR-seed3", "only the second starting agent is another one (plan.md, \"The starting agents\")"
    fields = ("num_envs", "env_groups", "num_steps", "num_minibatches", "window_games", "fixed_levels", "fixed_each", "reach_each")
    assert all(getattr(new.FULL, f) == getattr(was.FULL, f) for f in fields)
    a, b = vars(new.ppo_config(new.FULL)), vars(was.ppo_config(was.FULL))
    changed = {k for k in a if a[k] != b[k]}
    assert changed <= {"learning_rate", "ent_coef", "gamma", "clip_vloss"} and reward.weights() == old("reward").weights(), changed
    return len(names) + len(fields) + len(a) - len(changed), sorted(changed)


def places():
    from boss import games as G
    from boss import settings
    from checks.check_starts import manifest

    with tempfile.TemporaryDirectory() as d:
        s = manifest(d, (60, 100, 80, 110))
        new, was = ([m.places(s, f, kind) for kind in (G.FIXED, G.REACH)] for m, f in ((G, settings.FULL), (old("games"), old("settings").FULL)))
    assert new == was and [len(x) for x in new] == [1052, 300]
    return sum(map(len, new))


def run(smoke):
    n = copies()
    learners()
    return "%d copied files; 8 iterations; 40 practice games, %d steps, of which the new rules pay %d otherwise; %d settings, and %s changed; %d places" % (n, *games(), *same_settings(), places())

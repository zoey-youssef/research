"""Without a hold, the program is 2026-12-23-boss-coupling's, whose two `whole` runs go on here."""

import importlib.util
import os
import sys
import tempfile

import numpy as np

KIND = "identity"
WHAT = "without a hold the learner has the weights of boss-coupling's learner after 8 iterations, bit for bit; its practice games, their pay and the pull's steps are the same step by step, and the windows move alike; the settings that both have are the same; the test games start from the same places with the same seeds"

OLD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "2026-12-23-boss-coupling", "src"))


def old(name):
    """A module of boss-coupling's `boss`, under another name. What it takes from `hold` and `scoring` is a copy here."""
    if "old_boss" not in sys.modules:
        spec = importlib.util.spec_from_file_location("old_boss", os.path.join(OLD, "boss", "__init__.py"), submodule_search_locations=[os.path.join(OLD, "boss")])
        sys.modules["old_boss"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules["old_boss"])
    return importlib.import_module("old_boss." + name)


CHANGED = ("__init__.py", "context.py", "device.py", "games.py", "learner.py", "report.py", "rules.py", "scheduler.py", "settings.py", "smoke.py", "stage.py", "trainer.py", "control.py", "tail.py", "truth.py")
"""What of `boss` isn't a plain copy. The rest is the old code byte for byte: the games, the reward, the starts, the measures, the network."""


def copies():
    here, n = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), 0
    for folder in ("hold", "scoring", "boss"):
        for f in sorted(os.listdir(os.path.join(here, folder))):
            if f.endswith(".py") and not (folder == "boss" and f in CHANGED):
                a, b = (open(os.path.join(x, folder, f), encoding="utf-8").read() for x in (here, OLD))
                assert a == b, "%s/%s isn't boss-coupling's" % (folder, f)
                n += 1
    return n


def learners():
    import torch
    from boss import device, model

    out = []
    for module in (None, old("learner")):
        tr = device.make(torch.device("cpu"), 6, lambda row: None, **({} if module is None else {"learner": module}))
        tr.train(until_step=8 * device.ENVS * device.STEPS)
        out.append(model.digest(tr.policy.state_dict()))
    assert out[0] == out[1], out
    changed = device.make(torch.device("cpu"), 6, lambda row: None, bomb=device.BOMB)
    changed.train(until_step=8 * device.ENVS * device.STEPS)
    assert model.digest(changed.policy.state_dict()) != out[0]


def games():
    from boss import env, progress, settings, smoke, starts

    was, steps = old("env"), 0
    with tempfile.TemporaryDirectory() as d:
        points, path = smoke.make_starts(d), os.path.join(d, "level.json")
        windows = [starts.Windows(points, 3), old("starts").Windows(points, 3)]
        for w in windows:
            w.release()
        late, spec = (points.folder, path), env.Spec.of("toy", settings.TOY_PROTOCOL)
        progress.write_json(path, windows[0].state())
        two = [env.make_training(spec, late), was.make_training(was.Spec.of("toy", settings.TOY_PROTOCOL), late)]
        try:
            for seed in range(25):
                rng, over, terms = np.random.default_rng(seed), False, ({}, {})
                a, b = (e.reset(seed=seed) for e in two)
                assert np.array_equal(a[0], b[0]) and a[1]["pull"] == b[1]["pull"]
                while not over:
                    action = int(rng.integers(8)) | 1
                    a, b = (e.step(action) for e in two)
                    x, y = a[4]["reward_terms"], b[4]["reward_terms"]
                    assert np.array_equal(a[0], b[0]) and a[1:4] == b[1:4] and a[4]["pull"] == b[4]["pull"] and x == y, (x, y)
                    for t, now in zip(terms, (x, y)):
                        t.update({k: t.get(k, 0) + v for k, v in now.items()})
                    over, steps = a[2] or a[3], steps + 1
                for w, t in zip(windows, terms):
                    w.add(t)
                assert windows[0].state() == windows[1].state()
                progress.write_json(path, windows[0].state())
        finally:
            for e in two:
                e.close()
    assert windows[0].state()["moves"] > 0
    return steps


def same_settings():
    from boss import settings as new

    was = old("settings")
    for name in ("GAMMA", "GAE_LAMBDA", "LEARNING_RATE", "REWARD_SCALE", "PULL", "PROTOCOL", "AGENTS", "STARTS_SHA256", "WINDOW_NEAR_S", "WINDOW_FAR_S", "WINDOW_STEP_S", "KILLS_TO_MOVE", "TOGETHER"):
        assert getattr(new, name) == getattr(was, name), name
    fields = ("num_envs", "env_groups", "num_steps", "num_minibatches", "schedule_steps", "critic_steps", "pull_end", "window_games", "final_seeds", "fixed_levels", "fixed_each", "reach_each")
    assert all(getattr(new.FULL, f) == getattr(was.FULL, f) for f in fields) and new.ppo_config(new.FULL) == was.ppo_config(was.FULL)
    assert vars(was.ARMS["whole"]) == vars(new.ARMS["whole"]) and was.REWARD == new.REWARD and was.LEAST_KILLS == new.LEAST_KILLS and was.REACH_PARTS == new.REACH_PARTS
    assert was.FULL.stop_steps == new.FULL.hold_from == new.SHAKE.hold_from
    from boss import reward

    assert reward.weights() == old("reward").weights()
    return len(fields) + 15


def places():
    from boss import games as G
    from boss import settings
    from checks.check_starts import manifest

    with tempfile.TemporaryDirectory() as d:
        s = manifest(d, (60, 100, 80, 110))
        new, was = ([m.places(s, settings.FULL, kind) for kind in (G.FIXED, G.REACH)] for m in (G, old("games")))
    assert new == was and [len(x) for x in new] == [1052, 300]
    return sum(map(len, new))


def run(smoke):
    n = copies()
    learners()
    return "%d copied files; 8 iterations; 25 practice games, %d steps; %d settings; %d places" % (n, games(), same_settings(), places())

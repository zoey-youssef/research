"""The control's settings, run by the code in the folder given: `beside.py <a src folder> <a spec, JSON> <out.json> [train]`. `boss.look` and check_control run it over this experiment's src and over
power-habit's, and compare. It uses only what both have, and what this experiment adds is left out by the comparison, not here."""

import hashlib
import json
import os
import sys

WALL = ("sps", "wall_s", "rollout_s", "update_s", "turn_wait_s", "seconds", "_s", "gpu", "timing")


def play(spec, arm, seeds, most, env, np):
    """[per game: a hash of all pictures and pay, the pay, the counts, how long] of random buttons."""
    e, can, out = env.make_training(spec, arm), np.flatnonzero(env.allowed(spec)), []
    try:
        for seed in seeds:
            for again in (False, True):
                rng, h, paid, counts, n, over = np.random.default_rng([seed, again]), hashlib.sha256(), [], {}, 0, False
                obs, _ = e.reset(seed=None if again else seed)
                while n < most and not over:
                    h.update(np.asarray(obs).tobytes())
                    obs, r, terminated, truncated, info = e.step(int(rng.choice(can)))
                    paid.append(float(r))
                    n, over = n + 1, terminated or truncated
                    for k, v in info["reward_terms"].items():
                        counts[k] = counts.get(k, 0) + v
                h.update(json.dumps(paid).encode())
                out.append({"hash": h.hexdigest(), "paid": sum(paid), "counts": counts, "decisions": n, "over": bool(over)})
    finally:
        e.close()
    return out


def train(spec, arm, iterations, env, settings):
    """A short training on the CPU, as `boss.trainer` sets it up: its log, without the clock's, and a hash of the weights."""
    import torch
    from boss import course, learner, model

    from gthrun import entry

    torch.set_num_threads(1)
    sc, a, rows = settings.SMOKE, settings.ARMS[arm], []
    entry.seed_all(1)
    policy = model.make_policy((*spec.settings["obs_size"], 3), env.allowed(spec), spec.game)
    entry.seed_all(1)
    line = (settings.RATE, settings.RATE_THEN, sc.check)
    rates = lambda f: (course.value(f, line, [], "lr"), settings.ENTROPY)  # noqa: E731
    envs = env.training_groups(spec, sc, arm)
    try:
        tr = learner.Learner(
            envs, policy, settings.ppo_config(sc, a), every=a.every, rates=rates, bomb=env.holds(spec, settings.BOMB_SLOT), at_once=sc.part, norms_every=sc.norms_every, device=torch.device("cpu"), game_of_env=[0] * sc.num_envs,
            total_steps=settings.CEILING, seed=1, log=rows.append, conv_tf32=False, encoder_kernels=settings.kernels("cpu"),
        )
        tr.train(until_step=iterations * sc.batch(a))
    finally:
        envs.close()
    plain = lambda x: {str(k): plain(v) for k, v in x.items() if not any(str(k).endswith(w) for w in WALL)} if isinstance(x, dict) else [plain(v) for v in x] if isinstance(x, (list, tuple)) else x.item() if hasattr(x, "item") else x  # noqa: E731
    return {"rows": plain(rows), "weights": model.digest(policy.state_dict())}


def stored(files, steps, game, reward, pay):
    """[per credit of the stored tables: how many steps, a hash of what every step counts for the reward, what it pays]."""
    out, weight = [], reward.weights()
    for f in files:
        table = steps.Table.load(f)
        for c in steps.credits(table, game.ships):
            counter, h, paid = reward.Counter(game, pay.BEFORE), hashlib.sha256(), 0.0
            counter.begin(table.rows[c.first].tolist(), 0)
            for row, frames in zip(table.rows[c.first + 1 : c.last + 1].tolist(), table.frames[c.first + 1 : c.last + 1].tolist()):
                count = counter.step(row, 0, frames)
                h.update(json.dumps([count[k] for k in sorted(weight)]).encode())
                paid += reward.pay(weight, count)
            out.append([c.last - c.first, h.hexdigest(), paid])
    return out


def main(src, spec, out, *what):
    sys.path[:0] = [src, os.path.normpath(os.path.join(src, "..", "..", "..", "lib"))]
    import numpy as np
    from boss import env, settings

    d = json.loads(spec)
    if "stored" in what:
        from boss import pay, reward
        from scoring import game, steps

        found = stored(d["files"], steps, game.GUNBIRD, reward, pay)
    else:
        seeds, most, iterations = d.pop("seeds"), d.pop("most"), d.pop("iterations", 0)
        s = env.Spec.of(d["game"], settings.TOY_PROTOCOL if d["game"].startswith("toy") else settings.PROTOCOL, d.get("data_dir"), d.get("rom_dir"))
        found = {arm: {"games": play(s, arm, seeds, most, env, np)} for arm in ("four", "two")}
        if "train" in what:
            for arm, x in found.items():
                x["training"] = train(s, arm, iterations, env, settings)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(found, f)


if __name__ == "__main__":
    main(*sys.argv[1:])

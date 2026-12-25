"""Plays the long run's full games again from their seeds, so that a table with one row per step is there (plan.md, "Method"): its files keep totals only. The settings, the sampling and the
network are 2026-12-24-long-run's. Each game must give the distance, score, length, frames and return that the long run stored. One file per game, so a second call goes on."""

from __future__ import annotations

import glob
import json
import os
import time

import numpy as np

from boss import pay
from scoring import game as G
from scoring import steps

import pays

PROTOCOL = dict(frameskip=4, maxpool=True, sticky_prob=0.25, noop_max=30, obs_size=(160, 112), grayscale=True, interpolation="area", max_episode_frames=288_000, later_episodes="reload", credits=1)
STACK = 4
AGENTS = ("C-seed1", "GLR-seed3")
MARKS = {"start": None, "20M": (17, 18, 19, 20), "40M": (37, 38, 39, 40), "60M": (57, 58, 59, 60)}
FIRST_SEED = 1000
_policy = {}


def players(where):
    """[(agent, mark, snapshot file, the folder with its stored full games)], in the order of the stored games' shares: game i was played by share i % 4, the last snapshot first."""
    out = []
    for agent in AGENTS:
        for mark, at in MARKS.items():
            if at is None:
                out.append((agent, mark, [os.path.join(where["start_agents"], "start-%s.pt" % agent)], [os.path.join(where["stored"], "start-" + agent, "games", "full")]))
                continue
            files = [glob.glob(os.path.join(where["snapshots"], agent + "-long", "snapshots", "%dM-*.pt" % m)) for m in reversed(at)]
            if any(len(f) != 1 for f in files):
                raise ValueError("not one snapshot each for %s %s: %s" % (agent, mark, files))
            out.append((agent, mark, [f[0] for f in files], [os.path.join(where["stored"], "%s-long-%dM" % (agent, m), "games", "full") for m in reversed(at)]))
    return out


def jobs(where, folder, games):
    """Round by round, so that a run that is stopped has the same number of games of each."""
    out = []
    for i in range(games):
        for agent, mark, files, stored in players(where):
            k = i % len(files)
            seed = FIRST_SEED + i
            found = glob.glob(os.path.join(stored[k], "*-%d.json" % seed))
            if len(found) != 1:
                raise ValueError("%s %s: no stored game for seed %d" % (agent, mark, seed))
            out.append({"id": "%s-%s-%d" % (agent, mark, seed), "snapshot": files[k], "stored": found[0], "seed": seed, "out": os.path.join(folder, "%s-%s-%d.npz" % (agent, mark, seed)), "data": where["data"], "roms": where["roms"], "probe": where["probe"]})
    return out


def policy_of(path, mask, probe):
    import torch
    from gthrl.encoders import make_encoder
    from gthrl.policy import ActorCritic, Head
    from gthrun import resume

    if path not in _policy:
        torch.set_num_threads(1)
        policy = ActorCritic(make_encoder("impala", in_channels=STACK, obs_hw=PROTOCOL["obs_size"]), recurrent_hidden=None, heads=[Head.of("gunbird", mask)], core_norm=False)
        kept = resume.load_ckpt(path)
        policy.load_state_dict(kept["policy"])
        policy.eval()
        want, frames = kept["ref_logits"], np.load(probe)
        x = torch.from_numpy(np.stack([frames[i : i + STACK, ..., 0] for i in range(len(want))]))
        with torch.inference_mode():
            got = policy(x, policy.initial_state(len(want), torch.device("cpu")), torch.zeros(len(want)), torch.zeros(len(want), dtype=torch.long))[0]
        if not float((got.double() - want).abs().max()) <= 1e-4:
            raise ValueError("a snapshot doesn't give its stored outputs here")
        _policy[path] = policy, kept["snapshot_id"]
    return _policy[path]


def play(job):
    """In a worker: plays one game, compares it with the stored one and writes its table."""
    import torch
    from gtharness.rewards import no_reward
    from gthrl import envs

    t0, game = time.time(), G.GUNBIRD
    policy, sid = policy_of(job["snapshot"], np.array(envs.distinct_actions_mask(envs.game_config("gunbird")), bool), job["probe"])
    env = envs.retro_env("gunbird", job["data"], job["roms"], reward=no_reward, fire_on_reset=False, **PROTOCOL)
    try:
        obs, info = env.reset(seed=job["seed"])
        e, gen = env.unwrapped, torch.Generator().manual_seed(job["seed"])
        stack = np.repeat(np.asarray(obs).reshape(1, *PROTOCOL["obs_size"]), STACK, 0)
        frame = int(info["episode_frame"])
        look = lambda: (lambda m: (game.read(m), pay.ended_word(game, m)))(e.memory(G.SYSTEM_RAM))  # noqa: E731
        (row, word), over, cut = look(), False, False
        rows, words, frames = [row], [word], [frame - sum(n for _, n in e.config.reset_inputs or [])]
        while not (over or cut):
            with torch.inference_mode():
                logits = policy(torch.from_numpy(stack[None]), policy.initial_state(1, torch.device("cpu")), torch.zeros(1), torch.zeros(1, dtype=torch.long))[0]
            obs, _, over, cut, info = env.step(int(torch.multinomial(torch.softmax(logits, -1), 1, generator=gen)))
            stack = np.concatenate([stack[1:], np.asarray(obs).reshape(1, *PROTOCOL["obs_size"])])
            row, word = look()
            rows.append(row)
            words.append(word)
            frames.append(int(info["episode_frame"]) - frame)
            frame = int(info["episode_frame"])
    finally:
        env.close()
    table = steps.Table(game.columns, rows, frames, [0] * len(rows), rows[0])
    with open(job["stored"], encoding="utf-8") as f:
        stored = json.load(f)
    credit = steps.Credit(0, len(rows) - 1, bool(over), True)
    now = pays.counts(table, np.array(words), credit, "now")
    got = {**steps.progress(table, credit, steps.clock(table)), "score": int(table["score"][-1]), "length": len(rows) - 1, "frames": frame, "return": pays.total(now), "stage": int(table["stage"].max())}
    wrong = {k: (v, stored[k]) for k, v in got.items() if abs(v - stored[k]) > 1e-6}
    if wrong or stored["snapshot_id"] != sid:
        raise ValueError("%s isn't the stored game: %s" % (job["id"], wrong))
    pays.save(job["out"], table, np.array(words))
    return job["id"], time.time() - t0

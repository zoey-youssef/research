"""Evaluation: a checkpoint plays whole games on the CPU, each from a fixed seed, and each game
gives its `gthrl.readouts.readout`, optionally recorded as a ``.gthrec``.

Each game runs in a fresh environment from ``make_env`` (the training settings, with one
credit: `evaluate` refuses any other), reset with its seed; the policy's actions are sampled with a
``torch.Generator`` seeded with the same number (or taken greedily), so a seed plays the same
game on any machine with the same torch and harness. `EvalProcess` runs evaluations in a
separate spawned process, beside a training run, so they cost the trainer no device time.
Nothing here names a game.
"""

from __future__ import annotations

import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch
from gthrun import resume

from .ppo import FrameStack, life_lost
from .readouts import readout

DEVICE = torch.device("cpu")


@torch.no_grad()
def play_game(policy, env, *, game, frame_stack, life_loss_ends_episode, greedy, seed):
    """Plays one game of ``env`` (a single, unvectorised environment with flat actions) to its
    end with ``policy`` (on the CPU, in eval mode).

    Args:
        game: this game's index in the policy: its head, and what an encoder that is told its game gets.
        frame_stack, life_loss_ends_episode: as the policy was trained (`PPOConfig`): with
            the latter, a lost life restarts the frame stack and the LSTM's state.
        greedy: take the most likely action instead of sampling one.
        seed: the environment's reset seed and the action sampler's.

    Returns the game's readout with its ``seed``.
    """
    obs, info = env.reset(seed=seed)
    gen = torch.Generator(device=DEVICE).manual_seed(seed)
    h, w, c = obs.shape
    stack = FrameStack(1, frame_stack, (h, w, c), DEVICE)
    head = torch.tensor([game], dtype=torch.long)
    state = policy.initial_state(1, DEVICE)
    start = torch.ones(1, dtype=torch.bool)
    x = stack.push(_nchw(obs), start)
    done = torch.zeros(1)
    lives = _lives(info) if life_loss_ends_episode else None
    ret, length, terms = 0.0, 0, {}
    while True:
        logits, _, state = policy(x, state, done, head)
        if greedy:
            action = int(logits.argmax(-1))
        else:
            action = int(torch.multinomial(torch.softmax(logits, -1), 1, generator=gen))
        obs, reward, terminated, truncated, info = env.step(action)
        ret += float(reward)
        length += 1
        for k, v in info.get("reward_terms", {}).items():
            terms[k] = terms.get(k, 0) + int(v)
        if terminated or truncated:
            return {"seed": seed, **readout(ret=ret, length=length, terms=terms, final=info, terminated=terminated, truncated=truncated)}
        restart = False
        if lives is not None:
            now = _lives(info)
            restart = bool(life_lost(lives, now, np.zeros(1, bool))[0])
            lives = now
        done = torch.tensor([float(restart)])
        x = stack.push(_nchw(obs), torch.tensor([restart]))


def _nchw(obs):
    return torch.from_numpy(np.ascontiguousarray(obs)).permute(2, 0, 1).unsqueeze(0)


def _lives(info):
    lives = info.get("ram", {}).get("lives")
    if lives is None:
        raise ValueError("life_loss_ends_episode needs the game's lives RAM variable")
    return np.array([lives], dtype=np.int64)


def summarize(games):
    """Per-run numbers over games' readouts: ``clear_rate``, ``stage_mean``, ``score_mean``,
    ``frames_mean``, ``past_stage1_rate`` (the share with ``stage`` at least 1: past the first
    stage), ``lives_lost_mean``, ``truncated_rate`` and ``games``. A number is None when a game
    lacks the readout it needs."""

    def mean(key, f=float):
        values = [g[key] for g in games]
        return None if not values or any(v is None for v in values) else float(np.mean([f(v) for v in values]))

    stages = [g["stage"] for g in games]
    return {
        "games": len(games),
        "clear_rate": mean("cleared"),
        "stage_mean": mean("stage"),
        "score_mean": mean("score"),
        "frames_mean": mean("frames"),
        "past_stage1_rate": None if not games or None in stages else float(np.mean([s >= 1 for s in stages])),
        "lives_lost_mean": mean("lives_lost"),
        "truncated_rate": mean("truncated"),
    }


def evaluate(checkpoint, *, make_policy, make_env, game, frame_stack, life_loss_ends_episode, greedy, seeds, record):
    """Plays one game per seed with a checkpoint's policy, on the CPU.

    Args:
        checkpoint: a `Trainer.save` file (its ``policy``, written from any device), loaded
            onto the CPU. Pass a snapshot the trainer won't replace while it is read: on
            Windows, replacing a file another process has open fails.
        make_policy: () -> an untrained policy of the checkpoint's architecture.
        make_env: (record=) -> a fresh environment with the training settings and
            ``credits=1`` (a ValueError otherwise: an evaluation game is one credit);
            ``record`` is a `gtharness.record.Record` or None. Both must be picklable for
            `EvalProcess` (``functools.partial`` of module-level functions).
        game, frame_stack, life_loss_ends_episode, greedy: `play_game`'s.
        seeds: one game per seed.
        record: a `gtharness.record.Record` to record every game, or None.

    Returns {"games": [readout + ``seed`` (+ ``recording``: the ``.gthrec`` path)],
    "summary": `summarize`'s}.
    """
    policy = make_policy()
    policy.load_state_dict(resume.load_ckpt(checkpoint)["policy"])
    policy.to(DEVICE).eval()
    games = []
    for seed in seeds:
        env = make_env(record=record)
        credits = env.unwrapped.credits
        if credits != 1:
            env.close()
            raise ValueError("make_env gives credits=%r: an evaluation game is one credit (credits=1)" % (credits,))
        try:
            result = play_game(policy, env, game=game, frame_stack=frame_stack, life_loss_ends_episode=life_loss_ends_episode, greedy=greedy, seed=int(seed))
        finally:
            env.close()
        if record is not None:
            # The recording finishes at close: the game's one.
            result["recording"] = str(env.unwrapped.recordings[-1])
        games.append(result)
    return {"games": games, "summary": summarize(games)}


def _init_worker(threads):
    # No GPU in the evaluator by construction: CUDA reads this when it initialises, and
    # nothing here has used it yet.
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    torch.set_num_threads(threads)


class EvalProcess:
    """One spawned CPU process that runs `evaluate` calls in turn: ``submit`` returns a
    ``concurrent.futures.Future`` of its result. The process imports torch and loads a policy
    once per call; ``threads`` caps its torch threads (the CPU it takes from the environment
    processes) and it never sees a CUDA device.

    ``with`` waits for every submitted evaluation on a normal exit and cancels those not yet
    started when the block raises; `close` says which.
    """

    def __init__(self, *, threads):
        self._pool = ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"), initializer=_init_worker, initargs=(int(threads),))

    def submit(self, checkpoint, **kwargs):
        return self._pool.submit(evaluate, str(checkpoint), **kwargs)

    def close(self, *, cancel_pending):
        """Waits for the running evaluation; the ones not yet started run too, or with
        ``cancel_pending`` are cancelled (their futures say so)."""
        self._pool.shutdown(wait=True, cancel_futures=cancel_pending)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close(cancel_pending=exc_type is not None)

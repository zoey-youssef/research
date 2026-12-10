"""PPO on one Atari game through the harness, with CleanRL's ppo_atari.py protocol.

    python -I lib/gthrl/train_atari.py --game atari-pong --out runs/gthrl/pong-1 \
        --data-dir <harness data> --rom-dir <ROMs> --device mps --encoder nature \
        --recurrent none --num-envs 8 --spin-wait 0.002 --total-steps 10000000 --seed 1 \
        --ram-cap-gb 4 --checkpoint-every 50 [--resume]

Writes to ``--out``: ``curve.jsonl`` (one line per iteration, appended across resumes, which
first drop the lines past the checkpoint),
``episodes.jsonl`` (every finished game's readout: raw return, length, frames and,
where the game has them, score, stage, cleared, lives lost and reward terms), ``checkpoint.pt``, and
``summary.json`` (steps, SPS, the memory guard's peaks and caps, the device, the seed and the
command line). A memory-cap trip writes a checkpoint and exits with gthrun's GUARD_EXIT (3);
rerun with ``--resume``. Every choice that changes the result is a required argument.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # lib/, for -I runs
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import argparse  # noqa: E402
import functools  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import random  # noqa: E402
import time  # noqa: E402

# Torch and the modules that import it are imported in parse() and main(), not here: the vector
# env spawns its environment processes, and spawn imports this file in each of them (as
# __mp_main__). A module-level torch import loaded torch and its CUDA libraries into each of
# them: 511 MB resident per environment process against 45 MB, on TheaterPC (README.md, "Memory").


def recurrent_arg(s):
    if s == "none":
        return None
    v = int(s)
    if v < 1:
        raise argparse.ArgumentTypeError("--recurrent is none or a hidden size >= 1")
    return v


def positive_int(s):
    v = int(s)
    if v < 1:
        raise argparse.ArgumentTypeError("must be >= 1, not %d" % v)
    return v


def truncate_jsonl(path, key, last):
    """Drops ``path``'s lines whose ``key`` is past ``last``: on resume, the rows written after
    the checkpoint (a crash or kill between checkpoints), which the resumed run writes again,
    and a torn last line; a bad line elsewhere raises."""
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    keep = []
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            if i == len(lines) - 1:
                break  # a torn last line (a power loss mid-write): drop it
            raise
        if row[key] <= last:
            keep.append(line if line.endswith("\n") else line + "\n")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.writelines(keep)
    os.replace(path + ".tmp", path)
    return len(lines) - len(keep)


def parse(argv):
    from gthrl import device as devices
    from gthrl.encoders import ENCODERS
    from gthrl.ppo import CLEANRL_ATARI_PPO

    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--game", required=True, help="a harness Atari game id, e.g. atari-pong")
    p.add_argument("--out", required=True)
    p.add_argument("--data-dir", required=True, help="the harness's data dir (cores/, system/)")
    p.add_argument("--rom-dir", required=True)
    p.add_argument("--device", required=True, choices=devices.DEVICES)
    p.add_argument("--encoder", required=True, choices=ENCODERS)
    p.add_argument("--recurrent", required=True, type=recurrent_arg, help="none, or the LSTM's hidden size (CleanRL: 128)")
    p.add_argument("--num-envs", required=True, type=int, help="CleanRL: 8")
    p.add_argument("--spin-wait", required=True, type=float, help="seconds ProcessVecEnv spins before sleeping on a reply (0: never spin)")
    p.add_argument("--total-steps", required=True, type=int, help="agent steps over all environments (CleanRL: 10M)")
    p.add_argument("--seed", required=True, type=int)
    p.add_argument("--ram-cap-gb", required=True, type=float, help="the memory guard's cap on this process tree's private memory")
    p.add_argument("--checkpoint-every", required=True, type=positive_int, help="iterations between checkpoints")
    p.add_argument("--resume", action="store_true", help="continue from --out's checkpoint.pt")
    a = p.parse_args(argv)
    # ppo_atari_lstm.py feeds the core one frame a step; ppo_atari.py stacks 4.
    a.frame_stack = 1 if a.recurrent is not None else CLEANRL_ATARI_PPO["frame_stack"]
    return a


def main(argv=None):
    import numpy as np
    import torch
    from gtharness.rewards import score_delta
    from gtharness.vecenv import ProcessVecEnv
    from gthrun import memguard
    from gthrun.jsonio import save_json

    from gthrl import device as devices
    from gthrl import envs as genvs
    from gthrl.encoders import make_encoder
    from gthrl.policy import ActorCritic, Head
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig, Trainer

    a = parse(argv)
    os.makedirs(a.out, exist_ok=True)
    ckpt = os.path.join(a.out, "checkpoint.pt")
    if a.resume != os.path.exists(ckpt):
        raise SystemExit("%s: %s" % (ckpt, "missing, nothing to resume" if a.resume else "exists: pass --resume or use a new --out"))
    log_path = os.path.join(a.out, "log.txt")

    def log(msg):
        line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    device = devices.resolve(a.device)
    device_name = device.type
    caps = memguard.caps(device_name, ram_cap_gb=a.ram_cap_gb)
    log(memguard.describe(caps))
    guard = memguard.MemoryGuard(caps["ram_cap_bytes"], log, device=device_name).start()

    random.seed(a.seed)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)

    config = genvs.game_config(a.game)
    head = Head.of(a.game, genvs.atari_minimal_mask(config))
    # CleanRL wraps FireResetEnv only where the minimal set starts NOOP, FIRE.
    protocol = {**genvs.CLEANRL_ATARI, "fire_on_reset": genvs.cleanrl_fire_on_reset(config)}
    factory = functools.partial(genvs.retro_env, a.game, os.path.abspath(a.data_dir), os.path.abspath(a.rom_dir), reward=score_delta, **protocol)
    envs = ProcessVecEnv([factory] * a.num_envs, autoreset_mode="SameStep", copy=False, spin_wait=a.spin_wait)
    try:
        h, w, c = envs.single_observation_space.shape
        cfg = PPOConfig(**{**CLEANRL_ATARI_PPO, "frame_stack": a.frame_stack})
        encoder = make_encoder(a.encoder, in_channels=cfg.frame_stack * c, obs_hw=(h, w))
        policy = ActorCritic(encoder, recurrent_hidden=a.recurrent, heads=[head]).to(device)

        def on_iteration(row):
            for ep in row.pop("episodes"):
                episodes.write(json.dumps({"global_step": row["global_step"], **ep}) + "\n")
            episodes.flush()
            curve.write(json.dumps(row) + "\n")
            curve.flush()
            if row["iteration"] % 10 == 0 or row["iteration"] == 1:
                log("iter %(iteration)d step %(global_step)d sps %(sps).0f pg %(pg_loss).4f v %(v_loss).4f ent %(entropy).3f" % row)

        trainer = Trainer(envs, policy, cfg, device=device, game_of_env=[0] * a.num_envs, teachers=[], total_steps=a.total_steps, seed=a.seed, log=on_iteration)
        curve_path, episodes_path = os.path.join(a.out, "curve.jsonl"), os.path.join(a.out, "episodes.jsonl")
        if a.resume:
            trainer.load(ckpt)
            dropped = truncate_jsonl(curve_path, "iteration", trainer.iteration) + truncate_jsonl(episodes_path, "global_step", trainer.global_step)
            log("resumed at iteration %d, step %d (dropped %d log lines past the checkpoint)" % (trainer.iteration, trainer.global_step, dropped))
        t0, step0 = time.time(), trainer.global_step
        exit_code = 0
        try:
            with open(curve_path, "a", encoding="utf-8") as curve, open(episodes_path, "a", encoding="utf-8") as episodes, guard.stage("train"):
                trainer.train(checkpoint_path=ckpt, checkpoint_every=a.checkpoint_every, guard=guard)
        except memguard.MemoryCapExceeded as e:
            # The trainer checks between iterations and saves; a trip at the stage's start
            # comes before it does (the state is still the loaded one, or untrained).
            trainer.save(ckpt)
            log("stopped: %s (checkpoint written; rerun with --resume)" % e)
            exit_code = memguard.GUARD_EXIT
        elapsed = time.time() - t0
        env_peaks = envs.peak_rss()
    finally:
        envs.close()
        guard.stop()
    summary = {
        "game": a.game,
        "argv": sys.argv if argv is None else list(argv),
        "seed": a.seed,
        "device": devices.describe(device),
        "platform": platform.platform(),
        "protocol": {k: (list(v) if isinstance(v, tuple) else v) for k, v in protocol.items()},
        "ppo": cfg.__dict__,
        "encoder": a.encoder,
        "recurrent_hidden": a.recurrent,
        "num_envs": a.num_envs,
        "spin_wait": a.spin_wait,
        "iteration": trainer.iteration,
        "global_step": trainer.global_step,
        "invocations": trainer.invocations,
        "this_invocation": {"steps": trainer.global_step - step0, "seconds": elapsed, "sps": (trainer.global_step - step0) / elapsed if elapsed > 0 else None},
        "memory": {**guard.summary(), "caps": caps, "env_process_peak_rss_bytes": env_peaks},
        "exit_code": exit_code,
    }
    save_json(os.path.join(a.out, "summary.json"), summary)
    log("summary: %d steps, %.0f SPS this invocation, peak private %.2f GB, peak resident %.2f GB" % (trainer.global_step, summary["this_invocation"]["sps"] or 0, guard.overall_peak / memguard.GB, guard.overall_peak_rss / memguard.GB))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

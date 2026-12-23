"""How often the bomb is pressed at each stage of training, from everything that is stored. Not in plan.md: asked for by the supervisor after
the first full run, because one game at each point is thin. No new play. Writes bomb-over-training.md and .json beside this file.

  <venv>/bin/python -I -B analysis/bomb_over_training.py --games <gunbird-2x2's recorded games> --run <the 25M run lstm-kick-seed3>
      --shards <Zoey's games as pictures (gthrl.export_demos)> --logs <boss-practice's trained runs> --gamma <2026-12-15-gunbird-gamma/results.json>

<venv> is the one that run.sh builds."""

import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "..", "..", "lib")]

import numpy as np  # noqa: E402
import pictures as P  # noqa: E402
import provenance  # noqa: E402
import torch  # noqa: E402
import usage  # noqa: E402

STEPS = 800
"""Of each of Zoey's games, from its start: what the network is shown."""
SHOWN = 13
AT = (2_000_000, 3_000_000, 4_000_000, 5_000_000, 6_000_000, 8_000_000, 10_000_000, 15_000_000, 20_000_000, 24_999_936)


def pictures(path, n):
    import zstandard

    z, out, have = np.load(path), [], 0
    for name in sorted(k for k in z.files if k.startswith("frames_")):
        part = np.frombuffer(zstandard.ZstdDecompressor().decompressobj().decompress(bytes(z[name])), np.uint8).reshape(-1, P.H, P.W)
        out.append(part)
        have += len(part)
        if have >= n:
            break
    seg = z["segment"][:n]
    return np.concatenate(out)[:n], np.concatenate([[True], seg[1:] != seg[:-1]]), float((z["buttons"][:n] & P.BOMB_BIT > 0).mean())


def policy(path):
    from gthrl.encoders import make_encoder
    from gthrl.policy import ActorCritic, Head
    from gthrun import resume

    w = resume.load_ckpt(path)["policy"]
    lstm = w["lstm.weight_ih_l0"].shape[0] // 4 if "lstm.weight_ih_l0" in w else None
    stack = w["encoder.trunk.0.conv.weight"].shape[1]
    p = ActorCritic(make_encoder("impala", in_channels=stack, obs_hw=(P.H, P.W)), recurrent_hidden=lstm, heads=[Head.of("gunbird", P.MASK)], core_norm=any(k.startswith("core_norm") for k in w))
    p.load_state_dict(w)
    return p.eval(), stack


@torch.no_grad()
def chance(p, stack, frames, starts):
    """The mean chance of a bomb action over a game that the network watches."""
    at = np.maximum(np.arange(len(frames))[:, None] - np.arange(stack - 1, -1, -1), np.maximum.accumulate(np.where(starts, np.arange(len(frames)), 0))[:, None])
    x, done, state, out = torch.from_numpy(frames[at]), torch.from_numpy(starts.astype(np.float32)), p.initial_state(1, torch.device("cpu")), []
    for i in range(0, len(x), 100):
        logits, _, state = p(x[i : i + 100], state, done[i : i + 100], torch.zeros(len(x[i : i + 100]), dtype=torch.long))
        out.append(torch.softmax(logits, 1)[:, torch.from_numpy(P.BOMB)].sum(1))
    return float(torch.cat(out).mean())


def spread(x):
    return {"mean": float(np.mean(x)), "low": float(min(x)), "high": float(max(x)), "n": len(x)}


def main():
    a = argparse.ArgumentParser()
    for n in ("games", "run", "shards", "logs", "gamma"):
        a.add_argument("--" + n, required=True)
    a.add_argument("--fingerprint-only", action="store_true", help="only write the inputs' fingerprints into the .json that is there")
    a = a.parse_args()
    if a.fingerprint_only:
        with open(os.path.join(HERE, "bomb-over-training.json"), encoding="utf-8") as f:
            r = json.load(f)
        return save(r, a)
    torch.set_num_threads(4)
    r = {"games": {}, "run_games": {}, "watched": {}, "logs": {}}
    for f in sorted(glob.glob(os.path.join(a.games, "*.gthrec"))):
        r["games"][os.path.basename(f)[:-7]] = usage.press_share(f)
    for f in glob.glob(os.path.join(a.run, "recordings", "*")):
        (one,) = glob.glob(os.path.join(f, "*.gthrec"))
        r["run_games"][int(os.path.basename(f).split("-")[0])] = usage.press_share(one)
    shown = [pictures(f, STEPS) for f in sorted(glob.glob(os.path.join(a.shards, "*.npz")))]
    shown = [s for s in shown if len(s[0]) == STEPS][:SHOWN]
    r["zoey"] = spread([s[2] for s in shown])
    snaps = {int(os.path.basename(f).split("-")[0]): f for f in glob.glob(os.path.join(a.run, "snapshots", "*.pt"))}
    for when, f in [("after imitation alone", os.path.join(a.run, "imitation.pt"))] + [(s, snaps[s]) for s in AT if s in snaps]:
        p, stack = policy(f)
        r["watched"][str(when)] = spread([chance(p, stack, *s[:2]) for s in shown])
        print(when, r["watched"][str(when)], flush=True)
    for f in sorted(glob.glob(os.path.join(a.logs, "*", "details.jsonl"))):
        d = os.path.dirname(f)
        r["logs"][os.path.basename(d)] = usage.in_training(d)
    with open(a.gamma, encoding="utf-8") as f:
        m = json.load(f)["metrics"]
    for step in ("10M", "20M"):
        r["delay_" + step] = {**spread([v["value"] for k, v in m.items() if re.fullmatch(r"\w+-seed\d\.%s\.bomb_delay" % step, k)]), "games_each": 100}
    save(r, a)


def save(r, a):
    named = {}
    for kind, folder, what in (("games", a.games, ["*.gthrec"]), ("run", a.run, ["recordings/*/*.gthrec", "imitation.pt"]), ("shards", a.shards, ["*.npz"]), ("logs", a.logs, ["*/details.jsonl"])):
        named.update({"%s/%s" % (kind, os.path.relpath(p, folder)): p for w in what for p in glob.glob(os.path.join(folder, w))})
    used = {str(s) for s in AT}
    named.update({"run/snapshots/" + os.path.basename(p): p for p in glob.glob(os.path.join(a.run, "snapshots", "*.pt")) if os.path.basename(p).split("-")[0] in used})
    r["made_from"] = {**provenance.of(__file__, {**named, "gamma/results.json": a.gamma}), "fingerprint_only": a.fingerprint_only}
    with open(os.path.join(HERE, "bomb-over-training.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, indent=1)
    write(r)


def pct(x):
    return "%.1f%%" % (100 * x) if x < 0.1 else "%.0f%%" % (100 * x)


def write(r):
    from report import table

    kick10 = [v for k, v in r["games"].items() if "kick" in k and k.endswith("-10M")]
    plain10 = [v for k, v in r["games"].items() if "kick" not in k and k.endswith("-10M")]
    one = "stack-kick-seed1-"
    L = ["# How often the bomb is pressed as training goes on", "", "Not in the plan: added after the first full run. Written by `bomb_over_training.py` from stored games, networks and logs, with no new play. A coin flip is 50%. A run's own games are played, so they hold the button's sticky repeats.", ""]
    L += ["## At the start: after imitating Zoey, before any reward training", ""]
    L += table(["Rests on", "Presses"], [
        ["`stack-kick-seed1`: 1 run, 1 recorded game", pct(r["games"][one + "imitation-alone"])],
        ["`lstm-kick-seed3`: 1 run, its network watching %d of Zoey's games, %d steps each; between games %s to %s" % (r["watched"]["after imitation alone"]["n"], STEPS, pct(r["watched"]["after imitation alone"]["low"]), pct(r["watched"]["after imitation alone"]["high"])), pct(r["watched"]["after imitation alone"]["mean"])],
        ["Zoey in the same %d stretches" % r["zoey"]["n"], pct(r["zoey"]["mean"])],
    ])
    L += ["", "## During training", "", "The pull toward the imitating network fades until 2.5M steps.", ""]
    steps = sorted({int(k.rsplit("-", 1)[1][:-1]) for k in r["games"] if k.startswith(one) and k.endswith("M")} | {round(int(k) / 1e6) for k in r["watched"] if k.isdigit()})
    at = lambda s: next((v for k, v in r["watched"].items() if k.isdigit() and round(int(k) / 1e6) == s), None)  # noqa: E731
    played = {round(int(k) / 1e6): v for k, v in r["run_games"].items()}
    L += table(["Steps", "`stack-kick-seed1`, 1 game each", "`lstm-kick-seed3`, 1 game each", "`lstm-kick-seed3` watching %d games: mean (between games)" % r["watched"]["after imitation alone"]["n"]], [
        ["%dM" % s, pct(r["games"][one + "%dM" % s]) if one + "%dM" % s in r["games"] else "", pct(played[s]) if s in played else "", "%s (%s to %s)" % tuple(pct(at(s)[k]) for k in ("mean", "low", "high")) if at(s) else ""] for s in steps])
    L += ["", "## At the end", ""]
    L += table(["Rests on", "Presses"], [
        ["10M steps, began with imitation: %d runs, 1 game each" % len(kick10), "%s to %s" % (pct(min(kick10)), pct(max(kick10)))],
        ["10M steps, began from nothing: %d runs, 1 game each" % len(plain10), "%s to %s" % (pct(min(plain10)), pct(max(plain10)))],
        ["The boss practice, 20M to 22M steps: %d runs, every action of the training" % len(r["logs"]), "%s to %s (fifths of a run)" % (pct(min(min(x["parts"]) for x in r["logs"].values())), pct(max(max(x["parts"]) for x in r["logs"].values())))],
    ])
    L += ["", "In 2026-12-15-gunbird-gamma (%d runs that began with imitation, 100 games each) a new ship dropped its first bomb %.1f steps after it could be steered at 10M steps (runs: %.1f to %.1f) and %.1f at 20M (%.1f to %.1f)." % (r["delay_10M"]["n"], *(r["delay_10M"][k] for k in ("mean", "low", "high")), *(r["delay_20M"][k] for k in ("mean", "low", "high"))), "", "The code's last commit and the inputs' SHA-256 are in bomb-over-training.json%s. No made-up check covers this script." % (", added after the numbers, without computing them again" if r["made_from"]["fingerprint_only"] else ""), ""]
    with open(os.path.join(HERE, "bomb-over-training.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


if __name__ == "__main__":
    main()

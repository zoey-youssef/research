"""Summarise a train_atari.py run for the Pong check (README.md, "The Pong check (stage 2)"), and
with a destination write the committed results directory: summary.json, episodes.jsonl and
log.txt as the run wrote them (with the home directory written as ~, since the repo is public
and CI rejects private home paths), every tenth row of curve.jsonl (and the last), and check.json
holding the numbers below. Standard library only.

    python3 lib/gthrl/results/summarize.py <run dir> [<results dir>]

check.json:
- last100_*: the returns of the last 100 finished games (episodes.jsonl, in step order);
- mean_return_per_million: the mean return of the games that ended in each 1M steps;
- invocations: each invocation's steps, steps/s and peak memory, from log.txt's "summary:"
  lines (summary.json keeps only the last invocation's), and seconds = its steps / steps/s;
- rollout_s, update_s: curve.jsonl's per-iteration times summed over every row (rollout is the
  environments' steps plus the policy's inference; update is the PPO epochs), and the rates
  they give: rollout_sps = steps / rollout_s, update_sps = steps / update_s.
"""

import json
import os
import re
import statistics
import sys

SUMMARY = re.compile(r"summary: (\d+) steps, (\d+) SPS this invocation, peak private ([\d.]+) GB, peak resident ([\d.]+) GB")


def jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def summarize(src):
    eps = jsonl(os.path.join(src, "episodes.jsonl"))
    curve = jsonl(os.path.join(src, "curve.jsonl"))
    with open(os.path.join(src, "summary.json")) as f:
        s = json.load(f)
    invocations, before = [], 0
    with open(os.path.join(src, "log.txt")) as f:
        for line in f:
            m = SUMMARY.search(line)
            if m:
                steps, sps = int(m.group(1)), int(m.group(2))
                invocations.append({"to_step": steps, "steps": steps - before, "sps": sps, "seconds": round((steps - before) / sps),
                                    "peak_private_gb": float(m.group(3)), "peak_resident_gb": float(m.group(4))})
                before = steps
    last = [e["return"] for e in eps[-100:]]
    steps = curve[-1]["global_step"]
    rollout = sum(r["rollout_s"] for r in curve)
    update = sum(r["update_s"] for r in curve)
    millions = int((steps + 999999) // 1000000)
    return {
        "global_step": steps,
        "episodes": len(eps),
        "last100_mean": statistics.mean(last),
        "last100_std": statistics.pstdev(last),
        "last100_min": min(last),
        "mean_return_per_million": [round(statistics.mean(e["return"] for e in eps if m * 1e6 <= e["global_step"] < (m + 1) * 1e6), 2) for m in range(millions)],
        "invocations": invocations,
        "seconds": sum(i["seconds"] for i in invocations),
        "rollout_s": rollout,
        "update_s": update,
        "rollout_sps": steps / rollout,
        "update_sps": steps / update,
        "update_share": update / (rollout + update),
        "env_process_peak_rss_mb": [round(b / 1e6, 1) for b in s["memory"]["env_process_peak_rss_bytes"]],
        "peak_vram_gb": max((st.get("peak_vram_bytes") or 0) for st in s["memory"]["stages"].values()) / 1e9,
        "device": s["device"],
        "platform": s["platform"],
        "exit_code": s["exit_code"],
    }


def write(src, dst, out):
    os.makedirs(dst, exist_ok=True)
    home = os.path.expanduser("~").replace(os.sep, "/").rstrip("/") + "/"
    for name in ("summary.json", "episodes.jsonl", "log.txt"):
        with open(os.path.join(src, name), encoding="utf-8", newline="") as f:
            text = f.read()
        with open(os.path.join(dst, name), "w", encoding="utf-8", newline="") as f:
            f.write(text.replace(home, "~/"))
    curve = jsonl(os.path.join(src, "curve.jsonl"))
    with open(os.path.join(dst, "curve-every10.jsonl"), "w", newline="\n") as f:
        for i, r in enumerate(curve):
            if r["iteration"] % 10 == 0 or i == len(curve) - 1:
                f.write(json.dumps(r) + "\n")
    with open(os.path.join(dst, "check.json"), "w", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    result = summarize(sys.argv[1])
    print(json.dumps(result, indent=1))
    if len(sys.argv) == 3:
        write(sys.argv[1], sys.argv[2], result)

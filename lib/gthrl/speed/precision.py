"""The precision audit (README.md, "Precision"): which number formats could make the update cheaper without a visible
risk to what is learned. It trains nothing. Rollouts are played with copied checkpoints' weights, then the update's
loss on their minibatches is computed forward and backward with each candidate, at the same weights.

    python -I -B -u -X utf8 lib/gthrl/speed/precision.py time --out D:/x/time --networks D:/x/networks \\
        --data-dir D:/research/gth/data --rom-dir D:/research/roms
    python ... precision.py errors --out D:/x/errors --networks ... --data-dir ... --rom-dir ...
    python ... precision.py summary D:/x/time D:/x/errors

``time``: every candidate on the same minibatches, rounds in alternating order. It reports the GPU time per minibatch
and the peak memory. ``errors``: per network and weights (`WHEN`), `--rollouts` rollouts of 4 minibatches each. Each
candidate's gradient is compared with the baseline's, "fused" (fp32, TF32 off), and fp64 is computed on the first
minibatch of each. ``summary`` prints the table with the verdicts of `RULES`, which were fixed before any result.

The loss is the update's (`gthrl.ppo.Trainer._loss`) without the distillation term: no teacher is loaded, so for
the kickstarted cells it is PPO's part only. The gradients are taken before clipping, and no optimizer step is
timed, since both are the same work for every candidate.
"""

from __future__ import annotations

import os
import sys

_LIB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_SRC = os.path.join(os.path.dirname(_LIB), "experiments", "2026-12-12-gunbird-2x2", "src")
if __name__ == "__main__":
    sys.path[:0] = [_SRC, _LIB]

import argparse  # noqa: E402
import contextlib  # noqa: E402
import copy  # noqa: E402
import json  # noqa: E402
import statistics  # noqa: E402
import time  # noqa: E402

import torch  # noqa: E402
from torch.utils.checkpoint import checkpoint  # noqa: E402

from gthrl import device as devices  # noqa: E402
from gthrl import fused  # noqa: E402
from gthrl.unroll import Recorded  # noqa: E402

CANDIDATES = {
    # name: (encoder kernels, activations, gradient maps, TF32, autocast dtype)
    "fused": ("fused", "fp32", "fp32", False, None),
    "fused-bf16": ("fused", "bf16", "fp32", False, None),
    "fused-fp16": ("fused", "fp16", "fp32", False, None),
    "fused-bf16-grads": ("fused", "bf16", "bf16", False, None),
    "fused-fp16-grads": ("fused", "fp16", "fp16", False, None),
    "torch": ("torch", None, None, False, None),
    "torch-tf32": ("torch", None, None, True, None),
    "torch-bf16": ("torch", None, None, False, torch.bfloat16),
    "torch-fp16": ("torch", None, None, False, torch.float16),
}
"""The baseline is "fused". "torch" is the same arithmetic in PyTorch's kernels, and "torch-tf32" is what every run
trained with before TF32 was turned off. Both are yardsticks. "-grads" keeps the backward's gradient maps in 16 bits
too, and fp16's are scaled (`gthrl.fused.GRAD_RANGE`). "torch-bf16" and "torch-fp16" run the encoder under autocast,
and fp16 then scales the loss by `LOSS_SCALE`."""
BASELINE = "fused"
LOSS_SCALE = 2.0**16
"""torch-fp16's loss scale: GradScaler's first, fixed. A gradient that overflows with it counts as an overflow, though
GradScaler would skip that step and halve the scale: the audit's overflows aren't training's."""
WHEN = {"early": "teacher.pt", "late": "checkpoint.pt"}
"""The weights: where PPO starts (the kickstarted runs' teacher) and where a run ended."""
CELLS = {"stack-kick": "stack", "lstm-kick": "lstm-norm"}
RULES = {
    "time_saved": 0.05,
    "memory_saved": 0.10,
    "zeros": 0.01,
    "gradient_error": 0.05,
    "ratio_error": 0.01,
    "ratio_samples": 1e-3,
}
"""Fixed before any result (the plan, "Ruled out if"). A candidate is dropped after timing if it saves under
``time_saved`` of the GPU time and under ``memory_saved`` of the peak memory. It is ruled out by any NaN or overflow;
by over ``zeros`` of a parameter tensor's gradient values that are 0 where the baseline's aren't; by a gradient error,
for the whole network or any parameter tensor, over ``gradient_error`` of the difference between two minibatches'
gradients; or by a PPO ratio off by over ``ratio_error`` of the clip range in more than ``ratio_samples`` of the
samples."""


class _Autocast:
    """`gthrl.fused.Fused`'s `used` for PyTorch's kernels under autocast to ``dtype``."""

    def __init__(self, encoder, dtype):
        self.encoder, self.dtype = encoder, dtype

    def _features(self, x):
        e = self.encoder
        with torch.autocast("cuda", dtype=self.dtype):
            return e.head(e.trunk(x.float() / 255.0)).float()

    @contextlib.contextmanager
    def used(self):
        self.encoder.in_update = self._features
        try:
            yield
        finally:
            self.encoder.in_update = None


class _Exact:
    """The encoder in fp64, 64 images at a time, recomputed in the backward to fit on the card."""

    def __init__(self, encoder):
        self.encoder = encoder

    def _features(self, x):
        e = self.encoder

        def part(v):
            return e.head(e.trunk(v.double() / 255.0))

        return torch.cat([checkpoint(part, x[k : k + 64], use_reentrant=False) for k in range(0, len(x), 64)])

    used = _Autocast.used


class Audit:
    """Gradients of ``trainer``'s update loss by each candidate, at the trainer's weights, which nothing changes."""

    def __init__(self, trainer, names):
        self.tr, self.names = trainer, list(names)
        unknown = set(self.names) - set(CANDIDATES)
        if unknown:
            raise ValueError("unknown candidates %s" % sorted(unknown))
        p, obs = trainer.policy, trainer.obs
        chw = tuple(obs.shape[2:])
        self.how = {}
        for name in self.names:
            kernels, maps, grad_maps, _, dtype = CANDIDATES[name]
            if kernels == "fused":
                self.how[name] = fused.Fused(p.encoder, chw, trainer.device, maps=maps, grad_maps=grad_maps)
            else:
                self.how[name] = _Autocast(p.encoder, dtype) if dtype is not None else None

    def gradients(self, name, b, mb, envs):
        """({parameter: gradient}, each sample's PPO ratio, the loss; detached) of candidate ``name``."""
        tr, (_, _, _, tf32, dtype) = self.tr, CANDIDATES[name]
        scale = LOSS_SCALE if dtype == torch.float16 else 1.0
        tr.policy.zero_grad(set_to_none=True)
        tr.fused = self.how[name]
        with devices.conv_tf32(tf32):
            loss, _, ratio = tr._loss(b, mb, envs)
            (loss * scale).backward()
        grads = {n: (q.grad / scale if q.grad is not None else torch.zeros_like(q)) for n, q in tr.policy.named_parameters()}
        return grads, ratio, loss.detach()

    def exact(self, b, mb, envs):
        """The same as `gradients` in fp64 (PyTorch's kernels), from a copy of the policy."""
        tr = self.tr
        p64 = copy.deepcopy(tr.policy).double()
        saved = tr.policy, tr.core, tr.fused, getattr(tr, "initial_state", None)
        try:
            tr.policy, tr.core, tr.fused = p64, Recorded(p64, tr.device, record=False), _Exact(p64.encoder)
            if saved[3] is not None:
                tr.initial_state = tuple(s.double() for s in saved[3])
            loss, _, ratio = tr._loss(b, mb, envs)
            loss.backward()
            grads = {n: q.grad for n, q in p64.named_parameters()}
            return grads, ratio, loss.detach()
        finally:
            tr.policy, tr.core, tr.fused = saved[:3]
            if saved[3] is not None:
                tr.initial_state = saved[3]

    def minibatches(self, advantages, returns):
        """`_batch`'s b and the update's first epoch's minibatches, as [(mb, envs)]."""
        return self.tr._batch(advantages, returns), list(self.tr._minibatches())


def norm(g):
    return float(torch.cat([v.double().flatten() for v in g.values()]).norm()) if isinstance(g, dict) else float(g.double().norm())


def compare(cand, ref, other, ratio, ratio_ref, clip):
    """One minibatch's numbers for a candidate's gradients ``cand`` against the baseline's ``ref``, with ``other`` the
    baseline's on another minibatch (the yardstick)."""
    out = {"finite": bool(all(v.isfinite().all() for v in cand.values()) and ratio.isfinite().all()), "tensors": {}}
    whole_err = norm({n: cand[n].double() - ref[n].double() for n in ref})
    whole_apart = norm({n: ref[n].double() - other[n].double() for n in ref})
    out["whole"] = {"error": whole_err, "apart": whole_apart, "share": whole_err / whole_apart if whole_apart else float("inf")}
    for n in ref:
        err, apart = norm(cand[n].double() - ref[n].double()), norm(ref[n].double() - other[n].double())
        zeros = float(((cand[n] == 0) & (ref[n] != 0)).double().mean())
        out["tensors"][n] = {"error": err, "apart": apart, "share": err / apart if apart else (0.0 if err == 0 else float("inf")), "zeros": zeros}
    off = (ratio.double() - ratio_ref.double()).abs()
    out["ratio"] = {"max": float(off.max()), "over": int((off > RULES["ratio_error"] * clip).sum()), "samples": int(off.numel())}
    return out


def worst(entry):
    """The parameter tensor whose error is the largest share of the yardstick, and that share."""
    name = max(entry["tensors"], key=lambda n: entry["tensors"][n]["share"])
    return name, entry["tensors"][name]["share"]


def errors(audit, rollouts, out, tag, log=print, baseline=BASELINE):
    """`rollouts` rollouts of ``audit``'s trainer, every minibatch of each by every candidate against ``baseline``: a line
    of JSON a minibatch in ``out``. fp64 on the first minibatch."""
    tr, clip = audit.tr, audit.tr.cfg.clip_coef
    for r in range(rollouts):
        with torch.no_grad():
            adv, ret, _ = tr._rollout()
        b, mbs = audit.minibatches(adv, ret)
        base = [audit.gradients(baseline, b, mb, envs) for mb, envs in mbs]
        for k, (mb, envs) in enumerate(mbs):
            ref, ratio_ref, loss_ref = base[k]
            other = base[(k + 1) % len(mbs)][0]
            row = {"tag": tag, "rollout": r, "minibatch": k, "baseline": baseline, "loss": float(loss_ref), "candidates": {}}
            for name in audit.names:
                if name == baseline:
                    continue
                g, ratio, loss = audit.gradients(name, b, mb, envs)
                row["candidates"][name] = {**compare(g, ref, other, ratio, ratio_ref, clip), "loss": float(loss)}
            if r == 0 and k == 0:
                g64, ratio64, loss64 = audit.exact(b, mb, envs)
                g64 = {n: v.float() for n, v in g64.items()}
                row["fp64"] = {name: {"whole": norm({n: g[n].double() - g64[n].double() for n in g64}) / norm(g64)} for name, g in [(baseline, ref)] + [(n, audit.gradients(n, b, mb, envs)[0]) for n in audit.names if n != baseline]}
                row["fp64_apart_share"] = norm({n: ref[n].double() - g64[n].double() for n in g64}) / norm({n: ref[n].double() - other[n].double() for n in ref})
                row["fp64_ratio_max"] = float((ratio_ref.double() - ratio64).abs().max())
                del g64
            out.write(json.dumps(row) + "\n")
            out.flush()
            short = {n: "%.1e/%s" % (c["whole"]["share"], "%.1e" % worst(c)[1]) for n, c in row["candidates"].items()}
            log("ERR %s rollout %d minibatch %d %s" % (tag, r, k, json.dumps(short)))


def timed(audit, rounds, per_round, log=print):
    """GPU time per minibatch (ms, the median of ``rounds``, each ``per_round`` minibatches of one rollout) and peak
    memory (GB, live and reserved) of every candidate, in alternating order."""
    tr = audit.tr
    with torch.no_grad():
        adv, ret, _ = tr._rollout()
    b, mbs = audit.minibatches(adv, ret)
    times, peaks = {}, {}
    for r in range(rounds):
        for name in audit.names if r % 2 == 0 else audit.names[::-1]:
            audit.gradients(name, b, *mbs[0])  # warm: compiles, records the core, fills the allocator's cache
            torch.cuda.synchronize()
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            audit.gradients(name, b, *mbs[0])
            torch.cuda.synchronize()
            t = time.perf_counter()
            for k in range(per_round):
                audit.gradients(name, b, *mbs[k % len(mbs)])
            torch.cuda.synchronize()
            times.setdefault(name, []).append(1e3 * (time.perf_counter() - t) / per_round)
            peaks[name] = (torch.cuda.max_memory_allocated() / 1e9, torch.cuda.max_memory_reserved() / 1e9)
    result = {n: {"ms": statistics.median(times[n]), "low": min(times[n]), "high": max(times[n]), "rounds": times[n], "live_gb": peaks[n][0], "reserved_gb": peaks[n][1]} for n in audit.names}
    for n, v in result.items():
        log("TIME %s %s" % (n, json.dumps({k: round(x, 3) for k, x in v.items() if k != "rounds"})))
    return result


def gunbird_trainer(networks, cell, when, data_dir, rom_dir, seed):
    """An `OverlapTrainer` on Gunbird with the weights of ``networks``/<cell>-seed1/<WHEN[when]>, its rollouts the runs'
    (16 environments, 128 steps), after 4 rollouts to leave the games' first frames, as Fable's checks did."""
    import games
    import model
    from gthrl.overlap import OverlapTrainer, make_groups
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    d = torch.device("cuda")
    spec = games.EnvSpec.of(games.GUNBIRD, games.PROTOCOL, data_dir=data_dir, rom_dir=rom_dir)
    mask = games.action_mask(games.game_config(spec))
    net = CELLS[cell]
    src = torch.load(os.path.join(networks, cell + "-seed1", WHEN[when]), map_location="cpu", weights_only=False)["policy"]
    if net.startswith("lstm") and not any("core_norm" in k for k in src):
        net = "lstm"
    p = model.make_policy(net, (160, 112, 1), mask, games.GUNBIRD)
    p.load_state_dict(src)
    p.to(d)
    cfg = PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": 128, "gamma": 0.995, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": model.NETWORKS[net]["frame_stack"]})
    envs = make_groups(games.factory(spec), 16, 2, 0.0)
    try:
        tr = OverlapTrainer(envs, p, cfg, device=d, game_of_env=[0] * 16, teachers=[], total_steps=10**7, seed=seed, log=None)
        torch.manual_seed(seed)
        tr.game_np = tr.game.cpu().numpy()
        tr._reset_envs()
        p.eval()  # as in the rollout; no layer of these networks acts otherwise in training
        with torch.no_grad():
            for _ in range(4):
                tr._rollout()
    except BaseException:
        envs.close()
        raise
    return tr


def summary(time_dir, errors_dir):
    """The table: time, memory, errors, verdict per candidate, as Markdown, and the verdicts as a dict."""
    t = {}
    for f in sorted(os.listdir(time_dir)) if time_dir else []:
        if f.endswith(".json"):
            with open(os.path.join(time_dir, f), encoding="utf-8") as fh:
                t[f[:-5]] = json.load(fh)
    rows = []
    for f in sorted(os.listdir(errors_dir)) if errors_dir else []:
        if f.endswith(".jsonl"):
            with open(os.path.join(errors_dir, f), encoding="utf-8") as fh:
                rows += [json.loads(line) for line in fh if line.strip()]
    names = sorted(({n for r in rows for n in r["candidates"]} | {n for v in t.values() for n in v}) - {BASELINE}, key=list(CANDIDATES).index)
    lines = ["| Candidate | " + " | ".join("%s ms (saved)" % k for k in t) + " | " + " | ".join("%s live GB (saved)" % k for k in t)
             + " | NaN/inf | worst zeros | gradient error / minibatch difference: whole, median / worst | worst tensor | ratio samples over | vs fp64 | verdict |",
             "|" + "---|" * (6 + 2 * len(t) + 2)]
    verdicts = {}
    for n in names:
        why = []
        cells = []
        for k, v in t.items():
            if n in v:
                cells.append("%.1f (%+.0f%%)" % (v[n]["ms"], 100 * (1 - v[n]["ms"] / v[BASELINE]["ms"])))
            else:
                cells.append("")
        mem = []
        for k, v in t.items():
            if n in v:
                mem.append("%.2f (%+.0f%%)" % (v[n]["live_gb"], 100 * (1 - v[n]["live_gb"] / v[BASELINE]["live_gb"])))
            else:
                mem.append("")
        timed_out = [k for k, v in t.items() if n in v and 1 - v[n]["ms"] / v[BASELINE]["ms"] < RULES["time_saved"] and 1 - v[n]["live_gb"] / v[BASELINE]["live_gb"] < RULES["memory_saved"]]
        if t and len(timed_out) == len([k for k, v in t.items() if n in v]):
            why.append("saves too little")
        c = [r["candidates"][n] for r in rows if n in r["candidates"]]
        if c:
            bad = sum(not x["finite"] for x in c)
            zeros = max(z["zeros"] for x in c for z in x["tensors"].values())
            whole = [x["whole"]["share"] for x in c]
            worsts = [worst(x) for x in c]
            far = max(worsts, key=lambda w: w[1])
            over = sum(x["ratio"]["over"] for x in c)
            samples = sum(x["ratio"]["samples"] for x in c)
            fp64 = [r["fp64"][n]["whole"] for r in rows if "fp64" in r and n in r["fp64"]]
            if bad:
                why.append("NaN or overflow in %d minibatches" % bad)
            if zeros > RULES["zeros"]:
                why.append("zeros")
            if max(max(whole), far[1]) > RULES["gradient_error"]:
                why.append("gradient error")
            if over > RULES["ratio_samples"] * samples:
                why.append("PPO ratio")
            err = "%.3f, %.3f / %.3f" % (statistics.median(whole), statistics.median(w[1] for w in worsts), far[1])
            cells_e = [str(bad), "%.2g" % zeros, err, far[0], "%d of %d" % (over, samples), "%.1e to %.1e" % (min(fp64), max(fp64)) if fp64 else ""]
        else:
            cells_e = [""] * 6
        verdicts[n] = "ruled out: " + ", ".join(why) if why else ("not ruled out" if c else "not measured")
        lines.append("| %s | %s | %s | %s | %s |" % (n, " | ".join(cells), " | ".join(mem), " | ".join(cells_e), verdicts[n]))
    base64 = [r["fp64"][r["baseline"]]["whole"] for r in rows if "fp64" in r]
    if base64:
        lines.append("\nThe baseline against fp64 (whole gradient, relative): %.1e to %.1e; as a share of the minibatch difference %.1e to %.1e." % (min(base64), max(base64), min(r["fp64_apart_share"] for r in rows if "fp64" in r), max(r["fp64_apart_share"] for r in rows if "fp64" in r)))
    return "\n".join(lines), verdicts


def parse(argv):
    p = argparse.ArgumentParser(description="The precision audit (the module's docstring).")
    p.add_argument("mode", choices=("time", "errors", "summary"))
    p.add_argument("dirs", nargs="*", help="summary: the time and the errors folders ('-' for none)")
    p.add_argument("--out")
    p.add_argument("--networks", help="COPIES of finished runs' folders, <cell>-seed1/{teacher.pt, checkpoint.pt}")
    p.add_argument("--data-dir")
    p.add_argument("--rom-dir")
    p.add_argument("--candidates", nargs="+", default=list(CANDIDATES))
    p.add_argument("--cells", nargs="+", default=list(CELLS))
    p.add_argument("--when", nargs="+", default=list(WHEN))
    p.add_argument("--rollouts", type=int, default=16, help="errors: rollouts per network and weights, 4 minibatches each")
    p.add_argument("--rounds", type=int, default=4)
    p.add_argument("--per-round", type=int, default=16)
    p.add_argument("--seed", type=int, default=1)
    return p.parse_args(argv)


def main(argv):
    a = parse(argv)
    if a.mode == "summary":
        table, verdicts = summary(*[None if d == "-" else d for d in a.dirs])
        print(table)
        return 0
    if BASELINE not in a.candidates:
        raise SystemExit("the candidates must include the baseline, %r" % BASELINE)
    os.makedirs(a.out, exist_ok=False)
    cells = a.cells
    for cell in cells:
        for when in a.when if a.mode == "errors" else ["late"]:
            tr = gunbird_trainer(a.networks, cell, when, a.data_dir, a.rom_dir, a.seed)
            try:
                audit = Audit(tr, a.candidates)
                if a.mode == "time":
                    with open(os.path.join(a.out, "%s.json" % cell), "w", encoding="utf-8") as f:
                        json.dump(timed(audit, a.rounds, a.per_round), f, indent=1)
                else:
                    with open(os.path.join(a.out, "%s-%s.jsonl" % (cell, when)), "w", encoding="utf-8") as f:
                        errors(audit, a.rollouts, f, "%s-%s" % (cell, when))
            finally:
                tr.envs.close()
            del tr, audit
            torch.cuda.empty_cache()
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

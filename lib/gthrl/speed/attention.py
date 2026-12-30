"""What attention costs in an update, and what our kernels and a recording change (README.md, "The attention
block's kernels"). It trains nothing: made-up frames go forward and backward through an encoder of stages, with
each of `VARIANTS`, at the same weights.

    python -I -B -u -X utf8 lib/gthrl/speed/attention.py --out D:/x/attention-encoder --scope encoder
    python ... attention.py --out D:/x/attention-blocks --scope blocks
    python ... attention.py --out D:/x/a --scope blocks --variants torch ours-recorded --seconds 120

``--scope encoder`` is the whole encoder (three convolution stages, a projection, the attention blocks, a norm, the
last layer); ``blocks`` is the attention blocks alone, on made-up cells, where the convolutions don't hide them. A
run stops starting rounds after ``--seconds`` (default 240), so it is a block of under five minutes; each scope is
one run. Every round prints a line of JSON per variant, and the end writes ``<out>/attention.json`` and prints the
table (`table`).

Per variant: the wall time of a pass (passes launched back to back, waited for once at the end, so the gaps
between launches count); the span of a pass on the card, from CUDA events read after that wait (first work to last,
the card's waits in between included, so it is not the card's working time); the memory it took at most and what it
keeps loaded; which implementation PyTorch's attention chose. Then, in two more passes under torch.profiler: how
many launches the processor made, how many kernels and copies ran, and the time in which the card ran any of them
(busy). The card's idle share is the rest of the unprofiled pass's wall time: the profiler slows the launches, not
the kernels, so this takes the busy time as the same without it. The profiled passes' own idle share is given
beside it, and is larger. For a recorded variant, compare its kernel count with the unrecorded one's before
trusting its idle share: a traced graph may not run as an untraced one does. The gradients are compared with the
first variant's (the largest relative difference over the output and every gradient, and where it is), each
variant's with its own of the pass before, and a recorded variant's with the same one launched step by step:
where a variant gives the same bits twice, its recording must give them too.

``--mode act`` is the pass of acting instead: forward alone, no gradients, each pass waited for before the next
(the copy of the games' frames to the card is not in it). Our kernels are called there directly, since a trainer's
acting stays with PyTorch's. ``--exact`` adds every variant's distance from the same
pass in fp64.

TF32 is off for convolutions throughout, as the trainers have it, recordings included. A variant that can't run
here, can't be recorded or runs out of memory (``--card-gb``), at any point, is reported with the reason and leaves
the card; the rest go on, and ``attention.json`` is written after every round. All chosen variants stay loaded for
the alternating rounds, and a recorded one keeps a whole pass's maps ("Held GB"): where memory is short, measure a
few at a time (``--variants``, the first being the yardstick) or with fewer ``--samples``.
"""

from __future__ import annotations

import os
import sys

_LIB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if __name__ == "__main__":
    sys.path[:0] = [_LIB]

import argparse  # noqa: E402
import contextlib  # noqa: E402
import copy  # noqa: E402
import json  # noqa: E402
import statistics  # noqa: E402
import time  # noqa: E402

import torch  # noqa: E402
from torch import nn  # noqa: E402

from gthrl import attention, fused  # noqa: E402
from gthrl import device as devices  # noqa: E402
from gthrl.acting import nothing_freed, record  # noqa: E402
from gthrl.encoders import Attention, Conv, Norm, Project, Staged  # noqa: E402
from gthrl.speed import analysis  # noqa: E402

VARIANTS = {
    # name: (the convolution stages' kernels, attention in our kernels, recorded as CUDA graphs)
    "torch": ("torch", False, False),
    "torch-math": ("torch", False, False),
    "torch-recorded": ("torch", False, True),
    "cnn": ("fused", False, False),
    "cnn-recorded": ("fused", False, True),
    "ours": ("fused", True, False),
    "ours-recorded": ("fused", True, True),
}
""""torch" is PyTorch as it comes (TF32 off, as the trainers have it), and the yardstick. "cnn" has fused.cu's kernels
for the convolution stages and PyTorch's for the blocks; "ours" adds attention.cu's for attention.
"torch-math" is "torch" with scaled_dot_product_attention held to PyTorch's plain implementation (two matrix
products and a softmax, `torch.nn.attention.sdpa_kernel`), where "torch" lets it choose: on CUDA it also has a
memory-efficient kernel and FlashAttention, the latter for 16-bit floats only (PyTorch 2.10's documentation). With
``--scope blocks`` there are no convolutions, so "cnn" is "torch" there and is left out."""
LAUNCHES = ("LaunchKernel", "GraphLaunch", "Memcpy", "Memset")
"""Parts of the names of the CUDA calls that put work on the card."""


def stages(a):
    blocks = [Attention(a.width, a.heads, a.mlp, a.activation, a.norm, "learned" if i == 0 else "none") for i in range(a.blocks)]
    if not blocks:  # the convolution stages alone, as "impala" is: what attention is added to
        return [Conv(c) for c in a.channels]
    return [*(Conv(c) for c in a.channels), Project(a.width), *blocks, Norm(a.norm)]


class Encoder(nn.Module):
    """The whole encoder with one variant's kernels: frames -> features."""

    def __init__(self, encoder, how):
        super().__init__()
        self.encoder, self.how = encoder, how

    def forward(self, x):
        if self.how is not None and not torch.is_grad_enabled():
            return self.how._features(x)  # acting: the trainers leave it to PyTorch's kernels, so this is asked for here
        with fused.used(self.how):
            return self.encoder(x)


class Blocks(nn.Module):
    """The attention blocks alone with one variant's kernels: cells -> cells."""

    def __init__(self, blocks, kernels):
        super().__init__()
        self.blocks, self.kernels = nn.ModuleList(blocks), kernels

    def forward(self, x):
        for b, k in zip(self.blocks, self.kernels, strict=True):
            x = b(x) if k is None else k(x)
        return x


def made(a, name, encoder, device):
    """(the module of variant ``name``, its input, the weights of the made-up loss)."""
    cnn, attend, _ = VARIANTS[name]
    g, update = torch.Generator().manual_seed(1), a.mode == "update"
    if a.scope == "encoder":
        how = fused.Fused(encoder, tuple(a.frames), device, attend=attend) if cnn == "fused" else None
        x = torch.randint(0, 256, (a.samples, *a.frames), dtype=torch.uint8, generator=g).to(device)
        return Encoder(encoder, how), x, torch.randn(a.samples, encoder.out_dim, generator=g).to(device) if update else None
    blocks = [m for m in encoder.trunk if isinstance(m, attention.Block)]
    kernels = [attention.Kernels(b, device) if attend else None for b in blocks]
    x = torch.randn(a.samples, blocks[0].cells, a.width, generator=g).to(device).requires_grad_(update)
    return Blocks(blocks, kernels), x, torch.randn(x.shape, generator=g).to(device) if update else None


def recorded(module, x, update):
    """``module`` on inputs like ``x`` as CUDA graphs: its forward and backward (`torch.cuda.make_graphed_callables`),
    or for acting its forward alone, as `gthrl.acting` records it: the input is copied in and the graph replayed."""
    sample = x.detach().clone().requires_grad_(x.requires_grad)
    if update:
        with nothing_freed():
            return torch.cuda.make_graphed_callables(module, (sample,))
    with torch.no_grad():
        graph, out = record(lambda: module(sample), lambda: module(sample))

    def run(x):
        sample.copy_(x)
        graph.replay()
        return out

    return run


def exact(a, encoder, device):
    """The pass in fp64 with PyTorch's kernels: what `gradients` gives, for the comparison of every variant."""
    module, x, weight = made(a, "torch", encoder, device)
    module = copy.deepcopy(module).double()
    if a.scope == "encoder":
        return [g.detach() for g in gradients(lambda x: module.encoder.head(module.encoder.trunk(x.double() / 255.0)), module, x, None if weight is None else weight.double())]
    x = x.detach().double().requires_grad_(x.requires_grad)
    return [g.detach() for g in gradients(module, module, x, None if weight is None else weight.double())]


class Math(nn.Module):
    """``module`` with scaled_dot_product_attention held to PyTorch's plain implementation."""

    def __init__(self, module):
        super().__init__()
        self.module = module

    def forward(self, x):
        with torch.nn.attention.sdpa_kernel(torch.nn.attention.SDPBackend.MATH):
            return self.module(x)


def gradients(run, module, x, weight):
    """One pass: the output and the gradients of sum(weight * output) for the input (where it has one) and every
    parameter; without ``weight`` (acting) the output alone, with no gradients kept. Not waited for."""
    if weight is None:
        with torch.no_grad():
            return [run(x)]
    y = run(x)
    wanted = [*([x] if x.requires_grad else []), *module.parameters()]
    return [y, *torch.autograd.grad((y * weight).sum(), wanted)]


def off(a, b):
    return float((a.double() - b.double()).norm() / b.double().norm().clamp(min=1e-30))


def launch_report(trace, span="speed/passes"):
    """A torch.profiler Chrome trace (loaded) -> {"launches", "kernels", "copies", "busy_s", "window_s", "idle_share"}
    over its ``span`` annotations: the processor's calls that put work on the card, the kernels and the copies and
    fills that ran, and the share of the spans' time in which none ran. None without device events (no CUDA)."""
    spans, device, calls = [], [], []
    for e in trace.get("traceEvents", []):
        if e.get("ph") != "X":
            continue
        s, cat, name = float(e["ts"]), e.get("cat"), str(e.get("name", ""))
        piece = (s, s + float(e.get("dur", 0)))
        if cat == "user_annotation" and name == span:
            spans.append(piece)
        elif cat in analysis.DEVICE_CATS:
            device.append((*piece, cat))
        elif cat in analysis.RUNTIME_CATS and any(part in name for part in LAUNCHES):
            calls.append(s)
    spans = analysis.union(spans)
    inside = [d for d in device if any(s <= d[0] < e for s, e in spans)]
    if not spans or not inside:
        return None
    busy = analysis.length(analysis.intersect(analysis.union((s, e) for s, e, _ in inside), spans))
    window = analysis.length(spans)
    return {
        "launches": sum(any(s <= c < e for s, e in spans) for c in calls), "kernels": sum(cat == "kernel" for *_, cat in inside),
        "copies": sum(cat != "kernel" for *_, cat in inside), "busy_s": busy / 1e6, "window_s": window / 1e6, "idle_share": 1 - busy / window,
    }


def profiled(run, module, x, weight, passes, path):
    """`launch_report` of ``passes`` passes under torch.profiler, each count and the busy time per pass; its trace
    goes to ``path``."""
    acts = [torch.profiler.ProfilerActivity.CPU, torch.profiler.ProfilerActivity.CUDA]
    with torch.profiler.profile(activities=acts) as trace:
        with torch.profiler.record_function("speed/passes"):
            for _ in range(passes):
                gradients(run, module, x, weight)
                if weight is None:
                    torch.cuda.synchronize()
            torch.cuda.synchronize()
    trace.export_chrome_trace(path)
    with open(path, encoding="utf-8") as f:
        report = launch_report(json.load(f))
    if report is None:
        return None
    return {
        **{k: report[k] / passes for k in ("launches", "kernels", "copies")}, "busy_ms": 1e3 * report["busy_s"] / passes,
        "profiled_ms": 1e3 * report["window_s"] / passes, "profiled_idle_share": report["idle_share"],
    }


def timed(run, module, x, weight, passes, cuda):
    """(wall ms a pass, the span of a pass on the card in ms or None): ``passes`` passes launched back to back and
    waited for once (an update), or each waited for (acting, without ``weight``). The span is from a pass's first work on the card to its last, the card's waits for the next
    launch included: it is not the time the card worked."""
    events = [(torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)) for _ in range(passes)] if cuda else []
    start = time.perf_counter()
    for i in range(passes):
        if cuda:
            events[i][0].record()
        gradients(run, module, x, weight)
        if cuda:
            events[i][1].record()
            if weight is None:  # acting: the game waits for each pass's result
                torch.cuda.synchronize()
    if cuda:
        torch.cuda.synchronize()
    wall = 1e3 * (time.perf_counter() - start) / passes
    return wall, statistics.median(a.elapsed_time(b) for a, b in events) if cuda else None


def backend(a, cells, device, math):  # noqa: D401
    """Which implementation scaled_dot_product_attention takes for a block's queries, keys and values here, by
    PyTorch's own choice (`torch._fused_sdp_choice`, private): "math", "efficient_attention", "flash_attention", ..."""
    choose, kinds = getattr(torch, "_fused_sdp_choice", None), torch.nn.attention.SDPBackend
    if choose is None:
        return "unknown: this torch has no _fused_sdp_choice"
    qkv = torch.zeros(a.samples, cells, 3 * a.width, device=device, requires_grad=a.mode == "update")
    q, k, v = qkv.view(a.samples, cells, 3, a.heads, a.width // a.heads).permute(2, 0, 3, 1, 4)  # as encoders.Block has them
    with torch.nn.attention.sdpa_kernel(kinds.MATH) if math else contextlib.nullcontext():  # as the variant runs
        return kinds(choose(q, k, v)).name.lower()


def failure(e):
    return "%s: %s" % (type(e).__name__, str(e).splitlines()[0] if str(e) else "")


def loaded(a, name, encoder, device, runs, first, truth):
    """Variant ``name`` made, recorded where it is to be, and run twice: (what `timed` takes and its gradients, its
    row of the results)."""
    cuda, row = device.type == "cuda", {}
    _, attend, record = VARIANTS[name]
    if VARIANTS[name][0] == "fused" and not cuda:
        raise RuntimeError("our kernels are for CUDA")
    if record and not cuda:
        raise RuntimeError("CUDA graphs are for CUDA")
    before = torch.cuda.memory_allocated() if cuda else 0
    if cuda:
        torch.cuda.reset_peak_memory_stats()
    module, x, weight = made(a, name, encoder, device)
    if name == "torch-math":
        module = Math(module)
    run = recorded(module, x, a.mode == "update") if record else module
    passes = [[g.detach().clone() for g in gradients(run, module, x, weight)] for _ in range(3)]  # warm, too
    grads = passes[-1]
    row["same_bits_twice"] = all(torch.equal(g, p) for g, p in zip(grads, passes[-2], strict=True))  # the variant against itself
    if cuda:
        torch.cuda.synchronize()
        row["peak_gb"], row["held_gb"] = (torch.cuda.max_memory_allocated() - before) / 1e9, (torch.cuda.memory_allocated() - before) / 1e9
    cells = next((m.cells for m in encoder.trunk if isinstance(m, attention.Block)), None)
    row["attention"] = None if cells is None else "ours" if attend else backend(a, cells, device, name == "torch-math")
    base = grads if name == first else runs[first][4] if first in runs else None
    names = ["output", *(["input"] if x.requires_grad else []), *(k for k, _ in module.named_parameters())][: len(grads)]  # acting: the output alone
    row["off_first"], row["off_first_at"] = (None, None) if base is None else max((off(g, f), k) for g, f, k in zip(grads, base, names, strict=True))
    row["off_first_output"] = None if base is None else off(grads[0], base[0])
    row["off_exact"], row["off_exact_at"] = (None, None) if truth is None else max((off(g, f), k) for g, f, k in zip(grads, truth, names, strict=True))
    plain = runs.get(name.removesuffix("-recorded")) if record else None
    row["same_bits_as_unrecorded"] = all(torch.equal(g, p) for g, p in zip(grads, plain[4], strict=True)) if plain else None
    return (run, module, x, weight, grads), row


def measure(a, log=print):
    with devices.conv_tf32(False):  # for everything: a recording keeps the kernels it was recorded with
        return _measure(a, log)


def _measure(a, log):
    device = devices.resolve(a.device)
    cuda = device.type == "cuda"
    if cuda and a.card_gb is not None:  # past it a variant fails (and says so) where Windows would spill into shared memory
        torch.cuda.set_per_process_memory_fraction(min(1.0, a.card_gb * 1e9 / torch.cuda.get_device_properties(device).total_memory), torch.cuda.current_device() if device.index is None else device.index)
    torch.manual_seed(0)
    encoder = Staged(a.frames[0], tuple(a.frames[1:]), stages=stages(a), out_dim=a.out_dim).to(device)
    names = [n for n in (a.variants or VARIANTS) if not (a.scope == "blocks" and VARIANTS[n][0] == "fused" and not VARIANTS[n][1])]
    truth = exact(a, encoder, device) if a.exact else None
    began, runs, out = time.perf_counter(), {}, {"settings": {**vars(a), "device": devices.describe(device)}, "variants": {}}
    os.makedirs(a.out, exist_ok=True)

    def save():
        out["seconds"] = time.perf_counter() - began
        with open(os.path.join(a.out, "attention.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(out, f, indent=1, default=str)

    def dropped(name, e):
        """A variant that failed (out of memory, say) is reported, leaves the card, and the others go on."""
        runs.pop(name, None)
        out["variants"][name]["cant"] = failure(e)
        log(json.dumps({"variant": name, "cant": out["variants"][name]["cant"]}))
        if cuda:
            torch.cuda.synchronize()
            torch.cuda.empty_cache()
        save()

    for name in names:
        out["variants"][name] = {"wall_ms": [], "span_ms": []}
        try:
            runs[name], row = loaded(a, name, encoder, device, runs, names[0], truth)
            out["variants"][name].update(row)
        except Exception as e:
            dropped(name, e)
    save()
    for r in range(a.rounds):
        if time.perf_counter() - began > a.seconds:
            out["stopped_after_rounds"] = r
            break
        for name in list(runs)[:: 1 if r % 2 == 0 else -1]:  # alternating order
            try:
                wall, span = timed(*runs[name][:4], a.passes, cuda)
            except Exception as e:
                dropped(name, e)
                continue
            row = out["variants"][name]
            row["wall_ms"].append(wall)
            row["span_ms"].append(span)
            log(json.dumps({"variant": name, "round": r, "wall_ms": round(wall, 3), "span_ms": span and round(span, 3)}))
        save()
    for name in list(runs) if cuda else []:
        if time.perf_counter() - began > a.seconds + 30:
            out["profiles_cut_short"] = True
            break
        try:
            p = out["variants"][name]["profile"] = profiled(*runs[name][:4], 2, os.path.join(a.out, "trace-%s.json" % name))
        except Exception as e:
            dropped(name, e)
            continue
        walls = out["variants"][name]["wall_ms"]
        if p and walls:
            out["variants"][name]["idle_share"] = 1 - p["busy_ms"] / statistics.median(walls)
        save()
    save()
    return out


def table(out):
    """The results as a Markdown table, a row a variant; times are medians over the rounds. "Card busy" is the time
    in which a kernel or copy ran, from the profiled passes; "Card idle" is the rest of the unprofiled pass."""
    heads = ("Variant", "Attention by", "ms a pass", "Span on the card", "Card busy ms", "Card idle", "Idle, profiled", "Launches a pass", "Kernels run", "Peak GB", "Held GB", "Against fp64", "Largest at", "Against the first", "Largest at", "Output against the first", "Same bits twice", "Same bits as unrecorded")
    lines = ["| %s |" % " | ".join(heads), "|" + "---|" * len(heads)]

    def cell(v, form="%s"):
        return "-" if v is None else form % v

    def share(v):
        return None if v is None else 100 * v

    for name, row in out["variants"].items():
        if "cant" in row:
            lines.append("| %s | can't: %s |%s" % (name, row["cant"], " |" * (len(heads) - 2)))
            continue
        p = row.get("profile") or {}
        wall = statistics.median(row["wall_ms"]) if row["wall_ms"] else None
        span = statistics.median(row["span_ms"]) if row["span_ms"] and row["span_ms"][0] is not None else None
        lines.append("| %s |" % " | ".join((
            name, cell(row.get("attention")), cell(wall, "%.2f"), cell(span, "%.2f"), cell(p.get("busy_ms"), "%.2f"), cell(share(row.get("idle_share")), "%.0f%%"),
            cell(share(p.get("profiled_idle_share")), "%.0f%%"), cell(p.get("launches"), "%.0f"), cell(p.get("kernels"), "%.0f"),
            cell(row.get("peak_gb"), "%.2f"), cell(row.get("held_gb"), "%.2f"), cell(row.get("off_exact"), "%.1e"), cell(row.get("off_exact_at")), cell(row.get("off_first"), "%.1e"), cell(row.get("off_first_at")), cell(row.get("off_first_output"), "%.1e"),
            cell(row.get("same_bits_twice")), cell(row.get("same_bits_as_unrecorded")),
        )))
    return "\n".join(lines)


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--out", required=True, help="a folder for attention.json and the traces")
    p.add_argument("--scope", required=True, choices=("encoder", "blocks"))
    p.add_argument("--mode", default="update", choices=("update", "act"), help="update: forward and backward, passes back to back. act: forward alone without gradients, each pass waited for, as when the agents play (--samples is then the pictures of one pass: a group of games)")
    p.add_argument("--exact", action="store_true", help="also compare every variant with the same pass in fp64 (PyTorch's kernels; twice the memory, once)")
    p.add_argument("--device", default="cuda", choices=devices.DEVICES)
    p.add_argument("--variants", nargs="+", choices=tuple(VARIANTS), help="default: all, the first is the yardstick")
    p.add_argument("--samples", type=int, default=512, help="pictures a pass: a minibatch (the Gunbird runs': 512), or with --mode act one group of games (the Gunbird runs': 8, half of 16 games)")
    p.add_argument("--frames", type=int, nargs=3, default=(12, 160, 112), metavar=("C", "H", "W"), help="the Gunbird runs' frames")
    p.add_argument("--channels", type=int, nargs="+", default=(16, 32, 32), help="the convolution stages' (IMPALA's)")
    p.add_argument("--width", type=int, default=64)
    p.add_argument("--heads", type=int, default=4)
    p.add_argument("--mlp", type=int, default=128)
    p.add_argument("--blocks", type=int, default=2, help="attention blocks; 0: the convolution stages alone (--scope encoder)")
    p.add_argument("--activation", default="gelu")
    p.add_argument("--norm", default="layer")
    p.add_argument("--out-dim", type=int, default=256)
    p.add_argument("--rounds", type=int, default=4)
    p.add_argument("--passes", type=int, default=16, help="passes a round (the Gunbird runs' update has 16 minibatches)")
    p.add_argument("--seconds", type=float, default=240.0, help="no round starts after this long")
    p.add_argument("--card-gb", type=float, help="the most GPU memory this process may take, all variants together: each stays loaded for the alternating rounds, and a recording keeps a pass's maps")
    return p.parse_args(argv)


def main(argv):
    out = measure(parse(argv))
    print(table(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

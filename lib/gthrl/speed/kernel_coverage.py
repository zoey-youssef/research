"""How much of the card's time runs in our own kernels, for each of the three network types, and what is still
PyTorch's (README.md, "How much is ours").

    python -I -B -u -X utf8 lib/gthrl/speed/kernel_coverage.py trace --out D:/x/coverage     # on CUDA: a trace for each network and pass
    python lib/gthrl/speed/kernel_coverage.py read impala/update=x.json squares/acting=y.json --pictures 512 --card "RTX 3080"
    python lib/gthrl/speed/kernel_coverage.py left impala/update                              # all that is still PyTorch's

``read`` takes torch.profiler's traces into ``kernel_coverage.json`` and writes the README's tables from it; a network and pass
that isn't named keeps its numbers. Only kernels count, not copies or gaps. A kernel is ours if its name begins with one of
the kinds that our .cu files define (``KERNEL_<KIND>``), so a new one counts by itself, and a test fails until
`OPERATIONS` has a row that says what it does. Torch is needed for ``trace`` only."""

from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GTHRL = os.path.dirname(HERE)
if __name__ == "__main__":
    sys.path[:0] = [os.path.dirname(GTHRL)]
NUMBERS, README = os.path.join(HERE, "kernel_coverage.json"), os.path.join(GTHRL, "README.md")
BEGIN, END = "<!-- speed/kernel_coverage.py writes from here -->", "<!-- to here -->"
SPAN = "speed/passes"
"""The annotation around the traced passes."""

NETWORKS = {
    # name: (what the table calls it, the trainer's encoder_kernels that the traces are made with)
    "impala": ("`impala`", "fused"),
    "staged": ("`Staged`: IMPALA's stages and two attention blocks", "fused"),
    "squares": ("`Squares`", "torch"),
}
PASSES = ("update", "acting")

OPERATIONS = (
    # (the operation, forward kernels, backward kernels, the shapes measured, speed against PyTorch, error against fp64 and PyTorch's)
    ("A stage's convolution, bias and max-pool", ("entry",), ("entry_weights", "entry_input"), "160 x 112 x 12, 80 x 56 x 16, 40 x 28 x 32", "2.0 times, all of IMPALA's stages together", "features up to 7e-7 (PyTorch's alike); gradients up to 1.7e-6 (4.8e-6), ties decided alike"),
    ("A residual block's ReLU, convolution, bias and sum", ("conv",), ("conv", "conv_weights"), "80 x 56 x 16, 40 x 28 x 32, 20 x 14 x 32", "in the row above", "in the row above"),
    ("Attention: scores, softmax, weighted sum", ("attend",), ("attend_back",), "280 cells, 4 heads of 16", "3.6 times", "up to 6.8e-7 (6.7e-7), output and gradients"),
)

KINDS_OF_PYTORCH = (
    # (a pattern in a kernel's name, what it is); the first that matches counts
    ("[Ff]oreach|multi_tensor|[Aa]dam", "the optimizer"),
    ("fmha|MemEffAttention", "attention"),
    ("layer_norm", "layer norms"),
    ("gemm|gemv|cublas", "matrix products"),
    ("conv|dnn|winograd", "convolutions"),
    ("pool", "pooling"),
    ("Gelu", "GELU"),
    ("threshold|[Rr]elu", "ReLU"),
    ("softmax", "softmax"),
    ("reduce|norm|Norm", "sums and norms"),
    ("copy|Copy|Cat|[Ff]ill", "copies and fills"),
    ("elementwise", "sums and products by element"),
)


def our_kinds():
    """The kinds of kernel that our .cu files define, longest first."""
    found = set()
    for path in glob.glob(os.path.join(GTHRL, "*.cu")):
        with open(path, encoding="utf-8") as f:
            found.update(k.lower() for k in re.findall(r"defined\(KERNEL_(\w+)\)|#\s*ifdef\s+KERNEL_(\w+)", f.read()) for k in k if k)
    return sorted(found, key=lambda k: (-len(k), k))


def is_ours(name, kinds):
    """Our kernels are named <kind>[_back]_<sizes> (fused.py, attention.py)."""
    return re.match(r"(?:%s)(?:_back)?_\d" % "|".join(kinds), name) is not None


def pytorchs(name):
    """What a kernel of PyTorch's or its libraries' is, in a word or two."""
    return next((what for pattern, what in KINDS_OF_PYTORCH if re.search(pattern, name)), "other")


def shares(trace, kinds):
    """A loaded trace -> {"ms": the kernels' time in it, "ours": their share that is ours, "left": {what: share}, the
    largest first}, over the `SPAN` annotations."""
    events = [e for e in trace.get("traceEvents", []) if e.get("ph") == "X"]
    spans = [(float(e["ts"]), float(e["ts"]) + float(e["dur"])) for e in events if e.get("cat") == "user_annotation" and e.get("name") == SPAN]
    if not spans:
        raise ValueError("the trace has no %r annotation" % SPAN)
    ours, left = 0.0, collections.Counter()
    for e in events:
        if e.get("cat") == "kernel" and any(s <= float(e["ts"]) < t for s, t in spans):
            if is_ours(e["name"], kinds):
                ours += float(e["dur"])
            else:
                left[pytorchs(e["name"])] += float(e["dur"])
    total = ours + sum(left.values())
    if not total:
        raise ValueError("the trace has no kernels: was it made on CUDA?")
    return {"ms": round(total / 1e3, 2), "ours": round(ours / total, 4), "left": {k: round(v / total, 4) for k, v in left.most_common()}}


def table(numbers):
    """The README's two tables."""
    percent = lambda x: "%.0f%%" % (100 * x) if x >= 0.095 or not x else "%.1f%%" % (100 * x)  # noqa: E731
    out = ["| Network | Pass | Ours | Still PyTorch's, largest first | Traced |", "|---|---|---|---|---|"]
    for name, (title, _) in NETWORKS.items():
        for which in PASSES:
            x = numbers.get("%s/%s" % (name, which))
            if x is None:
                out.append("| %s | %s | not traced yet | | |" % (title, which))
                continue
            left = ", ".join("%s %s" % (k, percent(v)) for k, v in x["left"].items() if v >= 0.01)
            out.append("| %s | %s | **%s** | %s | %s, %d pictures |" % (title, which, percent(x["ours"]), left, x["card"], x["pictures"]))
    named = lambda kernels: ", ".join("`%s`" % k for k in kernels)  # noqa: E731
    out += ["", "| Operation | Forward | Backward | Measured at | Speed against PyTorch | Largest error against fp64 (PyTorch's) |", "|---|---|---|---|---|---|"]
    out += ["| %s | %s | %s | %s | %s | %s |" % (what, named(f), named(b), shapes, speed, error) for what, f, b, shapes, speed, error in OPERATIONS]
    return "\n".join(out)


def written(readme, numbers):
    """``readme``'s text with the tables of ``numbers`` between the two marks."""
    head, rest = readme.split(BEGIN)
    return "%s%s\n%s\n%s%s" % (head, BEGIN, table(numbers), END, rest.split(END)[1])


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def network(name, *, obs, device):
    """(the encoder told or not told its game with a last layer, as ``run(frames, game)``; its parameters; what
    `fused.used` takes): the ladder's sizes."""
    import torch
    from gthrl import fused, squares
    from gthrl.encoders import Attention, Conv, Norm, Project, Staged, make_encoder
    from torch import nn

    torch.manual_seed(0)
    if name == "squares":
        encoder = squares.Squares(obs[0], obs[1:], square=8, width=128, blocks=4, head_width=16, games=3, own_vectors=True)
    elif name == "staged":
        block = lambda position: Attention(64, 4, 128, "gelu", "layer", position)  # noqa: E731
        encoder = Staged(obs[0], obs[1:], stages=[Conv(16), Conv(32), Conv(32), Project(64), block("learned"), block("none"), Norm("layer")], out_dim=256)
    else:
        encoder = make_encoder(name, in_channels=obs[0], obs_hw=obs[1:])
    head = nn.Linear(encoder.out_dim, 144).to(device)
    encoder.to(device)
    kernels = NETWORKS[name][1] if device.type == "cuda" else "torch"
    how = fused.Fused(encoder, obs, device) if kernels == "fused" else None
    return (lambda x, g: head(encoder(x, g) if name == "squares" else encoder(x))), [*encoder.parameters(), *head.parameters()], how


def passes(name, which, *, obs, device, pictures, times, warm=5):
    """Makes ``warm`` passes, and gives back a function that makes ``times`` more and waits for them. An update is
    forward, backward, the clip and Adam's step; acting is forward alone, in PyTorch's kernels as the trainers have it."""
    import torch
    from gthrl import fused
    from torch import nn

    run, params, how = network(name, obs=obs, device=device)
    x = torch.randint(0, 256, (pictures, *obs), dtype=torch.uint8, device=device)
    game = torch.arange(pictures, device=device) % 3
    optimizer = torch.optim.Adam(params, 2.5e-4)

    def update():
        optimizer.zero_grad()
        with fused.used(how):
            run(x, game).square().mean().backward()
        nn.utils.clip_grad_norm_(params, 0.5)
        optimizer.step()

    def act():
        with torch.no_grad():
            run(x, game).cpu()

    def go(n):
        for _ in range(n):
            update() if which == "update" else act()
        if device.type == "cuda":
            torch.cuda.synchronize()

    go(warm)
    return lambda: go(times)


def trace(a):
    import torch
    from gthrl import device as devices

    device = devices.resolve("cuda")
    os.makedirs(a.out, exist_ok=True)
    torch.cuda.set_per_process_memory_fraction(min(1.0, a.card_gb * 1e9 / torch.cuda.get_device_properties(device).total_memory))
    card, acts, found = torch.cuda.get_device_name(device).replace("NVIDIA GeForce ", ""), torch.profiler.ProfilerActivity, {}
    with devices.conv_tf32(False):
        for name in NETWORKS:
            for which in PASSES:
                pictures = a.update_pictures if which == "update" else a.acting_pictures
                go = passes(name, which, obs=(12, 160, 112), device=device, pictures=pictures, times=3)
                with torch.profiler.profile(activities=[acts.CPU, acts.CUDA]) as made, torch.profiler.record_function(SPAN):
                    go()
                path = os.path.join(a.out, "%s-%s.json" % (name, which))
                made.export_chrome_trace(path)
                found["%s/%s" % (name, which)] = {**shares(load(path), our_kinds()), "card": card, "pictures": pictures}
                print(json.dumps({name + "/" + which: found[name + "/" + which]}), flush=True)
                del go
                torch.cuda.empty_cache()
    with open(os.path.join(a.out, "kernel_coverage.json"), "w", encoding="utf-8") as f:
        json.dump(found, f, indent=1)


def read(a):
    numbers, kinds = load(a.numbers) if os.path.exists(a.numbers) else {}, our_kinds()
    for item in a.traces:
        if "=" not in item:  # what `trace` wrote
            numbers.update(load(item))
            continue
        key, path = item.split("=", 1)
        if key not in known():
            raise SystemExit("%r isn't one of %s" % (key, ", ".join(known())))
        if a.pictures is None or a.card is None:
            raise SystemExit("a trace needs --pictures and --card")
        numbers[key] = {**shares(load(path), kinds), "card": a.card, "pictures": a.pictures}
    numbers = {k: numbers[k] for k in known() if k in numbers}
    with open(a.readme, encoding="utf-8") as f:
        text = written(f.read(), numbers)
    with open(a.numbers, "w", encoding="utf-8") as f:
        f.write(json.dumps(numbers, indent=1) + "\n")
    with open(a.readme, "w", encoding="utf-8") as f:
        f.write(text)


def known():
    return ["%s/%s" % (n, p) for n in NETWORKS for p in PASSES]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--numbers", default=NUMBERS, help=argparse.SUPPRESS)
    p.add_argument("--readme", default=README, help=argparse.SUPPRESS)
    sub = p.add_subparsers(required=True)
    t = sub.add_parser("trace")
    t.add_argument("--out", required=True)
    t.add_argument("--update-pictures", type=int, default=512)
    t.add_argument("--acting-pictures", type=int, default=16)
    t.add_argument("--card-gb", type=float, default=8.5, help="the most of the card's memory it may take")
    t.set_defaults(do=trace)
    r = sub.add_parser("read")
    r.add_argument("traces", nargs="+", metavar="network/pass=trace.json or the kernel_coverage.json of `trace`")
    r.add_argument("--pictures", type=int)
    r.add_argument("--card")
    r.set_defaults(do=read)
    w = sub.add_parser("left")
    w.add_argument("which", choices=known())
    w.set_defaults(do=lambda a: print("\n".join("%5.1f%%  %s" % (100 * v, k) for k, v in load(a.numbers)[a.which]["left"].items())))
    a = p.parse_args(argv)
    a.do(a)


if __name__ == "__main__":
    main()

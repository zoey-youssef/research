"""What `gthrl.squares.Squares` costs to teach and to ask for moves, beside `impala`, and whether attention written
out is still worth keeping (README.md, "Squares and a game token"). It learns nothing: made-up frames and answers.

    python -I -B -u -X utf8 lib/gthrl/speed/squares.py --device mps        # about 3 minutes of the GPU

An update is ``--pictures`` pictures of each of 3 games, forward and backward in parts, and one step of Adam. The time
given is a third of it, the median of ``--updates`` after 3 that don't count. Each run is a process of its own, so that
its peak memory (`gthrun.memguard`) is its own, and prints a line of JSON; the variants alternate for ``--rounds``
rounds, whose spread shows what a difference is worth. On MPS a process may take ``--card-gb`` at most.
"""

from __future__ import annotations

import os
import sys

_LIB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if __name__ == "__main__":
    sys.path[:0] = [_LIB]

import argparse  # noqa: E402
import json  # noqa: E402
import statistics  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

import psutil  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from torch import nn  # noqa: E402
from torch.profiler import record_function  # noqa: E402

from gthrl import device as devices  # noqa: E402
from gthrl import squares  # noqa: E402
from gthrl.encoders import make_encoder  # noqa: E402
from gthrun import memguard  # noqa: E402

VARIANTS = {"written out": squares.written_out, "pytorch": F.scaled_dot_product_attention, "impala": None}
"""`Squares` with either attention, and today's encoder, which learns from all the pictures at once."""
GAMES, ACTIONS, WARM = 3, 36, 3


class Network(nn.Module):
    def __init__(self, variant):
        super().__init__()
        self.told = variant != "impala"
        if self.told:
            self.encoder = squares.Squares(12, (160, 112), square=8, width=128, blocks=4, head_width=16, games=GAMES, own_vectors=True)
        else:
            self.encoder = make_encoder("impala", in_channels=12, obs_hw=(160, 112))
        self.actor = nn.Linear(self.encoder.out_dim, ACTIONS)

    def forward(self, x, game):
        return self.actor(self.encoder(x, game) if self.told else self.encoder(x))


def measure(variant, device, *, pictures, part, updates, card_gb):
    """One variant in this process -> its readings."""
    if device.type == "mps":
        torch.mps.set_per_process_memory_fraction(card_gb * 1e9 / torch.mps.recommended_max_memory())
    if VARIANTS[variant] is not None:
        squares.attend = VARIANTS[variant]
    torch.manual_seed(0)
    net = Network(variant).to(device)
    opt = torch.optim.Adam(net.parameters(), 3e-4)
    frames = torch.randint(0, 256, (GAMES, pictures, 12, 160, 112), dtype=torch.uint8)
    part = part if net.told else pictures
    took = []
    for _ in range(WARM + updates):
        start = time.perf_counter()
        opt.zero_grad(set_to_none=True)
        total = 0
        for g in range(GAMES):
            for x in frames[g].to(device).split(part):
                loss = -torch.log_softmax(net(x, torch.full((len(x),), g, device=device)), -1).mean(1).sum() / (GAMES * pictures)
                loss.backward()
                total = total + loss.detach()
        nn.utils.clip_grad_norm_(net.parameters(), 0.5)
        opt.step()
        float(total + sum(p.detach().sum() for p in net.parameters()))  # waits for the step
        took.append((time.perf_counter() - start) / GAMES)
    x, g, moves = frames[0, :8].to(device), torch.zeros(min(8, pictures), dtype=torch.int64, device=device), []
    with torch.no_grad():
        for _ in range(30):
            start = time.perf_counter()
            net(x, g).cpu()
            moves.append(time.perf_counter() - start)
    return {
        "variant": variant, "pictures": pictures, "part": part, "weights": sum(p.numel() for p in net.parameters()),
        "update_s": round(statistics.median(took[WARM:]), 4), "slowest_s": round(max(took[WARM:]), 4),
        "moves_ms": round(1e3 * statistics.median(moves[5:]), 2), "peak_gb": round(memguard.peak_private_bytes(psutil.Process()) / 1e9, 2),
    }


def spans_us(blocks=4, passes=2000):
    """What the names in a trace cost the CPU in one pass while nothing records, in microseconds."""
    start = time.perf_counter()
    for _ in range(passes * (blocks + 2)):
        with record_function("squares/block0"):
            pass
    return 1e6 * (time.perf_counter() - start) / passes


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--device", required=True)
    p.add_argument("--variants", nargs="+", choices=VARIANTS, default=list(VARIANTS))
    p.add_argument("--rounds", type=int, default=2)
    p.add_argument("--pictures", type=int, default=256)
    p.add_argument("--part", type=int, default=64)
    p.add_argument("--updates", type=int, default=10)
    p.add_argument("--card-gb", type=float, default=5.0)
    p.add_argument("--here", action="store_true", help="measure the one variant given in this process (what each run is started with)")
    a = p.parse_args(argv)
    if a.here:
        if len(a.variants) != 1:
            p.error("--here takes one variant")
        print(json.dumps(measure(a.variants[0], devices.resolve(a.device), pictures=a.pictures, part=a.part, updates=a.updates, card_gb=a.card_gb)), flush=True)
        return
    print(json.dumps({"torch": torch.__version__, "device": a.device, "spans_us": round(spans_us(), 1)}), flush=True)
    same = ["--here", "--device", a.device, "--pictures", str(a.pictures), "--part", str(a.part), "--updates", str(a.updates), "--card-gb", str(a.card_gb)]
    for _ in range(a.rounds):
        for variant in a.variants:
            subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), *same, "--variants", variant], check=True)


if __name__ == "__main__":
    main()

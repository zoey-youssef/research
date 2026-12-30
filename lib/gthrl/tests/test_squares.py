"""gthrl.squares.Squares: a transformer over squares of the picture, told its game by a token (README.md, "Squares and a
game token")."""

import copy
import json
import math
import os
import subprocess
import sys

import pytest
import torch
import torch.nn.functional as F
from rl_support import off
from torch.profiler import profile

from gthrl import squares
from gthrl.encoders import NORM_EPS
from gthrl.squares import Squares

HW = (24, 16)
GAMES = 3


def net(own=True, *, seed=0, moved=True, **kw):
    """A small `Squares`; ``moved`` takes every weight away from where it starts, since the scales start at zero and
    hide the game's second path."""
    torch.manual_seed(seed)
    e = Squares(4, HW, **{**dict(square=8, width=16, blocks=2, head_width=8, games=GAMES, game_vector=6, own_vectors=own), **kw})
    if moved:
        with torch.no_grad():
            for p in e.parameters():
                p.add_(0.1 * torch.randn_like(p))
    return e


def frames(n, channels=4, hw=HW, seed=1):
    return torch.randint(0, 256, (n, channels, *hw), dtype=torch.uint8, generator=torch.Generator().manual_seed(seed))


def games(*g):
    return torch.tensor(g, dtype=torch.int64)


def gradients(e, x, g, goal, parts):
    """The gradients of a loss summed over ``x``, learned in ``parts``; on the CPU, since `off` needs fp64."""
    e.zero_grad(set_to_none=True)
    for a, b, c in zip(x.chunk(parts), g.chunk(parts), goal.chunk(parts), strict=True):
        (e(a, b) * c).sum().backward()
    return [p.grad.cpu().clone() for p in e.parameters()]


def test_the_plans_size():
    """160 x 112 at 8 pixels: 280 squares, 1.0M weights at width 128, of which each game's own are 160."""
    make = lambda own, games: Squares(12, (160, 112), square=8, width=128, blocks=4, head_width=16, games=games, own_vectors=own)
    count = lambda e: sum(p.numel() for p in e.parameters())
    e = make(True, 3)
    assert e.where.shape == (280, 128) and e.out_dim == 128 and e.blocks[0].spec.heads == 8
    assert count(e) == 993_632
    assert count(make(True, 4)) - count(e) == 128 + 32
    assert count(make(False, 3)) == count(e) - 2 * (128 + 32) == count(make(False, 7))
    y = e(frames(2, 12, (160, 112)), games(0, 2))
    assert y.shape == (2, 128) and y.dtype == torch.float32


def by_hand(e, x, g):
    """The network from its formulas, square by square, with `encoders.Block`'s parts spelled out."""
    def normed(v):
        c = v - v.mean(-1, keepdim=True)
        return c / torch.sqrt(c.square().mean(-1, keepdim=True) + NORM_EPS)

    p, w, out = e.square, e.out_dim, []
    for picture, game in zip(x.to(torch.float64) / 255, g.tolist(), strict=True):
        cells = [e.token[game]]
        for r in range(HW[0] // p):
            for c in range(HW[1] // p):
                square = picture[:, r * p : (r + 1) * p, c * p : (c + 1) * p]
                cells.append(e.cut.weight @ square.flatten() + e.cut.bias + e.where[r * (HW[1] // p) + c])
        z = torch.stack(cells)
        v = e.vector[game] / e.vector[game].norm()
        for b in e.blocks:
            a0, b0, a1, b1 = (b.scales.weight @ v + b.scales.bias).split(w)
            q, k, val = ((normed(z) * (1 + a0) + b0) @ b.qkv.weight.T + b.qkv.bias).split(w, 1)
            d, heads = w // b.spec.heads, []
            for h in range(b.spec.heads):
                s = slice(h * d, (h + 1) * d)
                heads.append(torch.softmax(q[:, s] @ k[:, s].T / math.sqrt(d), 1) @ val[:, s])
            z = z + torch.cat(heads, 1) @ b.out.weight.T + b.out.bias
            z = z + F.gelu((normed(z) * (1 + a1) + b1) @ b.fc0.weight.T + b.fc0.bias) @ b.fc1.weight.T + b.fc1.bias
        out.append(normed(z[0]) * e.norm.weight + e.norm.bias)
    return torch.stack(out)


def in_fp64(e):
    """``e`` in fp64; its input is cast to the weights' type on the way into the first layer."""
    e = copy.deepcopy(e).double()
    e.cut.register_forward_pre_hook(lambda _, args: (torch.round(args[0].double() * 255) / 255,))
    return e


@pytest.mark.parametrize("own", [True, False])
def test_it_is_its_formulas(own, device):
    x, g = frames(4), games(0, 2, 1, 2)
    e = net(own)
    exact = in_fp64(e)
    want = by_hand(exact, x, g if own else 0 * g)
    assert torch.allclose(exact(x, g), want, rtol=1e-11, atol=1e-11)
    got = e.to(device)(x.to(device), g.to(device))
    assert torch.allclose(got.cpu().double(), want, rtol=1e-4, atol=1e-5)


@pytest.mark.parametrize("at", [False, True], ids=["as it starts", "moved"])
def test_both_attentions_agree(at, device, monkeypatch):
    """Written out and PyTorch's own, at the plan's sizes: features within 1e-5 of their size, and each parameter's
    gradient within 1e-4 of its size."""
    torch.manual_seed(0)
    e = Squares(12, (160, 112), square=8, width=128, blocks=4, head_width=16, games=3, own_vectors=True)
    with torch.no_grad():
        for p in e.parameters():
            p.add_(0.02 * torch.randn_like(p) * at)
    e.to(device)
    x, g = frames(4, 12, (160, 112)).to(device), games(0, 1, 2, 1).to(device)
    goal = torch.randn(4, 128, generator=torch.Generator().manual_seed(2)).to(device)
    results = []
    for way in (squares.written_out, F.scaled_dot_product_attention):
        monkeypatch.setattr(squares, "attend", way)
        results.append((e(x, g).detach().cpu(), gradients(e, x, g, goal, 1)))
    (y, dy), (z, dz) = results
    assert off(y, z) < 1e-5
    for (name, _), a, b in zip(e.named_parameters(), dy, dz, strict=True):
        assert off(a, b) < 1e-4 or (a == 0).all() and (b == 0).all(), name


def test_which_attention_runs(device, monkeypatch):
    ran = []
    for module, name in ((squares, "written_out"), (F, "scaled_dot_product_attention")):
        real = getattr(module, name)
        monkeypatch.setattr(module, name, lambda *a, real=real, name=name: ran.append(name) or real(*a))
    net().to(device)(frames(2).to(device), games(0, 1).to(device))
    assert ran == ["written_out" if device == "mps" else "scaled_dot_product_attention"] * 2


def test_learning_in_parts(device):
    """The same gradient in one go and in parts, to fp32's rounding."""
    e = net().to(device)
    x, g = frames(12).to(device), games(0, 1, 2, 2, 1, 0, 0, 0, 1, 2, 1, 1).to(device)
    goal = torch.randn(12, 16, generator=torch.Generator().manual_seed(2)).to(device)
    whole = gradients(e, x, g, goal, 1)
    for parts in (3, 12):
        for (name, _), a, b in zip(e.named_parameters(), gradients(e, x, g, goal, parts), whole, strict=True):
            assert off(a, b) < 1e-5, (name, parts)


def test_one_vector_is_every_game_with_the_same(device):
    """With the same vectors in every row, the network with a vector for each game is the one with a shared vector:
    the same features, and gradients that add up to the shared vector's."""
    own, shared = net(True).to(device), net(False).to(device)
    state = shared.state_dict()
    own.load_state_dict({k: v.expand(GAMES, -1) if k in ("token", "vector") else v for k, v in state.items()})
    x, g, goal = frames(6).to(device), games(0, 1, 2, 2, 1, 0).to(device), torch.ones(6, 16, device=device)
    goal[:, ::2] = -1
    assert torch.equal(own(x, g), shared(x, g))
    a, b = (dict(zip(dict(e.named_parameters()), gradients(e, x, g, goal, 1), strict=True)) for e in (own, shared))
    for name in b:
        assert off(a[name].sum(0, keepdim=True) if name in ("token", "vector") else a[name], b[name]) < 1e-5, name
    # and a shared vector can't tell games apart
    assert torch.equal(shared(x, g), shared(x, (g + 1) % GAMES))


def test_a_wrong_game_reaches_each_path(device):
    e = net().to(device)
    x, right, wrong = frames(3).to(device), games(0, 1, 2).to(device), games(1, 2, 0).to(device)
    with torch.no_grad():
        y = e(x, right)
        assert torch.equal(y, e(x, right, scale_game=right))
        both, scales, token = e(x, wrong), e(x, right, scale_game=wrong), e(x, wrong, scale_game=right)
        assert torch.equal(both, e(x, wrong, scale_game=wrong))
    for i in range(3):  # every picture, and the three ways differ
        for a, b in ((y, both), (y, scales), (y, token), (both, scales), (both, token), (scales, token)):
            assert off(a[i].cpu(), b[i].cpu()) > 1e-3
    # Each argument reaches its own vectors only.
    e(x[:1], right[:1], scale_game=wrong[:1]).square().sum().backward()
    assert e.token.grad.abs().sum(1).nonzero().flatten().tolist() == [0]
    assert e.vector.grad.abs().sum(1).nonzero().flatten().tolist() == [1]


def test_the_vectors_length_doesnt_matter():
    e, x, g = net(), frames(3), games(0, 1, 2)
    with torch.no_grad():
        y = e(x, g)
        e.vector.mul_(7)
        assert off(e(x, g), y) < 1e-5


@pytest.mark.parametrize("own", [True, False])
def test_every_parameter_learns(own, device):
    """As it starts, the scales' weights are zero, so the vectors behind them get their first gradient after one
    update; everything else has one at once."""
    e = net(own, moved=False).to(device)
    x, g = frames(6).to(device), games(0, 1, 2, 2, 1, 0).to(device)
    goal = torch.randn(6, 16, generator=torch.Generator().manual_seed(2)).to(device)
    opt = torch.optim.Adam(e.parameters(), 1e-3)
    for update in range(2):
        for (name, _), d in zip(e.named_parameters(), gradients(e, x, g, goal, 1), strict=True):
            rows = d.abs().flatten(1).sum(1) if name in ("token", "vector", "where") else d.abs().sum()[None]
            assert d.isfinite().all() and ((rows == 0).all() if name == "vector" and update == 0 else (rows > 0).all()), (name, update)
        opt.step()


def test_seeds():
    """A seed repeats, another differs, and both kinds of network get the same weights but for their vectors, of which
    the shared pair is the first game's."""
    a, b, other = (net(moved=False, seed=s).state_dict() for s in (0, 0, 1))
    shared = net(False, moved=False).state_dict()
    assert list(a) == list(shared)
    for name in a:
        assert torch.equal(a[name], b[name])
        assert ".scales." in name or name.startswith("norm.") or not torch.equal(a[name], other[name])
        assert torch.equal(a[name][: len(shared[name])], shared[name])


def test_where_it_starts():
    """Positions and tokens at 0.02, small beside the squares; the scales at zero."""
    torch.manual_seed(0)
    e = Squares(12, (160, 112), square=8, width=128, blocks=4, head_width=16, games=3, own_vectors=True)
    for drawn in (e.where, e.token):
        assert 0.018 < float(drawn.detach().std()) < 0.022
    assert all((p == 0).all() for b in e.blocks for p in b.scales.parameters())


def test_the_speed_script():
    """Every variant in a process of its own, small and on the CPU."""
    script = os.path.join(os.path.dirname(squares.__file__), "speed", "squares.py")
    small = ["--device", "cpu", "--rounds", "1", "--pictures", "2", "--part", "1", "--updates", "1"]
    done = subprocess.run([sys.executable, "-I", "-B", script, *small], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr
    head, *runs = map(json.loads, done.stdout.splitlines())
    assert head["spans_us"] > 0 and [(r["variant"], r["part"]) for r in runs] == [("written out", 1), ("pytorch", 1), ("impala", 2)]
    assert all(r["update_s"] > 0 and r["moves_ms"] > 0 and r["peak_gb"] > 0 for r in runs)


def test_wrong_input_is_refused():
    e, x, g = net(), frames(3), games(0, 1, 2)
    for bad in (x[:, :3], x[:, :, :16], x.transpose(2, 3), x[0], x.float()):
        with pytest.raises(ValueError, match="frames must be"):
            e(bad, g)
    with pytest.raises(ValueError, match="N at least 1"):
        e(x[:0], g[:0])
    for network in (e, net(False)):  # the shared one doesn't read the game, but refuses the same
        for bad in (g[:2], g[:, None], g.float(), g.int(), g + 1, g - 1):
            with pytest.raises(ValueError, match="^game must be"):
                network(x, bad)
            with pytest.raises(ValueError, match="^scale_game must be"):
                network(x, g, scale_game=bad)


@pytest.mark.parametrize("change, says", [
    (dict(square=5), "don't divide into squares"),
    (dict(head_width=5), "doesn't divide into heads"),
    (dict(square=0), "square must be"),
    (dict(blocks=0), "blocks must be"),
    (dict(games=0), "games must be"),
    (dict(game_vector=0), "game_vector must be"),
])
def test_wrong_sizes_are_refused(change, says):
    with pytest.raises(ValueError, match=says):
        net(**change)


def test_a_trace_names_the_parts():
    e = net()
    with profile() as trace:
        e(frames(2), games(0, 1))
    named = [ev.name for ev in sorted(trace.events(), key=lambda ev: ev.time_range.start) if ev.name.startswith("squares/")]
    assert named == ["squares/cut", "squares/block0", "squares/block1", "squares/read"]

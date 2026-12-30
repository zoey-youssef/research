"""gthrl.attention against the same block in fp64, and with `gthrl.fused` in an encoder of stages.
The kernels are CUDA's, so without a card only what they refuse is tested."""

import copy

import numpy as np
import pytest
import rl_support
from rl_support import off, same
import torch

from gthrl import attention, fused, nvrtc
from gthrl.encoders import Attention, Block, Conv, Norm, Project, Staged
from gthrl.policy import ActorCritic, Head

needs_cuda = pytest.mark.skipif(not torch.cuda.is_available(), reason="the kernels are for CUDA")
# For what a stand-in for `nvrtc` on the CPU (an emulator of the kernels, not in the repo) can't do: CUDA graphs, the card's limits.
needs_the_card = pytest.mark.skipif(not (torch.cuda.is_available() and torch.cuda.device_count()), reason="needs the card itself")
SIZES = [(20, 14, 64, 4, 128, 3), (7, 5, 32, 2, 48, 2), (3, 2, 8, 2, 12, 5), (6, 6, 96, 4, 144, 2), (4, 4, 64, 8, 256, 1)]
"""Rows, columns, width, heads, feed-forward width, samples: the size of IMPALA's grid on Gunbird's frames; cells that
aren't a multiple of a warp; fewer cells than a warp; wide heads; many narrow heads."""
KINDS = [("layer", "gelu"), ("rms", "gelu"), ("layer", "relu"), ("rms", "relu")]


def block(rows, cols, width, heads, mlp, norm, activation, position="learned", seed=0):
    torch.manual_seed(seed)
    b = Block(Attention(width, heads, mlp, activation, norm, position), rows, cols)
    with torch.no_grad():  # away from their starting values, which hide mistakes (a gain of 1, a bias of 0)
        for p in b.parameters():
            p.add_(0.2 * torch.randn_like(p))
    return b.cuda()


def cells(n, b, seed=1):
    return torch.randn(n, b.cells, b.spec.width, generator=torch.Generator().manual_seed(seed)).cuda()


def gradients(b, x, weight, how=None):
    """[output, the input's gradient, each parameter's] of sum(weight * block(x)): by ``how`` (a `Kernels`), else PyTorch's."""
    b.zero_grad(set_to_none=True)
    x = x.detach().clone().requires_grad_()
    y = (how or b)(x)
    (y * weight).sum().backward()
    return [y.detach(), x.grad, *(p.grad.detach().clone() for p in b.parameters())]


def names(b):
    return ["output", "input", *(k for k, _ in b.named_parameters())]


@needs_cuda
@pytest.mark.parametrize("norm, activation", KINDS)
@pytest.mark.parametrize("rows, cols, width, heads, mlp, n", SIZES)
def test_the_gradient_of_fp64(rows, cols, width, heads, mlp, n, norm, activation):
    """The output and every gradient are fp64's but for fp32's rounding, as PyTorch's fp32 ones are. A ReLU whose input
    is 0 but for rounding may open otherwise than in fp64 (README.md, "The encoder's kernels", ties): on these
    made-up inputs none is that near."""
    b = block(rows, cols, width, heads, mlp, norm, activation)
    x = cells(n, b)
    weight = torch.randn(x.shape, generator=torch.Generator().manual_seed(2)).cuda()
    ours = gradients(b, x, weight, attention.Kernels(b, "cuda"))
    exact = copy.deepcopy(b).double()
    want = gradients(exact, x.double(), weight.double())
    theirs = gradients(b, x, weight)
    for name, a, e, t in zip(names(b), ours, want, theirs, strict=True):
        assert a.shape == e.shape and a.dtype == torch.float32, name
        assert off(a, e) < max(2e-6, 4 * off(t, e)), (name, off(a, e), off(t, e))


@needs_cuda
@pytest.mark.parametrize("rows, cols, width, heads, mlp, n", SIZES[1:4])
def test_the_same_bits_again_and_for_a_sample_alone(rows, cols, width, heads, mlp, n):
    """Twice the same bits; and attention's output and gradient for a sample don't depend on what else is in the
    minibatch (the block's linear layers are PyTorch's, which doesn't promise that)."""
    b = block(rows, cols, width, heads, mlp, "layer", "gelu")
    x = cells(n, b)
    weight = torch.randn(x.shape, generator=torch.Generator().manual_seed(2)).cuda()
    k = attention.Kernels(b, "cuda")
    want = gradients(b, x, weight, k)
    assert same(gradients(b, x, weight, k), want)

    def attended(qkv, weight):
        qkv = qkv.clone().requires_grad_()
        out = attention._Attend.apply(qkv, k.attention)
        return out.detach(), torch.autograd.grad((out * weight).sum(), qkv)[0]

    qkv = torch.randn(n, b.cells, 3 * width, generator=torch.Generator().manual_seed(4)).cuda()
    whole, alone = attended(qkv, weight), attended(qkv[1:2], weight[1:2])
    assert torch.equal(alone[0], whole[0][1:2]) and torch.equal(alone[1], whole[1][1:2])


@needs_cuda
@pytest.mark.parametrize("norm, activation", KINDS)
def test_what_isnt_finite_stays_so(norm, activation):
    """A NaN in one sample's input makes that sample's output and gradients NaN and leaves the other samples' alone, as
    with PyTorch's kernels, so a run's check for non-finite losses and weights sees it. The same for a weight that
    overflows."""
    rows, cols, width, heads, mlp, n = SIZES[1]
    b = block(rows, cols, width, heads, mlp, norm, activation)
    x = cells(n + 1, b)
    weight = torch.randn(x.shape, generator=torch.Generator().manual_seed(2)).cuda()
    x[1, 3, 5] = float("nan")
    k = attention.Kernels(b, "cuda")
    ours, theirs = gradients(b, x, weight, k), gradients(b, x, weight)
    assert not ours[0][1].isfinite().any() and ours[0][0].isfinite().all() and ours[0][2].isfinite().all()
    for name, a, t in zip(names(b), ours, theirs, strict=True):
        assert torch.equal(a.isfinite(), t.isfinite()), name
    x = cells(n, b)
    with torch.no_grad():
        b.qkv.weight.mul_(1e30)
    ours, theirs = gradients(b, x, weight[:n], k), gradients(b, x, weight[:n])
    assert not ours[0].isfinite().any()
    for name, a, t in zip(names(b), ours, theirs, strict=True):
        assert bool(a.isfinite().all()) == bool(t.isfinite().all()), name


@needs_cuda
def test_a_card_without_the_shared_memory(monkeypatch):
    b = block(20, 14, 64, 4, 128, "layer", "gelu")
    monkeypatch.setattr(attention, "_made", {})
    monkeypatch.setattr(nvrtc, "shared_per_block", lambda: 48 * 1024)  # every CUDA card has this much
    with pytest.raises(RuntimeError, match='attend_back.*shared memory.*encoder_kernels="torch"'):
        attention.Kernels(b, "cuda")
    assert attention.Kernels(block(10, 14, 64, 4, 128, "layer", "gelu"), "cuda").attention.back.shared <= 48 * 1024


@needs_cuda
def test_blocks_of_one_size_share_their_kernels(monkeypatch):
    monkeypatch.setattr(attention, "_made", {})
    a = attention.Kernels(block(3, 2, 8, 2, 8, "layer", "gelu"), "cuda")
    made = dict(attention._made)
    b = attention.Kernels(block(3, 2, 8, 2, 8, "layer", "gelu", seed=1), "cuda")
    assert attention._made == made and len(made) == 2 and a.attention.back is b.attention.back


def encoder(seed=0):
    torch.manual_seed(seed)
    stages = [Conv(8), Conv(16), Conv(16), Project(32), Attention(32, 4, 64, "gelu", "layer", "learned"), Attention(32, 2, 48, "gelu", "rms", "none"), Norm("layer")]
    return Staged(4, (48, 36), stages=stages, out_dim=64).cuda()


@needs_cuda
def test_an_encoder_of_stages_with_them():
    """`fused.Fused` runs the three convolution stages and both blocks in our kernels and leaves the rest to PyTorch:
    the features and every parameter's gradient are PyTorch's but for rounding (and the convolutions' few ties)."""
    e = encoder()
    x = torch.randint(0, 256, (5, 4, 48, 36), dtype=torch.uint8, generator=torch.Generator().manual_seed(1)).cuda()
    weight = torch.randn(5, 64, generator=torch.Generator().manual_seed(2)).cuda()
    f = fused.Fused(e, (4, 48, 36), "cuda")
    assert sorted(f.blocks) == [5, 6] and fused.Fused(e, (4, 48, 36), "cuda", attend=False).blocks == {}  # attention left to PyTorch

    def gradients(how):
        e.zero_grad(set_to_none=True)
        with fused.used(how):
            y = e(x)
        (y * weight).sum().backward()
        return [y.detach(), *(p.grad.detach().clone() for p in e.parameters())]

    ours, theirs = gradients(f), gradients(None)
    for name, a, b in zip(["features", *(k for k, _ in e.named_parameters())], ours, theirs, strict=True):
        assert off(a, b) < 1e-3, (name, off(a, b))
    assert same(gradients(f), ours)
    with f.used(), torch.no_grad():  # only passes with gradients use them
        assert torch.equal(e(x), theirs[0])


def recorded(k, x):
    """``k`` (a `Kernels`) on inputs like ``x``, forward and backward, as CUDA graphs."""

    class Module(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.block = k.block

        def forward(self, x):
            return k(x)

    from gthrl.acting import nothing_freed

    with nothing_freed():
        return torch.cuda.make_graphed_callables(Module(), (x.detach().clone().requires_grad_(),))


@needs_the_card
def test_recorded_as_a_cuda_graph_the_same_bits():
    """A block's forward and backward can be recorded as CUDA graphs and replayed (the kernels' launches are all on the
    stream): the same bits as launched one by one,
    also after the weights change in place."""
    rows, cols, width, heads, mlp, n = SIZES[0]
    b = block(rows, cols, width, heads, mlp, "layer", "gelu")
    for p in b.parameters():  # a recording writes its gradients to the same memory each time: copies (gthrl.unroll)
        p.register_hook(torch.clone)
    k = attention.Kernels(b, "cuda")
    x = cells(n, b)
    replay = recorded(k, x)
    for step in range(3):
        x = cells(n, b, seed=10 + step)
        weight = torch.randn(x.shape, generator=torch.Generator().manual_seed(step)).cuda()
        assert same(gradients(b, x, weight, replay), gradients(b, x, weight, k))
        with torch.no_grad():
            for p in b.parameters():
                p.mul_(1.01)


@needs_the_card
def test_other_tiles_the_same_bits(monkeypatch):
    """Threads a block of attention's kernels change the speed, not the bits."""
    rows, cols, width, heads, mlp, n = SIZES[0]
    b = block(rows, cols, width, heads, mlp, "layer", "gelu")
    x = cells(n, b)
    weight = torch.randn(x.shape, generator=torch.Generator().manual_seed(2)).cuda()
    want = gradients(b, x, weight, attention.Kernels(b, "cuda"))
    monkeypatch.setattr(attention, "_made", {})
    monkeypatch.setattr(attention, "MAX_THREADS", 128)
    assert same(gradients(b, x, weight, attention.Kernels(b, "cuda")), want)


def trainer(testcore, device, **kw):
    torch.manual_seed(0)
    policy = ActorCritic(encoder(), recurrent_hidden=16, heads=[Head.of("x", np.ones(144, bool))])
    rows = []
    return rl_support.small_trainer(testcore, device, policy, hw=(48, 36), log=rows.append, **kw), rows


@needs_the_card
def test_a_training_with_them(testcore):
    """Learns what PyTorch's kernels do but for rounding, and twice the same bits."""
    weights = []
    for kernels in ("fused", "fused", "torch"):
        tr, rows = trainer(testcore, "cuda", encoder_kernels=kernels)
        try:
            start = [p.detach().clone() for p in tr.policy.parameters()]
            tr.train(until_step=64)
            assert rows[0]["encoder_kernels"] == kernels and (tr.fused is not None) == (kernels == "fused")
            weights.append([p.detach().clone() for p in tr.policy.parameters()])
        finally:
            tr.envs.close()
    assert same(weights[0], weights[1])
    moved = torch.cat([(a - s).flatten() for a, s in zip(weights[0], start, strict=True)])
    apart = torch.cat([(a - b).flatten() for a, b in zip(weights[0], weights[2], strict=True)])
    assert 0 < float(apart.norm()) < 0.05 * float(moved.norm())


def test_where_they_cant_run():
    b = Block(Attention(8, 2, 12, "gelu", "layer", "none"), 3, 2)
    with pytest.raises(ValueError, match="for CUDA, not cpu"):
        attention.Kernels(b, "cpu")
    with pytest.raises(ValueError, match="an encoders.Block, not Linear"):
        attention.Kernels(b.qkv, "cuda")
    with pytest.raises(ValueError, match="a head's channels in fours, not 2"):
        attention.Kernels(Block(Attention(8, 4, 12, "gelu", "layer", "none"), 3, 2), "cuda")
    policy = ActorCritic(Staged(4, (48, 36), stages=[Conv(8), Conv(8), Project(8), Attention(8, 2, 8, "gelu", "layer", "none")], out_dim=16), recurrent_hidden=None, heads=[Head.of("x", np.ones(144, bool))])
    with pytest.raises(ValueError, match="three Conv stages first and none later"):
        fused.made("fused", policy, (4, 48, 36), "cuda")
    assert fused.made("torch", policy, (4, 48, 36), "cpu") is None

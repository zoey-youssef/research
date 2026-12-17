"""gthrl.fused against the same encoder in fp64. The kernels are CUDA's, so without a card only the
errors are tested."""

import numpy as np
import pytest
import torch
import torch.nn.functional as F

from gthrl import fused, nvrtc
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head

needs_cuda = pytest.mark.skipif(not torch.cuda.is_available(), reason="the kernels are for CUDA")
SIZES = [(4, (160, 112), 64), (1, (160, 112), 64), (3, (45, 38), 5), (8, (36, 52), 1)]
"""Channels, height and width, images: the runs', and others that the tiles don't divide."""


def encoder(channels, hw, seed=0):
    torch.manual_seed(seed)
    return make_encoder("impala", in_channels=channels, obs_hw=hw).cuda()


def frames(kind, n, channels, hw):
    g = torch.Generator().manual_seed(1)
    x = torch.randint(0, 256, (n, channels, *hw), dtype=torch.uint8, generator=g)
    if kind == "ties":  # blocks of one colour: most windows of the pooling have several largest pixels
        x = x[:, :, ::16, ::16].repeat_interleave(16, 2).repeat_interleave(16, 3)[:, :, : hw[0], : hw[1]]
    elif kind == "border":
        x[:, :, 1:-1, 1:-1] = 0
    return x.contiguous().cuda()


def gradients(e, x, weight, how=None):
    """[features, each parameter's gradient] of sum(weight * features): by ``how`` (a `Fused`), else PyTorch's."""
    e.zero_grad(set_to_none=True)
    with fused.used(how):
        y = e(x)
    (y * weight).sum().backward()
    return [y.detach(), *(p.grad.detach().clone() for p in e.parameters())]


def off(a, b):
    return float((a.double() - b.double()).norm() / b.double().norm().clamp(min=1e-30))


def same(a, b):
    return all(torch.equal(x, y) for x, y in zip(a, b, strict=True))


def decisions(f, x):
    """What the kernels decided on ``x``: per stage which of its window's pixels each pooled one took and where its four
    ReLUs were open, then the two ReLUs after the stages. Maps as [image, channel, row, column]."""
    t, out = f.encoder.trunk, []
    y = fused._Trunk.apply(x, f.stages, *fused._parameters(t[:3]))
    for k in range(3):
        _, won, *maps = (m.permute(0, 3, 1, 2) if k or i else m for i, m in enumerate(y.grad_fn.saved_tensors[6 * k : 6 * k + 6]))
        out += [won.long(), *(m > 0 for m in maps)]
    flat = y.detach().flatten(1)
    return [*out, flat > 0, f.encoder.head[0](torch.relu(flat)) > 0]


def following(e, x, decided):
    """The encoder's features, taking every ReLU and pooling window as ``decided`` says."""
    decided = iter(decided)

    def relu(v):
        return v * next(decided)

    for s in list(e.trunk)[:3]:
        y, won = s.conv(x), next(decided)
        rows, cols = (2 * torch.arange(n, device=x.device) - 1 for n in won.shape[2:])
        at = (rows.view(-1, 1) + won // 3) * y.shape[3] + cols + won % 3
        x = y.flatten(2).gather(2, at.flatten(2)).view(won.shape)
        for r in (s.res0, s.res1):
            x = x + r.conv1(relu(r.conv0(relu(x))))
    return relu(e.head[0](relu(x.flatten(1))))


def pooled(y):
    """PyTorch's pooling of an entry's convolution ``y``: its output, which of its window's 9 pixels each took (as `won`),
    and the windows [image, channel, 9, pooled pixel] with -infinity outside the image."""
    out, at = F.max_pool2d(y, 3, 2, 1, return_indices=True)
    rows, cols = (2 * torch.arange(n, device=y.device) - 1 for n in out.shape[2:])
    won = (at // y.shape[3] - rows.view(-1, 1)) * 3 + at % y.shape[3] - cols
    return out, won, F.unfold(F.pad(y, (1, 1, 1, 1), value=float("-inf")), 3, stride=2).view(*y.shape[:2], 9, -1)


def decided_by(e, x):
    """`decisions` as ``e`` itself takes them on ``x``, each with how far another decision is from it: by how much the
    pixel it takes is below the window's largest, or the ReLU's input is from 0, relative to the map's largest value.
    With cuDNN off, so that equal neighbourhoods give equal bits."""
    out = []

    def relu(v):
        out.append((v > 0, lambda other: v.abs() / v.abs().max()))

    with torch.no_grad(), torch.backends.cudnn.flags(enabled=False):
        for s in list(e.trunk)[:3]:
            x, won, windows = pooled(s.conv(x))
            top = x.abs().max()
            out.append((won, lambda other, x=x, windows=windows, top=top: (x - windows.gather(2, other.flatten(2).unsqueeze(2)).view(x.shape)) / top))
            for r in (s.res0, s.res1):
                relu(x)
                middle = r.conv0(torch.relu(x))
                relu(middle)
                x = x + r.conv1(torch.relu(middle))
        relu(x.flatten(1))
        relu(e.head[0](torch.relu(x.flatten(1))))
    return out


@needs_cuda
@pytest.mark.parametrize("kind", ["noise", "ties", "border"])
@pytest.mark.parametrize("channels, hw, n", SIZES)
def test_the_gradient_of_fp64(channels, hw, n, kind):
    """Where a ReLU's input is 0 but for rounding, or two pixels of a pooling window are equal but for it, fp32 and fp64
    may decide otherwise, and the gradient jumps, with PyTorch's kernels as with these. So fp64 is told what the
    kernels decided: every other difference has to be rounding. And the decisions have to be fp64's, but for near-ties
    (within 1e-5 of the map's largest value, at most one decision in 10^4), and exact ties go PyTorch's way: the first
    of equal pixels wins."""
    e, x = encoder(channels, hw), frames(kind, n, channels, hw)
    weight = torch.randn(n, 256, generator=torch.Generator().manual_seed(2)).cuda()
    f = fused.Fused(e, (channels, *hw), "cuda")
    ours, decided = gradients(e, x, weight, f), decisions(f, x)
    exact = make_encoder("impala", in_channels=channels, obs_hw=hw).cuda().double()
    exact.load_state_dict(e.state_dict())
    theirs, apart = decided_by(exact, x.double() / 255), []
    for a, (b, far) in zip(decided, theirs, strict=True):
        other = a != b
        apart.append(int(other.sum()))
        worst = float(far(a)[other].max()) if other.any() else 0.0
        assert worst < 1e-5, "a decision that isn't a near-tie in fp64"
    assert sum(apart) <= 1e-4 * sum(a.numel() for a in decided), apart
    if kind == "ties":  # the first of equal pixels wins, as in PyTorch: equal in fp64, they are in fp32 too
        with torch.backends.cudnn.flags(enabled=False):
            out, won, windows = pooled(exact.trunk[0].conv(x.double() / 255))
        tied = (windows == out.flatten(2).unsqueeze(2)).sum(2).view(out.shape) > 1
        assert tied.float().mean() > 0.5 and torch.equal(decided[0][tied], won[tied])
    y = following(exact, x.double() / 255, decided)
    (y * weight.double()).sum().backward()
    for name, a, b in zip(["features", *(k for k, _ in e.named_parameters())], ours, [y.detach(), *(p.grad for p in exact.parameters())], strict=True):
        assert a.shape == b.shape and off(a, b) < 2e-5, name
    with torch.no_grad():
        free = exact.head(exact.trunk(x.double() / 255))
    assert off(ours[0], free) < 2e-6


@needs_cuda
@pytest.mark.parametrize("broken", ["nan", "overflow"])
def test_what_isnt_finite_stays_so(broken):
    """A NaN, or an activation that overflows (inf - inf in a sum gives NaN), reaches the features and the gradients
    where it does with PyTorch's own convolutions, so a run's check for non-finite losses and weights sees it. cuDNN's
    may leave a weight-gradient entry finite where the products in its sum give a NaN (0 x inf; seen on an RTX 3080
    with the overflow), so against cuDNN only each tensor's having a non-finite value has to agree."""
    channels, hw, n = 4, (36, 52), 2
    e, x = encoder(channels, hw), frames("noise", n, channels, hw)
    with torch.no_grad():
        if broken == "nan":
            e.trunk[0].res0.conv0.bias[3] = float("nan")
        else:
            for conv in (e.trunk[1].res0.conv0, e.trunk[1].res0.conv1):
                conv.weight.mul_(1e30)
    weight = torch.randn(n, 256, generator=torch.Generator().manual_seed(2)).cuda()
    ours = gradients(e, x, weight, fused.Fused(e, (channels, *hw), "cuda"))
    with torch.backends.cudnn.flags(enabled=False):
        theirs = gradients(e, x, weight)
    cudnn = gradients(e, x, weight)
    assert not ours[0].isfinite().all()
    for name, a, b, c in zip(["features", *(k for k, _ in e.named_parameters())], ours, theirs, cudnn, strict=True):
        assert torch.equal(a.isfinite(), b.isfinite()), name
        assert bool(a.isfinite().all()) == bool(c.isfinite().all()), name


@needs_cuda
def test_gradients_are_the_slope_of_the_loss():
    channels, hw, n = SIZES[0]
    e, x = encoder(channels, hw), frames("noise", n, channels, hw)
    weight, f = torch.randn(n, 256, generator=torch.Generator().manual_seed(2)).cuda(), fused.Fused(e, (channels, *hw), "cuda")
    grads = gradients(e, x, weight, f)[1:]
    for (name, p), g in zip(e.named_parameters(), grads, strict=True):
        way, loss = g / g.norm(), []
        for step in (3e-3, -3e-3):
            with torch.no_grad():
                p.add_(way, alpha=step)
            with fused.used(f):
                loss.append(float((e(x).detach().double() * weight).sum()))
            with torch.no_grad():
                p.add_(way, alpha=-step)
        assert (loss[0] - loss[1]) / 6e-3 == pytest.approx(float(g.norm()), rel=0.05), name


@needs_cuda
@pytest.mark.parametrize("channels, hw, n", SIZES[1:])
def test_the_same_bits_again_and_with_every_tile(channels, hw, n, monkeypatch):
    e, x = encoder(channels, hw), frames("noise", n, channels, hw)
    weight = torch.randn(n, 256, generator=torch.Generator().manual_seed(2)).cuda()
    f = fused.Fused(e, (channels, *hw), "cuda")
    want = gradients(e, x, weight, f)
    assert same(gradients(e, x, weight, f), want)
    tiles = fused.TILES
    for k in range(1, max(len(t) for t in tiles.values())):
        monkeypatch.setattr(fused, "TILES", {kind: (t[min(k, len(t) - 1)],) for kind, t in tiles.items()})
        assert same(gradients(e, x, weight, fused.Fused(e, (channels, *hw), "cuda")), want)


@needs_cuda
def test_a_card_without_the_shared_memory(monkeypatch):
    e = encoder(4, (36, 36))
    limit = nvrtc.shared_per_block()
    monkeypatch.setattr(nvrtc, "shared_per_block", lambda: 48 * 1024)  # every CUDA card has this much
    used = fused.Fused(e, (4, 36, 36), "cuda")
    assert all(layer.kernel.shared <= 48 * 1024 < limit for s in used.stages for layer in vars(s).values() if isinstance(layer, fused._Layer))
    monkeypatch.setattr(nvrtc, "shared_per_block", lambda: 1024)
    with pytest.raises(RuntimeError, match='shared memory.*encoder_kernels="torch"'):
        fused.Fused(e, (4, 36, 36), "cuda")


@needs_cuda
def test_only_the_update_uses_them_and_nothing_is_kept():
    channels, hw, n = SIZES[0]
    e, x = encoder(channels, hw), frames("noise", n, channels, hw)
    f, calls = fused.Fused(e, (channels, *hw), "cuda"), []
    f._features = lambda x, inner=f._features: calls.append(len(x)) or inner(x)
    with f.used():
        with torch.no_grad():
            e(x)
        assert not calls
        with pytest.raises(ValueError, match="uint8"):
            e(x[:, :, 1:])
        calls.clear()
        weight, held = torch.ones(n, 256).cuda(), set()
        for _ in range(4):
            e.zero_grad(set_to_none=True)
            (e(x) * weight).sum().backward()
            held.add(torch.cuda.memory_allocated())
    assert len(calls) == 4 and len(held) == 1
    e(x)
    assert len(calls) == 4


def trainer_policy(hw):
    torch.manual_seed(0)
    return ActorCritic(make_encoder("impala", in_channels=4, obs_hw=hw), recurrent_hidden=16, heads=[Head.of("x", np.ones(144, bool))])


def test_where_they_cant_run():
    policy = trainer_policy((48, 36))
    with pytest.raises(ValueError, match="encoder_kernels must be one of"):
        fused.made("cudnn", policy, (4, 48, 36), "cpu")
    with pytest.raises(ValueError, match="for CUDA, not cpu"):
        fused.made("fused", policy, (4, 48, 36), "cpu")
    policy.encoder = make_encoder("nature", in_channels=4, obs_hw=(48, 36))
    with pytest.raises(ValueError, match="impala encoder, not NatureCNN"):
        fused.made("fused", policy, (4, 48, 36), "cuda")
    assert fused.made("torch", policy, (4, 48, 36), "cpu") is None

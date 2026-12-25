"""gthrl.fused against the same encoder in fp64, and what a trainer does with the setting.
The kernels are CUDA's, so without a card only the setting is tested."""

import contextlib
import functools

import numpy as np
import pytest
import rl_support
import torch
import torch.nn.functional as F

from gthrl import fused, nvrtc, overlap
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

needs_cuda = pytest.mark.skipif(not torch.cuda.is_available(), reason="the kernels are for CUDA")
SIZES = [(4, (160, 112), 64), (1, (160, 112), 64), (3, (45, 38), 5), (8, (36, 52), 1), (12, (160, 112), 64)]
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
    y = fused._Trunk.apply(x, f.stages, f.formats, *fused._parameters(t[:3]))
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


class _Kept(torch.autograd.Function):
    """``kept`` (a map as the kernels stored it) in ``v``'s place: forward its value, backward the gradient rounded to
    ``fmt`` as the kernels keep it. fp16's scale (a list of one) is set as the kernels set it, from the first gradient
    to come back: the stages' output's."""

    @staticmethod
    def forward(ctx, v, kept, fmt, scale):
        ctx.fmt, ctx.scale = fmt, scale
        return kept.to(v.dtype)

    @staticmethod
    def backward(ctx, g):
        if ctx.scale[0] is None:
            top = float(g.abs().max().clamp(min=2.0**-100))
            ctx.scale[0] = min(max(2.0 ** np.floor(np.log2(fused.GRAD_RANGE / top)), 2.0**-60), 2.0**60) if ctx.fmt == "fp16" else 1.0
        s = ctx.scale[0]
        return (g * s).to(fused.FORMATS[ctx.fmt][1]).to(g.dtype) / s, None, None, None


def rounding_off(v, stored, dtype):
    """How far ``stored`` is from the exact ``v`` rounded to ``dtype``: the largest |stored - v| beyond half a unit in the last
    place of ``dtype`` at v, relative to the map's largest value (what fp32's arithmetic may add), and the share of values that
    aren't v's nearest."""
    v = v.double()
    exponent = torch.floor(torch.log2(v.abs().clamp(min=torch.finfo(dtype).smallest_normal)))
    beyond = ((stored.double() - v).abs() - 0.5 * torch.exp2(exponent) * torch.finfo(dtype).eps).clamp(min=0)
    return float(beyond.max() / v.abs().max()), float((stored != v.to(dtype)).float().mean())


@needs_cuda
@pytest.mark.parametrize("maps, grad_maps", [("bf16", "fp32"), ("fp16", "fp32"), ("bf16", "bf16"), ("fp16", "fp16")])
@pytest.mark.parametrize("channels, hw, n", [SIZES[0], SIZES[2]])
def test_16_bit_maps_are_the_layers_rounded(channels, hw, n, maps, grad_maps):
    """Each map the kernels keep is its layer's exact (fp64) output from the kept inputs, rounded to the nearest, but for
    fp32's rounding: by at most 1e-6 of the map's largest value beyond that, and other than the nearest rarely. The gradients are then the
    exact ones of that computation, given its decisions, with the gradient maps rounded where they are kept.
    Against PyTorch's fp32 they differ by far more: one rounding that goes the other way changes the next layer's
    input, and so on (README.md, "Precision")."""
    e, x = encoder(channels, hw), frames("noise", n, channels, hw)
    weight = torch.randn(n, 256, generator=torch.Generator().manual_seed(2)).cuda() * 1e-3
    f, dtype = fused.Fused(e, (channels, *hw), "cuda", maps=maps, grad_maps=grad_maps), fused.FORMATS[maps][1]
    ours = gradients(e, x, weight, f)
    y = fused._Trunk.apply(x, f.stages, f.formats, *fused._parameters(e.trunk[:3]))
    kept = [m.permute(0, 3, 1, 2) if m.dim() == 4 and k else m for k, m in enumerate(y.grad_fn.saved_tensors[:18])]
    exact = make_encoder("impala", in_channels=channels, obs_hw=hw).cuda().double()
    exact.load_state_dict(e.state_dict())
    scale, worst, rare = [None], 0.0, []
    def keep(v, stored):
        nonlocal worst
        beyond, other = rounding_off(v.detach(), stored, dtype)
        worst = max(worst, beyond)
        rare.append(other)
        return _Kept.apply(v, stored, grad_maps, scale)
    h = x.double() / 255
    nexts = [kept[6], kept[12], y.detach()]
    for k, s in enumerate(list(exact.trunk)[:3]):
        won = kept[6 * k + 1].long()
        conv = s.conv(h)
        rows, cols = (2 * torch.arange(m, device=x.device) - 1 for m in won.shape[2:])
        at = (rows.view(-1, 1) + won // 3) * conv.shape[3] + cols + won % 3
        h = keep(conv.flatten(2).gather(2, at.flatten(2)).view(won.shape), kept[6 * k + 2])
        for b, r in enumerate((s.res0, s.res1)):
            middle = keep(r.conv0(torch.relu(h)), kept[6 * k + 3 + 2 * b])
            out = h + r.conv1(torch.relu(middle))
            h = keep(out, kept[6 * k + 4 + 2 * b] if b == 0 else nexts[k])
    want = exact.head(torch.relu(h.flatten(1)))
    (want * weight.double()).sum().backward()
    assert worst < 1e-6 and max(rare) < 0.01, (worst, rare)
    # fp32 and fp64 round a gradient map's sum to different neighbours now and then, and the step goes on: limits by the
    # unit in the last place of the gradient maps. The fp32 case shows the arrangement exactly, and the 16-bit ones
    # differ from it only in Map<GS>.
    limit = 2e-5 if grad_maps == "fp32" else 2 * torch.finfo(fused.FORMATS[grad_maps][1]).eps
    for name, a, b in zip(["features", *(k for k, _ in e.named_parameters())], ours, [want.detach(), *(p.grad for p in exact.parameters())], strict=True):
        assert off(a, b) < limit, (name, off(a, b))


@needs_cuda
def test_fp16_gradient_maps_back_off_where_they_overflow(monkeypatch):
    """With the gradient scaled so far that its maps overflow fp16 (GRAD_RANGE at 2^30), the backward is done again
    with smaller scales until none does, and gives the gradients of the usual scale: a power of two changes no
    rounding while nothing overflows or becomes subnormal."""
    channels, hw, n = SIZES[0]
    e, x = encoder(channels, hw), frames("noise", n, channels, hw)
    weight = torch.randn(n, 256, generator=torch.Generator().manual_seed(2)).cuda() * 1e-3
    usual = gradients(e, x, weight, fused.Fused(e, (channels, *hw), "cuda", grad_maps="fp16"))
    monkeypatch.setattr(fused, "GRAD_RANGE", 2.0**30)
    monkeypatch.setattr(fused, "BACK_OFFS", 0)
    broken = gradients(e, x, weight, fused.Fused(e, (channels, *hw), "cuda", grad_maps="fp16"))
    assert not all(t.isfinite().all() for t in broken[1:]), "2^30 should overflow without a back-off"
    monkeypatch.setattr(fused, "BACK_OFFS", 4)
    ours = gradients(e, x, weight, fused.Fused(e, (channels, *hw), "cuda", grad_maps="fp16"))
    for k, (a, b) in enumerate(zip(ours, usual, strict=True)):
        assert a.isfinite().all() and off(a, b) < 1e-3, (k, off(a, b))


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


def trainer(testcore, device, hw, **kw):
    policy = trainer_policy(hw).to(device)
    envs = overlap.make_groups(functools.partial(rl_support.testcore_env, testcore, max_episode_frames=23, obs_size=hw), 4, 2, 0.0)
    cfg = PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": 16, "num_minibatches": 2, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4})
    rows = []
    return overlap.OverlapTrainer(envs, policy, cfg, device=device, game_of_env=[0] * 4, teachers=[], total_steps=3 * 64, seed=3, log=rows.append, **kw), rows


@needs_cuda
def test_a_training_with_them(testcore, tmp_path):
    """Learns what PyTorch's kernels do but for rounding, twice the same bits, and goes on with them from its checkpoint."""
    weights, path = [], str(tmp_path / "ck.pt")
    for kernels in ("fused", "fused", "torch"):
        tr, rows = trainer(testcore, "cuda", (48, 36), encoder_kernels=kernels)
        try:
            tr.train(until_step=64, checkpoint_path=path if kernels == "fused" else str(tmp_path / "other.pt"), checkpoint_every=1)
            assert rows[0]["encoder_kernels"] == kernels and (tr.fused is not None) == (kernels == "fused")
            weights.append([p.detach().clone() for p in tr.policy.parameters()])
            if kernels == "torch":
                tr.load(path)
                assert tr.encoder_kernels == "fused" and isinstance(tr.fused, fused.Fused)
                tr.train(until_step=128)
                assert rows[-1]["encoder_kernels"] == "fused"
        finally:
            tr.envs.close()
    assert same(weights[0], weights[1])
    start = [p.detach().clone() for p in trainer_policy((48, 36)).parameters()]
    moved = torch.cat([(a - s.cuda()).flatten() for a, s in zip(weights[0], start, strict=True)])
    apart = torch.cat([(a - b).flatten() for a, b in zip(weights[0], weights[2], strict=True)])
    assert 0 < float(apart.norm()) < 0.05 * float(moved.norm())


def trainer_policy(hw):
    torch.manual_seed(0)
    return ActorCritic(make_encoder("impala", in_channels=4, obs_hw=hw), recurrent_hidden=16, heads=[Head.of("x", np.ones(144, bool))])


def test_a_run_keeps_the_kernels_it_began_with(testcore, tmp_path, monkeypatch):
    """PyTorch's unless asked for, recorded with the run, and PyTorch's in a checkpoint from before it was recorded."""
    used = []

    class Stand:
        def __init__(self, encoder, obs_chw, device):
            assert obs_chw == (4, 48, 36)

        def used(self):
            used.append("fused")
            return contextlib.nullcontext()

    monkeypatch.setattr(fused, "Fused", Stand)
    for kernels in ("torch", "fused"):
        tr, rows = trainer(testcore, "cpu", (48, 36), **({"encoder_kernels": kernels} if kernels == "fused" else {}))
        try:
            tr.train(until_step=64, checkpoint_path=str(tmp_path / kernels), checkpoint_every=1)
            assert rows[-1]["encoder_kernels"] == kernels and bool(used) == (kernels == "fused")
            other = {"torch": "fused", "fused": "torch"}[kernels]
            tr._use_kernels(other)
            tr.load(str(tmp_path / kernels))
            assert tr.encoder_kernels == kernels and (tr.fused is None) == (kernels == "torch")
            if kernels == "fused":
                old = torch.load(str(tmp_path / kernels), weights_only=False)
                del old["encoder_kernels"]
                torch.save(old, tmp_path / "old")
                tr.load(str(tmp_path / "old"))
                assert tr.encoder_kernels == "torch" and tr.fused is None
        finally:
            tr.envs.close()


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

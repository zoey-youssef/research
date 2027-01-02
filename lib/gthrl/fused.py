"""The IMPALA encoder's forward and backward in the update with kernels of our own (README.md, "The encoder's
kernels"; fused.cu), and with them the attention blocks of an encoder of stages (attention.py). PyTorch runs each small step over whole feature maps as its own kernel: convolution, bias,
ReLU, pooling, residual sum, and the same again backward. Here one kernel does a layer's steps together, and the
backward of the pooling's convolution visits only the pixels the pooling chose.

The arithmetic is fp32 throughout, as PyTorch's without TF32; the results differ from it by rounding only, and
two passes over the same data give the same bits. The feature maps between the kernels can be kept in 16 bits
(``maps``, ``grad_maps``; README.md, "Precision"). CUDA only. Acting keeps PyTorch's kernels."""

from __future__ import annotations

import contextlib

import torch
from torch.autograd.function import once_differentiable

from . import attention, encoders, nvrtc
from .encoders import Block, Staged

KERNELS = ("torch", "fused")
"""What a trainer's ``encoder_kernels`` may be."""

FORMATS = {"fp32": (0, torch.float32), "bf16": (1, torch.bfloat16), "fp16": (2, torch.float16)}
"""How a feature map may be kept in memory: fused.cu's number for it, and the tensors' dtype. The arithmetic is fp32."""
GRAD_RANGE = 2.0**10
"""fp16 gradient maps: the stages' output gradient is scaled by a power of two that brings its largest value to
between half this and this, and the weights' gradients by its inverse. fp16 reaches 65504, so there is a factor
of 64 for the gradient to grow through the stages. Where it grows more, a map overflows: the backward is then done
again with the scale divided by `BACK_OFF`, up to `BACK_OFFS` times (one synchronisation per backward, fp16 only)."""
BACK_OFF, BACK_OFFS = 2.0**8, 4
"""fp16 gradient maps: when the incoming gradient is finite but one of the backward's isn't, the factor the scale is
divided by before the backward is done again, and how many times at most. Then the non-finite gradients are returned,
as fp32's would be."""

# (TH, TW) of each kernel by stage: the fastest first on an RTX 3080 with Gunbird's frames and 512 images, then smaller
# ones for a card with less shared memory. They change the speed, not the results.
TILES = {
    ("entry", 1): ((8, 7), (4, 7)),
    ("entry", 2): ((8, 14), (5, 14), (4, 7), (2, 7)),
    ("entry", 3): ((5, 14), (4, 7), (2, 7)),
    ("entry_input", 2): ((16, 14), (10, 14)),
    ("entry_input", 3): ((8, 28), (8, 14)),
    ("conv", 1): ((20, 14), (16, 14)),
    ("conv", 2): ((20, 7), (10, 7)),
    ("conv", 3): ((20, 7), (10, 7)),
}
# (TH, TW, S, GT) of the weight gradients. They decide the order of the sums, so a card gets these or an error.
ENTRY_SUMS = {1: (4, 28, 8, 1), 2: (8, 7, 2, 2), 3: (5, 7, 1, 1)}
CONV_SUMS = {1: (10, 14, 2, None), 2: (10, 7, 1, None), 3: (10, 7, 1, None)}


class _Layer:
    """One kernel of fused.cu for ``ci`` channels in and ``co`` out at a convolution over ``h`` x ``w``."""

    def __init__(self, kind, stage, ci, co, h, w, *, frames=False, relu=False, back=False, stored=None):
        """``stored``: fused.cu's XS, MS, KS, OS, GS (`FORMATS`' numbers), the format of each map argument."""
        self.ci, self.co, self.back = ci, co, back or kind == "entry_input"
        self.convolves = kind in ("entry", "entry_input", "conv")
        if co % 4 or (not frames and ci % 4):
            raise ValueError("the fused kernels need channels in fours, not %d to %d" % (ci, co))
        v = 4 if ci % 4 == 0 else 1
        sums = {"entry_weights": ENTRY_SUMS, "conv_weights": CONV_SUMS}.get(kind)
        shared_limit, why = nvrtc.shared_per_block(), None
        for th, tw, s, gt in [sums[stage]] if sums else [(*t, None, None) for t in TILES[kind, stage]]:
            rows, cols = (2 * th + 1, 2 * tw + 1) if kind in ("entry", "entry_weights") else (th, tw)
            first = nvrtc.up((rows + 2) * (cols + 2) * ci, 4)
            second = {"entry": rows * cols * co // 4, "conv_weights": th * tw * co // 4}.get(kind, 0)
            over = (nvrtc.up(h, 2), nvrtc.up(w, 2)) if kind == "entry" else (h, w)
            if sums:
                blocks, threads = 1, co * s * (ci // v // gt) if kind == "entry_weights" else (ci // 4) * (co // 4) * 3 * s
            else:
                blocks, threads = nvrtc.up(over[0], th) * nvrtc.up(over[1], tw), rows * cols
            self.shares = s
            shared = 16 * (first + second)
            if shared > shared_limit:
                why = "needs %d bytes of shared memory a block, this card allows %d" % (shared, shared_limit)
                continue
            name = "%s%s_%dx%d_%dto%d" % (kind, "_back" if back else "", h, w, ci, co)
            if any(stored.values()):
                name += "_" + "".join(str(stored[k]) for k in ("XS", "MS", "KS", "OS", "GS"))
            defines = {**stored, "KERNEL_" + kind.upper(): 1, "NAME": name, "CI": ci, "CO": co, "H": h, "W": w, "TH": th, "TW": tw, "SAT": first, "FRAMES": int(frames), "RELU": int(relu), "CONVOLVES": int(self.convolves)}
            defines.update({k: n for k, n in (("S", s), ("GT", gt)) if n is not None})
            self.kernel = nvrtc.Kernel(nvrtc.source("fused.cu"), name, defines, file="fused.cu", blocks=blocks, threads=threads, shared=shared)
            return
        raise RuntimeError("the fused kernels can't run here: stage %d's %s %s. encoder_kernels=\"torch\" can" % (stage, kind, why))

    def run(self, weight, images, *args):
        """Runs a kernel that convolves with ``weight`` [co, ci, 3, 3], or with ``back`` its transpose's."""
        w = weight.detach()
        if self.back:
            w = w.transpose(0, 1).flip(2, 3)
        v = 4 if self.ci % 4 == 0 else 1
        self.kernel.use_constants("weights", w.reshape(self.co, self.ci // v, v, 9).permute(1, 3, 0, 2).contiguous())
        self.kernel(images, *args)

    def sums(self, images, *args):
        """(the weights' gradient, the bias's) from a kernel that writes them in parts."""
        part = torch.empty((images * self.shares, self.co * self.ci * 9 + self.co), device="cuda")
        self.kernel(images, *args, part)
        total = part.sum(0)
        return total[: -self.co].reshape(self.co, self.ci, 3, 3), total[-self.co :].clone()


class _Stage:
    def __init__(self, k, ci, co, h, w, a, g):
        """``a``, ``g``: fused.cu's numbers for the activations' format and the gradients'."""
        self.first = k == 1

        def stored(x=0, m=0, s=0, o=0, d=0):
            return {"XS": x, "MS": m, "KS": s, "OS": o, "GS": d}

        self.entry = _Layer("entry", k, ci, co, h, w, frames=self.first, stored=stored(x=a, o=a))
        self.entry_weights = _Layer("entry_weights", k, ci, co, h, w, frames=self.first, stored=stored(x=a, d=g))
        self.entry_input = None if self.first else _Layer("entry_input", k, co, ci, h, w, stored=stored(o=g, d=g))
        self.shape = h, w, _ = nvrtc.up(h, 2), nvrtc.up(w, 2), co
        self.conv = _Layer("conv", k, co, co, h, w, relu=True, stored=stored(x=a, s=a, o=a))
        self.conv_back = _Layer("conv", k, co, co, h, w, back=True, stored=stored(x=g, m=a, s=g, o=g))
        self.conv_weights = _Layer("conv_weights", k, co, co, h, w, relu=True, stored=stored(x=a, d=g))


class _Trunk(torch.autograd.Function):
    """The three stages: frames [N, C, H, W] of bytes -> [N, C', H', W'] in fp32. ``parameters``: `_parameters`'.
    ``formats``: (the activations', the gradients'), keys of `FORMATS`."""

    @staticmethod
    def forward(ctx, frames, stages, formats, *parameters):
        n, x, p, saved = len(frames), frames, iter(parameters), []
        none = torch.empty(0, device=x.device)  # a null pointer
        kept = FORMATS[formats[0]][1]
        for s in stages:
            y = torch.empty((n, *s.shape), dtype=kept, device=x.device)
            won = torch.empty((n, *s.shape), dtype=torch.uint8, device=x.device)
            s.entry.run(next(p), n, x, next(p), y, won)
            saved += [x, won]
            for _ in range(2):  # y = x + conv1(relu(conv0(relu(x))))
                x, middle, y = y, torch.empty_like(y), torch.empty_like(y)
                s.conv.run(next(p), n, x, next(p), none, none, middle)
                s.conv.run(next(p), n, middle, next(p), none, x, y)
                saved += [x, middle]
            x = y
        ctx.stages, ctx.saved, ctx.grads = stages, len(saved), formats[1]
        ctx.save_for_backward(*saved, *parameters)
        return x.permute(0, 3, 1, 2).float().contiguous()

    @staticmethod
    @once_differentiable
    def backward(ctx, g):
        saved, p = ctx.saved_tensors[: ctx.saved], ctx.saved_tensors[ctx.saved :]
        g = g.permute(0, 2, 3, 1)
        if ctx.grads != "fp16":
            return (None, None, None, *_backward(ctx.stages, saved, p, g.to(FORMATS[ctx.grads][1]).contiguous()))
        # A power of two: exact both ways. A NaN or an infinity in g leaves every gradient NaN.
        top = g.abs().amax().clamp(min=2.0**-100)
        scale = torch.exp2(torch.floor(torch.log2(GRAD_RANGE / top))).clamp(2.0**-60, 2.0**60)
        finite = g.isfinite().all()
        for _ in range(BACK_OFFS + 1):
            grads = _backward(ctx.stages, saved, p, (g * scale).half().contiguous())
            if not bool(finite & ~torch.stack([d.isfinite().all() for d in grads]).all()):
                break  # no map overflowed (or g wasn't finite to begin with)
            scale = scale / BACK_OFF
        return (None, None, None, *(d / scale for d in grads))


def _backward(stages, saved, p, g):
    """The weights' gradients, in `_parameters`' order, from the features' gradient ``g`` (NHWC, the gradient maps'
    dtype). ``saved``, ``p``: the forward's kept maps and the parameters; not changed."""
    saved, p, n, grads, none = list(saved), list(p), len(g), [], torch.empty(0, device=g.device)

    def weight():
        p.pop()  # its bias, which no gradient depends on
        return p.pop()

    for s in reversed(stages):
        for _ in range(2):
            middle, x = saved.pop(), saved.pop()
            grads += reversed(s.conv_weights.sums(n, middle, g))
            inner = torch.empty_like(g)
            s.conv_back.run(weight(), n, g, none, middle, none, inner)
            grads += reversed(s.conv_weights.sums(n, x, inner))
            out = torch.empty_like(g)
            s.conv_back.run(weight(), n, inner, none, x, g, out)
            g = out
            del inner, out  # a map less at the peak: the next ones are made before these names are used again
        won, x = saved.pop(), saved.pop()
        grads += reversed(s.entry_weights.sums(n, x, g, won))
        w = weight()
        if not s.first:
            out = torch.empty(x.shape, dtype=g.dtype, device=g.device)
            s.entry_input.run(w, n, g, won, out)
            g = out
    return list(reversed(grads))


def _parameters(stages):
    for s in stages:
        for conv in (s.conv, s.res0.conv0, s.res0.conv1, s.res1.conv0, s.res1.conv1):
            yield conv.weight
            yield conv.bias


class Fused:
    """The kernels for ``encoder`` on frames of ``obs_chw``, compiled here (seconds). `used` puts them in its
    place for passes with gradients. Raises where they can't run, so a run that asks for them never goes on
    with others.

    ``encoder`` is an `encoders.Staged` that starts with three `Conv` stages, as ``impala`` is: those run in fused.cu's
    kernels, each `Attention` block after them in attention.cu's, and `Project` and `Norm` stages in PyTorch's."""

    def __init__(self, encoder, obs_chw, device, *, maps="fp32", grad_maps="fp32", attend=True):
        """``maps``: how the activations between the kernels, and those kept for the backward, are stored (a key
        of `FORMATS`); ``grad_maps``: the same for the gradient maps of the backward. ``attend``: False leaves
        attention to PyTorch too, for measuring: a trainer's "fused" has ours."""
        if maps not in FORMATS or grad_maps not in FORMATS:
            raise ValueError("maps and grad_maps must be one of %s, not %r and %r" % (tuple(FORMATS), maps, grad_maps))
        self.formats = maps, grad_maps
        if torch.device(device).type != "cuda":
            raise ValueError("the fused kernels are for CUDA, not %s" % device)
        if not isinstance(encoder, Staged):
            raise ValueError("the fused kernels are for the impala encoder and others of stages (encoders.Staged), not %s" % type(encoder).__name__)
        self.encoder, self.obs_chw = encoder, tuple(obs_chw)
        self._uncentred()
        _, h, w = self.obs_chw
        modules = list(encoder.trunk)[:-2]
        stages = [m for m in modules if isinstance(m, encoders._Stage)]
        if len(stages) != 3 or modules[:3] != stages:
            raise ValueError("the fused kernels are for three Conv stages first and none later, not %s" % (encoder.stages,))
        self.stages = []
        for k, s in enumerate(stages, 1):
            self.stages.append(_Stage(k, s.conv.in_channels, s.conv.out_channels, h, w, FORMATS[maps][0], FORMATS[grad_maps][0]))
            h, w, _ = self.stages[-1].shape
        # The attention blocks after them, by their place in the trunk (attention.py); what else is there stays PyTorch's.
        self.blocks = {i: attention.Kernels(m, device) for i, m in enumerate(modules) if isinstance(m, Block) and attend}

    def _uncentred(self):
        if self.encoder.centre is not None:  # the first kernel divides by 255 itself and would leave the mean in
            raise ValueError("the fused kernels don't take the mean picture away (encoder.centre): encoder_kernels=\"torch\" does")

    @contextlib.contextmanager
    def used(self):
        self._uncentred()
        self.encoder.in_update = self._features
        try:
            yield
        finally:
            self.encoder.in_update = None

    def _features(self, x):
        if x.dtype != torch.uint8 or tuple(x.shape[1:]) != self.obs_chw:
            raise ValueError("the fused kernels were made for uint8 %s frames, not %s %s" % (self.obs_chw, x.dtype, tuple(x.shape[1:])))
        t = self.encoder.trunk
        x = _Trunk.apply(x.contiguous(), self.stages, self.formats, *_parameters(t[:3]))
        for i in range(3, len(t)):
            x = self.blocks[i](x) if i in self.blocks else t[i](x)
        return self.encoder.head(x)


def made(kernels, policy, obs_chw, device):
    """What a trainer keeps for its ``encoder_kernels``: a `Fused`, or None for PyTorch's."""
    if kernels not in KERNELS:
        raise ValueError("encoder_kernels must be one of %s, not %r" % (KERNELS, kernels))
    return Fused(policy.encoder, obs_chw, device) if kernels == "fused" else None


def used(fused):
    return contextlib.nullcontext() if fused is None else fused.used()

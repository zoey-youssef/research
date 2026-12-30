"""gthrl.encoders.Staged: encoders from a list of stages, IMPALA's and attention blocks (README.md, "Stages")."""

import math

import numpy as np
import pytest
import rl_support
import torch
from torch import nn

from gthrl import encoders
from gthrl.encoders import Attention, Block, Conv, ImpalaCNN, Norm, Project, Staged
from gthrl.policy import ActorCritic, Head

MIXED = [Conv(8), Conv(16), Project(24), Attention(24, 4, 40, "gelu", "layer", "learned"), Attention(24, 2, 48, "relu", "rms", "none"), Norm("layer")]
BLOCKS = [(norm, position, activation) for norm in encoders.NORMS for position in encoders.POSITIONS for activation in encoders.ACTIVATIONS]


class OldImpala(nn.Module):
    """`ImpalaCNN` as it was before `Staged`, to the letter."""

    def __init__(self, in_channels, obs_hw, channels=(16, 32, 32), out_dim=256):
        super().__init__()
        stages, c = [], in_channels
        for out in channels:
            stages.append(encoders._Stage(c, out))
            c = out
        self.trunk = nn.Sequential(*stages, nn.Flatten(), nn.ReLU())
        self.head = nn.Sequential(encoders.layer_init(nn.Linear(encoders._flat_dim(self.trunk, in_channels, obs_hw), out_dim)), nn.ReLU())

    def forward(self, x):
        return self.head(self.trunk(x.float() / 255.0))


def frames(n, channels, hw, seed=1):
    return torch.randint(0, 256, (n, channels, *hw), dtype=torch.uint8, generator=torch.Generator().manual_seed(seed))


def test_impala_is_what_it_was(device, monkeypatch):
    """The same seed gives the same weights under the same names, an old checkpoint loads, and the features and
    gradients are the same bits."""
    monkeypatch.setattr(torch.backends.cudnn, "deterministic", True)  # else cuDNN's gradients differ from one pass to the next on CUDA
    made = []
    for make in (OldImpala, ImpalaCNN, lambda c, hw: encoders.make_encoder("impala", in_channels=c, obs_hw=hw)):
        torch.manual_seed(5)
        made.append(make(4, (45, 38)))
        made[-1].after = torch.rand(3)  # the generator is where it was, too
    old, new, by_name = made
    assert torch.equal(old.after, new.after) and torch.equal(old.after, by_name.after)
    assert list(old.state_dict()) == list(new.state_dict()) == list(by_name.state_dict())
    for (name, a), b, c in zip(old.state_dict().items(), new.state_dict().values(), by_name.state_dict().values(), strict=True):
        assert torch.equal(a, b) and torch.equal(a, c), name
    fresh = ImpalaCNN(4, (45, 38))
    fresh.load_state_dict(old.state_dict(), strict=True)
    x, weight = frames(3, 4, (45, 38)).to(device), torch.randn(3, 256, generator=torch.Generator().manual_seed(2)).to(device)
    results = []
    for e in (old, new, fresh):
        e.to(device)
        y = e(x)
        (y * weight).sum().backward()
        results.append([y.detach(), *(p.grad for p in e.parameters())])
    for other in results[1:]:
        for a, b in zip(results[0], other, strict=True):
            assert torch.equal(a, b)


def test_stages_in_any_order(device):
    """Shapes, the adapters between grids and cells, and a gradient for every parameter."""
    for stages, modules, flat in [
        (MIXED, ["_Stage", "_Stage", "_Cells", "Linear", "Block", "Block", "LayerNorm"], 12 * 10 * 24),
        ([Conv(8), Attention(8, 2, 16, "gelu", "rms", "sine"), Conv(12), Norm("rms")], ["_Stage", "_Cells", "Block", "_Grid", "_Stage", "_Cells", "Rms"], 12 * 10 * 12),
        ([Attention(4, 1, 8, "relu", "layer", "none"), Conv(8)], ["_Cells", "Block", "_Grid", "_Stage"], 9 * 7 * 8),
    ]:
        hw = (18, 14) if len(stages) == 2 else (45, 38)
        torch.manual_seed(0)
        e = Staged(4, hw, stages=stages, out_dim=32).to(device)
        assert [type(m).__name__ for m in e.trunk[:-2]] == modules and e.stages == tuple(stages)
        assert e.head[0].in_features == flat and e.out_dim == 32
        y = e(frames(3, 4, hw).to(device))
        assert y.shape == (3, 32) and y.dtype == torch.float32
        y.sum().backward()
        for name, p in e.named_parameters():
            assert p.grad is not None and p.grad.isfinite().all() and p.grad.abs().sum() > 0, name


def test_a_grid_comes_back_as_it_went():
    x = torch.randn(2, 5, 4, 3)
    cells = encoders._Cells()(x)
    assert cells.shape == (2, 12, 5) and torch.equal(cells[1, 7], x[1, :, 2, 1])
    assert torch.equal(encoders._Grid(4, 3)(cells), x)


def written_out(block, x):
    """`Block.attended` from the formulas, with the softmax and the products spelled out."""
    s = block.spec
    b, n, w = x.shape
    d = w // s.heads

    def norm(m, v):
        if s.norm == "layer":
            c = v - v.mean(-1, keepdim=True)
            return c / torch.sqrt(c.square().mean(-1, keepdim=True) + encoders.NORM_EPS) * m.weight + m.bias
        return v / torch.sqrt(v.square().mean(-1, keepdim=True) + encoders.NORM_EPS) * m.weight

    qkv = norm(block.n0, x) @ block.qkv.weight.T + block.qkv.bias
    out = torch.zeros_like(x)
    for h in range(s.heads):
        q, k, v = (qkv[:, :, part * w + h * d : part * w + (h + 1) * d] for part in range(3))
        scores = torch.einsum("bid,bjd->bij", q, k) / math.sqrt(d)
        p = torch.exp(scores - scores.amax(2, keepdim=True))
        out[:, :, h * d : (h + 1) * d] = torch.einsum("bij,bjd->bid", p / p.sum(2, keepdim=True), v)
    x = x + out @ block.out.weight.T + block.out.bias
    u = norm(block.n1, x) @ block.fc0.weight.T + block.fc0.bias
    u = 0.5 * u * (1 + torch.erf(u / math.sqrt(2))) if s.activation == "gelu" else u.clamp(min=0)
    return x + u @ block.fc1.weight.T + block.fc1.bias


def block(norm, position, activation, *, width=8, heads=2, mlp=12, rows=3, cols=2, seed=0):
    torch.manual_seed(seed)
    b = Block(Attention(width, heads, mlp, activation, norm, position), rows, cols)
    with torch.no_grad():  # away from their starting values, which hide mistakes (a gain of 1, a bias of 0)
        for p in b.parameters():
            p.add_(0.3 * torch.randn_like(p))
    return b


@pytest.mark.parametrize("norm, position, activation", BLOCKS)
def test_a_block_is_its_formulas(norm, position, activation, device):
    """Against the formulas in fp64 on the CPU: the device's fp32 to rounding."""
    b = block(norm, position, activation)
    x = torch.randn(5, 6, 8, generator=torch.Generator().manual_seed(3))
    exact = b.double()
    want = written_out(exact, exact.placed(x.double()))
    assert torch.allclose(exact(x.double()), want, rtol=1e-12, atol=1e-12)
    got = block(norm, position, activation).to(device)(x.to(device))
    assert got.dtype == torch.float32 and torch.allclose(got.cpu().double(), want, rtol=1e-4, atol=1e-5)
    if position == "none":  # nothing tells the cells apart: reordered cells give reordered output
        order = torch.tensor([4, 0, 5, 2, 1, 3])
        assert torch.allclose(exact(x.double()[:, order]), want[:, order], rtol=1e-12, atol=1e-12)
    else:
        assert exact.where.shape == (6, 8) and exact.where.requires_grad == (position == "learned")
        assert not torch.allclose(exact(x.double()[:, [1, 0, 2, 3, 4, 5]]), want[:, [1, 0, 2, 3, 4, 5]], atol=1e-3)


@pytest.mark.parametrize("norm, position, activation", BLOCKS)
def test_a_blocks_gradients_in_fp64(norm, position, activation):
    """Finite differences in fp64, for the input and every parameter."""
    b = block(norm, position, activation, width=4, mlp=6).double()
    x = torch.randn(2, 6, 4, dtype=torch.float64, generator=torch.Generator().manual_seed(3), requires_grad=True)
    names = [name for name, _ in b.named_parameters()]
    assert ("where" in names) == (position == "learned")
    values = [p.detach().clone().requires_grad_() for p in b.parameters()]

    def run(x, *values):
        return torch.func.functional_call(b, dict(zip(names, values, strict=True)), (x,))

    assert torch.autograd.gradcheck(run, (x, *values), eps=1e-6, atol=1e-6, rtol=1e-4)


def test_sines_tell_every_cell_apart():
    s = encoders.sines(20, 14, 32)
    assert s.shape == (280, 32) and s.abs().max() <= 1
    apart = torch.cdist(s.double(), s.double()) + torch.eye(280)
    assert apart.min() > 0.05
    grid = s.view(20, 14, 32)
    assert torch.equal(grid[3, :, :16], grid[3, :1, :16].expand(14, 16)) and torch.equal(grid[:, 5, 16:], grid[:1, 5, 16:].expand(20, 16))
    assert torch.allclose(grid[2, 0, 0], torch.sin(torch.tensor(2.0))) and torch.allclose(grid[0, 3, 17], torch.cos(torch.tensor(3.0)))


def test_what_a_stage_list_refuses():
    for stages, match in [
        ([], "stages is empty"),
        ([Conv(8), Attention(16, 2, 32, "gelu", "layer", "none")], r"put Project\(16\) before it"),
        ([Conv(8), Attention(8, 3, 32, "gelu", "layer", "none")], "doesn't divide into 3 heads"),
        ([Conv(8), Attention(8, 2, 32, "tanh", "layer", "none")], "activation must be one of"),
        ([Conv(8), Attention(8, 2, 32, "gelu", "batch", "none")], "norm must be one of"),
        ([Conv(8), Attention(8, 2, 32, "gelu", "layer", "relative")], "position must be one of"),
        ([Conv(6), Attention(6, 2, 32, "gelu", "layer", "sine")], "a width in fours"),
        ([Conv(8), Norm("batch")], "norm must be one of"),
        ([Conv(8), "attention"], "a stage must be"),
    ]:
        with pytest.raises(ValueError, match=match):
            Staged(4, (20, 16), stages=stages, out_dim=16)
    with pytest.raises(TypeError):
        Attention(8, 2, 32)  # no defaults: every choice is spelled out
    with pytest.raises(TypeError):
        Staged(4, (20, 16), stages=[Conv(8)])


def trainer(testcore, device, **kw):
    torch.manual_seed(0)
    encoder = Staged(4, (48, 36), stages=[Conv(8), Conv(16), Project(24), Attention(24, 4, 48, "gelu", "layer", "learned"), Norm("layer")], out_dim=64)
    policy = ActorCritic(encoder, recurrent_hidden=16, heads=[Head.of("x", np.ones(144, bool))])
    return rl_support.small_trainer(testcore, device, policy, hw=(48, 36), log=lambda row: None, **kw)


def test_a_training_with_attention(testcore, tmp_path, device):
    """PPO trains a policy whose encoder mixes both kinds of stage, every parameter moves, and its checkpoint brings
    the same weights back."""
    path, tr = str(tmp_path / "ck.pt"), trainer(testcore, device)
    try:
        start = [p.detach().clone() for p in tr.policy.parameters()]
        tr.train(until_step=128, checkpoint_path=path, checkpoint_every=1)
        for (name, p), was in zip(tr.policy.named_parameters(), start, strict=True):
            assert p.isfinite().all() and not torch.equal(p, was), name
        end = [p.detach().clone() for p in tr.policy.parameters()]
    finally:
        tr.envs.close()
    again = trainer(testcore, device)
    try:
        again.load(path)
        for a, b in zip(again.policy.parameters(), end, strict=True):
            assert torch.equal(a, b)
    finally:
        again.envs.close()

"""The six networks (plan.md, "Networks"). Each takes pictures [B, 12, 160, 112] uint8 and nothing else, and gives (two logits [B, 2]: hit, on course; the ship's cell [B, 280] logits or None)."""

import math

import torch
from gthrl.encoders import _Residual, make_encoder
from settings import COLS, H, PICTURES, ROWS, W
from torch import nn
from torch.nn import functional as F

CHANNELS, WIDTH, HEADS, LAYERS, EXTRA = 32, 64, 4, 2, 5
WAVES = 8


class Block(nn.Module):
    """A pre-norm attention layer."""

    def __init__(self):
        super().__init__()
        self.n0, self.qkv, self.out = nn.LayerNorm(WIDTH), nn.Linear(WIDTH, 3 * WIDTH), nn.Linear(WIDTH, WIDTH)
        self.n1, self.mlp = nn.LayerNorm(WIDTH), nn.Sequential(nn.Linear(WIDTH, 2 * WIDTH), nn.GELU(), nn.Linear(2 * WIDTH, WIDTH))

    def forward(self, x):
        b, n, _ = x.shape
        q, k, v = self.qkv(self.n0(x)).view(b, n, 3, HEADS, WIDTH // HEADS).permute(2, 0, 3, 1, 4)
        x = x + self.out(F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(b, n, WIDTH))
        return x + self.mlp(self.n1(x))


def waves(d):
    """d: offsets in cells [B, N, 2] -> sines and cosines [B, N, 4 * WAVES]."""
    f = (2 * math.pi / torch.logspace(math.log10(2), math.log10(2 * ROWS), WAVES)).to(d.device)  # the Mac's GPU has no logspace
    a = (d[..., None] * f).flatten(2)
    return torch.cat([a.sin(), a.cos()], -1)


class Attention(nn.Module):
    """``relative``: positions from the ship's place, given as an argument, in place of learned absolute ones. It starts as the identity, so b starts as a."""

    def __init__(self, relative):
        super().__init__()
        self.relative, self.into, self.back, self.norm = relative, nn.Linear(CHANNELS, WIDTH), nn.Linear(WIDTH, CHANNELS), nn.LayerNorm(WIDTH)
        self.blocks = nn.ModuleList(Block() for _ in range(LAYERS))
        if relative:
            self.where = nn.Linear(4 * WAVES, WIDTH)
        else:
            self.where = nn.Parameter(0.02 * torch.randn(1, ROWS * COLS, WIDTH))
        nn.init.zeros_(self.back.weight)
        nn.init.zeros_(self.back.bias)
        self.register_buffer("cells", cells(), persistent=False)

    def forward(self, grid, ship):
        x = self.into(grid.flatten(2).transpose(1, 2))
        x = x + (self.where(waves(self.cells[None] - ship[:, None])) if self.relative else self.where)
        for b in self.blocks:
            x = b(x)
        return grid + self.back(self.norm(x)).transpose(1, 2).view_as(grid)


def cells():
    """[280, 2]: each cell's (row, column)."""
    r, c = torch.meshgrid(torch.arange(ROWS), torch.arange(COLS), indexing="ij")
    return torch.stack([r.flatten(), c.flatten()], 1).float()


class Net(nn.Module):
    def __init__(self, kind):
        super().__init__()
        enc = make_encoder("impala", in_channels=3 * PICTURES, obs_hw=(H, W))
        self.stages, self.head = nn.Sequential(*list(enc.trunk)[:3]), enc.head
        self.more = nn.Sequential(*[_Residual(CHANNELS) for _ in range(EXTRA)]) if kind in ("a+", "a+place") else None
        self.attention = Attention(kind == "c") if kind in ("b", "b+place", "c") else None
        self.place = nn.Conv2d(CHANNELS, 1, 1) if kind in ("a+place", "b+place", "c") else None
        self.labels = nn.Linear(enc.out_dim, 2)
        self.register_buffer("cells", cells(), persistent=False)

    def forward(self, pictures):
        grid = self.stages(pictures.float() / 255.0)
        place = ship = None
        if self.place is not None:
            place = self.place(torch.relu(grid)).flatten(1)
            ship = place.detach().softmax(1) @ self.cells  # where the network itself sees the ship
        if self.more is not None:
            grid = self.more(grid)
        if self.attention is not None:
            grid = self.attention(grid, ship)
        return self.labels(self.head(torch.relu(grid.flatten(1)))), place


def make(kind, seed):
    torch.manual_seed(seed)
    return Net(kind)


def size(net):
    return sum(p.numel() for p in net.parameters())


def size_seeing(net):
    """Without the last 256-unit layer, which all networks share and which is most of each."""
    return size(net) - size(net.head)

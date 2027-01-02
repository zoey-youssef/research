"""A transformer without convolutions that is told its game (README.md, "Squares and a game token").

The stacked frames are cut into squares; each square, all its frames and colours together, becomes a cell through one
linear layer. A token joins the cells, and the features are the token's own final state. The game enters in two places:

- the token starts as the game's vector of ``width`` numbers;
- a second vector of ``game_vector`` numbers, brought to length 1, scales and shifts both normalizations of every
  block (`ScaledBlock`).

All other weights are shared by the games. With ``own_vectors=False`` the games share these two vectors as well, so the
network has the same paths but isn't told anything.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn
from torch.profiler import record_function

from .centre import scaled
from .encoders import NORM_EPS, Attention, Block


def written_out(q, k, v):
    """Attention as two matrix products and a softmax: [N, heads, cells, head width] each, and out."""
    n, heads, cells, d = q.shape
    q, k, v = (z.reshape(n * heads, cells, d) for z in (q, k, v))
    # beta=0 ignores the first argument; alpha scales inside the product, without a second map of scores
    scores = torch.baddbmm(q.new_zeros(1, 1, 1), q, k.transpose(1, 2), beta=0, alpha=d**-0.5)
    return torch.bmm(torch.softmax(scores, -1), v).view(n, heads, cells, d)


def attend(q, k, v):
    """`written_out` on MPS, where it is faster than PyTorch's own; PyTorch's own elsewhere."""
    return written_out(q, k, v) if q.device.type == "mps" else F.scaled_dot_product_attention(q, k, v)


class ScaledBlock(Block):
    """`encoders.Block` (pre-norm, GELU, no position) whose two normalizations take their scale and shift from a
    vector ``g`` [N, vector]:

        a0, b0, a1, b1 = scales(g)
        x = x + out(attention(qkv(norm(x) * (1 + a0) + b0)))
        x = x + fc1(gelu(fc0(norm(x) * (1 + a1) + b1)))

    ``scales`` starts at zero, so at first the vector changes nothing. Its bias is the gain and shift that all games
    share, so the norms have none of their own."""

    def __init__(self, width, heads, mlp, cells, vector):
        super().__init__(Attention(width, heads, mlp, "gelu", "layer", "none"), cells, 1)
        self.n0, self.n1 = (nn.LayerNorm(width, NORM_EPS, elementwise_affine=False) for _ in range(2))
        self.scales = nn.Linear(vector, 4 * width)
        nn.init.zeros_(self.scales.weight)
        nn.init.zeros_(self.scales.bias)

    def forward(self, x, g):
        n, cells, w = x.shape
        heads = self.spec.heads
        a0, b0, a1, b1 = self.scales(g).unsqueeze(1).chunk(4, -1)
        q, k, v = self.qkv(self.n0(x) * (1 + a0) + b0).view(n, cells, 3, heads, w // heads).permute(2, 0, 3, 1, 4)
        x = x + self.out(attend(q, k, v).transpose(1, 2).reshape(n, cells, w))
        return x + self.fc1(self.activation(self.fc0(self.n1(x) * (1 + a1) + b1)))


class Squares(nn.Module):
    """Args:
    in_channels: stacked channels (frames x colours).
    obs_hw: the frames' (height, width), both a multiple of ``square``.
    square: a square's side in pixels.
    width: numbers per cell, and of the features (``out_dim``).
    blocks: how many `ScaledBlock`s.
    head_width: numbers per attention head; ``width`` is a multiple of it.
    games: how many games ``game`` may name.
    game_vector: the length of the vector behind the scales and shifts.
    own_vectors: True, a token and a vector for each game; False, one of each for all games.
    """

    takes_game = True
    """`gthrl.policy.ActorCritic` calls it with the games beside the frames."""

    def __init__(self, in_channels, obs_hw, *, square, width, blocks, head_width, games, game_vector=32, own_vectors):
        super().__init__()
        h, w = obs_hw
        for name, value in (("in_channels", in_channels), ("height", h), ("width of the frames", w), ("square", square), ("width", width), ("blocks", blocks), ("head_width", head_width), ("games", games), ("game_vector", game_vector)):
            if value < 1:
                raise ValueError("%s must be at least 1, not %r" % (name, value))
        if h % square or w % square:
            raise ValueError("frames of %d x %d don't divide into squares of %d" % (h, w, square))
        if width % head_width:
            raise ValueError("width %d doesn't divide into heads of %d" % (width, head_width))
        self.in_channels, self.obs_hw, self.square, self.games, self.own_vectors = in_channels, (h, w), square, games, own_vectors
        self.out_dim = width
        self.centre = None
        cells = (h // square) * (w // square)
        self.cut = nn.Linear(in_channels * square * square, width)
        self.where = nn.Parameter(0.02 * torch.randn(cells, width))
        self.blocks = nn.ModuleList(ScaledBlock(width, width // head_width, 4 * width, cells + 1, game_vector) for _ in range(blocks))
        self.norm = nn.LayerNorm(width, NORM_EPS)
        # Drawn last, and the shared pair first, so that a seed gives both kinds of network the same other weights.
        rows = [(0.02 * torch.randn(width), torch.randn(game_vector)) for _ in range(games if own_vectors else 1)]
        self.token, self.vector = (nn.Parameter(torch.stack(column)) for column in zip(*rows, strict=True))

    def _rows(self, game, n, name):
        """``game`` checked, as rows of `token` and `vector`."""
        if game.shape != (n,) or game.dtype != torch.int64:
            raise ValueError("%s must be int64 [%d], not %s %s" % (name, n, game.dtype, list(game.shape)))
        # On a GPU the check would wait for the device at every pass.
        if game.device.type == "cpu" and not 0 <= int(game.min()) <= int(game.max()) < self.games:
            raise ValueError("%s must be from 0 to %d" % (name, self.games - 1))
        return game if self.own_vectors else torch.zeros_like(game)

    def forward(self, x, game, scale_game=None):
        """``x`` uint8 [N, C, H, W], ``game`` int64 [N] -> features [N, width]: the token's state after the last
        block, normalized. N is at least 1: MPS can't do attention over nothing.

        ``scale_game`` int64 [N]: the game whose vector sets the scales and shifts, where it isn't ``game``, which
        then only chooses the token. For checks of what a wrong game does on each path."""
        if x.dtype != torch.uint8 or x.dim() != 4 or not len(x) or tuple(x.shape[1:]) != (self.in_channels, *self.obs_hw):
            raise ValueError("frames must be uint8 [N, %d, %d, %d] with N at least 1, not %s %s" % (self.in_channels, *self.obs_hw, x.dtype, list(x.shape)))
        n, c, h, w = x.shape
        row = self._rows(game, n, "game")
        scale_row = row if scale_game is None else self._rows(scale_game, n, "scale_game")
        p = self.square
        with record_function("squares/cut"):
            x = scaled(x, self.centre).reshape(n, c, h // p, p, w // p, p).permute(0, 2, 4, 1, 3, 5).reshape(n, -1, c * p * p)
            x = torch.cat([self.token[row].unsqueeze(1), self.cut(x) + self.where], 1)
            g = F.normalize(self.vector, dim=-1)[scale_row]
        for i, block in enumerate(self.blocks):
            with record_function("squares/block%d" % i):
                x = block(x, g)
        with record_function("squares/read"):
            return self.norm(x[:, 0])

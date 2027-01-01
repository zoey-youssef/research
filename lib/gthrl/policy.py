"""The actor-critic: an encoder, an optional LSTM core, and one policy and value head per game.

Every game in the harness has the same flat action space (``Discrete(144)``: a direction
times the four button slots, docs/actions.md in the harness), so a policy for several games
shares its encoder and core and keeps a head per game: its logits over the 144 actions, with
the actions the game doesn't use masked out (`Head.mask`), and its own value, since reward
scales differ between games. Each environment's game index picks its head (`game`), and an encoder that is
told its game (`gthrl.squares.Squares`) gets the same index. Games can also share a head (`head_of_game`).

The recurrent core is CleanRL's ppo_atari_lstm.py's: an LSTM after the encoder, its state
zeroed where an episode starts (``done``), stepped one time step at a time so a reset inside
a sequence cuts it there.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from torch import nn
from torch.distributions import Categorical

from .encoders import layer_init

MASKED = -1e9
"""The logit of a masked action: exp underflows to exactly 0 in float32, and unlike -inf it
keeps ``logits * probs`` (the entropy) finite on every device."""


@dataclass(frozen=True)
class Head:
    """One game's head. ``mask``: bool ``[n_actions]``, True for the actions the policy may
    take in that game (`gthrl.envs.distinct_actions_mask`, `atari_minimal_mask`)."""

    name: str
    mask: tuple

    @staticmethod
    def of(name, mask):
        mask = tuple(bool(m) for m in np.asarray(mask).reshape(-1))
        if not any(mask):
            raise ValueError("head %r masks out every action" % name)
        return Head(name, mask)


def unroll(lstm, hidden, state, done):
    """``hidden`` [T*B, F] in time-major order, ``done`` [T*B]: ``lstm`` stepped over T, its state zeroed
    before each step whose ``done`` is set. Returns ([T*B, H], the last state)."""
    batch = state[0].shape[1]
    hidden = hidden.reshape(-1, batch, lstm.input_size)
    keep = (1.0 - done.float()).reshape(-1, batch, 1)
    # torch.lstm_cell on nn.LSTM's own parameters, the same step: nn.LSTM's backward on MPS
    # aborts in a Metal assertion when stepped one time step at a time with batch 1 (a
    # recurrent minibatch of one environment; torch 2.10, README.md "MPS").
    h, c = state[0][0], state[1][0]
    out = []
    for x, k in zip(hidden, keep):
        h, c = torch.lstm_cell(x, (k * h, k * c), lstm.weight_ih_l0, lstm.weight_hh_l0, lstm.bias_ih_l0, lstm.bias_hh_l0)
        out.append(h)
    return torch.flatten(torch.stack(out), 0, 1), (h.unsqueeze(0), c.unsqueeze(0))


class ActorCritic(nn.Module):
    """Args:
    encoder: from `gthrl.encoders.make_encoder`; its ``out_dim`` features feed the core.
    recurrent_hidden: the LSTM's hidden size, or None for no recurrent core (CleanRL's LSTM
        agent uses 128).
    core_norm: whether the core reads the features through a LayerNorm. Without one the encoder's
        scale is free to grow until the LSTM's gates saturate (README.md, "Saturated gates").
    heads: the `Head`s, all over the same number of actions: one per game, unless ``head_of_game`` says otherwise.
    head_of_game: each game's index in ``heads``, or None: game k has head k. With ``(0, 0, 0)`` three games share
        one head, and only an encoder that is told its game can tell them apart by number.
    """

    def __init__(self, encoder, *, recurrent_hidden, heads, core_norm=False, head_of_game=None):
        super().__init__()
        if not heads:
            raise ValueError("heads is empty: a policy needs at least one game's head")
        n_actions = {len(h.mask) for h in heads}
        if len(n_actions) != 1:
            raise ValueError("every head must cover the same action space, not sizes %s" % sorted(n_actions))
        self.n_actions = n_actions.pop()
        self.head_names = [h.name for h in heads]
        if head_of_game is not None and sorted(set(head_of_game)) != list(range(len(heads))):
            raise ValueError("head_of_game %s must name each of the %d heads, and no other" % (tuple(head_of_game), len(heads)))
        self.n_games = len(heads if head_of_game is None else head_of_game)
        self.told = getattr(encoder, "takes_game", False)
        if self.told and encoder.games != self.n_games:  # on a GPU the encoder can't check a game's number
            raise ValueError("the encoder is made for %d games and the policy for %d" % (encoder.games, self.n_games))
        self.encoder = encoder
        self.core_in_update = None  # set by `gthrl.unroll.Recorded` around the update
        features = encoder.out_dim
        if core_norm and recurrent_hidden is None:
            raise ValueError("core_norm is for a recurrent core")
        self.core_norm = nn.LayerNorm(features) if core_norm else None
        if recurrent_hidden is None:
            self.lstm = None
        else:
            self.lstm = nn.LSTM(features, int(recurrent_hidden))
            for name, param in self.lstm.named_parameters():
                if "bias" in name:
                    nn.init.constant_(param, 0)
                elif "weight" in name:
                    nn.init.orthogonal_(param, 1.0)
            features = int(recurrent_hidden)
        self.actors = nn.ModuleList(layer_init(nn.Linear(features, self.n_actions), std=0.01) for _ in heads)
        self.critics = nn.ModuleList(layer_init(nn.Linear(features, 1), std=1.0) for _ in heads)
        self.register_buffer("masks", torch.tensor([h.mask for h in heads], dtype=torch.bool), persistent=False)
        self.register_buffer("head_of_game", None if head_of_game is None else torch.tensor(head_of_game, dtype=torch.long), persistent=False)

    @property
    def recurrent(self):
        return self.lstm is not None

    def initial_state(self, num_envs, device):
        """The core's zero state for ``num_envs`` environments, or None without a core."""
        if self.lstm is None:
            return None
        z = torch.zeros(1, num_envs, self.lstm.hidden_size, device=device)
        return (z, z.clone())

    def features(self, obs, game):
        """The encoder's features of ``obs``, each from the ``game`` at its place."""
        return self.encoder(obs, game) if self.told else self.encoder(obs)

    def _core(self, hidden, state, done):
        if self.core_in_update is not None and torch.is_grad_enabled():
            return self.core_in_update(hidden, state, done)
        return unroll(self.lstm, hidden, state, done)

    def forward(self, obs, state, done, game):
        """``obs`` uint8 [T*B, C, H, W] (time-major when recurrent), ``state`` from
        `initial_state` or the last call (None without a core), ``done`` [T*B] (whether each
        observation starts an episode), ``game`` long [T*B] (each sample's game: its head, and what an encoder
        that is told its game gets).

        Returns (masked logits [T*B, A], values [T*B], new state)."""
        hidden = self.features(obs, game)
        if self.head_of_game is not None:
            game = self.head_of_game[game]
        if self.lstm is not None:
            hidden, state = self._core(hidden if self.core_norm is None else self.core_norm(hidden), state, done)
        if len(self.actors) == 1:
            logits = self.actors[0](hidden)
            values = self.critics[0](hidden).squeeze(-1)
        else:
            all_logits = torch.stack([a(hidden) for a in self.actors])  # [H, N, A]
            all_values = torch.stack([c(hidden).squeeze(-1) for c in self.critics])  # [H, N]
            rows = torch.arange(hidden.shape[0], device=hidden.device)
            logits = all_logits[game, rows]
            values = all_values[game, rows]
        logits = logits.masked_fill(~self.masks[game], MASKED)
        return logits, values, state

    def act(self, obs, state, done, game, action=None):
        """CleanRL's get_action_and_value: (action, log-prob, entropy, value, logits, state).
        Samples an action when ``action`` is None."""
        logits, values, state = self(obs, state, done, game)
        dist = Categorical(logits=logits)
        if action is None:
            action = dist.sample()
        return action, dist.log_prob(action), dist.entropy(), values, logits, state

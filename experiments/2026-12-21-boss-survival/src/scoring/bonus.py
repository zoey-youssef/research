"""Question B's two bonuses, fitted on the CPU to stored games (plan.md, "B. The bonuses"): random
network distillation on one frame, and the error of predicting the next sound event."""

from __future__ import annotations

import os

import numpy as np

BATCH = 128
RATE = 1e-4
CLIP = 5.0
FEATURES = 512
EVENTS = 32
CLIPS = 10_000
KMEANS_ROUNDS = 100
BUTTONS = 16

BOMB_S, MUSIC_S = 2.0, 5.0
EXPLOSION_SHARE = 0.05
KINDS = ("new", "bomb", "explosion", "music", "plain")


# --- Sound -----------------------------------------------------------------------------------

FFT = 4096
BANDS = 40
LOW_HZ, HIGH_HZ = 50.0, 16_000.0


def mel_filters(rate):
    """[bands, FFT/2+1] triangles evenly spaced on the mel scale."""
    mel = lambda f: 2595 * np.log10(1 + f / 700)  # noqa: E731
    hz = lambda m: 700 * (10 ** (m / 2595) - 1)  # noqa: E731
    edges = hz(np.linspace(mel(LOW_HZ), mel(min(HIGH_HZ, rate / 2)), BANDS + 2))
    f = np.fft.rfftfreq(FFT, 1 / rate)
    up = (f - edges[:-2, None]) / (edges[1:-1] - edges[:-2])[:, None]
    down = (edges[2:, None] - f) / (edges[2:] - edges[1:-1])[:, None]
    return np.maximum(0, np.minimum(up, down))


def spectrum(samples, filters):
    """The log mel spectrum of one step's int16 stereo ``samples`` ([n, 2])."""
    mono = np.asarray(samples, dtype=np.float64).reshape(-1, 2).mean(1)[-FFT:] / 32768
    if not len(mono):
        return np.zeros(len(filters), dtype=np.float32)
    power = np.abs(np.fft.rfft(mono * np.hanning(len(mono)), FFT)) ** 2
    return np.log1p(filters @ power).astype(np.float32)


class Events:
    """K-means classes of spectra, each band scaled by its spread over the clips."""

    def __init__(self, centres, scale):
        self.centres, self.scale = np.asarray(centres), np.asarray(scale)

    def of(self, spectra):
        x = np.asarray(spectra, dtype=np.float64) / self.scale
        return _nearest(x, self.centres)[0]

    @staticmethod
    def fit(clips, rng, k=EVENTS):
        clips = np.asarray(clips, dtype=np.float64)
        scale = np.maximum(clips.std(0), 1e-6)
        x = clips / scale
        centres = [x[rng.integers(len(x))]]
        for _ in range(1, k):  # k-means++
            d = _nearest(x, np.array(centres))[1]
            total = d.sum()
            centres.append(x[rng.choice(len(x), p=d / total) if total > 0 else rng.integers(len(x))])
        centres = np.array(centres)
        for _ in range(KMEANS_ROUNDS):
            at = _nearest(x, centres)[0]
            new = np.array([x[at == c].mean(0) if (at == c).any() else centres[c] for c in range(k)])
            if np.array_equal(new, centres):
                break
            centres = new
        return Events(centres, scale)


def _nearest(x, centres):
    d = np.maximum(0, (x * x).sum(1)[:, None] - 2 * x @ centres.T + (centres * centres).sum(1)[None])
    at = d.argmin(1)
    return at, d[np.arange(len(x)), at]


# --- Networks --------------------------------------------------------------------------------


def button_bits(buttons):
    """[steps, 16] floats: which RetroPad buttons were held."""
    return (np.asarray(buttons, dtype=np.int64)[:, None] >> np.arange(BUTTONS) & 1).astype(np.float32)


def _trunk():
    from torch import nn

    return nn.Sequential(nn.Conv2d(1, 32, 8, 4), nn.ReLU(), nn.Conv2d(32, 64, 4, 2), nn.ReLU(), nn.Conv2d(64, 64, 3, 1), nn.ReLU(), nn.Flatten())


FLAT = 64 * 7 * 7


class Novelty:
    """Random network distillation: how badly a trained copy predicts a fixed random network's
    features of the frame a step ends on."""

    kind = "rnd"

    def __init__(self, seed, mean, std):
        import torch
        from torch import nn

        torch.manual_seed(seed)
        self.target = nn.Sequential(_trunk(), nn.Linear(FLAT, FEATURES)).requires_grad_(False)
        self.net = nn.Sequential(_trunk(), nn.Linear(FLAT, FEATURES), nn.ReLU(), nn.Linear(FEATURES, FEATURES), nn.ReLU(), nn.Linear(FEATURES, FEATURES))
        for m in self.target.modules():
            if hasattr(m, "weight"):
                nn.init.orthogonal_(m.weight, 2**0.5)
                nn.init.zeros_(m.bias)
        self.mean, self.std = torch.as_tensor(mean), torch.as_tensor(std)
        self.optimizer = torch.optim.Adam(self.net.parameters(), lr=RATE)

    def _errors(self, game, at):
        x = _whiten(game["frames"][at + 1], self.mean, self.std)
        return (self.net(x) - self.target(x)).pow(2).mean(1)

    def state(self):
        return {"net": self.net.state_dict(), "target": self.target.state_dict(), "optimizer": self.optimizer.state_dict(), "mean": self.mean, "std": self.std}

    def load(self, state):
        self.net.load_state_dict(state["net"])
        self.target.load_state_dict(state["target"])
        self.optimizer.load_state_dict(state["optimizer"])
        self.mean, self.std = state["mean"], state["std"]


class SoundSurprise:
    """The cross-entropy of the sound event a step makes, predicted from the frame before it and
    the buttons held on it."""

    kind = "sound"

    def __init__(self, seed, mean, std):
        import torch
        from torch import nn

        torch.manual_seed(seed)
        self.trunk = _trunk()
        self.head = nn.Sequential(nn.Linear(FLAT + BUTTONS, FEATURES), nn.ReLU(), nn.Linear(FEATURES, EVENTS))
        self.mean, self.std = torch.as_tensor(mean), torch.as_tensor(std)
        self.optimizer = torch.optim.Adam([*self.trunk.parameters(), *self.head.parameters()], lr=RATE)

    def _errors(self, game, at):
        import torch
        from torch.nn import functional as F

        x = self.trunk(_whiten(game["frames"][at], self.mean, self.std))
        held = torch.from_numpy(button_bits(game["buttons"][at + 1]))
        return F.cross_entropy(self.head(torch.cat([x, held], 1)), torch.from_numpy(np.asarray(game["events"][at + 1], dtype=np.int64)), reduction="none")

    def state(self):
        return {"trunk": self.trunk.state_dict(), "head": self.head.state_dict(), "optimizer": self.optimizer.state_dict(), "mean": self.mean, "std": self.std}

    def load(self, state):
        self.trunk.load_state_dict(state["trunk"])
        self.head.load_state_dict(state["head"])
        self.optimizer.load_state_dict(state["optimizer"])
        self.mean, self.std = state["mean"], state["std"]


MODELS = {m.kind: m for m in (Novelty, SoundSurprise)}


def _whiten(frames, mean, std):
    import torch

    x = torch.from_numpy(np.ascontiguousarray(frames)).float()
    return ((x - mean) / std).clamp(-CLIP, CLIP).unsqueeze(1)


def pixel_scale(games):
    """Each pixel's mean and spread (at least one grey level) over some games' frames."""
    n, s, q = 0, 0.0, 0.0
    for f in games:
        f = f.astype(np.float64)
        n, s, q = n + len(f), s + f.sum(0), q + (f * f).sum(0)
    mean = s / n
    return mean.astype(np.float32), np.maximum(np.sqrt(np.maximum(q / n - mean**2, 0)), 1.0).astype(np.float32)


def play_through(model, game, *, learn):
    """The bonus of every row of a game (row 0, no step's, gets 0). ``game``: {"frames",
    "buttons", "events" (sound only)}. With ``learn`` the network trains on each batch right after
    scoring it, so a step's bonus is its error before it was learnt."""
    import torch

    n = len(game["frames"]) - 1
    out = np.zeros(n + 1, dtype=np.float64)
    for i in range(0, n, BATCH):
        at = np.arange(i, min(n, i + BATCH))
        with torch.set_grad_enabled(learn):
            e = model._errors(game, at)
        if learn:
            model.optimizer.zero_grad(set_to_none=True)
            e.mean().backward()
            model.optimizer.step()
        out[at + 1] = e.detach().double().numpy()
    if not np.isfinite(out).all():
        raise ValueError("the %s network diverged" % model.kind)
    return out


def fit(kind, seed, scale, names, load, path, *, after_game=None):
    """Trains a network once through the games ``names``, in order; saves to ``path`` after each,
    and goes on from there when the file exists. Returns ({name: its bonuses before the network
    learnt them}, model). ``load(name)`` gives a game for `play_through`."""
    import torch
    from gthrun import resume

    model, bonuses = MODELS[kind](seed, *scale), {}
    if os.path.exists(path):
        saved = resume.load_ckpt(path)
        if saved["names"] != list(names) or saved["seed"] != seed or saved["kind"] != kind:
            raise ValueError("%s belongs to another fit" % path)
        model.load(saved["model"])
        bonuses = {k: v.numpy() for k, v in saved["bonuses"].items()}
    for name in names[len(bonuses) :]:
        bonuses[name] = play_through(model, load(name), learn=True)
        resume.save_ckpt(path, {"kind": kind, "seed": seed, "names": list(names), "model": model.state(), "bonuses": {k: torch.from_numpy(v) for k, v in bonuses.items()}})
        if after_game:
            after_game(name)
    return bonuses, model


# --- Where they peak ---------------------------------------------------------------------------


def big_scores(games):
    """The points above which a scoring step in a seen stage is an explosion: the top 5%.
    ``games``: [(table, credit, stages seen)]."""
    points = []
    for table, credit, seen in games:
        gained = np.diff(table["score"][credit.first : credit.last + 1])
        points.append(gained[(gained > 0) & (table["stage"][credit.first + 1 : credit.last + 1] < seen)])
    points = np.concatenate(points)
    return float(np.quantile(points, 1 - EXPLOSION_SHARE, method="higher")) if len(points) else np.inf


def step_kinds(table, credit, game, big):
    """One of `KINDS` per row of the credit's steps ("" elsewhere). A step that is several goes to
    the first of: music, bomb, explosion. In the new stages, those are left out instead."""
    n = len(table)
    rows = np.arange(n)
    inside = (rows > credit.first) & (rows <= credit.last) & (table["playing"] > 0)
    stage, boss, bombs = table["stage"], table["boss"], table["bombs"]

    def after(starts, steps):
        out = np.zeros(n, dtype=bool)
        for t in starts:
            out[t : t + steps] = True
        return out

    fell = np.flatnonzero((np.diff(bombs) < 0) & (np.diff(table["lives"]) == 0)) + 1
    pressed = [t for t in fell if (table.buttons[max(1, t - 1) : t + 1] & game.bomb_button).any()]
    enters = np.flatnonzero((boss[1:] > 0) & (boss[:-1] == 0)) + 1
    begins = np.flatnonzero(np.diff(stage) > 0) + 1
    music = after([credit.first + 1, *enters, *begins], game.steps(MUSIC_S))
    bomb = after(pressed, game.steps(BOMB_S))
    explosion = np.concatenate([[0], np.diff(table["score"])]) >= big
    seen, new = stage < game.seen_stages, np.isin(stage, game.new_stages)
    out = np.full(n, "", dtype="<U9")
    out[inside & seen] = "plain"
    out[inside & new & ~explosion & ~bomb] = "new"
    out[inside & seen & explosion] = "explosion"
    out[inside & seen & bomb] = "bomb"
    out[inside & music] = "music"
    return out

"""One training run: the same moments, batch order and number of updates for every network. It can be stopped and resumed: the order of the batches is a function of (seed, update) alone."""

import os
import queue
import threading
import time

import nets
import numpy as np
import torch
from gthrun import resume
from settings import CELL, COLS, MARKS, PLACE_WEIGHT, ROWS
from torch.nn import functional as F

SAY = 50


def cell(x, y):
    """The grid cell of a ship at (x, y) in the game's pixels."""
    return np.clip(y // CELL, 0, ROWS - 1).astype(np.int64) * COLS + np.clip(x // CELL, 0, COLS - 1).astype(np.int64)


class Diverged(FloatingPointError):
    """A loss or an output that isn't finite. The same run would meet it again, so it is kept as the run's result."""


class Moments:
    """The table and the pictures. ``weight`` is normalised to a mean of 1 over the training's moments."""

    def __init__(self, table, reader):
        self.t, self.reader = table, reader
        self.targets = np.stack([table["hit"], table["course"]], 1).astype(np.float32)
        self.cells = cell(table["x"], table["y"])
        self.weight = (table["weight"] / table["weight"][table["part"] == "train"].mean()).astype(np.float32)

    def train(self, numbers):
        return np.flatnonzero((self.t["part"] == "train") & np.isin(self.t["game"], [str(n) for n in numbers]))

    def part(self, name):
        return np.flatnonzero(self.t["part"] == name)


def order(which, batch, seed, update):
    """The moments of one update: each pass over the data goes through a new order."""
    per = len(which) // batch
    if per == 0:
        raise ValueError("%d moments don't fill a batch of %d" % (len(which), batch))
    epoch, k = divmod(update, per)
    return which[np.random.default_rng([seed, epoch]).permutation(len(which))[k * batch : (k + 1) * batch]]


class Loader:
    """Reads batches ahead in one thread; ``waited`` is the time that training stood still for them."""

    def __init__(self, m, which, batch, seed, first, last):
        self.q, self.stop, self.waited = queue.Queue(4), threading.Event(), 0.0
        self.args = (m, which, batch, seed, first, last)
        self.t = threading.Thread(target=self.read, daemon=True)
        self.t.start()

    def put(self, x):
        while not self.stop.is_set():
            try:
                return self.q.put(x, timeout=0.2)
            except queue.Full:
                pass

    def read(self):
        m, which, batch, seed, first, last = self.args
        try:
            for u in range(first, last):
                if self.stop.is_set():
                    return
                i = order(which, batch, seed, u)
                self.put((m.reader.batch(i), i))
        except BaseException as e:  # raised again where the batch is taken
            self.put(e)

    def next(self):
        t = time.perf_counter()
        x = self.q.get()
        self.waited += time.perf_counter() - t
        if isinstance(x, BaseException):
            raise x
        return x

    def close(self):
        self.stop.set()
        self.t.join(timeout=10)


def loss_of(net, m, x, i, device):
    y, w = torch.from_numpy(m.targets[i]).to(device), torch.from_numpy(m.weight[i]).to(device)
    out, place = net(torch.from_numpy(x).to(device))
    loss = (F.binary_cross_entropy_with_logits(out, y, reduction="none").sum(1) * w).mean()
    if place is not None:
        loss = loss + PLACE_WEIGHT * F.cross_entropy(place, torch.from_numpy(m.cells[i]).to(device))
    return loss


def sync(device):
    if device == "mps":
        torch.mps.synchronize()


class Trainer:
    def __init__(self, kind, seed, rate, m, which, batch, device):
        self.net = nets.make(kind, seed).to(device)
        self.opt = torch.optim.Adam(self.net.parameters(), lr=rate, eps=1e-5)
        self.m, self.which, self.batch, self.seed, self.device, self.at = m, which, batch, seed, device, 0
        self.lines, self.best = [], None

    def state(self):
        return {"net": self.net.state_dict(), "opt": self.opt.state_dict(), "at": self.at, "lines": self.lines, "best": self.best}

    def load(self, s):
        self.net.load_state_dict(s["net"])
        self.opt.load_state_dict(s["opt"])
        self.at, self.lines, self.best = s["at"], s["lines"], s["best"]

    def judge(self, ap):
        """Keeps the weights if ``ap`` is the best on the validation games so far."""
        if self.best is None or ap > self.best[0]:
            self.best = (ap, self.at, {k: v.detach().cpu().clone() for k, v in self.net.state_dict().items()})

    def run(self, until, guard, log, every=0, save=None):
        """Trains to update ``until``. Adds to ``lines`` a line per `SAY` updates (update, loss, s an update, of which waiting for data, ms of the GPU for the last one)."""
        self.net.train()
        load, first, t, waited, marks, said = Loader(self.m, self.which, self.batch, self.seed, self.at, until), len(self.lines), time.perf_counter(), 0.0, [], self.at
        try:
            while self.at < until:
                x, i = load.next()
                say = (self.at + 1) % SAY == 0 or self.at + 1 == until
                mark = [torch.mps.event.Event(enable_timing=True) for _ in range(2)] if say and self.device == "mps" else None
                if mark:
                    mark[0].record()
                loss = loss_of(self.net, self.m, x, i, self.device)
                self.opt.zero_grad(set_to_none=True)
                loss.backward()
                self.opt.step()
                if mark:
                    mark[1].record()
                self.at += 1
                guard.check()
                if say:
                    value = float(loss.detach())  # waits for the device, once a line
                    if not np.isfinite(value):
                        raise Diverged("the loss is %r at update %d" % (value, self.at))
                    now, n = time.perf_counter(), self.at - said
                    marks.append(mark)
                    self.lines.append([self.at, value, (now - t) / n, (load.waited - waited) / n])
                    t, waited, said = now, load.waited, self.at
                    log("  update %d loss %.4f, %.1f ms an update, %.1f of them waiting for data" % (self.at, value, 1000 * self.lines[-1][2], 1000 * self.lines[-1][3]))
                if save and every and self.at % every == 0 and self.at < until:
                    resume.save_ckpt(save, self.state())
        finally:
            load.close()
        sync(self.device)
        for line, k in zip(self.lines[first:], marks):
            line.append(k[0].elapsed_time(k[1]) if k else float("nan"))


def predict(net, m, which, device, guard, batch=64):
    """(logits [n, 2], the predicted ship's distance from the true one in game pixels [n] or None)."""
    net.eval()
    out, off = [], []
    with torch.no_grad():
        for k in range(0, len(which), batch):
            i = which[k : k + batch]
            y, place = net(torch.from_numpy(m.reader.batch(i)).to(device))
            out.append(y.float().cpu().numpy())
            if place is not None:
                at = (place.softmax(1) @ net.cells).cpu().numpy() * CELL + CELL / 2
                off.append(np.hypot(at[:, 0] - m.t["y"][i], at[:, 1] - m.t["x"][i]))
            guard.check()
    return np.concatenate(out), np.concatenate(off) if off else None


def looks(updates):
    """The updates after which a run is judged."""
    return sorted({max(1, int(updates * x)) for x in MARKS})


def finish(path, ck, out):
    np.savez(path + ".tmp.npz", **out)
    os.replace(path + ".tmp.npz", path)
    if os.path.exists(ck):
        os.remove(ck)
    return dict(np.load(path))


def whole(path, kind, seed, rate, updates, m, which, parts, batch, device, guard, log, judge, every=500, stop_at=None):
    """A run from start to its predictions of ``parts``, kept in ``path`` (npz), or read from there. After each of `MARKS` of the updates, ``judge(logits)`` scores the validation moments, and
    the predictions are made with the best weights. A run that diverges is kept too, as ``diverged``: the update. ``stop_at``: the checks' interruption."""
    if os.path.exists(path):
        return dict(np.load(path))
    t, ck, val = Trainer(kind, seed, rate, m, which, batch, device), path + ".ckpt", m.part("val")
    if os.path.exists(ck):
        t.load(resume.load_ckpt(ck))
        log("  resumed at update %d" % t.at)
    for mark in looks(updates):
        if mark <= t.at:
            continue
        until = min(mark, stop_at or mark)
        try:
            t.run(until, guard, log, every, ck)
            if until == mark:
                y = predict(t.net, m, val, device, guard)[0]
                if not np.isfinite(y).all():
                    raise Diverged("an output isn't finite at update %d" % t.at)
                t.judge(judge(y))
        except Diverged as x:
            log("  DIVERGED: %s" % x)
            return finish(path, ck, {"diverged": t.at})
        resume.save_ckpt(ck, t.state())
        if stop_at == until:
            return None
    ap, at, weights = t.best
    t.net.load_state_dict(weights)
    log("  best on the validation games: %.4f at update %d" % (ap, at))
    lines = [x if len(x) == 5 else [*x, float("nan")] for x in t.lines]  # a save inside a run has lines whose GPU times weren't read yet
    out = {"lines": np.array(lines), "best_at": at, "best_ap": ap}
    for p in parts:
        out["p_" + p], off = predict(t.net, m, m.part(p), device, guard)
        if off is not None:
            out["off_" + p] = off
    return finish(path, ck, out)


def speed(kind, m, which, batch, device, guard, warm, timed):
    """Seconds an update, loading included, after a warm-up."""
    t = Trainer(kind, 0, 3e-4, m, which, batch, device)
    quiet = lambda s: None  # noqa: E731
    t.run(warm, guard, quiet)
    sync(device)
    t0 = time.perf_counter()
    t.run(warm + timed, guard, quiet)
    return (time.perf_counter() - t0) / timed


def predict_s(kind, m, which, device, guard):
    """Seconds a moment when predicting, loading included."""
    net = nets.make(kind, 0).to(device)
    predict(net, m, which[:64], device, guard)
    t = time.perf_counter()
    predict(net, m, which, device, guard)
    return (time.perf_counter() - t) / len(which)


def look_ms(kind, x, device, n):
    """Median ms for one moment's pictures at batch 1."""
    net, times = nets.make(kind, 0).to(device).eval(), []
    with torch.no_grad():
        for k in range(n + 5):
            t = time.perf_counter()
            net(torch.from_numpy(x[:1]).to(device))[0].cpu()
            times.append(time.perf_counter() - t)
    return 1000 * float(np.median(times[5:]))


def reference(table, targets, weight, which, parts, seed, updates):
    """A small model on the exact bullets and ship from memory: what is reachable, not a network under test. Returns {part: logits}."""
    torch.manual_seed(seed)
    x, y, w = torch.from_numpy(table["exact"]), torch.from_numpy(targets), torch.from_numpy(weight)
    net = torch.nn.Sequential(torch.nn.Linear(x.shape[1], 128), torch.nn.ReLU(), torch.nn.Linear(128, 128), torch.nn.ReLU(), torch.nn.Linear(128, 2))
    opt, batch = torch.optim.Adam(net.parameters(), lr=1e-3), min(256, len(which))
    for u in range(updates):
        i = order(which, batch, seed, u)
        loss = (F.binary_cross_entropy_with_logits(net(x[i]), y[i], reduction="none").sum(1) * w[i]).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        return {p: net(x[i]).numpy() for p, i in parts.items()}

"""Pretraining a policy on a person's recorded play (a `gthrl.demos.DemoSet`), before PPO goes on
from it with a fading pull toward a frozen copy (`gthrl.ppo.Teacher` with a `LinearDecay`).

The play needn't be expert, so what is learned from it is chosen first (`select`): the steps just
before a lost life, the scenes between stages and the steps while a new ship flies in are left
out. The actor learns the recorded actions by cross-entropy; the critic learns the discounted
returns of the recorded play under the caller's reward, where the recordings show them.

A recorded step shown to the network once counts as one step (`Imitation.steps`). Batches are
functions of the seed and the update's number alone, so a resumed run goes on exactly where it
stopped. README.md, "Kickstart".
"""

from __future__ import annotations

import copy
import dataclasses

import numpy as np
import torch
from gthrun import resume
from torch import nn
from torch.nn import functional as F

from . import device as devices
from . import fused
from .demos import stack_indices

# --- What to learn from ---------------------------------------------------------------------


def score_rise_rewards(terms, *, score_rise, life_loss, stage_bonus):
    """`gthrl.rewards.ScoreRiseReward` on arrays of a demo set's counts per step (``terms``:
    {"stage_clear", "life_loss", "score"})."""
    lost = np.asarray(terms["life_loss"]) > 0
    other = score_rise * (np.asarray(terms["score"]) > 0) + stage_bonus * np.asarray(terms["stage_clear"])
    return np.where(lost, life_loss, other).astype(np.float64)


def discounted_returns(rewards, covers, episode, terminated, *, gamma, frameskip, unknown_weight):
    """``(returns, known)`` of steps in time order.

    A step that covers more frames than ``frameskip`` (observations are missing after it)
    discounts what follows by as many steps as it covers. ``known`` is False where the episode's
    recording stops before its end and what came after it would still weigh more than
    ``unknown_weight`` in the return, and outside episodes (``episode`` -1)."""
    n = len(rewards)
    returns, missing = np.zeros(n), np.zeros(n)
    ahead, weight = 0.0, 0.0  # the next step's return, and the weight in it of what wasn't recorded
    for i in reversed(range(n)):
        if i == n - 1 or episode[i + 1] != episode[i]:
            ahead, weight = 0.0, 0.0 if terminated[i] else 1.0
        g = gamma ** (covers[i] / frameskip)
        ahead, weight = rewards[i] + g * ahead, g * weight
        returns[i], missing[i] = ahead, weight
    return returns, (np.asarray(episode) >= 0) & (missing <= unknown_weight)


def select(demoset, *, drop_before_loss, reward, gamma, unknown_weight):
    """What to learn from each exported recording: ``{id: {"learn", "returns", "known"}}``, a row
    per sample.

    Args:
        drop_before_loss: the steps before each lost life that aren't learned from, the step that
            loses it being the last of them. Counted in time, so also across two recordings that
            join.
        reward: ({term: counts [n]}) -> the reward of each step (`score_rise_rewards`).
        gamma, unknown_weight: `discounted_returns`'.

    ``learn`` also leaves out invalid steps, scenes, and steps with the ship below the play area
    (a new one flying in: ``y`` under the game's ``ship_y``).
    """
    m = demoset.manifest
    skip, names, terms = m["protocol"]["frameskip"], m["ram_names"], m["reward_terms"]
    ship_y = m["demo_game"]["ship_y"]
    sittings = {}
    for r in demoset.recordings():
        sittings.setdefault(r["sitting"], []).append(r)
    out = {}
    for rows in sittings.values():
        parts, offset = [], 0
        for r in rows:
            with demoset.open(r) as demo:
                part = {k: np.asarray(demo[k]) for k in ("valid", "scene", "covers", "episode", "terminated", "reward_terms", "ram")}
                part["frame"] = np.asarray(demo["episode_frame"]) + offset
            parts.append(part)
            offset += r["frames"]
        x = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
        learn = x["valid"] & ~x["scene"]
        if ship_y is not None:
            learn &= x["ram"][:, names.index("y")] >= ship_y[0]
        counts = {t: x["reward_terms"][:, i] for i, t in enumerate(terms)}
        for at in x["frame"][counts["life_loss"] > 0]:
            learn &= ~((x["frame"] <= at) & (x["frame"] > at - drop_before_loss * skip))
        returns, known = discounted_returns(reward(counts), x["covers"], x["episode"], x["terminated"], gamma=gamma, frameskip=skip, unknown_weight=unknown_weight)
        at = 0
        for r, p in zip(rows, parts):
            s = slice(at, at + len(p["frame"]))
            out[r["id"]] = {"learn": learn[s], "returns": returns[s].astype(np.float32), "known": known[s]}
            at = s.stop
    return out


# --- The steps on the device ------------------------------------------------------------------


class Steps:
    """Recordings' samples on ``device``: frames (uint8 [N, C, H, W]), the actions, what to learn
    from them (`select`), and the runs a recurrent policy can be taken through. The frames are
    copied one recording at a time, so the host never holds more than one."""

    def __init__(self, demoset, entries, selected, *, frame_stack, device):
        self.device = torch.device(device)
        self.frame_stack = frame_stack
        sizes = [len(selected[e["id"]]["learn"]) for e in entries]
        self.n = sum(sizes)
        action, learn, returns, known, index, self.runs = [], [], [], [], [], []
        self.obs, at = None, 0
        for e, size in zip(entries, sizes):
            with demoset.open(e) as demo:
                frames = torch.from_numpy(np.ascontiguousarray(demo.observations(np.arange(size)))).permute(0, 3, 1, 2)
                if self.obs is None:
                    self.obs = torch.empty((self.n, *frames.shape[1:]), dtype=torch.uint8, device=self.device)
                self.obs[at : at + size] = frames.to(self.device)
                action.append(np.asarray(demo["action"], np.int64))
                index.append(stack_indices(_starts(demo, size), np.arange(size), frame_stack) + at)
                self.runs += [(at + b, at + s) for b, s in demo.runs() if s > b]
            s = selected[e["id"]]
            learn.append(s["learn"])
            returns.append(s["returns"])
            known.append(s["known"])
            at += size
        self.learn_np, self.action_np = np.concatenate(learn), np.concatenate(action)
        put = lambda x: torch.from_numpy(np.concatenate(x)).to(self.device)  # noqa: E731
        self.action = put(action).clamp(min=0)  # -1 where a step is invalid, which `learn` masks
        self.learn, self.known, self.returns, self.index = put(learn), put(known), put(returns), put(index)

    def stacked(self, samples):
        """uint8 [n, frame_stack * C, H, W], as `gthrl.ppo.FrameStack` gives them."""
        x = self.obs[self.index[samples]]
        return x.reshape(x.shape[0], -1, *x.shape[3:])

    def blind(self, frame):
        """The same steps with every frame replaced by ``frame`` (uint8 [C, H, W]): what a network
        trained on them learns, it learned without seeing anything."""
        out = copy.copy(self)
        out.obs = frame.to(self.device)[None].expand(self.n, *frame.shape)
        return out


def _starts(demo, size):
    """`demo`'s starts, and its first sample, which nothing in the recording comes before."""
    start = np.array(demo["start"], dtype=bool)
    if size:
        start[0] = True
    return start


# --- Batches ------------------------------------------------------------------------------------


class ShuffledBatches:
    """``batch(u)``: the samples of update ``u``, from passes over ``samples`` that are each
    shuffled by their own generator."""

    def __init__(self, samples, batch_size, seed):
        self.samples, self.size, self.seed = np.asarray(samples), int(batch_size), int(seed)
        if len(self.samples) == 0:
            raise ValueError("no steps to learn from")
        self._perms = {}

    def _pass(self, p):
        if p not in self._perms:
            self._perms = {q: v for q, v in self._perms.items() if q == p - 1}
            self._perms[p] = np.random.default_rng([self.seed, p]).permutation(self.samples)
        return self._perms[p]

    def batch(self, u):
        at = np.arange(u * self.size, (u + 1) * self.size)
        which, inside = at // len(self.samples), at % len(self.samples)
        return np.array([self._pass(int(p))[i] for p, i in zip(which, inside)], dtype=np.int64), None


class StreamBatches:
    """``batch(u)``: ``length`` consecutive samples of each of ``streams`` streams, time-major
    ([length * streams]), and whether each starts a run. A stream takes the next run of a
    shuffled queue when its own ends, so batch ``u + 1`` goes on where ``u`` stopped."""

    def __init__(self, runs, streams, length, seed, updates):
        if not runs:
            raise ValueError("no runs to learn from")
        total = length * updates
        self.length = length
        self.samples = np.empty((total, streams), dtype=np.int64)
        self.starts = np.zeros((total, streams), dtype=bool)
        queue, passes, now = [], 0, [(0, 0)] * streams
        for block in range(updates):
            for s in range(streams):
                t, end = block * length, (block + 1) * length
                while t < end:
                    begin, stop = now[s]
                    if begin == stop:
                        if not queue:
                            queue = [runs[i] for i in np.random.default_rng([seed, passes]).permutation(len(runs))]
                            passes += 1
                        begin, stop = queue.pop(0)
                        self.starts[t, s] = True
                    k = min(end - t, stop - begin)
                    self.samples[t : t + k, s] = np.arange(begin, begin + k)
                    now[s], t = (begin + k, stop), t + k

    def batch(self, u):
        s = slice(u * self.length, (u + 1) * self.length)
        return self.samples[s].reshape(-1), self.starts[s].reshape(-1)


# --- Training -----------------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class ImitationConfig:
    batch_size: int
    """Samples an update sees."""
    sequence_length: int
    """Consecutive steps a recurrent policy is taken through per update (of ``batch_size /
    sequence_length`` streams); unused without a core."""
    max_grad_norm: float
    """The clip of the encoder's, core's and policy heads' gradient, and, apart, of the critics'."""
    adam_eps: float


class Imitation:
    """Trains ``policy`` on ``steps`` for ``updates`` updates: the encoder, the core and the policy
    heads on the recorded actions alone, the critic heads on the returns, reading the features
    without shaping them. (Trained together under one clip, the value loss's gradient in the encoder
    was some hundred times the imitation's, since returns aren't of order 1.)

    Args:
        learning_rate: (samples shown so far) -> the update's learning rate.
        log: called with each update's dict: ``update``, ``steps``, ``lr``, ``ce``, ``v_loss``,
            ``learned`` (the share of the batch learned from), ``conv_tf32``,
            ``encoder_kernels``.
        conv_tf32, encoder_kernels: as `gthrl.ppo.Trainer`'s.
    """

    def __init__(self, policy, steps, config, *, updates, learning_rate, seed, log, conv_tf32=False, encoder_kernels="torch"):
        self.conv_tf32 = bool(conv_tf32)
        self.policy, self.data, self.cfg = policy, steps, config
        self._use_kernels(encoder_kernels)
        self.updates, self.learning_rate, self.seed, self.log = int(updates), learning_rate, int(seed), log
        self.update = 0
        if policy.recurrent:
            if config.batch_size % config.sequence_length:
                raise ValueError("batch_size %d isn't a number of %d-step sequences" % (config.batch_size, config.sequence_length))
            self.streams = config.batch_size // config.sequence_length
            self.batches = StreamBatches(steps.runs, self.streams, config.sequence_length, seed, self.updates)
            self.state = policy.initial_state(self.streams, steps.device)
        else:
            self.batches = ShuffledBatches(np.flatnonzero(steps.learn_np), config.batch_size, seed)
            self.state = None
        self.critics = list(policy.critics.parameters())
        theirs = {id(p) for p in self.critics}
        self.body = [p for p in policy.parameters() if id(p) not in theirs]
        self.optimizer = torch.optim.Adam(policy.parameters(), lr=learning_rate(0), eps=config.adam_eps)

    def _use_kernels(self, kernels):
        frames = self.data.stacked(torch.zeros(1, dtype=torch.long, device=self.data.device))
        self.fused = fused.made(kernels, self.policy, frames.shape[1:], self.data.device)
        self.encoder_kernels = kernels

    @property
    def steps(self):
        """Recorded steps shown so far."""
        return self.update * self.cfg.batch_size

    @property
    def done(self):
        return self.update >= self.updates

    def losses(self, samples, starts, state):
        """(cross-entropy, value loss, new core state, samples learned from)."""
        d = self.data
        at = torch.from_numpy(samples).to(d.device)
        done = torch.zeros(len(samples), device=d.device) if starts is None else torch.from_numpy(starts).to(d.device).float()
        game = torch.zeros(len(samples), dtype=torch.long, device=d.device)
        logits, values, state = self.policy(d.stacked(at), state, done, game)
        learn = d.learn[at].float()
        known = learn * d.known[at].float()
        ce = (F.cross_entropy(logits, d.action[at], reduction="none") * learn).sum() / learn.sum().clamp(min=1.0)
        v = 0.5 * ((values - d.returns[at]) ** 2 * known).sum() / known.sum().clamp(min=1.0)
        return ce, v, state, learn.mean()

    def step(self):
        """One update."""
        with devices.conv_tf32(self.conv_tf32), fused.used(self.fused):
            return self._step()

    def _step(self):
        self.policy.train()
        lr = self.optimizer.param_groups[0]["lr"] = self.learning_rate(self.steps)
        samples, starts = self.batches.batch(self.update)
        ce, v, state, learned = self.losses(samples, starts, self.state)
        self.optimizer.zero_grad()
        theirs = torch.autograd.grad(v, self.critics, retain_graph=True)
        ce.backward(inputs=self.body)
        for p, g in zip(self.critics, theirs):
            p.grad = g
        for part in (self.body, self.critics):
            nn.utils.clip_grad_norm_(part, self.cfg.max_grad_norm)
        self.optimizer.step()
        if state is not None:
            self.state = tuple(s.detach() for s in state)
        self.update += 1
        ce, v, learned = torch.stack([ce.detach(), v.detach(), learned]).cpu().tolist()
        row = {"update": self.update, "steps": self.steps, "lr": lr, "ce": ce, "v_loss": v, "learned": learned, "conv_tf32": self.conv_tf32, "encoder_kernels": self.encoder_kernels}
        self.log(row)
        return row

    def save(self, path):
        state = None if self.state is None else [s.cpu() for s in self.state]
        return resume.save_ckpt(path, {"policy": self.policy.state_dict(), "optimizer": self.optimizer.state_dict(), "update": self.update, "state": state, "run": self._run(), "conv_tf32": self.conv_tf32, "encoder_kernels": self.encoder_kernels})

    def load(self, path):
        """Goes on from `save`'s file; the config, the seed and the updates must match, and its
        ``conv_tf32`` and ``encoder_kernels`` are kept (from before they were recorded: on, and torch's)."""
        ck = resume.load_ckpt(path)
        if ck["run"] != self._run():
            raise ValueError("checkpoint %s is of another run: %r, not %r" % (path, ck["run"], self._run()))
        self.policy.load_state_dict(ck["policy"])
        self.optimizer.load_state_dict(ck["optimizer"])
        self.update = ck["update"]
        self.conv_tf32 = ck.get("conv_tf32", True)
        had = ck.get("encoder_kernels", "torch")
        if had != self.encoder_kernels:
            self._use_kernels(had)
        self.state = None if ck["state"] is None else tuple(s.to(self.data.device) for s in ck["state"])

    def _run(self):
        return {"config": dataclasses.asdict(self.cfg), "seed": self.seed, "updates": self.updates, "samples": self.data.n}


def action_frequencies(steps, mask):
    """float64 [n_actions]: how often each action of ``mask`` occurs among the learned steps, with
    one added to each count, so an action that never occurs isn't impossible."""
    mask = np.asarray(mask, bool)
    counts = np.bincount(steps.action_np[steps.learn_np], minlength=len(mask)).astype(np.float64)
    if counts[~mask].any():
        raise ValueError("the recordings hold actions outside the policy's mask: %s" % np.flatnonzero(counts * ~mask).tolist())
    counts = (counts + 1.0) * mask
    return counts / counts.sum()


def block_interval(values, *, block, resamples=10_000, seed=0):
    """(low, high): the 95% interval of the mean of ``values``, a series in time order, from a
    bootstrap over runs of ``block`` values in a row: neighbouring steps aren't independent."""
    x = np.asarray(values, np.float64)
    block = min(block, len(x))
    n = -(-len(x) // block)
    starts = np.random.default_rng(seed).integers(0, len(x) - block + 1, (resamples, n))
    sums = np.concatenate([[0.0], np.cumsum(x)])
    means = (sums[starts + block] - sums[starts]).sum(1) / (n * block)
    return tuple(float(q) for q in np.quantile(means, (0.025, 0.975)))


def held_out(policy, steps, frequencies, *, chunk, block, parts=None, mean_return=None):
    """How well ``policy`` predicts the learned steps of recordings it wasn't trained on: mean
    cross-entropy (``ce``) and the share of steps whose action is its most likely (``accuracy``),
    beside the cross-entropy of always predicting ``frequencies`` (``ce_frequencies``), and
    ``margin``, how much lower the policy's is, with its `block_interval` over ``block`` steps. A
    recurrent policy goes through each run from its start, ``chunk`` steps at a time.

    ``parts``: {name: int array, each action's class}, such as its direction: the same two
    cross-entropies of predicting the class alone, as ``parts[name]["ce"]`` and
    ``["ce_frequencies"]``.

    ``ce_constant`` is the cross-entropy of the best constant guess there is, these steps' own
    action frequencies, which nobody could know beforehand: a network that only drifts around the
    training set's frequencies can beat those by luck, but not this.

    ``mean_return``: the training set's, to also give the critic's mean squared error on the steps
    whose return is known (``value_error``) beside that of always predicting it
    (``value_error_constant``)."""
    return _measure(policy, steps, frequencies, chunk, block, parts or {}, mean_return)[0]


def against_blind(policy, steps, blind_policy, blind_steps, *, chunk, block):
    """How much lower ``policy``'s cross-entropy on ``steps`` is than ``blind_policy``'s on the same
    steps without their frames (`Steps.blind`), and the `block_interval` of that."""
    f = np.full(int(steps.action.max()) + 1, 1.0)
    ours, theirs = (_measure(p, s, f, chunk, block, {}, None)[1] for p, s in ((policy, steps), (blind_policy, blind_steps)))
    return {"margin": float((theirs - ours).mean()), "interval": list(block_interval(theirs - ours, block=block))}


@torch.no_grad()
def _measure(policy, steps, frequencies, chunk, block, parts, mean_return):
    """(`held_out`'s dict, each learned step's cross-entropy)."""
    ids = {k: torch.as_tensor(np.asarray(v), dtype=torch.long, device=steps.device) for k, v in parts.items()}
    per_step, per_part, errors = [], {k: [] for k in parts}, []
    was = policy.training
    policy.eval()
    right = 0
    for begin, stop in steps.runs:
        state = policy.initial_state(1, steps.device)
        for b in range(begin, stop, chunk):
            at = torch.arange(b, min(b + chunk, stop), device=steps.device)
            done = (at == begin).float()
            logits, values, state = policy(steps.stacked(at), state, done, torch.zeros_like(at))
            learn = steps.learn[at]
            if mean_return is not None:
                got, known = steps.returns[at], learn & steps.known[at]
                errors.append(torch.stack([(values.float() - got) ** 2, (mean_return - got) ** 2], 1)[known].cpu())
            logp = F.log_softmax(logits.float(), -1)
            per_step.append(-logp.gather(1, steps.action[at][:, None])[learn, 0].cpu())
            for k, c in ids.items():
                summed = torch.zeros(len(at), int(c.max()) + 1, device=steps.device).index_add_(1, c, logp.exp())
                per_part[k].append(-summed.gather(1, c[steps.action[at]][:, None])[learn, 0].clamp(min=1e-12).log().cpu())
            right += int(((logits.argmax(-1) == steps.action[at]) & learn).sum())
    policy.train(was)
    ours = torch.cat(per_step).double().numpy() if per_step else np.empty(0)
    if not len(ours):
        raise ValueError("the held-out recordings have no steps to learn from")
    f, actions = np.asarray(frequencies, np.float64), steps.action_np[steps.learn_np]
    guess = -np.log(f[actions])
    out = {"ce": float(ours.mean()), "accuracy": right / len(ours), "ce_frequencies": float(guess.mean()), "ce_constant": _entropy(actions), "steps": len(ours), "margin": float((guess - ours).mean()), "margin_interval": list(block_interval(guess - ours, block=block)), "parts": {}}
    for k, v in parts.items():
        shares = np.bincount(np.asarray(v), weights=f)
        out["parts"][k] = {"ce": float(torch.cat(per_part[k]).double().mean()), "ce_frequencies": float(-np.log(shares[np.asarray(v)[actions]]).mean())}
    if mean_return is not None:
        errors = torch.cat(errors).double()
        out["value_error"], out["value_error_constant"] = errors.mean(0).tolist() if len(errors) else (None, None)
    return out, ours


def _entropy(actions):
    share = np.bincount(actions) / len(actions)
    return float(-(share[share > 0] * np.log(share[share > 0])).sum())

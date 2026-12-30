"""One step of the plan in this process: its networks learn side by side on the very same batches. Everything of a step is under one folder, and a stopped step goes on where it saved itself."""

from __future__ import annotations

import json
import os
import time

import numpy as np
import torch
from gthrun import memguard, resume

from boss import model, progress

from . import nets, plan, prepare, stream

CLIP = 0.5
SLEPT_S = 30.0
WAYS = ("both", "token", "scales")
"""Through which ways a wrong token goes: both, the token's own start, or the scales and shifts."""


class Halted(RuntimeError):
    """Told to leave; it has saved itself."""


class NotFinite(RuntimeError):
    pass


class Learner:
    """A network and its optimizer; ``part``: how many pictures go through it at once."""

    def __init__(self, name, rate, data, seed):
        self.name, self.rate, self.about, self.data, self.dead = name, rate, plan.NETWORKS[name], data, False
        self.net = nets.make(name, data.hwc, data.mask, data.scale, seed).to(data.device)
        self.part = data.scale.part if self.about.kind == "squares" else 256
        self.opt = torch.optim.Adam(self.net.parameters(), lr=rate, eps=1e-5)

    def learn(self, batches, lr):
        """One step on ``batches``, [(the game's number, pictures, the teacher's odds)], one of each game: the mean of their gradients, whatever the parts. Returns each batch's error, on the device."""
        for group in self.opt.param_groups:
            group["lr"] = lr
        self.opt.zero_grad(set_to_none=True)
        errors = []
        for number, x, p in batches:
            error = 0.0
            for i in range(0, len(x), self.part):
                y = x[i : i + self.part]
                logp = torch.log_softmax(self.net(y, torch.full((len(y),), number, dtype=torch.long, device=y.device))[:, self.data.columns], -1)
                loss = -(p[i : i + self.part] * logp).sum() / len(x)
                (loss / len(batches)).backward()
                error = error + loss.detach()
            errors.append(error)
        torch.nn.utils.clip_grad_norm_([w for w in self.net.parameters() if w.grad is not None], CLIP)
        self.opt.step()
        return torch.stack(errors)

    def distance(self, aside, game, **wrong):
        x, p = aside[game]
        return prepare.distance(self.net, self.data.columns, x, p, self.data.device, plan.number(game), self.part, **wrong)

    def state(self):
        return {"net": self.net.state_dict(), "opt": self.opt.state_dict(), "dead": self.dead}

    def load(self, was):
        self.net.load_state_dict(was["net"])
        self.opt.load_state_dict(was["opt"])
        self.dead = was["dead"]


def wrong_token(learner, aside, yardstick):
    """{way: {game: {the token's game: distance closed}}}: each game's pictures with every other game's vector."""
    out = {w: {g: {} for g in aside} for w in WAYS}
    for g in aside:
        for other in aside:
            if other != g:
                k = plan.number(other)
                for way, how in (("both", dict(wrong=k, scale_wrong=k)), ("token", dict(wrong=k)), ("scales", dict(scale_wrong=k))):
                    out[way][g][other] = plan.closed(learner.distance(aside, g, **how), yardstick[g])
    return out


def memory(device, guard):
    """{"card": the graphics memory that the process holds, "now", "peak": the private memory of all its processes}, in GB."""
    card = torch.mps.driver_allocated_memory() if device.type == "mps" else 0
    return {"card": round(card / 1e9, 3), "now": round(guard.sample() / 1e9, 3), "peak": round(guard.overall_peak / 1e9, 3)}


def run(step, data, at, yardstick, binding, *, log, guard, halt=lambda: None, tell=lambda done, seconds: None, note=None):
    """Trains ``step`` (`plan.Step`) and returns its reading. ``at``: a path in the step's own folder; ``binding``: what a saved state must have been made with; ``halt``: a reason to leave now, or None; ``tell``:
    is called after every update with the updates done and this process's seconds for each; ``note``: gets what takes long before the first of them."""
    scale, device = data.scale, data.device
    os.makedirs(at(), exist_ok=True)
    prepare.disk_ok(at())
    learners = {name: Learner(network, rate, data, step.start) for name, network, rate in step.learners}
    aside = data.aside(prepare.TRIAL if step.trial else prepare.MARKS, step.games)
    pictures = stream.Pictures({g: data.specs[g] for g in step.games}, data.folders, plan.learned(prepare.seeds_of(scale), scale.aside, step.trial), scale, step.start)
    binding = {**binding, "step": repr(step), "scale": repr(scale)}
    done, spent, state = 0, 0.0, at("state.pt")

    def asked():
        why = halt()
        if why:
            raise Halted(why)
        guard.check()

    def save():
        if step.anew:
            return
        resume.save_ckpt(state, {"learners": {k: n.state() for k, n in learners.items()}, "done": done, "order": pictures.where, "spent": spent + time.monotonic() - began, "binding": binding})
        prepare.disk_ok(at())  # after it: what is saved needs little, and would be lost

    began = time.monotonic()
    if os.path.exists(state):
        was = resume.load_ckpt(state)
        if was["binding"] != binding:
            raise prepare.Refused("%s was made by other code, data or settings: %s, now %s" % (state, was["binding"], binding))
        for k, n in learners.items():
            n.load(was["learners"][k])
        done, spent = was["done"], was["spent"]
        rows = [x for x in progress.read_jsonl(at("curve.jsonl")) if x["update"] <= done]
        progress.write_text(at("curve.jsonl"), "".join(json.dumps(r) + "\n" for r in rows))
        log("%s goes on after %d of %d updates" % (step.name, done, step.updates))
    elif os.path.exists(at("curve.jsonl")):
        os.remove(at("curve.jsonl"))

    def look(trained, again=False):
        """Measures every network, and saves the step; ``again``: its line in the curve is there already."""
        found = {}
        for k, n in learners.items():
            if n.dead:
                continue
            found[k] = {g: n.distance(aside, g) for g in n.about.games}
            if not np.isfinite(list(found[k].values())).all():
                lost(k, n)
                del found[k]
        closed = {k: {g: plan.closed(x, yardstick[g]) for g, x in v.items()} for k, v in found.items()}
        if not again:
            progress.append(at("curve.jsonl"), {"update": done, "t": time.time(), "distance": found, "closed": closed, "memory_gb": memory(device, guard), **trained})
        save()
        log("%s, %d updates: %s; %s; %s" % (step.name, done, "; ".join("%s %s" % (k, " ".join("%s %.3f" % x for x in v.items())) for k, v in closed.items()), json.dumps(trained.get("seconds", {})), json.dumps(memory(device, guard))))
        return found, closed

    def lost(k, n):
        """A number that isn't finite: it ends the run, but in the trial only its own learning rate."""
        if not step.trial:
            raise NotFinite("%s: %s has a number that isn't finite after %d updates" % (step.name, k, done))
        n.dead = True
        log("%s: %s drops out after %d updates, with a number that isn't finite" % (step.name, k, done))

    gone = lambda: all(n.dead for n in learners.values())  # noqa: E731

    try:
        if done:
            again = done % scale.segment
            if again:
                (note or log)("%s draws the pictures of %d updates again before it goes on: some minutes" % (step.name, again))
            pictures.seek(done, was["order"], asked)
            del was
        found, closed = (None, None) if done else look({})
        fresh = lambda: dict.fromkeys(("wait", "copy", *learners), 0.0)  # noqa: E731
        seconds, errors, since, clock, wall = fresh(), {k: [] for k in learners}, time.monotonic(), time.monotonic(), time.time()
        while done < step.updates and not gone():
            asked()
            a = time.monotonic()
            drawn = pictures.draw(asked)
            b = time.monotonic()
            batch = {g: (plan.number(g), prepare.chw(pictures.pictures(drawn, g), device), data.batch_odds(g, drawn[g][0])) for g in step.games}
            pictures.give_back(drawn)
            c = time.monotonic()
            seconds["wait"] += b - a
            seconds["copy"] += c - b
            for k, n in learners.items():
                if not n.dead:
                    error = n.learn([batch[g] for g in n.about.games], plan.rate(done, step.updates, n.rate, scale.warm)).cpu()  # waits for the device: once an update for each network
                    errors[k].append(error)
                    d = time.monotonic()
                    seconds[k] += d - c
                    c = d
            del batch
            done += 1
            for k, n in learners.items():
                if not n.dead and not torch.isfinite(errors[k][-1]).all():
                    lost(k, n)
            slept = (time.time() - wall) - (time.monotonic() - clock)
            clock, wall = time.monotonic(), time.time()
            if slept > SLEPT_S:
                log("the Mac slept for %.0f s" % slept)
            tell(done, clock - a)
            if (done % step.look == 0 or done == step.updates) and not gone():
                mean = {k: {g: float(x) for g, x in zip(learners[k].about.games, torch.stack(e).mean(0))} for k, e in errors.items() if e and not learners[k].dead}
                found, closed = look({"train": mean, "seconds": {**{k: round(v, 2) for k, v in seconds.items()}, "all": round(time.monotonic() - since, 2)}, "updates": max(len(e) for e in errors.values())})
                seconds, errors, since = fresh(), {k: [] for k in learners}, time.monotonic()
        if gone():  # a trial of which no rate is left: `chain` goes on without them
            log("%s: no learning rate is left after %d updates" % (step.name, done))
            found, closed = {}, {}
        elif closed is None:  # it was stopped between its last update and its reading
            found, closed = look({}, again=any(x["update"] == done for x in progress.read_jsonl(at("curve.jsonl"))))
        out = {"step": step.name, "start": step.start, "updates": done, "networks": {k: {"network": n.name, "rate": n.rate, "distance": found.get(k), "closed": closed.get(k)} for k, n in learners.items()}, "order": dict(pictures.order)}
        out["wrong_token"] = {k: wrong_token(n, aside, yardstick) for k, n in learners.items() if n.about.own and not step.trial}
        for k, n in learners.items():
            resume.save_ckpt(at("net-%s.pt" % k), {"net": model.cpu_state(n.net), "network": n.name, "closed": closed.get(k)})
        out.update(memory_gb=memory(device, guard), peaks=[[r["update"], r["memory_gb"]["peak"]] for r in progress.read_jsonl(at("curve.jsonl"))], seconds=round(spent + time.monotonic() - began, 1), binding=binding)
        progress.write_json(at("reading.json"), out)
        if os.path.exists(state):
            os.remove(state)
        return out
    except (Halted, memguard.MemoryCapExceeded):
        if step.updates > done > 0 and pictures.at == done:  # not while it is going back to where it was
            save()
        raise
    finally:
        pictures.close()

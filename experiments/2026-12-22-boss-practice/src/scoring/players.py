"""Who plays the games that aren't recordings yet: random play and the stored policies, for the
harness's games through the training run's own code (`OldRun`), or the toy's players."""

from __future__ import annotations

import os
import shutil

import numpy as np

from . import cores, steps
from . import game as G

SAME = ("score", "frames", "ships", "bosses", "stage", "terms", "length")
"""What an unrecorded game must share with the stored one."""


class Watch:
    """Reads a game while it is played on, and sets the resource once: at the first ready row with
    the clock at ``at``, or before the first row (``at`` None)."""

    def __init__(self, game, core, pokes, at):
        self.game, self.core, self.pokes, self.at = game, core, pokes, at
        self.rows, self.frames, self.changed, self.kept = [], [], None, None

    def set_now(self):
        self.kept = cores.poke(self.core, self.game, self.pokes)

    def see(self, frames):
        self.rows.append(self.game.read(self.core.memory(G.SYSTEM_RAM)))
        self.frames.append(frames)
        if self.changed is not None:
            return
        if self.at is None:
            self.changed = 0
            return
        table = self.table(0)
        name, value = self.game.ready
        if steps.clock(table)[-1] >= self.at and table[name][-1] == value and table["lives"][-1] > 0:
            self.set_now()
            self.changed = len(self.rows) - 1
            self.rows[-1] = self.game.read(self.core.memory(G.SYSTEM_RAM))

    def table(self, first):
        rows = self.rows[first:]
        return steps.Table(self.game.columns, rows, self.frames[first:], np.zeros(len(rows)), rows[0])

    def result(self):
        if self.changed is None:
            return {"changed": False}
        table = self.table(self.changed)
        lost = np.flatnonzero(table["lives"] == 0)
        if not len(lost):
            raise ValueError("the game was stopped before its last ship was lost")
        clocks = steps.clock(table)
        return {"changed": True, "kept": self.kept, "progress": int(clocks[lost[0]] - clocks[0]), "steps": int(lost[0]), "from_clock": None if self.at is None else int(steps.clock(self.table(0))[self.changed])}


class Toy:
    """The smoke's players. A job's ``skill`` takes the place of a snapshot."""

    LIMIT = 4000

    def __init__(self, game, where):
        self.game = game

    def exact(self, job):
        a = self.record({**job, "folder": job["folder"] + "-a"})
        return {k: a[k] for k in ("score", "stage", "length")}

    def record(self, job):
        from . import toy

        shutil.rmtree(job["folder"], ignore_errors=True)
        got = toy.play(job["folder"], skill=job["skill"], seed=job["seed"], frameskip=self.game.frameskip, max_steps=self.LIMIT)
        return {**got, "path": job["folder"]}

    def change(self, job):
        from . import toy

        core = toy.ToyCore(audio=False, seed=job["seed"])
        watch = Watch(self.game, core, job["pokes"], job["at"])
        if job["state"]:
            with open(job["state"], "rb") as f:
                core.unserialize(f.read())
            core["rng"] = job["seed"] * 7919 + 1
            watch.set_now()
        act = toy.player(job["skill"], job["seed"])
        watch.see(0)
        for _ in range(self.LIMIT):
            if not core["lives"]:
                break
            core.run_inputs([(act(core), self.game.frameskip)])
            watch.see(self.game.frameskip)
        return watch.result()


    def read_back(self, job):
        """Every arm of ``job`` set once in its savestate (`cores.try_pokes`)."""
        from . import toy

        with open(job["state"], "rb") as f:
            return cores.try_pokes(toy.ToyCore(audio=False), self.game, f.read(), job["arms"])


class OldRun:
    """The 25M run's own code and harness (sys.path must have them first: `scoring.worker`).
    ``where``: {"data", "roms", "state" (the run folder's parent), "probe"}."""

    CREDITS = 1

    def __init__(self, game, where):
        import games
        import settings

        self.game, self.where, self.games = game, where, games
        self.spec = games.EnvSpec.of(game.name, games.PROTOCOL, data_dir=where["data"], rom_dir=where["roms"])
        if games.PROTOCOL["frameskip"] != game.frameskip or games.PROTOCOL["credits"] != self.CREDITS:
            raise ValueError("the run's protocol isn't the game's here")
        self.mask = tuple(bool(x) for x in games.action_mask(games.game_config(self.spec)))
        self.network = settings.network(where["cell"], "yes")

    def job(self, job, folder=None):
        return {
            "spec": self.spec, "network": self.network, "obs_hwc": (*self.games.PROTOCOL["obs_size"], 1), "mask": self.mask,
            "snapshot": job["snapshot"], "snapshot_id": job["snapshot_id"], "probe": self.where["probe"], "seed": job["seed"],
            "record_dir": folder, "player": job.get("player"), "clip_out": None, "die": None,
        }

    def exact(self, job):
        """Plays a stored game again, unrecorded: raises unless it is the same game."""
        import jobs

        got = jobs.play(self.job(job))
        different = {k: (got[k], job["stored"][k]) for k in SAME if got[k] != job["stored"][k]}
        if different:
            raise ValueError("seed %d isn't the stored game (played, stored): %s" % (job["seed"], different))
        return {k: got[k] for k in SAME}

    def record(self, job):
        shutil.rmtree(job["folder"], ignore_errors=True)
        os.makedirs(job["folder"])
        if job["snapshot"] is None:
            got = self._random(job)
        else:
            import jobs

            got = jobs.play(self.job(job, job["folder"]))
        return {**{k: got[k] for k in SAME + ("return", "clock")}, "path": got["recording"]}

    def _random(self, job):
        """`games.random_game`, recorded."""
        from gthrl.readouts import readout

        allowed = np.flatnonzero(np.asarray(self.mask))
        env = self.games.evaluation_env(self.spec, record=self.games.record_to(job["folder"], "scripted", "random play"))
        try:
            rng = np.random.default_rng(job["seed"])
            env.reset(seed=job["seed"])
            ret, length, terms = 0.0, 0, {}
            while True:
                _, r, terminated, truncated, info = env.step(int(rng.choice(allowed)))
                ret, length = ret + float(r), length + 1
                for k, v in info["reward_terms"].items():
                    terms[k] = terms.get(k, 0) + int(v)
                if terminated or truncated:
                    break
            out = {**readout(ret=ret, length=length, terms=terms, final=info, terminated=terminated, truncated=truncated), **env.summary()}
        finally:
            env.close()
        return {**out, "recording": str(env.unwrapped.recordings[-1])}

    def change(self, job):
        """The policy plays its own game up to the change, or on from a savestate."""
        import jobs
        import model
        from gthrl.evaluate import play_game

        full = self.job(job)
        policy, _ = jobs.policy_of(full)
        env = self.games.make_env(self.spec)
        base = env.unwrapped
        watch = Watch(self.game, base._core, job["pokes"], job["at"])
        reset, step = env.reset, env.step
        skip = self.game.frameskip

        def begin(**kwargs):
            obs, info = reset(**kwargs)
            if job["state"]:
                with open(job["state"], "rb") as f:
                    base._core.unserialize(f.read())
                watch.set_now()
                obs, _, _, _, info = step(0)  # nothing held: the first picture of the new state
                watch.see(skip)
            else:
                watch.see(int(info["episode_frame"]) - sum(n for _, n in base.config.reset_inputs or []))
            return obs, info

        def look(action):
            out = step(action)
            watch.see(skip)
            return out

        env.reset, env.step = begin, look
        try:
            play_game(policy, env, game=0, frame_stack=model.NETWORKS[self.network]["frame_stack"], life_loss_ends_episode=False, greedy=False, seed=job["seed"])
        finally:
            env.close()
        return watch.result()

    def read_back(self, job):
        """Every arm of ``job`` set once in its savestate, on the core `change` plays on."""
        env = self.games.make_env(self.spec)
        try:
            env.reset(seed=0)
            with open(job["state"], "rb") as f:
                return cores.try_pokes(env.unwrapped._core, self.game, f.read(), job["arms"])
        finally:
            env.close()


PLAYERS = {"toy": Toy, "harness": OldRun}

"""Plays some of the agents' measured games again and writes what they did at the boss into agents.json. By hand, once, with 2026-12-24-long-run's Python (it needs torch and the harness):

    python record_agents.py <folder> <agent> <out.json>       plays an agent's games
    python record_agents.py --join <agents.json> <out.json>...

<folder> has copies of the long run's files: probe.npy, <agent>.pt, games/<agent>/*.json (its stored full games), data/ (cores, system) and roms/. A game that doesn't give its stored
result again stops it."""

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
N = 13
SAME = ("score", "length", "frames", "how", "presses", "shot_steps", "boss_steps", "boss_points", "lost_at_boss")


def play(folder, agent, out):
    sys.path[:0] = [os.path.join(HERE, "..", "..", "2026-12-24-long-run", "src"), os.path.join(HERE, "..", "..", "..", "lib")]
    import torch

    torch.set_num_threads(1)
    from boss import env, jobs, settings
    from hold import stops
    from scoring import game as G
    from scoring import steps

    x, y = G.Field(0x2D8, size=2, signed=True), G.Field(0x2DC, size=2, signed=True)
    last = {}

    class Placed(env.Watched):
        def reset(self, **k):
            self.places = []
            got = super().reset(**k)
            last["env"] = self
            return got

        def look(self):
            m = self.unwrapped.memory(G.SYSTEM_RAM)
            self.places.append([x.read(m), y.read(m)])
            return super().look()

    env.Watched = Placed
    spec = env.Spec.of("gunbird", settings.PROTOCOL, os.path.join(folder, "data"), os.path.join(folder, "roms"))
    mask, shot = env.actions(spec)
    stored = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(folder, "games", agent, "*.json")))]
    kept = []
    for want in [g for g in stored if g["how"] != "no boss"][:N]:
        got = jobs.play({
            "spec": spec, "obs_hwc": (*settings.PROTOCOL["obs_size"], 1), "mask": mask, "shot": shot, "bomb": env.bombs(spec), "snapshot": os.path.join(folder, agent + ".pt"), "snapshot_id": want["snapshot_id"],
            "probe": os.path.join(folder, "probe.npy"), "seed": want["seed"], "how": jobs.SAMPLED, "start": None, "starts": None, "record_dir": None, "player": agent, "form": False, "die": None,
        })
        bad = [k for k in SAME if got[k] != want[k]]
        if bad:
            raise ValueError("%s, seed %d isn't its stored game: %s" % (agent, want["seed"], [(k, got[k], want[k]) for k in bad]))
        e = last["env"]
        t = e.table()
        f = stops.first_fight(t, steps.Credit(0, len(t) - 1, True, True))
        path, here = [], None
        for px, py in e.places[f.begin : f.end]:
            here = [px, py] if 0 <= py <= 272 or here is None else here  # a lost ship is off the screen until the next one comes
            path.append(here)
        kept.append({"seed": want["seed"], "how": got["how"], "shots": "".join(str(int(s)) for s in e.shots[f.begin + 1 : f.end + 1]), "path": path})
        print(agent, want["seed"], got["how"], len(path), "%.0f s" % got["seconds"], flush=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({agent: kept}, f)


def join(out, parts):
    got = {}
    for p in parts:
        with open(p, encoding="utf-8") as f:
            got.update(json.load(f))
    for agent, games in got.items():
        if not agent.endswith("60M"):  # only the 60M agents' places are used
            for g in games:
                g.pop("path")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(got, f, separators=(",", ":"))


if __name__ == "__main__":
    if sys.argv[1] == "--join":
        join(sys.argv[2], sys.argv[3:])
    else:
        play(*sys.argv[1:4])

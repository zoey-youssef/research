"""pictures.py any|loss SET N -> OUT/eye/<set>-<kind>.npz: the game's own pictures at N rows by chance, from play or right before a lost ship; draw.py draws on them."""

import glob
import json
import os
import random
import sys

import numpy as np
import tracing as T
from games import Game
from places import OUT, P

what, name, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
rng = random.Random(7)
G = {p: Game(p) for p in sorted(glob.glob("%s/traces/%s/*.npz" % (OUT, name)))}
where = [(p, int(i)) for p, g in G.items() for i in ([i - 1 for i in g.lost] if what == "loss" else np.flatnonzero(g.steer & ((np.diff(g.at) > 0) | (np.diff(g.eat) > 0))))]
want, shots = {}, []
for p, i in rng.sample(where, min(n, len(where))):
    want.setdefault(p, []).append(i)
ctx = T.make_context()
recordings = {x["id"]: x for x in T.read_json(P["recordings"])} if name == "human" else {}
for p, rows in want.items():
    g, me = G[p], os.path.basename(p)[:-4]
    e = T.env.base(ctx.spec)
    e.reset(seed=0 if recordings else int(me))
    core = e.unwrapped._core
    masks = T.load(core, recordings[me]["folder"]) if recordings else None
    for i in range(max(rows) + 1):
        if recordings:
            core.run_inputs([(m, 1) for m in masks[2 * i : 2 * i + 2]])
        elif i:
            e.step(int(g.ram[i, g.c["action"]]))  # the stored actions, without the policy
        if i in rows:
            if T.R.number(bytes(core.memory(2)), T.R.X) != g.x[i]:
                raise SystemExit("%s: another game at row %d" % (me, i))
            shots.append((p, i, np.array(core.native_frame())))
    e.close()
os.makedirs(OUT + "/eye", exist_ok=True)
np.savez_compressed("%s/eye/%s-%s.npz" % (OUT, name, what), pictures=np.stack([x[2] for x in shots]), where=json.dumps([x[:2] for x in shots]))
print(len(shots), "pictures")

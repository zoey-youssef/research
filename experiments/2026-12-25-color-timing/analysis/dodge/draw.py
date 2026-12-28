"""draw.py [OUT/eye/NAME.npz ...]: sheets of pictures.py's pictures with what was counted drawn in: bullets (yellow ring), enemies (cyan square, health), the box of a hit (white). Needs Pillow."""

import glob
import json
import os
import sys

import numpy as np
from games import Game
from PIL import Image, ImageDraw
from places import BOX, OUT

W, H, K, Z = 224, 320, 5, 2
for f in sys.argv[1:] or sorted(glob.glob(OUT + "/eye/*.npz")):
    z, games = np.load(f), {}
    where = json.loads(str(z["where"]))
    sheet = Image.new("RGB", (K * (W * Z + 8), -(-len(where) // K) * (H * Z + 22)), "black")
    for k, ((p, i), a) in enumerate(zip(where, z["pictures"])):
        if p not in games:
            games[p] = Game(p)
        g, im = games[p], Image.fromarray(a[..., :3])
        im = (im if im.size == (W, H) else im.transpose(Image.ROTATE_90)).resize((W * Z, H * Z), Image.NEAREST)
        q, at = ImageDraw.Draw(im), (k % K * (W * Z + 8), k // K * (H * Z + 22) + 20)
        for x, y in g.bullets(i)[:, 2:4] * Z:
            q.ellipse((x - 14, y - 14, x + 14, y + 14), outline="yellow", width=2)
        for x, y, _, health in g.enemies(i)[:, 2:] * (Z, Z, 1, 1):
            q.rectangle((x - 16, y - 16, x + 16, y + 16), outline="cyan", width=2)
            q.text((x - 14, y - 14), "%d" % health, fill="cyan")
        q.rectangle(tuple(Z * v for v in (g.x[i] + BOX[0], g.y[i] + BOX[2], g.x[i] + BOX[1], g.y[i] + BOX[3])), outline="white", width=2)
        sheet.paste(im, at)
        ImageDraw.Draw(sheet).text((at[0], at[1] - 14), "%d: %s row %d%s" % (k, os.path.basename(p)[:-4][-12:], i, " BOSS" if g.boss[i] else " stage %d" % (g.stage[i] + 1)), fill="white")
    sheet.save(f[:-4] + "-drawn.png")
    print(os.path.basename(f), len(where), "pictures")

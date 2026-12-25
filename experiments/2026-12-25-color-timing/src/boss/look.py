"""What the picture must pass before any training, on the real game (plan.md, "Before any training"; `run.sh --stage look`, on the Mac): the blinking ship, bullets against own shots, and the
same game in both arms. The emulator's sprite list says what is on a picture; no agent sees it."""

from __future__ import annotations

import dataclasses

import numpy as np

from . import env, same, settings

SPRITE = np.dtype([("flip", "i1"), ("prio", "i1"), ("palette", "<i2"), ("x", "<i4"), ("y", "<i4"), ("cols", "<i4"), ("rows", "<i4"), ("xzoom", "<i4"), ("yzoom", "<i4"), ("code", "<i4")])
WIDE, HIGH = 224, 320
BULLETS, BULLET_PALETTE = range(3597, 3618), 32
"""The orange balls (2026-12-24-long-run, `boss.probes`)."""
SHOTS, SHOT_PALETTE = range(4866, 4884), 80
"""The ship's own shots: seen to fly up from it, 10 to 30 pixels a frame, in a game that taps the button (2026-12-25)."""
SHIP, SHIP_PALETTE = range(3690, 3800), 128
"""The ship, banking to either side (3706 to 3778 seen)."""
X, Y, LIVES, PLAYING = 0x2D8, 0x2DC, 0x328, 0x274
BLINK = 150
"""Frames after a ship is lost over which the new one is looked for: it flies in and blinks all that time."""
ALONE = 14
"""Pixels: a bullet or shot counts for its colour only if no other sprite's middle is so near."""


def sprites(e):
    """The list the next picture is drawn from, read between two frames (as 2026-12-24-long-run's probes)."""
    lists = np.frombuffer(e.area("Psikyo sprite lists"), dtype=SPRITE).reshape(2, -1)
    index, ends = (np.frombuffer(e.area("Psikyo sprite list " + n), dtype="<i4") for n in ("index", "ends"))
    k = (int(index[0]) & 1) ^ 1
    return lists[k][: int(ends.reshape(2, -1)[k].max()) + 1].copy()


def middles(s):
    """(across, down) [n, 2] of the sprites' middles on the upright picture."""
    return np.stack([s["y"] + 8 * s["rows"], HIGH - s["x"] - 8 * s["cols"]], 1).astype(float)


def of(s, codes, palette):
    return np.isin(s["code"], codes) & (s["palette"] == palette)


@dataclasses.dataclass
class Frame:
    """One of the game's frames: the picture an agent would get of it, and what was on it."""

    picture: np.ndarray
    ship: tuple
    drawn: bool
    lives: int
    bullets: np.ndarray
    shots: np.ndarray


def film(spec, seed, frames):
    """The frames one by one of a game that moves at random and taps the shot, without bombs."""
    one = dataclasses.replace(spec, protocol=tuple(sorted({**spec.settings, "frameskip": 1}.items())))
    e, shot, bomb = env.base(one), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT)
    can, rng, out = [a for a in np.flatnonzero(env.allowed(spec)) if not bomb[a]], np.random.default_rng(seed), []
    try:
        e.reset(seed=seed)
        for f in range(frames):
            if f % 8 == 0:
                a = int(rng.choice([x for x in can if shot[x] == (f % 16 == 0)]))
            s = sprites(e.unwrapped)
            obs, _, over, cut, _ = e.step(a)
            memory = e.unwrapped.memory(2)
            x, y = (int.from_bytes(memory[k : k + 2], "little", signed=True) for k in (X, Y))
            at = middles(s)
            near = np.hypot(*(at - (x, HIGH - y)).T) < 24

            def alone(mine):
                return np.array([p for p in at[mine] if (np.hypot(*(at - p).T) < ALONE).sum() == 1 and 8 < p[0] < WIDE - 8 and 24 < p[1] < HIGH - 8]).reshape(-1, 2)  # noqa: B023

            out.append(Frame(np.array(obs), (x, HIGH - y), bool((of(s, SHIP, SHIP_PALETTE) & near).any()), memory[LIVES] if memory[PLAYING] == 1 else 0, alone(of(s, BULLETS, BULLET_PALETTE)), alone(of(s, SHOTS, SHOT_PALETTE))))
            if over or cut:
                break
    finally:
        e.close()
    return out


def blinks(films):
    """Every frame of a new ship's blink taken as the moment of a decision: how often none of the pictures that the network sees has the ship. So all four phases come up, in both arms:
    they see the same pictures. Beside it the 200M run's picture, which must fail: four decisions 4 frames apart, each the maximum of its last two frames."""
    out = {"ships": 0, "decisions": [0] * 4, "misses": 0, "decisions_before": 0, "misses_before": 0, "drawn": 0, "contrast": []}
    for frames in films:
        lost = [t for t in range(1, len(frames)) if 0 < frames[t].lives < frames[t - 1].lives and t + BLINK < len(frames)]
        for t0 in lost:
            on = [f.drawn for f in frames[t0 : t0 + BLINK]]
            begin = next((k for k, x in enumerate(on) if x), None)
            if begin is None:
                continue
            out["ships"] += 1
            for t in range(t0 + begin + 6, t0 + BLINK):
                if not all(0 <= f.ship[1] <= HIGH for f in frames[t - 6 : t + 1]) or frames[t].lives != frames[t0].lives:
                    continue
                out["decisions"][(t - t0) % 4] += 1
                out["drawn"] += frames[t].drawn
                out["misses"] += not any(frames[t - k * settings.PIECE].drawn for k in range(settings.PICTURES))
                if t >= t0 + begin + 13:  # its four pictures reach further back
                    out["decisions_before"] += 1
                    out["misses_before"] += not any(frames[t - 4 * k].drawn or frames[t - 4 * k - 1].drawn for k in range(4))
                for back in (2, 4):  # half a blink and a whole one
                    out["contrast"].append((frames[t].drawn != frames[t - back].drawn, crop(frames[t], frames[t].ship), crop(frames[t - back], frames[t - back].ship)))
    pairs = out.pop("contrast")
    diff = lambda want: [float(np.abs(a - b).mean()) for changed, a, b in pairs if changed == want and a.shape == b.shape and a.size]  # noqa: E731
    out["contrast"], out["contrast_same"] = (round(float(np.median(diff(w))), 1) if diff(w) else None for w in (True, False))
    return out


def crop(frame, at):
    h, w, _ = frame.picture.shape
    x, y = int(at[0] * w / WIDE), int(at[1] * h / HIGH)
    return frame.picture[max(0, y - 5) : y + 5, max(0, x - 5) : x + 5].astype(float)


def colours(films, every=3):
    """The colour of every enemy bullet and own shot that lies alone, [n, 3] each: of the 2 x 2 pixels of the agent's picture around its middle the mean, and under "bright ..." the brightest."""
    out = {"bullets": [], "shots": [], "bright bullets": [], "bright shots": []}
    for frames in films:
        for f in frames[::every]:
            h, w, _ = f.picture.shape
            for name in ("bullets", "shots"):
                for x, y in getattr(f, name):
                    c, r = int(round(x * w / WIDE)), int(round(y * h / HIGH))
                    four = f.picture[max(0, r - 1) : r + 1, max(0, c - 1) : c + 1].reshape(-1, 3).astype(float)
                    out[name].append(four.mean(0))
                    out["bright " + name].append(four[np.argmax(four @ GREY)])
    return {k: np.array(v).reshape(-1, 3) for k, v in out.items()}


def against_single(spec, arm, seed, decisions):
    """Every new picture that an arm's training environment gives in a random game, against the game run one frame at a time with the same buttons: (compared, different). Without sticky actions,
    which are drawn per step of the emulator. The harness draws only a piece's last frame in training."""
    plain = dataclasses.replace(spec, protocol=tuple(sorted({**spec.settings, "sticky_prob": 0.0}.items())))
    rng, can, held = np.random.default_rng(seed), np.flatnonzero(env.allowed(spec)), settings.ARMS[arm].held
    e, seen, buttons = env.make_training(plain, arm), {}, {}
    try:
        obs, _ = e.reset(seed=seed)
        start = e.frame
        seen[start] = np.array(np.split(obs, held, axis=-1)[-1])
        for _ in range(decisions):
            a, was = int(rng.choice(can)), e.frame
            obs, _, over, cut, _ = e.step(a)
            if over or cut:
                break
            for k, picture in enumerate(np.split(np.array(obs), held, axis=-1), 1):
                seen[was + k * settings.PIECE] = picture
            buttons.update({f: a for f in range(was, e.frame)})
    finally:
        e.env.close()
    single = env.base(dataclasses.replace(plain, protocol=tuple(sorted({**plain.settings, "frameskip": 1}.items()))))
    compared = different = 0
    try:
        obs, info = single.reset(seed=seed)
        while (frame := int(info["episode_frame"])) < max(seen):
            if frame in seen:
                compared, different = compared + 1, different + (not np.array_equal(obs, seen[frame]))
            obs, _, _, _, info = single.step(buttons.get(frame, 0))
    finally:
        single.close()
    return compared, different


GREY = np.array([0.299, 0.587, 0.114])


def apart(a, b):
    """{"apart", "spreads": the two standard deviations added, "ratio"} along the line between the means of [n, C]."""
    line = a.mean(0) - b.mean(0)
    far = float(np.linalg.norm(line))
    line = line / max(far, 1e-9)
    spread = float((a @ line).std() + (b @ line).std())
    return {"apart": round(far, 1), "spreads": round(spread, 1), "ratio": round(far / max(spread, 1e-9), 2)}


def run(spec, *, films=8, frames=3000, games=6, log=print):
    """{"passed", "why", the numbers}. One emulator at a time: a process can load only one."""
    why, shot = [], [film(spec, 100 + k, frames) for k in range(films)]
    blink = blinks(shot)
    log("the blinking ship: %s" % blink)
    if min(blink["decisions"]) < 100 or blink["ships"] < 5:
        why.append("too few blinks to say anything")
    if blink["misses"]:
        why.append("%d decisions without the ship in any picture" % blink["misses"])
    if not blink["misses_before"]:
        why.append("the 200M run's picture passes too, so this check can't see the fault")
    if not blink["contrast"] or not blink["contrast_same"] or blink["contrast"] < 2 * blink["contrast_same"]:
        why.append("the sprite list and the pictures don't agree on when the ship is there")
    c, colour = colours(shot), {}
    for kind in ("", "bright "):
        x, y = c[kind + "bullets"], c[kind + "shots"]
        if min(len(x), len(y)) < 100:
            why.append("too few bullets or shots: %d, %d" % (len(x), len(y)))
            break
        colour[kind.strip() or "mean"] = {"n": [len(x), len(y)], "bullets": x.mean(0).round().tolist(), "shots": y.mean(0).round().tolist(), "colour": apart(x, y), "grey": apart((x @ GREY)[:, None], (y @ GREY)[:, None])}
        if apart(x, y)["ratio"] <= 1:
            why.append("bullets and shots lie too near each other")
    log("bullets and own shots: %s" % colour)
    both = same.play(spec, range(games), 4000)
    log("the same buttons in both arms: %s" % {**both, "differences": both["differences"][:5]})
    planted = same.play(spec, [0], 400, wrong_at=30)
    single = [against_single(spec, arm, 50 + k, 1500 // settings.ARMS[arm].held) for arm in settings.ARMS for k in range(2)]
    log("the training environments' pictures against the game's own frames, (compared, different): %s" % single)
    if any(bad or n < 500 for n, bad in single):
        why.append("the training's pictures aren't the game's: %s" % single)
    if both["differences"] or not both["ended"] or not both["paid"]:
        why.append("the arms differ, or no game ended or paid: %s" % both["differences"][:3])
    if not planted["differences"]:
        why.append("another button in one arm isn't noticed")
    return {"passed": not why, "why": why, "blink": blink, "colours": colour, "same": {**both, "differences": len(both["differences"])}, "against_single": {"compared": sum(n for n, _ in single), "different": sum(b for _, b in single)}}

"""A person's recordings as training data for a policy of `gthrl.policy`: what an exported demo
set holds (`export_demos.py` writes it, README.md, "Demonstrations"), the rules that make its
labels, and its reader. Torch-free.

The observations are the harness's own shards (`gtharness.shards`), at the training
environment's settings. Everything else is here: a recording's frames become agent steps
(`step_actions`), its RAM becomes one-credit episodes as the environment would play them
(`find_episodes`, `label_steps`) and the points training can start from (`start_frames`).
RAM is used for labels and metadata only: `Demo.observations` and `Demo.stacked` give frames.
"""

from __future__ import annotations

import bisect
import dataclasses
import hashlib
import json
from pathlib import Path

import numpy as np

FORMAT_VERSION = 1
MANIFEST = "manifest.json"

LABELS = (
    "episode_frame",  # int64: the recording's frame the observation shows (1-based), as the shard's
    "action",         # int16: the flat action (`step_actions`); -1 where not `valid`
    "valid",          # bool: a step to learn from: in an episode, whole, only action buttons held
    "in_episode",     # bool: the environment would be playing here (valid or not)
    "start",          # bool: a frame stack or LSTM state starts afresh at this observation
    "episode",        # int32: index into the manifest's episodes, -1 outside
    "terminated",     # bool: the episode ends on this step
    "covers",         # int32: frames until the next observation of the episode (`step_rewards`)
    "scene",          # bool: not in play (`playing` is off: the scenes between stages)
    "reward",         # float32: the game's own reward over the frames it covers
    "reward_terms",   # int64 [n, terms]: its unweighted terms (manifest "reward_terms")
    "firing",         # bool: shot held on any of the step's frames (what `action` re-times)
    "varies",         # bool [n, 3]: direction, shot, bomb change inside the step
    "window",         # uint8 [n, frameskip, 2]: each frame's direction and button slots
    "ram",            # int64 [n, V]: labels only, never a policy's input (manifest "ram_names")
)


@dataclasses.dataclass(frozen=True)
class DemoGame:
    """What a game needs beyond its ``game.toml``. Offsets are into the core's system RAM.

    Args:
        characters: the names by the value of byte ``character``.
        character: the offset of the character byte, or None for a game without a choice.
        character_check: a second byte's offset and its value per character, which must agree.
        boss: the offset of a byte that is non-zero from the boss's entrance until the next stage.
        start_delay: frames from the game's first `playing` frame until the ship answers the
            stick, as the reset script waits.
        continue_delay: the same from the frame ``lives`` comes back, as ``episode.continue`` waits.
        ship_y: the ``y`` range in which the ship is in play, or None without a ``y`` variable.
    """

    characters: tuple
    character: int | None
    character_check: tuple | None
    boss: int | None
    start_delay: int
    continue_delay: int
    ship_y: tuple | None


GAMES = {
    # Found in Zoey's 18 recordings (6 games, all five characters): both character bytes are
    # constant through each game, its continues included, and agree with the select screens.
    # 0x27d goes to 255 as the dialogue before a boss opens and back to 0 as the next stage
    # starts, once in each of loop 1's first five stages. In the sixth it never rises, so that boss
    # is missing from a demo set's events and start points; in the seventh it rises twice, once
    # per boss. The delays are games/gunbird/game.toml's: its reset ends 90 frames after
    # `playing` rises, its continue 97 after `lives` does.
    "gunbird": DemoGame(
        characters=("Ash", "Marion", "Valnus", "Yuan-Nang", "Tetsu"),
        character=0x3E50,
        character_check=(0x32A, (4, 0, 2, 1, 3)),
        boss=0x27D,
        start_delay=90,
        continue_delay=97,
        ship_y=(32, 272),
    ),
}


# --- Actions -------------------------------------------------------------------------------


def step_actions(direction, buttons, before, starts, *, shot_bit, bomb_bit):
    """One action per agent step from the frames a person played it with.

    Args:
        direction, buttons: ``[n, frameskip]``, each frame's direction (0-8) and held slots.
        before: ``[n]``, the slots held on the frame before each step.
        starts: bool ``[n]``: the step follows no other, so no action was held before it.

    The environment holds one action for the whole step, so a change inside it needs a rule:

    - direction: the one held for most of the frames, the latest among equals;
    - bomb: held on any frame (a press is rare and must not be lost);
    - shot: a press inside the step is a *fresh* press, and the game fires on fresh presses. So a
      step with a new press shoots if the previous action didn't hold the shot, and lets go
      if it did, so the next one is fresh again. A step without one holds the shot when at
      least half its frames do.

    Autofire (2 frames on, 2 off) is why: at frameskip 4 "the first frame" or "most frames"
    gives whatever the phase is, and "any frame" a button held for ever, which fires once.

    Returns ``(direction [n], buttons [n], varies [n, 3])``.
    """
    direction, buttons = np.asarray(direction), np.asarray(buttons)
    n, k = direction.shape
    shot, bomb = buttons >> shot_bit & 1, buttons >> bomb_bit & 1
    counts = (direction[:, :, None] == direction[:, None, :]).sum(2)  # each frame's direction's
    latest = k - 1 - np.argmax((counts == counts.max(1, keepdims=True))[:, ::-1], axis=1)
    out_direction = direction[np.arange(n), latest]
    previous = np.concatenate([(np.asarray(before) >> shot_bit & 1)[:, None], shot[:, :-1]], axis=1)
    fresh = ((shot == 1) & (previous == 0)).any(1)
    most = 2 * shot.sum(1) >= k
    out_shot = np.zeros(n, dtype=np.int64)
    held = 0
    for i in range(n):
        if starts[i]:
            held = 0
        held = (1 - held) if fresh[i] else int(most[i])
        out_shot[i] = held
    varies = np.stack([(x != x[:, :1]).any(1) for x in (direction, shot, bomb)], axis=1)
    return out_direction, out_shot << shot_bit | bomb.max(1).astype(np.int64) << bomb_bit, varies


# --- Episodes and steps --------------------------------------------------------------------


class Timeline:
    """The per-frame RAM of one sitting: recordings that join (each starts with the RAM the one
    before it ended with). Frames are counted from 1 over all of them, as `info` counts; ``ram``
    has a row per frame."""

    def __init__(self, names, parts):
        """``parts``: ``[(recording, int64 [frames, len(names)])]`` in order."""
        self.names = list(names)
        self.recordings = [name for name, _ in parts]
        self.offsets = [0, *np.cumsum([len(ram) for _, ram in parts]).tolist()]
        self.ram = np.concatenate([ram for _, ram in parts])

    def __len__(self):
        return len(self.ram)

    def column(self, name, default=None):
        if name not in self.names and default is not None:
            return np.full(len(self.ram), default, dtype=np.int64)
        return self.ram[:, self.names.index(name)]

    def locate(self, frame):
        """``(recording, its own frame)`` of a frame of the sitting."""
        i = bisect.bisect_left(self.offsets, frame) - 1
        return self.recordings[i], int(frame - self.offsets[i])


@dataclasses.dataclass
class Episode:
    """One credit, as the environment plays it: observations from frame ``first``, until the
    frame ``end`` on which the game's ``terminate`` first holds (None: the recording stops first)."""

    game: int
    credit: int
    first: int
    end: int | None
    last: int
    """The last frame of it there is: ``end``, or the sitting's last."""


def find_episodes(timeline, game):
    """``(episodes, events)`` of a sitting. A game runs from the first frame in play (`playing`,
    with ships) to the mode after its end (`cleared`); a credit ends where ``lives`` reaches 0
    or the game is cleared, and the next starts as ``lives`` comes back."""
    playing = timeline.column("playing", 1)
    lives, cleared = timeline.column("lives"), timeline.column("cleared", 0)
    stage, score = timeline.column("stage"), timeline.column("score")
    boss = timeline.column("boss", 0)
    episodes, events = [], []
    games, credit, current = 0, 0, None
    in_game = False

    def event(kind, i):
        events.append({"kind": kind, "frame": i + 1, "game": games - 1, "credit": credit, "stage": int(stage[i]), "lives": int(lives[i]), "score": int(score[i])})

    for i in range(len(timeline)):
        up = lives[i] > 0
        if not in_game:
            if playing[i] == 1 and up and not cleared[i]:
                in_game, credit = True, 1
                games += 1
                event("game_start", i)
                # A sitting that starts in the middle of a game has no select screen to wait for.
                first = i + 1 + (game.start_delay if i else 0)
                current = Episode(games - 1, credit, first, None, len(timeline))
            continue
        if stage[i] > stage[i - 1]:
            event("stage_clear", i)
        if boss[i] and not boss[i - 1]:
            event("boss", i)
        if current is not None:
            if up and not cleared[i]:
                if lives[i] < lives[i - 1]:
                    event("life_lost", i)
                continue
            event("cleared" if up else "game_over", i)
            current.end = current.last = i + 1
            episodes.append(current)
            current = None
        elif up and not cleared[i]:
            credit += 1
            event("continue", i)
            current = Episode(games - 1, credit, i + 1 + game.continue_delay, None, len(timeline))
        if cleared[i]:
            in_game = False
            event("game_end", i)
    if current is not None:
        episodes.append(current)
    return [e for e in episodes if e.first < e.last], events


def episode_of(observations, episodes):
    """int32 per observation (a frame of the sitting): the index of its episode, or -1."""
    out = np.full(len(observations), -1, dtype=np.int32)
    for index, e in episodes:
        out[(observations >= e.first) & (observations < e.last)] = index
    return out


def step_rewards(timeline, observations, episodes, *, frameskip, reward):
    """What happens between each observation of a sitting and the episode's next one:
    ``{"covers", "terminated", "reward_terms", "reward"}``.

    Usually that is one step of ``frameskip`` frames. It is longer where the shard lacks the
    observations between: a sample is dropped when the next frame holds coin or start (Start
    skips the scenes after a boss, just as ``stage`` goes up), and the frames left over at a
    recording's end join the next one's first. The rewards there belong to the step before, so
    an episode's rewards sum to what its RAM says. The frames are taken ``frameskip`` at a
    time, as the environment would.
    """
    n, terms = len(observations), list(reward.weights)
    covers = np.zeros(n, dtype=np.int32)
    terminated = np.zeros(n, dtype=bool)
    counts = np.zeros((n, len(terms)), dtype=np.int64)
    episode = episode_of(observations, episodes)
    rows = [dict(zip(timeline.names, row)) for row in timeline.ram.tolist()]
    for index, e in episodes:
        mine = np.flatnonzero(episode == index)
        for j, i in enumerate(mine):
            begin = int(observations[i])
            # The last step runs whole, past the frame the episode ends on, as a step does.
            stop = int(observations[mine[j + 1]]) if j + 1 < len(mine) else min(max(begin + frameskip, e.last), len(timeline))
            covers[i] = stop - begin
            for f in range(begin, stop, frameskip):
                step = reward.terms(rows[f - 1], rows[min(f + frameskip, stop) - 1])
                counts[i] += [step.get(t, 0) for t in terms]
        if e.end is not None and len(mine):
            terminated[mine[-1]] = True
    weights = np.array([reward.weights[t] for t in terms])
    return {"covers": covers, "terminated": terminated, "reward_terms": counts, "reward": (counts @ weights).astype(np.float32)}


def check_rewards(rewards, terms, episode, observations, timeline, episodes, events):
    """Raises unless each episode's reward terms sum to what its RAM says happened after its
    first observation: the points, the stages cleared and the ships lost."""
    score = timeline.column("score")
    for index, e in episodes:
        mine = np.flatnonzero(episode == index)
        if not len(mine):
            continue
        begin, stop = observations[mine[0]], observations[mine[-1]] + rewards["covers"][mine[-1]]
        inside = [v["kind"] for v in events if v["game"] == e.game and v["credit"] == e.credit and v["frame"] > begin]
        truth = {"score": score[stop - 1] - score[begin - 1], "stage_clear": inside.count("stage_clear"), "life_loss": inside.count("life_lost") + inside.count("game_over")}
        for i, term in enumerate(terms):
            got = int(rewards["reward_terms"][mine, i].sum())
            if got != truth[term]:
                raise ValueError("episode %d: %s sums to %d over its steps, %d in RAM" % (index, term, got, truth[term]))


def label_steps(episode_frame, frame_direction, frame_buttons, frame_labelled, ram, episode, *, frameskip, config):
    """The other per-step labels (`LABELS`) of one recording's shard.

    Args:
        episode_frame: the shard's: each observation's frame, multiples of ``frameskip``.
        frame_direction, frame_buttons, frame_labelled: the shard's per-frame arrays.
        ram: ``(names, int64 [frames, V])``, the recording's per-frame RAM.
        episode: each observation's episode (`episode_of`).
    """
    names, values = ram
    obs = np.asarray(episode_frame).astype(np.int64)
    n, frames = len(obs), len(frame_direction)
    if (obs % frameskip).any():
        raise ValueError("observations aren't every %d frames" % frameskip)
    whole = obs + frameskip <= frames
    # Frame f is row f - 1, so the step after observation f is rows f to f + frameskip - 1.
    rows = np.minimum(obs[:, None] + np.arange(frameskip), frames - 1)
    direction, buttons = np.asarray(frame_direction)[rows], np.asarray(frame_buttons)[rows]
    in_episode = episode >= 0
    valid = in_episode & whole & np.asarray(frame_labelled)[rows].all(1)
    follows = np.zeros(n, dtype=bool)
    follows[1:] = (np.diff(obs) == frameskip) & (episode[1:] == episode[:-1])
    start = in_episode & ~follows

    shot_bit, bomb_bit = config.slots.index("shot"), config.slots.index("bomb")
    before = np.asarray(frame_buttons)[np.maximum(obs - 1, 0)]
    # An invalid step was no action of hers, so the next one has none held before it.
    fresh = start | ~np.concatenate([[False], valid[:-1]])
    d, b, varies = step_actions(direction, buttons, before, fresh, shot_bit=shot_bit, bomb_bit=bomb_bit)
    action = np.array([config.encode(int(x), int(y)) for x, y in zip(d, b)], dtype=np.int16).reshape(n)
    action[~valid] = -1
    return {
        "episode_frame": obs,
        "action": action,
        "valid": valid,
        "in_episode": in_episode,
        "start": start,
        "episode": episode,
        "scene": values[obs - 1][:, names.index("playing")] != 1 if "playing" in names else np.zeros(n, dtype=bool),
        "firing": (buttons >> shot_bit & 1).any(1),
        "varies": varies,
        "window": np.stack([direction, buttons], axis=2).astype(np.uint8),
        "ram": values[obs - 1],
    }


# --- Start points --------------------------------------------------------------------------


def start_frames(timeline, episodes, events, game, *, frameskip, every, boss_lead):
    """The frames to cut start points at: ``{frame: [kinds]}`` over the sitting, where the kinds
    are ``stage_start`` (the first frame in play of each stage), ``interval`` (every ``every``
    frames of each episode) and ``pre_boss`` (``boss_lead`` frames before each boss enters).

    Each moves to the nearest later (``pre_boss``: earlier) frame that ends an agent step of its
    recording, in an episode, with the ship in play. One with none within ``every`` frames
    (``pre_boss``: ``boss_lead``) is left out, and returned in the second value.
    """
    good = np.zeros(len(timeline) + 1, dtype=bool)
    for e in episodes:
        good[e.first : e.last] = True
    ok = (timeline.column("playing", 1) == 1) & (timeline.column("lives") > 0)
    if game.ship_y is not None:
        y = timeline.column("y")
        ok &= (y >= game.ship_y[0]) & (y <= game.ship_y[1])
    good[1:] &= ok
    for begin, stop in zip(timeline.offsets, timeline.offsets[1:]):
        local = np.arange(1, stop - begin + 1)
        good[begin + 1 : stop + 1] &= local % frameskip == 0
    frames = np.flatnonzero(good)

    wanted = []
    for e in episodes:
        if e.credit == 1:
            wanted.append(("stage_start", e.first))
        wanted += [("interval", f) for f in range(e.first, e.last, every)]
    for event in events:
        if event["kind"] == "stage_clear":
            wanted.append(("stage_start", event["frame"]))
        elif event["kind"] == "boss":
            wanted.append(("pre_boss", event["frame"] - boss_lead))
    found, missing = {}, []
    for kind, frame in wanted:
        if kind == "pre_boss":
            i = np.searchsorted(frames, frame, side="right") - 1
            near = i >= 0 and frame - frames[i] <= boss_lead
        else:
            i = np.searchsorted(frames, frame)
            near = i < len(frames) and frames[i] - frame <= every
        if not near:
            missing.append({"kind": kind, "frame": int(frame)})
        elif kind not in found.setdefault(int(frames[i]), []):
            found[int(frames[i])].append(kind)
    return dict(sorted(found.items())), missing


# --- Reading -------------------------------------------------------------------------------


def stack_indices(start, steps, k):
    """``[len(steps), k]`` sample indices, oldest first: each step's last ``k`` observations,
    with the first one repeated before a ``start``, as `gthrl.ppo.FrameStack` fills them."""
    steps = np.asarray(steps, dtype=np.int64)
    begins = np.flatnonzero(start)
    first = begins[np.searchsorted(begins, steps, side="right") - 1]
    return np.maximum(steps[:, None] - np.arange(k - 1, -1, -1), first[:, None])


class Demo:
    """One recording of a `DemoSet`: its labels (``demo["action"]``, ... : `LABELS`, one row per
    sample of its shard) and its observations. Frames decode a chunk at a time."""

    def __init__(self, root, entry):
        from gtharness.shards import Shard

        self.entry = entry
        self._shard = Shard(Path(root) / entry["shard"])
        with np.load(Path(root) / entry["labels"], allow_pickle=False) as z:
            self._labels = {k: z[k] for k in LABELS}
        if any(len(v) != len(self._shard) for v in self._labels.values()):
            raise ValueError("%s: the labels and the shard have different lengths" % entry["id"])

    def __getitem__(self, name):
        return self._labels[name]

    def __len__(self):
        return len(self._shard)

    def steps(self, *, scenes):
        """The samples to learn from. ``scenes``: whether to keep those of the scenes between
        stages, where the environment plays on but her presses do nothing."""
        return np.flatnonzero(self["valid"] if scenes else self["valid"] & ~self["scene"])

    def runs(self):
        """``[(begin, stop)]``: the unbroken stretches of episodes, for a recurrent policy. Mask
        the loss with ``valid`` (and ``scene``, as `steps` does): a run keeps the few steps whose
        buttons were no action."""
        begins = np.flatnonzero(self["start"])
        inside = self["in_episode"]
        out = []
        for i, begin in enumerate(begins):
            limit = begins[i + 1] if i + 1 < len(begins) else len(self)
            gaps = np.flatnonzero(~inside[begin:limit])
            out.append((int(begin), int(begin + gaps[0]) if len(gaps) else int(limit)))
        return out

    def observations(self, samples):
        """``uint8 [n, H, W, C]``, as the environment returns them."""
        samples = np.asarray(samples, dtype=np.int64)
        out = np.empty((len(samples), *self._shard.obs_shape), dtype=np.uint8)
        chunk = samples // int(self._shard.meta["chunk_samples"])
        for c in np.unique(chunk):
            at = np.flatnonzero(chunk == c)
            out[at] = self._shard.frames(int(c))[samples[at] - self._shard.chunk_range(int(c)).start]
        return out

    def stacked(self, samples, frame_stack):
        """``uint8 [n, frame_stack * C, H, W]``: what the trainer feeds the encoder."""
        index = stack_indices(self["start"], samples, frame_stack)
        unique, back = np.unique(index, return_inverse=True)
        x = self.observations(unique)[back.reshape(index.shape)]  # [n, k, H, W, C]
        n, k, h, w, c = x.shape
        return np.ascontiguousarray(x.transpose(0, 1, 4, 2, 3).reshape(n, k * c, h, w))

    def close(self):
        self._shard.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class DemoSet:
    """An exported set (`export_demos.py`'s ``--out``)."""

    def __init__(self, root):
        self.root = Path(root)
        self.manifest = json.loads((self.root / MANIFEST).read_text(encoding="utf-8"))
        if self.manifest["format_version"] != FORMAT_VERSION:
            raise ValueError("%s: format %r, this reader knows %d" % (root, self.manifest["format_version"], FORMAT_VERSION))

    def recordings(self, characters=None):
        """The exported recordings' manifest entries that hold a game of one of ``characters``."""
        return [r for r in self.manifest["recordings"] if r["exported"] and (characters is None or set(characters) & set(r["characters"]))]

    def open(self, entry):
        return Demo(self.root, entry)

    def batches(self, batch_size, *, frame_stack, rng, recordings_in_memory, scenes, characters=None):
        """One pass over the valid steps in random order: ``{"obs": uint8 [n, frame_stack * C,
        H, W], "action": int64 [n]}``. Recordings are visited in random order and shuffled
        ``recordings_in_memory`` at a time (a five-minute one is 80 MB decoded at 112x160 grey).
        ``scenes`` is `Demo.steps`'s."""
        of = {e["index"]: e["character"] for e in self.manifest["episodes"]}
        entries = self.recordings(characters)
        order = rng.permutation(len(entries))
        for i in range(0, len(order), recordings_in_memory):
            obs, index, action, base = [], [], [], 0
            for j in order[i : i + recordings_in_memory]:
                with self.open(entries[j]) as demo:
                    steps = demo.steps(scenes=scenes)
                    if characters is not None:
                        steps = steps[[of[e] in characters for e in demo["episode"][steps]]]
                    obs.append(demo.observations(np.arange(len(demo))))
                    index.append(stack_indices(demo["start"], steps, frame_stack) + base)
                    action.append(demo["action"][steps].astype(np.int64))
                    base += len(demo)
            obs, index, action = np.concatenate(obs), np.concatenate(index), np.concatenate(action)
            perm = rng.permutation(len(action))
            for b in range(0, len(perm), batch_size):
                x = obs[index[perm[b : b + batch_size]]]
                n, k, h, w, c = x.shape
                yield {"obs": np.ascontiguousarray(x.transpose(0, 1, 4, 2, 3).reshape(n, k * c, h, w)), "action": action[perm[b : b + batch_size]]}

    def start_points(self, *, safe_only, kinds=None, characters=None, stages=None):
        """The manifest's start points, filtered. ``safe_only``: leave out those where the ship
        is lost during the environment's longest no-op start."""
        return [
            s
            for s in self.manifest["start_points"]
            if (s["survives_noops"] or not safe_only)
            and (kinds is None or set(kinds) & set(s["kinds"]))
            and (characters is None or s["character"] in characters)
            and (stages is None or s["stage"] in stages)
        ]

    def state(self, point):
        """A start point's savestate: ``env.reset(options={"state": demos.state(point)})``."""
        import zstandard

        state = zstandard.ZstdDecompressor().decompress((self.root / point["file"]).read_bytes())
        if hashlib.sha256(state).hexdigest() != point["sha256"]:
            raise ValueError("%s doesn't match its SHA-256" % point["file"])
        return state

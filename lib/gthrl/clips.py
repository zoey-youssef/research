"""Clips: a recording (``.gthrec``, the harness's docs/recording-format.md) rendered to an
H.264 MP4, so a clip is exactly the recorded game.

The recording is replayed by the harness's `Replayer` (its checks catch a desync), and every
``step``-th emulated frame of the last ``last_seconds`` is taken at the core's own size, then
cropped and turned upright as the game's ``game.toml`` says (``crop``, ``orientation``), as
the observations are, but at full resolution. imageio-ffmpeg's ffmpeg binary (pinned in
gthrun's requirements) encodes it. Nothing here names a game.

Clips show ROM output: keep them under ``runs/``, never in git.
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from gtharness import _native
from gtharness.env import core_library, find_content
from gtharness.record import Replayer


def upright(frame, crop, orientation):
    """The core's frame (RGB8 ``[H, W, 3]``) cropped (``[x, y, width, height]`` in core
    pixels, or None) and then rotated ``orientation`` degrees clockwise (docs/games.md in the
    harness)."""
    if crop is not None:
        x, y, w, h = crop
        frame = frame[y : y + h, x : x + w]
    if orientation % 90:
        raise ValueError("orientation %r is not a multiple of 90 degrees" % orientation)
    return np.ascontiguousarray(np.rot90(frame, k=-(orientation // 90) % 4))


def _even(frame):
    """Pads to even height and width with black: H.264's 4:2:0 needs even sizes."""
    h, w, _ = frame.shape
    if h % 2 == 0 and w % 2 == 0:
        return frame
    return np.pad(frame, ((0, h % 2), (0, w % 2), (0, 0)))


def write_clip(recording, out_path, *, core_path, content_path, system_dir, fps, last_seconds, crf):
    """Renders ``recording``'s last ``last_seconds`` to ``out_path`` (H.264, yuv420p).

    Args:
        recording: the ``.gthrec`` directory.
        core_path, content_path, system_dir: the core, the content (None for a core without
            any) and the BIOS directory, as the recording was made with (`write_game_clip`
            finds them from a data directory).
        fps: the clip's target frame rate; it takes every ``round(core fps / fps)``-th frame,
            so its real rate is the core's divided by that whole step.
        last_seconds: how much of the game's end to keep (the whole game if shorter).
        crf: x264's constant rate factor (lower is larger and sharper; 23 is x264's default).

    Returns {"path", "frames" (in the clip), "fps" (its real rate), "width", "height",
    "start_frame", "end_frame" (the emulated frames shown, 1-based)}.
    """
    replayer = Replayer(recording, core_path, content_path, system_dir, 2, 2, None, 0, "area")
    try:
        meta = tomllib.loads(replayer.meta_toml)
        core_fps = float(meta["fps"])
        step = max(1, round(core_fps / fps))
        total = replayer.frames
        count = min(total, round(last_seconds * core_fps)) // step
        if count < 1:
            raise ValueError("%s: %d frames, under one clip frame" % (recording, total))
        frames = range(total - (count - 1) * step, total + 1, step)
        game = replayer.game
        crop, orientation = game.crop, game.orientation
        replayer.run_to(frames[0])
        first = _even(upright(replayer.native_frame(), crop, orientation))
        h, w, _ = first.shape
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_path.with_name(out_path.name + ".tmp.mp4")
        writer = imageio_ffmpeg.write_frames(
            str(tmp),
            (w, h),
            fps=core_fps / step,
            codec="libx264",
            pix_fmt_in="rgb24",
            pix_fmt_out="yuv420p",
            quality=None,
            macro_block_size=1,
            ffmpeg_log_level="error",
            output_params=["-crf", str(crf), "-preset", "medium", "-movflags", "+faststart"],
        )
        try:
            writer.send(None)
            try:
                writer.send(first)
                for f in frames[1:]:
                    replayer.run_to(f)
                    writer.send(_even(upright(replayer.native_frame(), crop, orientation)))
            finally:
                writer.close()
            os.replace(tmp, out_path)
        except BaseException:
            # No half-written clip left behind.
            tmp.unlink(missing_ok=True)
            raise
    finally:
        replayer.close()
    return {"path": str(out_path), "frames": count, "fps": core_fps / step, "width": w, "height": h, "start_frame": frames[0], "end_frame": frames[-1]}


def write_game_clip(recording, out_path, *, data_dir, rom_dir, fps, last_seconds, crf):
    """`write_clip` with the core, content and BIOS found as `RetroEnv.from_game` finds them:
    the core in ``data_dir/cores``, the BIOS in ``data_dir/system`` and the content by its
    SHA-1 under ``rom_dir``, from the recording's own ``game.toml`` and game id. As the
    harness's ``gtharness.dump.open_replay`` does, a recording without content (its meta.toml
    has none) needs none, and one without a game id goes by its directory's name; unlike it,
    no dump-only core options are set, so a clip shows the recorded frames."""
    recording = Path(recording)
    meta = tomllib.loads((recording / _native.META_TOML).read_text(encoding="utf-8"))
    config = _native.GameConfig.load(recording / _native.GAME_TOML)
    content = find_content(config, meta.get("game_id", recording.name), rom_dir) if "content" in meta else None
    return write_clip(
        recording,
        out_path,
        core_path=core_library(data_dir, config.core),
        content_path=content,
        system_dir=Path(data_dir) / "system",
        fps=fps,
        last_seconds=last_seconds,
        crf=crf,
    )

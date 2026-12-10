"""Clips (`gthrl.clips`): a test-core recording rendered to H.264 and read back. The test
core's background green is the low byte of the frame number (the harness's docs/libretro.md,
"Test core"), so the decoded frames say which emulated frames the clip shows."""

import os
import shutil
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import pytest
from gtharness import _native
from gtharness.record import Record

import rl_support
from gthrl import clips
from gthrl.clips import upright, write_clip, write_game_clip

FRAMES = 150
BACKGROUND = (200, 300)
"""A pixel (row, column) of the background, clear of the button strip and the square."""


@pytest.fixture
def recording(testcore, tmp_path):
    record = Record(directory=tmp_path / "rec", recorder="scripted", player="gthrl test", license="CC0-1.0", checks_every=30)
    env = rl_support.rewarded_env(testcore, max_episode_frames=FRAMES, record=record)
    try:
        env.reset(seed=3)
        rng = np.random.default_rng(0)
        while True:
            # Shot with a direction now and then: the square moves, the strip lights up.
            action = int(rng.choice([rl_support.SHOT, rl_support.SHOT + 16 * 3, rl_support.SHOT + 16 * 6]))
            if any(env.step(action)[2:4]):
                break
    finally:
        env.close()
    (path,) = env.recordings
    return path


def replayer(testcore, recording, size=(2, 2), crop=None, rotate=0):
    return _native.Replayer(recording, testcore, None, Path(testcore).parent, *size, crop, rotate, "area")


def read(path):
    gen = imageio_ffmpeg.read_frames(str(path))
    meta = next(gen)
    w, h = meta["size"]
    frames = [np.frombuffer(f, np.uint8).reshape(h, w, 3) for f in gen]
    return meta, frames


def test_clip_round_trip(testcore, recording, tmp_path):
    out = tmp_path / "clips" / "game.mp4"
    info = write_clip(recording, out, core_path=testcore, content_path=None, system_dir=Path(testcore).parent, fps=30, last_seconds=1.0, crf=18)
    r = replayer(testcore, recording)
    try:
        total = r.frames
        r.run_to(total)
        last = r.native_frame()
    finally:
        r.close()
    assert info["frames"] == 30 and info["fps"] == 30.0 and (info["width"], info["height"]) == (320, 240)
    assert info["end_frame"] == total and info["start_frame"] == total - 29 * 2
    meta, frames = read(out)
    assert meta["size"] == (320, 240) and meta["fps"] == pytest.approx(30.0)
    assert len(frames) == 30 and imageio_ffmpeg.count_frames_and_secs(str(out))[0] == 30
    assert not list(out.parent.glob("*.tmp.mp4"))
    # Every 2nd emulated frame, ending on the game's last.
    green = np.array([int(f[BACKGROUND][1]) for f in frames])
    # (yuv420p moves the decoded green by a level or two: the span over 29 steps tells a
    # step of 2 from 1 or 3.)
    assert abs(int(np.sum(np.diff(green) % 256)) - 29 * 2) <= 4
    assert abs(int(green[-1]) - int(last[BACKGROUND][1])) <= 3
    assert np.abs(frames[-1].astype(int) - last.astype(int)).mean() < 2


def test_a_short_game_is_clipped_whole(testcore, recording, tmp_path):
    info = write_clip(recording, tmp_path / "all.mp4", core_path=testcore, content_path=None, system_dir=Path(testcore).parent, fps=20, last_seconds=90, crf=23)
    r = replayer(testcore, recording)
    total = r.frames
    r.close()
    assert info["frames"] == total // 3 and info["fps"] == 20.0 and info["end_frame"] == total
    assert len(read(tmp_path / "all.mp4")[1]) == total // 3


def test_game_clip_finds_the_core_in_a_data_dir(testcore, recording, tmp_path):
    """`write_game_clip` finds the core as `RetroEnv.from_game` does (``data_dir/cores``), and
    a content-less recording needs no ROM directory: the same clip as `write_clip`'s."""
    data = tmp_path / "data"
    (data / "cores").mkdir(parents=True)
    (data / "system").mkdir()
    # A hard link, or a copy where there's none (a symlink needs admin on Windows).
    core = data / "cores" / ("gth_testcore_libretro" + Path(testcore).suffix)
    try:
        os.link(testcore, core)
    except OSError:
        shutil.copy2(testcore, core)
    kw = dict(fps=30, last_seconds=1.0, crf=18)
    via_data = write_game_clip(recording, tmp_path / "a.mp4", data_dir=data, rom_dir=tmp_path / "no-roms", **kw)
    direct = write_clip(recording, tmp_path / "b.mp4", core_path=testcore, content_path=None, system_dir=Path(testcore).parent, **kw)
    assert {k: v for k, v in via_data.items() if k != "path"} == {k: v for k, v in direct.items() if k != "path"}
    a, b = read(via_data["path"])[1], read(direct["path"])[1]
    assert len(a) == len(b) == direct["frames"] and all(np.array_equal(x, y) for x, y in zip(a, b))


def test_a_failed_clip_leaves_no_file(testcore, recording, tmp_path, monkeypatch):
    """A clip that fails after its first frames are encoded (a replay error, say) leaves
    neither the clip nor its temporary file."""
    calls = []

    def failing(frame, crop, orientation):
        calls.append(1)
        if len(calls) == 5:
            raise RuntimeError("replay failed")
        return upright(frame, crop, orientation)

    monkeypatch.setattr(clips, "upright", failing)
    with pytest.raises(RuntimeError, match="replay failed"):
        write_clip(recording, tmp_path / "bad.mp4", core_path=testcore, content_path=None, system_dir=Path(testcore).parent, fps=30, last_seconds=1.0, crf=18)
    assert len(calls) == 5 and list(tmp_path.glob("bad.mp4*")) == []


@pytest.mark.parametrize("rotate", [0, 90, 270])
def test_upright_matches_the_harness_pipeline(testcore, recording, rotate):
    """`upright` turns frames as the harness's observations do (crop, then clockwise)."""
    crop = (10, 4, 300, 230)
    size = (230, 300) if rotate in (0, 180) else (300, 230)
    r = replayer(testcore, recording, size=size, crop=crop, rotate=rotate)
    try:
        for _ in range(3):
            _, _, obs = r.step()
        np.testing.assert_array_equal(obs, upright(r.native_frame(), crop, rotate))
    finally:
        r.close()


def test_upright_and_odd_sizes():
    frame = np.arange(5 * 7 * 3, dtype=np.uint8).reshape(5, 7, 3)
    assert upright(frame, None, 90).shape == (7, 5, 3)
    np.testing.assert_array_equal(upright(frame, None, 90)[0, -1], frame[0, 0])  # clockwise: top-left goes top-right
    np.testing.assert_array_equal(upright(frame, (1, 2, 3, 2), 0), frame[2:4, 1:4])
    with pytest.raises(ValueError):
        upright(frame, None, 45)

"""train_atari.py's arguments (the Pong run itself is check.sh --mps / --cuda: it needs the ALE
core and Pong's ROM)."""

import pytest

from gthrl import train_atari

BASE = ["--game", "atari-pong", "--out", "o", "--data-dir", "d", "--rom-dir", "r", "--device", "cpu", "--encoder", "nature", "--num-envs", "8", "--spin-wait", "0", "--total-steps", "1024", "--seed", "1", "--ram-cap-gb", "4", "--checkpoint-every", "1"]


def test_every_choice_is_required():
    with pytest.raises(SystemExit):
        train_atari.parse(BASE)  # no --recurrent
    flags = [a for a in BASE if a.startswith("--")]
    for flag in flags:
        i = BASE.index(flag)
        with pytest.raises(SystemExit):
            train_atari.parse(BASE[:i] + BASE[i + 2 :] + ["--recurrent", "none"])


def test_recurrent_sets_cleanrl_frame_stacks():
    assert train_atari.parse(BASE + ["--recurrent", "none"]).frame_stack == 4
    a = train_atari.parse(BASE + ["--recurrent", "128"])
    assert (a.recurrent, a.frame_stack) == (128, 1)
    with pytest.raises(SystemExit):
        train_atari.parse(BASE + ["--recurrent", "0"])


def test_checkpoint_every_is_positive():
    for bad in ("0", "-1"):
        argv = [x if x != "1" or BASE[i - 1] != "--checkpoint-every" else bad for i, x in enumerate(BASE)]
        with pytest.raises(SystemExit):
            train_atari.parse(argv + ["--recurrent", "none"])


def test_resume_drops_rows_past_the_checkpoint(tmp_path):
    path = tmp_path / "curve.jsonl"
    path.write_text("".join('{"iteration": %d}\n' % i for i in range(1, 8)))
    assert train_atari.truncate_jsonl(str(path), "iteration", 5) == 2
    assert [line for line in path.read_text().splitlines()] == ['{"iteration": %d}' % i for i in range(1, 6)]
    assert train_atari.truncate_jsonl(str(tmp_path / "missing.jsonl"), "iteration", 5) == 0


def test_resume_drops_a_torn_last_line(tmp_path):
    path = tmp_path / "episodes.jsonl"
    path.write_text('{"global_step": 1}\n{"global_step": 2}\n{"global_st\x00\x00')
    assert train_atari.truncate_jsonl(str(path), "global_step", 5) == 1
    assert path.read_text() == '{"global_step": 1}\n{"global_step": 2}\n'
    path.write_text('{"global_step": 1}\n{"glob\n{"global_step": 2}\n')
    with pytest.raises(ValueError):  # not the last line: not a torn write
        train_atari.truncate_jsonl(str(path), "global_step", 5)

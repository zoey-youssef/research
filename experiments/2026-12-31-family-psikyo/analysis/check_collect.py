"""collect.py on made-up folders: <the experiment's Python> analysis/check_collect.py. The sixteen agents' folders are written as the chain copies them, and stage 0's games as the stage leaves them; what
collect.py stores gives the answers of the logs themselves, and it refuses a pair that isn't at a pass's end, a run that began otherwise and agents at different frames. A few seconds."""

import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import collect  # noqa: E402

from boss import answer, progress, settings, smoke, zero  # noqa: E402


def chain_of(root, agents, stage="done"):
    for name, a in agents.items():
        state = os.path.join(root, a["pair"], "trained")
        folder = os.path.join(state, "runs", name)
        os.makedirs(folder)
        for kind in ("feed", "resumes", "drift"):
            for r in a[kind]:
                progress.append(os.path.join(folder, kind + ".jsonl"), r)
        progress.write_json(os.path.join(folder, "started.json"), {**a["began"], "t": 1.0, "weights": "0" * 64})
        progress.write_json(os.path.join(state, "status.json"), {"pair": a["pair"], "stage": stage, "runs": []})
    return root


def refused(f, words):
    try:
        f()
    except SystemExit as e:
        assert words in str(e), e
        return True
    raise AssertionError("not refused: %s" % words)


def main():
    made = smoke.agents()
    with tempfile.TemporaryDirectory() as tmp:
        chain, out = chain_of(os.path.join(tmp, "chain"), made), os.path.join(tmp, "stored")
        rows = [{"player": name, "kind": kind, "game": g, "seed": zero.SEED + g, "ships": 3 + (g + len(name)) % 3, "frames": 5000, "all_frames": 6000, "decisions": 1500, "undirected": 150, "shot_anew": 370, "score": 9000, "reached": 0, "truncated": False, "actions": {"1": 1500}, "seconds": 1.0}
                for name, kind, _ in zero.players() for g in range(zero.games_of(kind))]
        os.makedirs(os.path.join(tmp, "zero"))
        progress.append(os.path.join(tmp, "zero", zero.LOG), *rows)
        collect.main(["--chain", chain, "--zero", os.path.join(tmp, "zero"), "--out", out])
        with open(os.path.join(out, answer.STORED), encoding="utf-8") as f:
            text = f.read()
        kept = json.loads(text)
        a, b = answer.answers(kept), answer.answers(made)
        assert a["faster"] == b["faster"] and a["lasts"] == b["lasts"] and answer.metrics(kept, a) == answer.metrics(made, b) and answer.restarts(kept) == answer.restarts(made)
        assert "weights" not in text and tmp not in text and len(text) < 400_000, "the stored logs hold more than the readings take"
        with open(os.path.join(out, zero.FOUND), encoding="utf-8") as f:
            assert json.load(f) == json.loads(json.dumps(zero.found(rows)))
        for spoil, words in ((lambda: chain_of(os.path.join(tmp, "a"), made, "training"), "isn't at a pass's end"), (lambda: chain_of(os.path.join(tmp, "b"), {**made, "four-seed11": {**made["four-seed11"], "began": {**made["four-seed11"]["began"], "carried_differences": 2}}}), "began otherwise"),
                             (lambda: chain_of(os.path.join(tmp, "c"), {**made, "four-seed28": {**made["four-seed28"], "feed": made["four-seed28"]["feed"][:-1]}}), "aren't at the same frame")):
            refused(lambda: collect.agents(spoil()), words)  # noqa: B023
    print("what collect.py stores gives the logs' own answers; 3 folders that it refuses; %d pairs" % len(settings.PAIRS))


if __name__ == "__main__":
    main()

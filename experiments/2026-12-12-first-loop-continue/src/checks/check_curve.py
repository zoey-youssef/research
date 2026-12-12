"""The progress page's curve at the full run's own scale: training ends at step 24,999,936, short
of the nominal 25,000,000 that names the final snapshot and its evaluation."""

import csv
import json
import os
import tempfile

KIND = "assertion"
WHAT = "through write_status at the full scale, on a made-up log of all 12,207 iterations: the finished curve ends at step 24,999,936 with the final evaluation, every other evaluation sits at the first row at or past its step, and an unfinished run gets no extra row"


def run(smoke):
    import games
    import pipeline
    import progress

    sc = pipeline.FULL
    batch = sc.num_envs * sc.num_steps
    n = sc.total_steps // batch
    end = n * batch
    assert (n, end) == (12_207, 24_999_936), (n, end)
    with tempfile.TemporaryDirectory() as d:
        # Gunbird's config needs no ROM; no environment is made.
        ctx = pipeline.Ctx({
            "id": "check", "commit": "0" * 40, "scale": "full", "spec": dict(game=games.GUNBIRD, protocol=games.PROTOCOL, data_dir=d, rom_dir=d),
            "state": os.path.join(d, "state"), "progress": os.path.join(d, "progress"), "device": "cpu", "share_min": 580,
        }, lambda msg: None, lambda: 0.0, lambda: None)
        rd, name = ctx.run_dir(*pipeline.RUN), pipeline.run_name(*pipeline.RUN)
        progress.write_json(ctx.path("pilot", "gate.json"), {"summary": {"score_mean": 10.0, "stage_mean": 0.0, "frames_mean": 10.0}})
        for b, kinds in pipeline.boundaries(sc).items():
            progress.write_json(os.path.join(rd, "snapshots", "%d.json" % b), {"snapshot_id": str(b)})
            m = b / 1e6
            progress.write_json(pipeline.result_path(ctx, name, b, kinds[0]), {"snapshot_id": str(b), "summary": {"score_mean": m, "stage_mean": 0.0, "frames_mean": m}})

        def curve(iterations):
            with open(os.path.join(rd, "curve.jsonl"), "w", encoding="utf-8") as f:
                for i in range(1, iterations + 1):
                    f.write(json.dumps({"iteration": i, "global_step": i * batch, "wall_s": float(i), "sps_recent": 500.0, "entropy": 1.0, "explained_variance": 0.5}) + "\n")
            pipeline.write_status(ctx)
            with open(os.path.join(ctx.progress, "curves", "%s.csv" % name), encoding="utf-8") as f:
                return list(csv.DictReader(f))

        rows = curve(n)
        assert int(rows[-1]["step"]) == end, "the finished curve ends at step %s, not %d" % (rows[-1]["step"], end)
        assert float(rows[-1]["eval_score_mean"] or "nan") == 25.0, "the last row's evaluation is %r, not the final one" % rows[-1]["eval_score_mean"]
        shown = {float(r["eval_score_mean"]): int(r["step"]) for r in rows if r["eval_score_mean"]}
        assert sorted(shown) == [float(m) for m in range(10, 26)], shown
        assert all(m * 1e6 <= s < m * 1e6 + batch for m, s in shown.items() if m < 25), shown
        steps = [int(r["step"]) for r in rows]
        assert steps == sorted(set(steps)), "a step is repeated"
        part = curve(n - 1)
        assert [r["step"] for r in part] == [r["step"] for r in rows[:-1]], "an unfinished run's curve has an extra row"
    return "%d rows, the last at step %d with the final evaluation; 16 evaluations from 10M to 25M" % (len(rows), end)

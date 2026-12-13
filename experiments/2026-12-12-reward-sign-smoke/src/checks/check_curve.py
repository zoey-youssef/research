"""Where the full run ends: its scale against plan.md, and the progress page's curve and status
there."""

import csv
import json
import os
import tempfile

KIND = "assertion"
WHAT = "the full scale is the pilot's except the stop and the final seeds: 1,465 iterations to step 3,000,320 on a learning rate that has fallen to 2.2e-4 of a 12,207-iteration schedule, snapshots at 1M, 2M and 3M; through write_status on a made-up log, the finished curve ends there with the final evaluation at 100%, and one iteration less is still training"


def run(smoke):
    import dataclasses

    import games
    import pipeline
    import progress
    import stages

    sc = stages.SCALES["full"]
    changed = {f.name for f in dataclasses.fields(pipeline.Scale) if getattr(sc, f.name) != getattr(pipeline.FULL, f.name)}
    assert changed == {"start_steps", "full_seeds"} and sc.start_steps == 0, changed
    n, end = sc.last_iteration, sc.last_iteration * sc.batch
    assert (n, end, sc.total_steps // sc.batch) == (1_465, 3_000_320, 12_207), (n, end)
    assert round(2.5e-4 * (1 - (n - 1) / 12_207), 6) == 2.2e-4
    assert stages.boundaries(sc) == {1_000_000: ["eval5", "clip"], 2_000_000: ["eval5", "clip"], 3_000_000: ["final", "clip"]}, stages.boundaries(sc)
    with tempfile.TemporaryDirectory() as d:
        # Gunbird's config needs no ROM; no environment is made.
        ctx = stages.Ctx({
            "id": "check", "commit": "0" * 40, "scale": "full", "spec": dict(game=games.GUNBIRD, protocol=games.PROTOCOL, data_dir=d, rom_dir=d),
            "state": os.path.join(d, "state"), "progress": os.path.join(d, "progress"), "device": "cpu", "share_min": 200,
        }, lambda msg: None, lambda: 0.0, lambda: None)
        rd, name = ctx.run_dir(*pipeline.RUN), pipeline.run_name(*pipeline.RUN)
        for b, kinds in stages.boundaries(sc).items():
            progress.write_json(os.path.join(rd, "snapshots", "%d.json" % b), {"snapshot_id": str(b)})
            progress.write_json(pipeline.result_path(ctx, name, b, kinds[0]), {"snapshot_id": str(b), "summary": {"score_mean": b / 1e6, "stage_mean": 0.0, "frames_mean": 1.0}})

        def written(iterations):
            with open(os.path.join(rd, "curve.jsonl"), "w", encoding="utf-8") as f:
                for i in range(1, iterations + 1):
                    f.write(json.dumps({"iteration": i, "global_step": i * sc.batch, "wall_s": float(i), "sps_recent": 500.0, "entropy": 1.0, "explained_variance": 0.5}) + "\n")
            ctx.training = True
            stages.write_status(ctx)
            with open(os.path.join(ctx.progress, "curves", "%s.csv" % name), encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            return rows, pipeline._json(os.path.join(ctx.progress, "status.json"))

        rows, status = written(n)
        assert int(rows[-1]["step"]) == end and status["percent"] == 100 and status["runs"][0]["state"] == "done", (rows[-1], status)
        shown = {float(r["eval_score_mean"]): int(r["step"]) for r in rows if r["eval_score_mean"]}
        assert sorted(shown) == [1.0, 2.0, 3.0] and shown[3.0] == end and all(m * 1e6 <= s < m * 1e6 + 100_000 for m, s in shown.items()), shown
        part, status = written(n - 1)
        assert status["percent"] < 100 and status["runs"][0]["state"] == "training" and status["time_left_min"] is not None, status
        assert all(float(r["eval_score_mean"] or 0) < 3 for r in part), part[-1]
    return "1,465 iterations to step %d; %d curve rows; the pilot's other settings unchanged" % (end, len(rows))

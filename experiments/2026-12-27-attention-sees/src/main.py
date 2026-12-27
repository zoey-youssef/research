"""The entry point behind run.sh (plan.md). The options are run.sh's, and:

    --places FILE    the folders of the stored games (data.Places). The full run needs it; a smoke without it uses made-up games.
    --device         cpu (the smoke's default) or mps (the full run's).
    --stage check-device    only the checks that depend on the device, on --device (the Mac's GPU slot is the caller's to hold).
    --stage data     stops once the moments are stored: the CPU part.

Everything is kept under runs/<id>/state as it completes, and --resume goes on from there."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

import json  # noqa: E402
import shutil  # noqa: E402

import data  # noqa: E402
import nets  # noqa: E402
import numpy as np  # noqa: E402
import score  # noqa: E402
import settings as S  # noqa: E402
import store  # noqa: E402
import train  # noqa: E402
from gthrun import entry, memguard  # noqa: E402
from gthrun import results as RES  # noqa: E402

EXPECTED_WALL_S = 240 * 60
NAME = {"a": "a", "a+": "a_plus", "a+place": "a_plus_place", "b": "b", "b+place": "b_place", "c": "c"}
PAIRS = (("b", "a"), ("b", "a+"), ("c", "a"), ("c", "a+"), ("c", "a+place"), ("c", "b+place"), ("b+place", "b"), ("a+place", "a+"), ("a+", "a"))
PARTS = ("val", "unseen", "seen", "human")


def log(s):
    print(s, flush=True)


def kept(path, make):
    """The JSON of ``path``, made once."""
    if not os.path.exists(path):
        x = make()
        with open(path + ".tmp", "w") as f:
            json.dump(x, f, indent=1)
        os.replace(path + ".tmp", path)
    with open(path) as f:
        return json.load(f)


def measure(run, args, scale, guard, state):
    """Returns (metrics, sections, notes)."""
    games = data.Places(args.places) if args.places else data.Toys(scale)
    with guard.stage("data"):
        table = data.build(games, scale, state, guard, log)
    if args.stage == "data":
        return None
    m = train.Moments(table, store.Reader(os.path.join(state, "pictures.zst"), table["ends"]))
    numbers, device, at = data.split()["train"], args.device, lambda *p: os.path.join(state, *p)
    everything = m.train(numbers)
    os.makedirs(at("runs"), exist_ok=True)

    def ap(logits, part, label=0):
        """The mean over the part's sets of games."""
        i = m.part(part)
        return score.Mean(logits[:, label], m.targets[i, label], table["set"][i]).ap(table["weight"][i])

    judge = lambda logits: ap(logits, "val")  # noqa: E731

    # How long each network takes, and so how many updates fit; then the learning rates, on validation games only.
    main = [(k, s, 1.0) for k in S.NETS for s in scale.seeds]
    curve = [(k, s, share) for share in scale.curve for k in S.CURVE_NETS for s in scale.curve_seeds]

    def timing():
        warm, timed = (10, 40) if not run.smoke else (1, 2)
        each = {k: train.speed(k, m, everything, scale.batch, device, guard, warm, timed) for k in S.NETS}
        val = m.part("val")
        some = {k: train.predict_s(k, m, val[:: max(1, len(val) // 300)], device, guard) for k in S.NETS}
        judging = sum(some[k] for k, _, _ in main + curve) * len(val) * len(S.MARKS)
        updates = scale.updates or int((scale.train_s - judging) / sum(each[k] for k, _, _ in main + curve) // 100 * 100)
        if updates < 1:
            raise SystemExit("not even 100 updates fit in %.0f s" % scale.train_s)
        x = m.reader.batch(everything[:1])
        devices = sorted({"cpu", device})
        return {"s_an_update": each, "s_a_moment_predicted": some, "s_judging": judging, "updates": updates, "ms": {k: {d: train.look_ms(k, x, d, 100 if not run.smoke else 3) for d in devices} for k in S.NETS}}

    with guard.stage("timing"):
        clock = kept(at("timing.json"), timing)
    updates = clock["updates"]
    log("judging takes %.0f s of all runs; looks at updates %s" % (clock["s_judging"], train.looks(updates)))
    log("updates a run: %d (%.1f passes over %d moments); s an update %s" % (updates, updates * scale.batch / len(everything), len(everything), clock["s_an_update"]))

    def rates():
        tried = {}
        for k in S.NETS:
            for r in S.RATES:
                log("rate %g of %s" % (r, k))
                got = train.whole(at("runs", "rate-%s-%g.npz" % (NAME[k], r)), k, S.RATE_SEED, r, max(1, updates // 4), m, everything, ("val",), scale.batch, device, guard, log, judge)
                tried.setdefault(k, {})[str(r)] = None if "diverged" in got else float(got["best_ap"])
        return tried

    with guard.stage("rates"):
        tried = kept(at("rates.json"), rates)
    for k, v in tried.items():
        if all(x is None for x in v.values()):
            raise SystemExit("%s diverges at every learning rate tried" % k)
    rate = {k: float(max((r for r in v if v[r] is not None), key=v.get)) for k, v in tried.items()}
    log("learning rates: %s" % rate)

    got = {}
    with guard.stage("training"):
        for k, s, share in main + curve:
            which = m.train(numbers[: max(1, round(share * len(numbers)))])
            if share < 1 and not len(which) < len(everything):
                raise SystemExit("%g of the games hold all moments: the learning curve would show nothing" % share)
            log("%s, seed %d, %g of the games, %d moments" % (k, s, share, len(which)))
            got[k, s, share] = train.whole(at("runs", "%s-%d-%g.npz" % (NAME[k], s, share)), k, s, rate[k], updates, m, which, PARTS, scale.batch, device, guard, log, judge)

    with guard.stage("scoring"):
        return report(m, table, scale, got, clock, tried, rate, ap, everything, run)


def report(m, table, scale, got, clock, tried, rate, ap, everything, run):
    metrics, sections = {}, []
    ci = lambda a, b: (a, b, 0.95)  # noqa: E731
    slug = lambda k: NAME.get(k, k)  # noqa: E731

    def done(k, share=1.0, seeds=scale.seeds, lost=S.LOST):
        """The runs that didn't diverge, or none if more than ``lost`` did."""
        each = [got[k, s, share] for s in seeds if "diverged" not in got[k, s, share]]
        return each if len(each) >= len(seeds) - lost else []

    def add(name, value, unit, n, *more):
        """Leaves out what no run gives."""
        if np.isfinite([value, *(x for c in more for x in c)]).all():
            metrics[name] = RES.metric(value, unit, n, *more)

    def compare(part, label, share, networks, seeds, pairs, more=(), lost=S.LOST):
        """``more``: lookup tables, compared like networks of one seed."""
        i = m.part(part)
        runs = {k: [e["p_" + part][:, label] for e in done(k, share, seeds, lost)] for k in networks}
        runs.update({k: [table["by_" + k][i]] for k in more})
        return score.compare(runs, m.targets[i, label], table["weight"][i], table["game"][i], table["set"][i], pairs, scale.boots, 1)

    ratios, aps = {}, {}
    looks = (*S.LOOKUPS, "lives")
    for part in ("unseen", "seen"):
        i = m.part(part)
        w, sets = table["weight"][i], table["set"][i]
        for label, what in enumerate(("hit", "course")):
            y, hit = m.targets[i, label], what == "hit"
            chance = np.mean([(w[sets == s] * y[sets == s]).sum() / w[sets == s].sum() for s in np.unique(sets)])
            metrics["chance_%s_%s" % (what, part)] = RES.metric(float(chance), "1", len(i))
            pairs = PAIRS + (tuple((k, x) for k in S.NETS for x in S.LOOKUPS) + (("lives", "bullets"),) if hit else ())
            one, two = compare(part, label, 1.0, S.NETS, scale.seeds, pairs, looks if hit else ())
            ratios[part, what], aps[part, what] = two, {k: v[0] for k, v in one.items()}
            for k, v in one.items():
                add("ap_%s_%s_%s" % (what, part, slug(k)), v[0], "1", len(i), ci(*v[1:3]))
            for k in S.NETS:
                if part == "unseen" and hit:
                    add("seed_spread_%s" % NAME[k], one[k][3] / one[k][0], "1", len(done(k)))
                if part == "unseen":
                    pooled = [score.average_precision(e["p_unseen"][:, label], y, w) for e in done(k)]
                    if pooled:
                        metrics["ap_%s_unseen_pooled_%s" % (what, NAME[k])] = RES.metric(float(np.mean(pooled)), "1", len(i))
            for (x, z), r in two.items():
                add("ratio_%s_%s_%s_over_%s" % (what, part, slug(x), slug(z)), r[0], "1", len(i), ci(*r[1:]))
    i = m.part("unseen")
    on, hits = m.targets[i, 1] > 0, m.targets[i, 0] > 0
    metrics["share_of_hits_on_course_unseen"] = RES.metric(float((table["weight"][i] * (on & hits)).sum() / (table["weight"][i] * hits).sum()), "1", int(hits.sum()))

    steps = []
    for share in (*scale.curve, 1.0):
        one, two = compare("unseen", 0, share, S.CURVE_NETS, scale.curve_seeds, (("b", "a"),), lost=0)
        r = two["b", "a"]
        steps.append(r[0])
        add("curve_ratio_b_over_a_%g" % share, r[0], "1", len(scale.curve_seeds), ci(*r[1:]))
        for k in S.CURVE_NETS:
            add("curve_ap_%s_%g" % (k, share), one[k][0], "1", len(scale.curve_seeds))
    rising = score.rises(steps)

    # What is reachable with the exact bullets and ship (a reference).
    ref = [train.reference(table, m.targets, m.weight, everything, {"unseen": i}, s, 2000 if not run.smoke else 20)["unseen"] for s in scale.seeds]
    for label, what in enumerate(("hit", "course")):
        metrics["ap_%s_unseen_exact" % what] = RES.metric(float(np.mean([ap(r, "unseen", label) for r in ref])), "1", len(ref))

    for k in S.NETS:
        each, net = done(k), nets.make(k, 0)
        metrics["runs_diverged_%s" % NAME[k]] = RES.metric(sum("diverged" in got[k, s, 1.0] for s in scale.seeds), "1", len(scale.seeds))
        metrics["parameters_%s" % NAME[k]] = RES.metric(nets.size(net), "1", 1)
        metrics["parameters_without_last_layer_%s" % NAME[k]] = RES.metric(nets.size_seeing(net), "1", 1)
        for d, ms in clock["ms"][k].items():
            metrics["ms_a_picture_%s_%s" % (d, NAME[k])] = RES.metric(ms, "ms", 1)
        if not each:
            continue
        lines = np.concatenate([e["lines"] for e in each])
        metrics["ms_an_update_%s" % NAME[k]] = RES.metric(1000 * float(lines[:, 2].mean()), "ms", len(lines))
        metrics["ms_waiting_for_data_%s" % NAME[k]] = RES.metric(1000 * float(lines[:, 3].mean()), "ms", len(lines))
        if np.isfinite(lines[:, 4]).any():
            metrics["ms_gpu_an_update_%s" % NAME[k]] = RES.metric(float(np.nanmean(lines[:, 4])), "ms", len(lines))
        metrics["best_at_%s" % NAME[k]] = RES.metric(float(np.mean([e["best_at"] for e in each]) / clock["updates"]), "1", len(each))
        if "off_unseen" in each[0]:
            metrics["ship_error_px_%s" % NAME[k]] = RES.metric(float(np.median(np.concatenate([e["off_unseen"] for e in each]))), "game px", len(each))
        human = [ap(e["p_human"], "human") for e in each]
        if np.isfinite(human).all():
            metrics["ap_hit_human_%s" % NAME[k]] = RES.metric(float(np.mean(human)), "1", len(human))
    steps_ = train.looks(clock["updates"])
    ends = ["- %s: %s" % (k, ", ".join("%d%s" % (e["best_at"], " (first look)" if e["best_at"] == steps_[0] else " (last look)" if e["best_at"] == steps_[-1] else "") for e in done(k)) or "no result") for k in S.NETS]
    gone = ["%s, seed %d, %g of the games: diverged by update %d" % (k, s, share, e["diverged"]) for (k, s, share), e in got.items() if "diverged" in e]

    rows = ["| Agents | Moments with a hit | " + " | ".join(S.NETS) + " |", "|---|---|" + "---|" * len(S.NETS)]
    for s in S.UNSEEN:
        k_ = table["set"][i] == s
        y, w = m.targets[i, 0][k_], table["weight"][i][k_]
        rows.append("| %s | %d | %s |" % (s, int(y.sum()), " | ".join("%.3f" % np.mean([score.average_precision(e["p_unseen"][k_, 0], y, w) for e in done(k)]) if done(k) else "-" for k in S.NETS)))

    hit, course = ratios["unseen", "hit"], ratios["unseen", "course"]
    stops = score.gate(hit, aps["unseen", "course"], S.LOOKUPS, S.LEARNT)
    read = score.reading(hit, stops, rising, S.GAIN)
    works = aps["unseen", "course"]["b"] >= S.LEARNT
    better = [k for k in ("b", "c") if score.beats(course, k, S.GAIN)]
    sections += [
        ("Reading", [
            "- Hit, agents never trained on: **%s**." % read,
            "- On course: the attention network %s (%.2f, bar %.2f); %s." % ("functions" if works else "doesn't learn it" if done("b") else "has no result, too many runs diverged", aps["unseen", "course"]["b"], S.LEARNT, "%s sees bullets on course better than today's" % " and ".join(better) if better else "no attention network is shown to see bullets on course better than today's"),
            "- Runs that diverged and are left out: %s." % ("; ".join(gone) or "none"),
            "- This doesn't show that an agent would play better. It covers one game, stages that were trained on, and only situations that these players got into.",
        ]),
        ("Hit by agent (average precision)", rows),
        ("Update with the best weights, by run (looks at %s)" % ", ".join(map(str, steps_)), ends),
        ("Learning rates tried (average precision on validation games)", ["- %s: %s; taken %g%s" % (k, ", ".join("%s %s" % (r, "diverged" if x is None else "%.3f" % x) for r, x in v.items()), rate[k], ", at the edge of those tried" if rate[k] in (min(S.RATES), max(S.RATES)) else "") for k, v in tried.items()]),
    ]
    notes = ["%d of the %d drawn moments have a bomb fall within the second; they stay in as they are" % (int(table["bomb"].sum()), len(table["bomb"])), "updates a run: %d" % clock["updates"]]
    return metrics, sections, notes


def main():
    p = entry.parser(__doc__)
    p.add_argument("--places")
    p.add_argument("--device", choices=("cpu", "mps"))
    p.add_argument("--stage", choices=("all", "data", "check-device"), default="all")
    args = p.parse_args()
    args.device = args.device or ("cpu" if args.smoke else "mps")
    if args.stage == "check-device":
        from checks import check_resume

        print("%s: %s" % (args.device, check_resume.on(args.device)))
        return
    if not args.smoke and not args.places:
        sys.exit("the full run needs --places (src/data.py, Places)")
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    scale, state = S.SMOKE if run.smoke else S.FULL, os.path.join(run.work, "state")
    if not args.resume:
        shutil.rmtree(state, ignore_errors=True)
    os.makedirs(state, exist_ok=True)
    entry.seed_all(0)
    guard = memguard.MemoryGuard(S.RAM_CAP_GB * memguard.GB, log, args.device).start()
    try:
        out = measure(run, args, scale, guard, state)
        memory = guard.summary()
    except memguard.MemoryCapExceeded as e:
        log(str(e))
        sys.exit(memguard.GUARD_EXIT)
    finally:
        guard.stop()
    if out is None:
        run.invocations.end()
        return log("the moments are stored; --resume goes on")
    metrics, sections, notes = out
    log("peak memory %.2f GB" % (guard.overall_peak / memguard.GB))
    metrics["peak_memory_gb"] = RES.metric(guard.overall_peak / memguard.GB, "GB", 1)
    res = run.write(verdicts={}, metrics=metrics, seeds=list(scale.seeds), device=args.device, checks=checks, expected_wall_s=EXPECTED_WALL_S, memory=memory, notes=notes, sections=sections)
    log("%s: results in %s (%.1f s over %d invocation(s))" % (run.id, run.out_dir, res["wall_clock_s"], len(res["invocations"])))


if __name__ == "__main__":
    main()

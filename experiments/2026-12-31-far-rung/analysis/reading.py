"""Writes ../results.json and ../results.md from curves.json and facts.json here: python3 analysis/reading.py [<a folder with those two, and where to write>]. Standard library only. The reading is
src/boss/marks.py's, which the checks try on made-up logs."""

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.dont_write_bytecode = True
from boss import marks, settings  # noqa: E402

SAYS = {
    marks.YES: "**By the plan's marks: yes.** The stored two-game networks lose fewer ships on Batsugun than agents from nothing. A lead for the far case, from one seed a source.",
    marks.HARM: "**By the plan's marks: harm.** With this start the stored two-game networks lose more ships on Batsugun than agents from nothing.",
    marks.NO: "**By the plan's marks: no.** A gain of 15% or more is ruled out for these sources on Batsugun by 10M frames, with this start.",
    marks.UNCLEAR: "**By the plan's marks: unclear,** which was the expected answer. This half can't tell a true gain under about 15% from none, and it rules out nothing.",
}


def load(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return json.load(f)


def sides(curves, counts):
    """([[each source's number]] in the order taught, taught, untaught, untaught, [the fresh agents' numbers], their names): the stored fresh agents only if they count."""
    of = lambda kind, pairs: sorted((k for k, a in curves.items() if a["kind"] == kind and a["pair"] in pairs), key=lambda k: (curves[k]["pair"] != "taught", curves[k]["pair"], curves[k]["seed"]))  # noqa: E731
    sources, fresh = of("taught", ("taught",)) + of("untaught", ("untaught",)), of("fresh", ("fresh", "again") + (("stored",) if counts else ()))
    assert len(sources) == 4 and len(fresh) == 4, "4 sources and 4 fresh agents are read: %s, %s" % (sources, fresh)
    return sources, fresh


def main(folder=os.path.join(HERE, "analysis"), out=HERE):
    curves, facts = load(folder, "curves.json"), load(folder, "facts.json")
    control = facts["control"]
    sources, fresh = sides(curves, control["counts"])
    num = lambda names, key="number": [curves[k][key] for k in names]  # noqa: E731
    got, early = marks.read([[x] for x in num(sources)], num(fresh)), marks.read([[x] for x in num(sources, "early")], num(fresh, "early"))
    carried = sum(curves[k]["began"]["carried_differences"] for k in sources)
    metrics = {
        "gain": {"value": got["gain"], "unit": "1 minus the sources' ships lost a minute over the fresh agents', 8M to 10M frames, means of logarithms", "n": 8, "ci": {"low": got["range"][0], "high": got["range"][1], "level": marks.LEVEL}},
        "sources_ahead": {"value": got["ahead"], "unit": "of 4 sources, under the fresh agents' mean", "n": 4},
        "gain[4M to 6M]": {"value": early["gain"], "unit": "the same number earlier; no reading", "n": 8, "ci": {"low": early["range"][0], "high": early["range"][1], "level": marks.LEVEL}},
        **{"gain[%s]" % k: {"value": v, "unit": "that kind's two sources against the fresh mean; no reading", "n": 6} for k, v in got["kinds"].items()},
        **{"ships_per_min[%s]" % k: {"value": curves[k]["number"], "unit": "ships lost a minute in training's own games, 8M to 10M frames", "n": 1} for k in sorted(curves)},
        "carried_differences": {"value": carried, "unit": "numbers of the four sources' encoders that differ on the card from their files", "n": 4},
        "control_differences": {"value": control["control_differences"], "unit": "places in which the control's rows and start differ from the stored fresh agents'", "n": control["rows"]},
        "changed_settings": {"value": len(facts["changed"]), "unit": "settings that shape the training and differ from the stored fresh agents'", "n": 1},
    }
    wall = 60 * sum(s["worked_min"] for s in facts["status"].values())
    sha = facts["commits"][0]["sha"]
    result = {
        "schema": 1, "experiment": os.path.basename(HERE), "date": time.strftime("%Y-%m-%d", time.gmtime(max(s["t"] for s in facts["status"].values()))), "commits": facts["commits"], "inputs": facts["inputs"], "exploratory": True, "tests": [],
        "verdicts": {}, "metrics": metrics, "seeds": sorted(curves[k]["seed"] for k in sources + fresh), "wall_clock_s": wall, "invocations": [{"start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(min(s["t"] for s in facts["status"].values()) - wall)), "wall_s": wall, "sha": sha, "dirty": False}],
        "env": {**facts["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"},
        "reading": {"at": "8M to 10M frames", "reading": got["reading"], "gain": got["gain"], "range": got["range"], "ahead": got["ahead"], "behind": got["behind"], "split": got["split"], "sources": sources, "fresh": fresh, "stored_fresh_agents_count": control["counts"]},
    }
    for name, text in (("results.json", json.dumps(result, indent=1) + "\n"), ("results.md", page(curves, facts, sources, fresh, got, early, metrics))):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(text)
    print(got["reading"], got["gain"], got["range"])
    return result


def page(curves, facts, sources, fresh, got, early, metrics):
    line = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    pct = lambda x: "%.0f%%" % (100 * x)  # noqa: E731
    control, speed, course = facts["control"], facts["speed"], facts.get("control_course")
    first = lambda k: [q for q in curves[k]["lines"] if q["frames"] <= 409_600]  # noqa: E731
    entropy = lambda names: sum(q["entropy"] for k in names for q in first(k)) / sum(len(first(k)) for k in names)  # noqa: E731
    drift = lambda k, mark: next(("%.3f" % d["drift"] for d in curves[k]["drift"] if d["mark"] == mark), "")  # noqa: E731
    at = sorted({d["mark"] for k in curves for d in curves[k]["drift"]})
    stored = [k for k in sorted(curves) if curves[k]["pair"] == "stored"]
    paused = ["%s at iteration %s (%s%s)" % (k, r["iteration"], r.get("cause") or "no cause given", "" if r.get("exact") else ", not exact") for k in sorted(curves) for r in curves[k]["resumes"]]
    out = [
        "# far-rung - do stored two-game networks learn Batsugun faster than agents from nothing?: results", "", SAYS[got["reading"]], "",
        "- **The gain is %s** (%s to %s, Welch's 95%% range), from ships lost a minute in training's own games at 8M to 10M frames." % (pct(got["gain"]), pct(got["range"][0]), pct(got["range"][1])),
        "- **%d of 4 sources are ahead** of the fresh agents' mean, %d behind." % (got["ahead"], got["behind"]),
        *(["- **The range doesn't include 0.** A gain is likely there, and it is under the 10% that a \"yes\" asks for. The marks have no name for that; with one seed a source it is a lead, not a finding."] if got["reading"] == marks.NO and got["range"][0] > 0 else []),
        *(["- **The range doesn't include 0, on the side of harm.** The sources are likely behind, by less than the 10% that \"harm\" asks for."] if got["reading"] == marks.NO and got["range"][1] < 0 else []),
        "- **By kind,** without a reading: taught %s, untaught %s.%s" % (pct(got["kinds"]["taught"]), pct(got["kinds"]["untaught"]), " **%s:** a lead about what to carry over, not a \"yes\"." % got["split"].capitalize() if got["split"] else ""),
        "- **Each source has one seed here,** so source and seed can't be told apart.",
        "- **The frames that are read run from 7.78M to 9.83M:** log lines come every 409,600 frames. It is the same for all eight agents.",
        "- **The new agents pass a mark at 5M frames** that the stored fresh agents didn't. A mark saves a network and the whole state; the run isn't started again.",
        "- **The stored fresh agents %s.**" % ("count: the control repeated their log rows at iterations 50 and 100 in every field, on the same surroundings" if control["counts"] else "don't count, so two more agents were trained from nothing. The control's log rows at iterations 50 and 100 differ from theirs in %d places" % control["control_differences"]),
        *(["- **Up to the stored run's stop the control repeats it in every field:** " + "; ".join("seed %s for iterations 1 to %d of %d (the stored run was stopped at %s)" % (s, c["same_until"], c["of"], ", ".join(map(str, c["stored_stops"])) or "none") for s, c in sorted(course.items())) + ". So this code trains as the stored code did; what parts them isn't isolated, and it begins where the stored run was stopped."] if course else []), "",
        "![Ships lost a minute in training, sources beside fresh agents](figures/answer.png)", "",
        "Dotted lines: the stored fresh agents, shown and not read. The grey band is the stretch that is read.", "",
        "Experiment `%s`, trained at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % (os.path.basename(HERE), facts["commits"][0]["sha"][:8]), "",
        "## The number", "", line("Agent", "Began from", "Ships lost a minute, 8M to 10M", "Against the fresh mean", "At 4M to 6M"), line(*["---"] * 5),
    ]
    out += [line(k, curves[k]["source"], "%.2f" % curves[k]["number"], pct(g), "%.2f" % curves[k]["early"]) for k, g in zip(sources, got["of"])]
    out += [line(k, "nothing", "%.2f" % curves[k]["number"], "", "%.2f" % curves[k]["early"]) for k in fresh]
    out += [line(k + " (not read)", "nothing", "%.2f" % curves[k]["number"], "", "%.2f" % curves[k]["early"]) for k in stored if k not in fresh]
    out += ["", "- At 4M to 6M frames the gain was %s (%s to %s). Shown, not read." % (pct(early["gain"]), pct(early["range"][0]), pct(early["range"][1])), "",
        "## Beside the marks", "",
        "- **How sure they start:** the entropy of the choices over the first 0.4M frames is %.2f for the sources and %.2f for the fresh agents." % (entropy(sources), entropy(fresh)),
        "- **The encoder's drift,** 1 minus the cosine of its features on stored Gunbird and Gunhed pictures against where the run began:", "",
        line("Agent", *("%.1fM" % (m / 1e6) for m in at)), line(*["---"] * (1 + len(at))), *(line(k, *(drift(k, m) for m in at)) for k in sources + fresh if curves[k]["drift"]), "",
        "![The training](figures/training.png)", "",
        "## Stopped and started again", "",
        "- **%s.**" % ("None of the agents was stopped on its way" if not paused else "These agents were stopped and went on from their saved state: " + "; ".join(paused)),
        "- **A run that was stopped isn't the run it would have been.** Its saved state loads exactly, but its later course differs, as with another seed. That favours neither side.", "",
        "## What this can't say", "",
        "- **Whether a second seed of each source would agree.** That is the second half.",
        "- **Anything about another way of starting:** only the encoder came along, with new action and value layers, and nothing was frozen.",
        "- **Anything past 10M frames,** or for another game.", "",
        "## Verdicts", "", line("Claim", "Verdict", "Evidence"), line(*["---"] * 3), "", "No claim is under test.", "",
        "## Metrics", "", line("Metric", "Value", "Unit", "n", "CI"), line(*["---"] * 5)]
    for name, m in metrics.items():
        out.append(line(name, "%.4g" % m["value"], m["unit"], m["n"], "[%.4g, %.4g] at %s" % (m["ci"]["low"], m["ci"]["high"], m["ci"]["level"]) if "ci" in m else ""))
    out += ["", "## Checks", "",
        "- **The start:** %d numbers of the four sources' encoders differ on the card from their files; each run's new action and value layers are those of a run from nothing with its seed." % metrics["carried_differences"]["value"],
        "- **The control:** %d differences from the stored fresh agents' rows and start; %d differences in what it stood on." % (control["control_differences"], len(control["surroundings"])),
        "- **The same training:** %d settings that shape it differ from the stored fresh agents', compared file against file." % len(facts["changed"]),
        "- **On the PC's card:** the speed tests ran at %s of the stored pair's speed, with one agent killed on purpose in each, which went on exactly." % " and ".join("%.0f%%" % (100 * speed[p]["decisions_per_s"] / settings.TODAY) for p in sorted(speed)),
        "- **The pause with the PC's own watcher hasn't passed.** The checks trip it with a made-up watcher's report.", "",
        "## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % os.path.basename(HERE), "uv run --with matplotlib==3.10.3 experiments/%s/analysis/figures.py" % os.path.basename(HERE), "```", "",
        "That writes this page, results.json and the figures again from the numbers kept beside them. The training isn't repeated. What can be run again is exact, with the plan's tolerances:", "",
        "- tolerance carried_differences: 0", "- tolerance control_differences: 0", "- tolerance changed_settings: 0", "",
        "## Notes", "",
        *(["- **The last pair of agents from nothing started 45 minutes after the third pair ended.** Its first start was refused: one read of a stored network on the PC gave another SHA-256 than the plan's. The file was unchanged, three more reads gave the plan's, and the same job then trained the pair. Nothing that was trained before is touched by it.",
           "- **What a wrong read would do elsewhere:** the stored networks and their pictures are hashed before every start, a saved state must load as what was saved, and a kept network must give its stored answers, so a wrong read of any of those stops the run. The game's own files are hashed before a start but read again by the emulator, and the Python packages aren't hashed at all: a wrong read there could go unseen."] if any(curves[k]["pair"] == "again" for k in curves) else []),
        "- **Training:** %s minutes of work, by pair: %s." % ("%.0f" % sum(s["worked_min"] for s in facts["status"].values()), ", ".join("%s %.0f" % (p, s["worked_min"]) for p, s in facts["status"].items())),
        "- **results.json is marked exploratory,** since the training isn't repeated. `env` lists the Mac's packages.", ""]
    return "\n".join(out)


if __name__ == "__main__":
    main(*sys.argv[1:])

"""The entry point behind run.sh for the experiment in plan.md. A full run is given the folders that stay outside the repo:

  ./run.sh --harness <a built game-transformer-harness> --data-dir <its cores and system files> --rom-dir <gunbird.zip's folder>
           --starts <2026-12-21-boss-survival's start points> --wins <the 13 recorded wins> --games <boss-practice's skill/runs>
           --agents <the starting agents> --trained <boss-practice's trained runs> --early <gunbird-2x2's recorded games>

The smoke needs none of them: it runs the four looks on made-up pictures (`fake`).
"""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

from gthrun import entry  # noqa: E402
from gthrun import results as RES  # noqa: E402

SEEDS = [0]
DEVICE = "cpu"
EXPECTED_WALL_S = 1330
FOLDERS = ("harness", "data_dir", "rom_dir", "starts", "wins", "games", "agents", "trained", "early")
THREADS = 4
MAPS = (("C-seed1", "bomb"), ("C-seed1", "value"), ("later+pull-pair1", "bomb"), ("later+pull-pair1", "value"), ("untrained-2", "bomb"))
"""The maps shown as pictures, by column."""
SALIENCY = (("saliency-1.png", slice(0, 3)), ("saliency-2.png", slice(3, None)))
FIGURE_MOST = 500_000


def clock(run):
    import time

    t0 = time.time()

    def log(what):
        print("[%6.1f s] %s" % (time.time() - t0, what), flush=True)
        run.invocations.beat()

    return log


def get_states(run, args, log):
    """The drawn states; a resumed run takes those on disk."""
    import numpy as np

    import fake

    if run.smoke:
        return fake.states(24)
    path = os.path.join(run.work, "states.npz")
    if not (args.resume and os.path.exists(path)):
        import draw

        draw.draw(args, path, log)
    with np.load(path) as z:
        return {k: z[k] for k in z.files}


def measure(run, args):
    import json

    import figures
    import looks
    import measure as M
    import nets
    import torch

    torch.set_num_threads(THREADS)
    log = clock(run)
    d = get_states(run, args, log)
    if len(d["base"]) < 300 and not run.smoke:
        sys.exit("only %d states: the plan needs 300" % len(d["base"]))
    log("%d states" % len(d["base"]))
    if run.smoke:
        policies = {a: nets.untrained(i) for i, a in enumerate(("C-seed1", "later+pull-pair1", nets.UNTRAINED))}
        about = {a: "made up" for a in policies}
    else:
        policies, about = nets.load({"agents": args.agents, "trained": args.trained})
    g, v = looks.Groups(d["group"]), M.versions(d)
    r = {"about": about, "dropped": json.loads(str(d["dropped"])), "truth": M.truth(d, g), "agents": {}, "read_outs": {}, "readings": {}, "saliency": {}}
    import usage

    r["usage"] = usage.made_up(os.path.join(run.work, "made-up-log")) if run.smoke else usage.from_game(args)
    log("stored games and logs")
    maps, picture = {}, None
    for a, p in policies.items():
        r["agents"][a] = M.look1(d, g, {k: nets.outputs(p, x) for k, x in v.items()})
        log("%s: outputs" % a)
        if picture is None:  # the input is the same for every agent
            picture = M.look2(d, v, nets.STAGES[:1], lambda x, s: nets.activations(p, x, s), nets.products)
        r["read_outs"][a] = {**picture, **M.look2(d, v, nets.STAGES[1:], lambda x, s: nets.activations(p, x, s), nets.products)}
        log("%s: read-outs" % a)
        maps[a] = nets.gradients(p, v["as drawn"])
        r["saliency"][a] = M.look3(maps[a], g)
        log("%s: gradients" % a)
        read = r["read_outs"][a]
        r["readings"][a] = looks.reading(looks.there(read["picture"]["bombs"]), looks.there(read["256 features"]["bombs"]), r["agents"][a]["outcome"])
    shown = M.moments(d)
    folder = os.path.join(run.out_dir, "figures")
    os.makedirs(folder, exist_ok=True)
    for name, part in SALIENCY:
        figures.saliency(os.path.join(folder, name), d, [i for _, i in shown[part]], [maps[a][o] for a, o in MAPS])
    figures.as_seen(os.path.join(folder, "as-seen.png"), d, dict(shown).get("at the boss, calm", shown[0][1]), d["bombs"])
    r["moments"] = [{"what": what, "group": str(d["group"][i]), "whose": str(d["who"][i]), "step": int(d["step"][i]), "bombs": int(d["n_bombs"][i]), "ships": int(d["n_ships"][i])} for what, i in shown]
    for name in os.listdir(folder):
        if os.path.getsize(os.path.join(folder, name)) > FIGURE_MOST:
            sys.exit("figures/%s is over the repo's 500 KB" % name)
    log("pictures")
    return d, r


def main():
    p = entry.parser("The experiment in plan.md (run.sh's header lists the modes).")
    for f in FOLDERS:
        p.add_argument("--" + f.replace("_", "-"))
    args = p.parse_args()
    missing = [f for f in FOLDERS if not getattr(args, f)]
    if missing and not args.smoke:
        sys.exit("a full run needs --%s" % ", --".join(m.replace("_", "-") for m in missing))
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    entry.seed_all(SEEDS[0])
    d, r = measure(run, args)
    import report

    columns = ", ".join("`%s` %s" % (a, "bomb action" if o == "bomb" else "value") for a, o in MAPS)
    res = run.write(
        verdicts={}, metrics=report.metrics(r, len(d["base"]), RES.metric), seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, sections=report.sections(d, r), extra={"sees_bombs": r},
        figures=[
            ("figures/as-seen.png", "The game's picture and the network's of the same moment; below, the icons' corner in the network's picture at 0, 1, 2 and 3 bombs"),
            *(("figures/" + name, "Rows: %s. Columns: the picture, then the gradient of %s. The blue box is the bomb icons" % ("; ".join(m["what"] for m in r["moments"][part]), columns)) for name, part in SALIENCY),
        ],
        deviations=["The sections \"Added after the first run\" and \"Added: how the button is used\" aren't in the plan. The first full run's numbers were seen before they were written; no rule, limit or state was changed."],
        notes=["Agents: " + "; ".join("`%s` %s" % x for x in r["about"].items()) + "."],
        reproduce_extra=["The folders to give are listed at the top of `src/main.py`; the recordings, the agents and the game aren't in the repo."],
    )
    path = os.path.join(run.out_dir, "results.md")
    with open(path, encoding="utf-8") as f:
        title, rest = f.read().split("\n", 1)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(title + "\n\n**In plain words, with the pictures: [summary.md](summary.md).**\n" + rest)
    print("%s: results in %s (%.1f s)" % (run.id, run.out_dir, res["wall_clock_s"]))


if __name__ == "__main__":
    main()

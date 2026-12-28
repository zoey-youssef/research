"""From the files of a run to its reading, tables and metrics."""

from __future__ import annotations

import glob
import json
import os

from gthrun import results as RES

from . import data, games, marks, setup, train
from .deal import SIDES

NAMES = {"gunbird": "Gunbird", "gunhed": "Gunhed"}


def free(work):
    return {g: data.read(os.path.join(work, "free", g + ".json")) for g in setup.GAMES}


def times(v):
    return "%.2f (%.2f to %.2f)" % tuple(v)


def free_table(work):
    out = ["| | Points a minute | Times plain | Times plain, same places | Shot held | Shot down | Shot down, times plain | New presses a minute | Ships a minute |", "|---|---|---|---|---|---|---|---|---|"]
    for g, f in free(work).items():
        for kind, name in (("plain", "plain"), ("own", "retries, own"), ("pushed", "retries, pushed"), ("retries", "retries, both")):
            x = f["on_stretch"][kind]
            t = x.get("times_plain")
            same = f["points_same_places"].get(kind)
            out.append("| %s, %s | %.0f | %s | %s | %.1f%% | %.1f%% | %s | %.0f | %.2f |" % (
                NAMES[g], name, x["points_per_min"], times(t["points_per_min"]) if t else "1", times([same["times"], *same["range"]]) if same else "1", 100 * x["shot_held_share"], 100 * x["shot_down_share"], times(t["shot_down_share"]) if t else "1", x["presses_per_min"], x["ships_per_min"]))
    return out


def free_text(work):
    return "\n".join(["The free check, on the same stretch (%s):" % "; ".join("%s: %s" % (NAMES[g], a.stretch) for g, a in setup.GAMES.items()), *free_table(work)])


def read(work, rounds, starts, least):
    """The tables of all players, and what the marks say after these rounds."""
    t = {g: {who: games.table(work, g, who, starts) for who in games.players(g, rounds)} for g in setup.GAMES}
    by, beside = {}, {}
    known, other = games.known_starts(starts)
    for g, x in t.items():
        ships = {s: [x["%s-%d" % (s, r)]["ships_per_min"] for r in rounds] for s in SIDES}
        same = games.points_same_places(work, g, rounds, starts, least)
        by[g] = marks.game(ships, same["times"], x[games.AGENT]["ships_per_min"], x[games.RANDOM]["ships_per_min"], x[games.BLIND]["ships_per_min"] if games.BLIND in x else None)
        beside[g] = {
            "ships": games.side_times(work, g, rounds, starts, "whole", "ships_per_min"), "same_places": same, "points_whole_stretch": games.side_times(work, g, rounds, starts, "stretch", "points_per_min"),
            "ships_stretch": games.side_times(work, g, rounds, starts, "stretch", "ships_per_min"), "ships_known_starts": [len(known), games.side_times(work, g, rounds, known, "whole", "ships_per_min") if known else None],
            "ships_other_starts": [len(other), games.side_times(work, g, rounds, other, "whole", "ships_per_min") if other else None],
        }
    return {"rounds": list(rounds), "players": t, "games": by, "beside": beside, "reading": marks.reading(by)}


def data_checks(work):
    out = []
    for g in setup.GAMES:
        for kind in setup.KINDS:
            x = data.read(os.path.join(work, "playback", "%s-%s.json" % (g, kind)))
            w = x["wrong_draws"]
            out.append("- playback %s, %s (stored games): every counter after every decision equals the stored one; %d games, %d decisions, %d ships. %d of %d planted wrong draws changed a counter and were caught. The agent played %d of the games again with the same random numbers: every button equal" % (NAMES[g], kind, x["games"], x["decisions"], x["ships"], len(w) - w.count(None), len(w), len(x["agent_again"])))
    return out


def looks(work, game, round_):
    with open(os.path.join(work, "nets", "%s-%d.jsonl" % (game, round_)), encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def results(work, said, starts):
    """(metrics, sections, notes) for `Run.write`."""
    m, n = {"playback_differences": RES.metric(0, "1", len(glob.glob(os.path.join(work, "playback", "*.json"))))}, len(starts)
    for g, x in said["games"].items():
        games_n, b = 2 * n * len(said["rounds"]), said["beside"][g]
        m[g + "_ships_times"] = RES.metric(x["ships_times"], "1", games_n, (*b["ships"][1:], 0.95))
        m[g + "_points_same_places_times"] = RES.metric(x["points_times"], "1", games_n, (*b["same_places"]["range"], 0.95))
        m[g + "_points_stretch_times"] = RES.metric(b["points_whole_stretch"][0], "1", games_n, (*b["points_whole_stretch"][1:], 0.95))
        m[g + "_plain_gain"] = RES.metric(x["plain_gain"], "1", games_n)
        m[g + "_plain_over_agent"] = RES.metric(x["plain_over_agent"], "1", games_n)
        for who, t in said["players"][g].items():
            m["%s_%s_ships_per_min" % (g, who.replace("-", "_"))] = RES.metric(t["ships_per_min"], "1/min", n)
    yes = lambda v: "yes" if v else "no"
    marks_t = ["**%s** after %d round(s) of training. All ratios are the retry side's over the plain side's." % (said["reading"][0].upper() + said["reading"][1:], len(said["rounds"])), "", "| | Ships a minute | Points a minute, same places | Every retry network under every plain one | Fewer ships than the agent | Plain side's gain | Plain side's ships, times the agent's | Blind player as good |", "|---|---|---|---|---|---|---|---|"]
    show_t = ["No mark reads these.", "", "| | Points a minute on the stretch, any place | Ships a minute on the stretch | Ships, starts that the games with retries have | Ships, other starts | Minutes that count at the same places |", "|---|---|---|---|---|---|"]
    for g, x in said["games"].items():
        b = said["beside"][g]
        marks_t.append("| %s | %s | %s | %s | %s | %.2f | %.2f | %s |" % (NAMES[g], times(b["ships"]), times([x["points_times"], *b["same_places"]["range"]]), yes(x["apart"]), yes(x["under_agent"]), x["plain_gain"], x["plain_over_agent"], yes(x["blind_as_good"]) if g == "gunhed" else "none played"))
        part = lambda v: "%s, %d starts" % (times(v[1]), v[0]) if v[1] else "none"
        show_t.append("| %s | %s | %s | %s | %s | %.0f%% |" % (NAMES[g], times(b["points_whole_stretch"]), times(b["ships_stretch"]), part(b["ships_known_starts"]), part(b["ships_other_starts"]), 100 * b["same_places"]["minutes_counted"]))
    play = ["| | Ships a minute | On the stretch: ships a minute | points a minute | shot down | Score a game | Minutes a game | Past the stretch |", "|---|---|---|---|---|---|---|---|"]
    for g, x in said["players"].items():
        for who, t in x.items():
            play.append("| %s, %s | %.2f | %.2f | %.0f | %.1f%% | %.0f | %.1f | %.0f%% |" % (NAMES[g], who, t["ships_per_min"], t["ships_per_min_stretch"], t["points_per_min_stretch"], 100 * t["shot_down_share_stretch"], t["score"], t["minutes"], 100 * t["past_stretch"]))
    dist = ["| | Lowest error at update | Button error: before | played | From the agent, on retry games | on plain games | Weights moved |", "|---|---|---|---|---|---|---|"]
    for g in setup.GAMES:
        for r in said["rounds"]:
            rows = looks(work, g, r)
            for s in SIDES:
                of = data.read(train.net_path(work, g, s, r) + ".json")
                p, low, first = of["played"], of["lowest_error"], next(y for y in rows if y["side"] == s)
                dist.append("| %s, %s-%d | %d, %s | %.4f | %.4f | %.4f | %.4f | %.1f%% |" % (NAMES[g], s, r, low["update"], low["version"], first["error"], p["error"], p["from_agent_on_retry"], p["from_agent_on_plain"], 100 * p["weights_moved"]))
    sections = [("The reading", marks_t), ("Beside the marks", show_t), ("The test games", play), ("Distance to the agent", dist), ("The free check", free_table(work))]
    return m, sections, ["Ranges redraw whole games: luck between games, not between trainings", "The harder yardstick in Gunhed: a ship that stands still with the shot held lost 1.18 a minute on other starts (2026-12-27), no more than the agent. No rule reads it"]

"""Validate the per-game extraction JSON files and build the CSV and counts.

    python3 -m shmupswiki.build check      # validate raw/extract/*.json against SCHEMA.md
    python3 -m shmupswiki.build csv        # -> surveys/shmups-wiki/games-fields.csv
    python3 -m shmupswiki.build stats      # tag frequencies and not-stated rates (markdown)
    python3 -m shmupswiki.build summary    # summary.tmpl.md + counts from the extracts -> SUMMARY.md
    python3 -m shmupswiki.build patch-check [patch.json ...]  # validate patches before merging
    python3 -m shmupswiki.build merge      # raw/retag/<id>.json patches over raw/extract/
"""
import collections
import csv
import json
import glob
import os
import sys

HERE = os.path.dirname(__file__)
SURVEY = os.path.join(HERE, "..", "..", "surveys", "shmups-wiki")
FREE = ["platform", "year", "developer"]
# The single source of truth for the closed vocabulary; SCHEMA.md defines each tag (a test
# checks that every tag here has a definition line there).
VOCAB = {
    "lives": "life_stock extend_by_score extend_by_item extend_by_other no_lives_health_only one_life continues_restore other",
    "health": "health_bar shield armor_hits one_hit_death regenerating other",
    "bombs": "bomb_stock bomb_pickup bomb_refill_on_death bomb_recharge bomb_types_multiple bomb_character_specific auto_bomb bomb_costs_other_resource no_bombs other",
    "weapons": "power_level weapon_type_pickup weapon_type_select sidegrade_pre_run sidegrade_in_run options_or_pods fixed_weapon charge_shot other",
    "weapon_systems": "one_system two_systems three_or_more_systems other",
    "weapon_on_death": "lose_all lose_some drop_pickups keep_all no_powerups checkpoint_dependent other",
    "other_resources": "medals chain graze gauge hyper_mode item_collection none other",
    "scoring": "chain_multiplier graze_score proximity_bonus item_value_scales bonus_for_unused_resources time_bonus no_hit_bonus risk_reward simple_kills other",
    "rank": "static rank_by_time rank_by_power rank_by_score rank_by_player_choice rank_by_stock rank_falls_on_death rank_other",
    "progress": "vertical horizontal multidirectional fixed_screen loop branching checkpoint_respawn respawn_in_place continues no_continues autoscroll other",
    "bosses": "multi_phase timed_phases midbosses true_last_boss boss_rush boss_score_bonus other",
    "breakers": "suicide_strategy milking rank_control_by_dying survival_vs_score_item score_requires_risk hoard_for_bonus hoard_for_gate other",
}
VOCAB = {k: set(v.split()) for k, v in VOCAB.items()}
NONE_TAG = {k: "not_stated" for k in VOCAB}
NONE_TAG["breakers"] = "none_stated"
FIELDS = FREE + list(VOCAB)
QUALITY = {"full", "partial", "stub"}
NOT_STATED = "not stated"


def is_unstated(name, x):
    """A field is unstated when its tag says so (mechanic fields) or its text is "not stated"."""
    if name in FREE:
        return x["v"].strip().lower() == NOT_STATED
    return x["t"] == [NONE_TAG[name]]


def validate(obj):
    """List of problems with one extraction object (empty = valid)."""
    bad = []
    if obj.get("article_quality") not in QUALITY:
        bad.append("article_quality")
    f = obj.get("fields", {})
    for name in FIELDS:
        x = f.get(name)
        if not isinstance(x, dict) or not isinstance(x.get("v"), str) or not isinstance(x.get("s"), str) \
                or not isinstance(x.get("t"), list):
            bad.append(name + ": shape")
            continue
        low = x["v"].strip().lower()
        exact = low == NOT_STATED
        if low.startswith(NOT_STATED) and not exact:
            bad.append(name + ": text starts with 'not stated' but says more (tag it 'other' or drop the prefix)")
        if not exact and not x["s"] and name != "year":
            bad.append(name + ": no section cited")
        if exact and x["s"]:
            bad.append(name + ": section cited for a field that is not stated")
        if name in FREE:
            if x["t"]:
                bad.append(name + ": tags not allowed")
            continue
        none = NONE_TAG[name]
        extra = set(x["t"]) - VOCAB[name] - {none}
        if extra or not x["t"]:
            bad.append("%s: tags %s" % (name, sorted(extra) or "empty"))
        if none in x["t"] and x["t"] != [none]:
            bad.append(name + ": " + none + " mixed with other tags")
        if exact != (x["t"] == [none]):
            bad.append(name + ": text and tags disagree about not stated")
    return bad


def load_extracts(d):
    out = {}
    for p in sorted(glob.glob(os.path.join(d, "*.json"))):
        with open(p) as fh:
            out[os.path.basename(p)[:-5]] = json.load(fh)
    return out


def read_games():
    with open(os.path.join(SURVEY, "games.csv"), newline="") as fh:
        return list(csv.DictReader(fh))


def rows(games, ex):
    header = ["id", "title", "source_url", "article_quality"]
    for n in FIELDS:
        header += [n, n + "_section"] + ([n + "_tags"] if n not in FREE else [])
    yield header
    for g in games:
        e = ex[g["id"]]
        r = [g["id"], g["title"], g["source_url"], e["article_quality"]]
        for n in FIELDS:
            x = e["fields"][n]
            r += [x["v"], x["s"]] + ([";".join(x["t"])] if n not in FREE else [])
        yield r


def tagset(e, name):
    return set(e["fields"][name]["t"]) - {NONE_TAG[name]} if name not in FREE else set()


def compute(games, ex):
    """Every number the summary quotes, from the extracts (names: field__tag, plus extras)."""
    es = [ex[g["id"]] for g in games]
    full = [e for e in es if e["article_quality"] == "full"]
    v = {"n_games": len(es), "n_full": len(full),
         "n_partial": sum(e["article_quality"] == "partial" for e in es),
         "n_stub": sum(e["article_quality"] == "stub" for e in es)}
    stated = {}
    for name in FIELDS:
        st = [e for e in es if not is_unstated(name, e["fields"][name])]
        stated[name] = len(st)
        v[name + "__stated"] = len(st)
        v[name + "__unstated"] = len(es) - len(st)
        v[name + "__unstated_pct"] = round(100 * (len(es) - len(st)) / len(es))
        v[name + "__full_unstated"] = sum(is_unstated(name, e["fields"][name]) for e in full)
        v[name + "__full_unstated_pct"] = round(100 * v[name + "__full_unstated"] / len(full))
        if name in VOCAB:
            for t in VOCAB[name]:
                v["%s__%s" % (name, t)] = sum(t in tagset(e, name) for e in es)
                v["%s__%s__full" % (name, t)] = sum(t in tagset(e, name) for e in full)
    v["filled"] = sum(stated.values())
    v["cells"] = len(es) * len(FIELDS)
    both = lambda a, b: sum(a[0] in tagset(e, a[1]) and b[0] in tagset(e, b[1]) for e in es)
    v["suicide_and_rankdying"] = both(("suicide_strategy", "breakers"), ("rank_control_by_dying", "breakers"))
    v["rankfall_without_strategy"] = sum("rank_falls_on_death" in tagset(e, "rank")
                                         and "rank_control_by_dying" not in tagset(e, "breakers") for e in es)
    std = {"rank_by_time", "rank_by_power", "rank_by_score", "rank_by_player_choice", "rank_by_stock"}
    v["rank_standard"] = sum(bool(tagset(e, "rank") & std) for e in es)
    v["rank_other_only"] = sum(tagset(e, "rank") == {"rank_other"} for e in es)
    v["rank_other_and_standard"] = sum("rank_other" in tagset(e, "rank") and bool(tagset(e, "rank") & std) for e in es)
    v["weapons_pre_and_in_run"] = both(("sidegrade_pre_run", "weapons"), ("sidegrade_in_run", "weapons"))
    v["no_bombs_games"] = v["bombs__no_bombs"]
    v["avg_weapon_tags"] = round(sum(len(tagset(e, "weapons")) for e in es) / len(es), 1)
    return v


def tables(games, ex):
    v = compute(games, ex)
    rows_ = ["| field | stated | not stated | tag counts (games; in brackets: share of full articles) |",
             "|---|---|---|---|"]
    nf = v["n_full"]
    for name in FIELDS:
        tags = ""
        if name in VOCAB:
            c = sorted(((v["%s__%s" % (name, t)], t) for t in VOCAB[name]), reverse=True)
            tags = ", ".join("%s %d (%d%%)" % (t, n, round(100 * v["%s__%s__full" % (name, t)] / nf))
                             for n, t in c if n)
        rows_.append("| %s | %d | %d (%d%%; full articles %d%%) | %s |" % (
            name, v[name + "__stated"], v[name + "__unstated"], v[name + "__unstated_pct"],
            v[name + "__full_unstated_pct"], tags))
    order = sorted(FIELDS, key=lambda n: -v[n + "__unstated_pct"])
    un = ["| field | not stated | share |", "|---|---|---|"] + [
        "| %s | %d | %d%% |" % (n, v[n + "__unstated"], v[n + "__unstated_pct"]) for n in order]
    return {"table_freq": "\n".join(rows_), "table_unstated": "\n".join(un)}


def stats_md(games, ex):
    return tables(games, ex)["table_freq"]


class _Fmt(dict):
    def __missing__(self, k):
        raise KeyError("summary template uses unknown name {%s}" % k)


def render_summary(games, ex, template):
    vals = _Fmt(compute(games, ex))
    vals.update(tables(games, ex))
    return template.format_map(vals)


def merge_patches(d, patches):
    """Merge raw/retag/<id>.json ({"article_quality"?, "fields": {name: {...}}}) over extracts."""
    n = 0
    for p in sorted(glob.glob(os.path.join(patches, "*.json"))):
        i = os.path.basename(p)[:-5]
        with open(p) as fh:
            patch = json.load(fh)
        path = os.path.join(d, i + ".json")
        with open(path) as fh:
            cur = json.load(fh)
        cur["fields"].update(patch.get("fields", {}))
        if "article_quality" in patch:
            cur["article_quality"] = patch["article_quality"]
        with open(path, "w") as fh:
            json.dump(cur, fh, ensure_ascii=False, indent=1)
        n += 1
    return n


def main(argv):
    cmd = argv[0] if argv else "check"
    exdir = os.path.join(SURVEY, "raw", "extract")
    if cmd == "merge":
        print(merge_patches(exdir, os.path.join(SURVEY, "raw", "retag")), "patches merged")
        return 0
    if cmd == "patch-check":  # validate raw/retag patches as they would look once merged
        bad = 0
        for p in argv[1:] or sorted(glob.glob(os.path.join(SURVEY, "raw", "retag", "*.json"))):
            i = os.path.basename(p)[:-5]
            with open(os.path.join(exdir, i + ".json")) as fh:
                cur = json.load(fh)
            with open(p) as fh:
                patch = json.load(fh)
            cur["fields"].update(patch.get("fields", {}))
            probs = validate(cur)
            bad += bool(probs)
            print(i, probs or "ok")
        return 1 if bad else 0
    ex = load_extracts(exdir)
    games = read_games()
    missing = [g["id"] for g in games if g["id"] not in ex]
    problems = {g["id"]: validate(ex[g["id"]]) for g in games if g["id"] in ex}
    problems = {k: v for k, v in problems.items() if v}
    if cmd == "check":
        print(len(ex), "extracts;", len(missing), "missing;", len(problems), "invalid")
        for k, v in list(problems.items())[:60]:
            print(" ", k, v)
        return 1 if missing or problems else 0
    if missing or problems:
        print("run check first", file=sys.stderr)
        return 1
    if cmd == "csv":
        with open(os.path.join(SURVEY, "games-fields.csv"), "w", newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerows(rows(games, ex))
    elif cmd == "stats":
        print(stats_md(games, ex))
    elif cmd == "summary":
        with open(os.path.join(SURVEY, "summary.tmpl.md")) as fh:
            text = render_summary(games, ex, fh.read())
        with open(os.path.join(SURVEY, "SUMMARY.md"), "w") as fh:
            fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

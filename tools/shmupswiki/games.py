"""Pick the game articles out of the cached wikitext and write one input file per game.

    python3 -m shmupswiki.games      # -> surveys/shmups-wiki/games.csv, raw/games/<slug>.txt

A page is a game when it has a {{GameInfobox}} or {{VideoIndex}} template, or is in EXTRA
(game articles that lack both, picked by hand from the 101 pages without either; the
rest are companies, people, glossary or guides). Subpages (/Strategy, /Bosses, ...) of a
game are appended to its input; /Video Index and /Gallery are skipped (links and images).
"""
import csv
import glob
import json
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(__file__)
SURVEY = os.path.join(HERE, "..", "..", "surveys", "shmups-wiki")
RAW = os.path.join(SURVEY, "raw")
SKIP_SUB = {"Video Index", "Gallery"}
EXTRA = """ALLTYNEX Second|Aeon Zenith|Alternative Sphere|Apare Usapie!|Arteus Victus|Blaynix|
Cotton 2: Magical Night Dreams|Danmaku Death|DoDonPachi DaiFukkatsu Ver 1.0|
DoDonPachi DaiFukkatsu Ver 1.5|DoDonPachi MAXIMUM|EX -Extra-|G-Stream G2020|
Galshell: Blood Red Skies|Harmful Park|Hellsinker|Soldier Force|Steel Empire|Tiny XEVIVOS|
TWilight INSanity|TWilight refrAIN|World of Twain|XCUTE(me) Demo|Xenoslaive Overdrive|Xyanide|
Zakesta|Vastynex|弾幕の器""".replace("\n", "").split("|")


def load(raw=RAW):
    d = {}
    for f in sorted(glob.glob(os.path.join(raw, "wikitext-*.json"))):
        with open(f) as fh:
            d.update(json.load(fh))
    return d


def is_subpage(title, titles):
    """A title is a subpage when the part before its last "/" is itself a page ("F/A" is not)."""
    return "/" in title and title.rsplit("/", 1)[0] in titles


def is_game(title, text, titles=()):
    return not is_subpage(title, titles) and ("GameInfobox" in text or "VideoIndex" in text or title in EXTRA)


def clean(text):
    """Drop markup that carries no mechanics (refs, file embeds, comments) to save tokens."""
    text = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"\[\[(?:File|Image):[^\]]*(?:\[\[[^\]]*\]\][^\]]*)*\]\]", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "game"


def game_input(title, pages):
    parts = ["# ARTICLE: %s\n\n%s" % (title, clean(pages[title]["text"]))]
    for t in sorted(pages):
        if t.startswith(title + "/") and t.split("/")[-1] not in SKIP_SUB and "/" not in t[len(title) + 1:]:
            parts.append("# SUBPAGE: %s\n\n%s" % (t, clean(pages[t]["text"])))
    return "\n\n".join(parts)


def url(title):
    return "https://shmups.wiki/library/" + urllib.parse.quote(title.replace(" ", "_"), safe="/:!'(),")


def main():
    pages = load()
    games = sorted(t for t, v in pages.items() if is_game(t, v["text"], pages))
    out = os.path.join(RAW, "games")
    os.makedirs(out, exist_ok=True)
    seen = {}
    with open(os.path.join(SURVEY, "games.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "title", "source_url", "revid", "wikitext_chars"])
        for t in games:
            s = slug(t)
            assert s not in seen, (s, t, seen[s])
            seen[s] = t
            txt = game_input(t, pages)
            with open(os.path.join(out, s + ".txt"), "w") as g:
                g.write(txt)
            w.writerow([s, t, url(t), pages[t]["revid"], len(txt)])
    print(len(games), "games")


if __name__ == "__main__":
    sys.exit(main())

"""Scrape Shmups Wiki (CC BY-SA 4.0) wikitext through its MediaWiki API.

Politeness: API only, at most one request per second, generic User-Agent, resumable
(pages already cached are not fetched again). Raw wikitext goes to a git-ignored cache
(default: surveys/shmups-wiki/raw/), never committed.

    python3 -m shmupswiki.scrape list              # allpages, main namespace -> pages.json
    python3 -m shmupswiki.scrape fetch [--subpages]  # wikitext -> raw/<n>.json batches
    python3 -m shmupswiki.scrape stats

Run from tools/ (or with PYTHONPATH=tools). Stdlib only.
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = "https://shmups.wiki/api.php"
USER_AGENT = "research-survey-bot"
MIN_INTERVAL = 1.0
BATCH = 50  # titles per revisions request (MediaWiki limit for content)

DEFAULT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "surveys", "shmups-wiki", "raw")

_last = [0.0]
requests_made = [0]
_now = time.monotonic  # tests replace these two with a fake clock
_sleep = time.sleep


def api_get(params, fetch=None):
    """One API request, rate limited. `fetch` is injectable for tests."""
    params = dict(params, format="json", formatversion="2")
    url = API + "?" + urllib.parse.urlencode(params)
    wait = MIN_INTERVAL - (_now() - _last[0])
    if wait > 0:
        _sleep(wait)
    _last[0] = _now()
    requests_made[0] += 1
    if fetch is not None:
        return fetch(url)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # network/5xx: back off and retry
            print("retry", attempt, e, file=sys.stderr)
            _sleep(5 * (attempt + 1))
    raise RuntimeError("API request failed: " + url)


def list_pages(fetch=None):
    """All main-namespace page titles (redirects excluded)."""
    titles, cont = [], {}
    while True:
        d = api_get(dict(action="query", list="allpages", apnamespace=0, aplimit=500,
                         apfilterredir="nonredirects", **cont), fetch)
        titles += [p["title"] for p in d["query"]["allpages"]]
        if "continue" not in d:
            return titles
        cont = d["continue"]


def parse_revisions(d):
    """{title: {"revid", "timestamp", "text"}} from a revisions response (main slot)."""
    out = {}
    for p in d.get("query", {}).get("pages", []):
        revs = p.get("revisions")
        if p.get("missing") or not revs:
            continue
        r = revs[0]
        text = r["slots"]["main"]["content"] if "slots" in r else r.get("content", "")
        out[p["title"]] = {"revid": r["revid"], "timestamp": r.get("timestamp"), "text": text}
    return out


def fetch_batch(titles, fetch=None):
    d = api_get(dict(action="query", prop="revisions", rvprop="ids|timestamp|content",
                     rvslots="main", titles="|".join(titles)), fetch)
    got = parse_revisions(d)
    # The API truncates a response that is too large and says so via "continue": ask again
    # for the titles it skipped (one at a time when only one remains and it still fails).
    missing = [t for t in titles if t not in got and t not in _normalized(d)]
    if missing and len(missing) < len(titles):
        got.update(fetch_batch(missing, fetch))
    elif missing and len(missing) > 1:
        half = len(missing) // 2
        got.update(fetch_batch(missing[:half], fetch))
        got.update(fetch_batch(missing[half:], fetch))
    return got


def _normalized(d):
    """Titles the API reports as missing (deleted since listing): not worth retrying."""
    return {p["title"] for p in d.get("query", {}).get("pages", []) if p.get("missing")}


def cached_titles(outdir):
    have = set()
    for name in os.listdir(outdir):
        if name.startswith("wikitext-") and name.endswith(".json"):
            with open(os.path.join(outdir, name)) as f:
                have |= set(json.load(f))
    return have


def fetch_all(titles, outdir, fetch=None):
    os.makedirs(outdir, exist_ok=True)
    todo = [t for t in titles if t not in cached_titles(outdir)]
    n = len(os.listdir(outdir))
    for i in range(0, len(todo), BATCH):
        got = fetch_batch(todo[i:i + BATCH], fetch)
        path = os.path.join(outdir, "wikitext-%05d.json" % (n + i // BATCH))
        with open(path + ".tmp", "w") as f:
            json.dump(got, f)
        os.replace(path + ".tmp", path)  # atomic: a killed run never leaves a half batch
        print("fetched", min(i + BATCH, len(todo)), "/", len(todo), file=sys.stderr)
    left = [t for t in titles if t not in cached_titles(outdir)]
    if left:  # deleted since listing, or the API never returned them
        print("NOT cached (%d): %s" % (len(left), "; ".join(left[:20])), file=sys.stderr)
    return len(todo)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "fetch", "stats"])
    ap.add_argument("--dir", default=DEFAULT_DIR)
    ap.add_argument("--subpages", action="store_true", help="also fetch titles containing '/'")
    a = ap.parse_args(argv)
    os.makedirs(a.dir, exist_ok=True)
    plist = os.path.join(a.dir, "pages.json")
    if a.cmd == "list":
        t = list_pages()
        with open(plist, "w") as f:
            json.dump(t, f)
        print(len(t), "pages;", requests_made[0], "requests")
    elif a.cmd == "fetch":
        with open(plist) as f:
            titles = json.load(f)
        if not a.subpages:
            titles = [t for t in titles if "/" not in t]
        n = fetch_all(titles, a.dir)
        print(n, "fetched;", requests_made[0], "requests")
    else:
        print(len(cached_titles(a.dir)), "cached pages")


if __name__ == "__main__":
    main()

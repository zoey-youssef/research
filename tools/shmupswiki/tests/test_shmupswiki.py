import json
import os
import tempfile
import unittest
import urllib.parse

from shmupswiki import build, games, scrape

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def fixture():
    with open(os.path.join(FIX, "revisions.json")) as f:
        return json.load(f)


class ScrapeTests(unittest.TestCase):
    def test_parse_revisions_skips_missing(self):
        got = scrape.parse_revisions(fixture())
        self.assertEqual(list(got), ["Sample Game"])
        self.assertEqual(got["Sample Game"]["revid"], 42)
        self.assertIn("Three bombs", got["Sample Game"]["text"])

    def test_fetch_all_is_resumable_and_offline(self):
        urls = []

        def fake(url):
            urls.append(url)
            return fixture()

        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(scrape.fetch_all(["Sample Game"], d, fake), 1)
            self.assertEqual(scrape.fetch_all(["Sample Game"], d, fake), 0)  # cached
        self.assertEqual(len(urls), 1)
        self.assertIn("titles=Sample+Game", urls[0])


class RateAndTruncationTests(unittest.TestCase):
    def setUp(self):
        self.t = [100.0]
        self.sleeps = []
        self._old = (scrape._now, scrape._sleep, scrape._last[0])
        scrape._now = lambda: self.t[0]
        scrape._sleep = lambda s: (self.sleeps.append(s), self.t.__setitem__(0, self.t[0] + s))
        scrape._last[0] = 0.0

    def tearDown(self):
        scrape._now, scrape._sleep, scrape._last[0] = self._old

    def test_at_most_one_request_per_second(self):
        for _ in range(3):
            scrape.api_get({"action": "query"}, lambda url: {})
            self.t[0] += 0.25  # a fast caller: 0.25 s of work between requests
        self.assertEqual(len(self.sleeps), 2)
        self.assertTrue(all(abs(s - 0.75) < 1e-9 for s in self.sleeps), self.sleeps)

    def test_truncated_response_is_requested_again(self):
        def page(title, rev):
            return {"pageid": rev, "ns": 0, "title": title, "revisions": [
                {"revid": rev, "timestamp": "t", "slots": {"main": {"content": title + " text"}}}]}

        calls = []

        def fake(url):  # first response holds only the first of three titles
            calls.append(url)
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["titles"][0].split("|")
            have = q[:1] if len(calls) == 1 else q
            return {"continue": {"rvcontinue": "x"}, "query": {"pages": [page(t, i) for i, t in enumerate(have, 1)]}}

        got = scrape.fetch_batch(["A", "B", "C"], fake)
        self.assertEqual(sorted(got), ["A", "B", "C"])
        self.assertEqual(len(calls), 2)
        self.assertIn("titles=B%7CC", calls[1])

    def test_deleted_title_is_not_retried_forever(self):
        fake = lambda url: {"query": {"pages": [{"title": "Gone", "missing": True}]}}
        self.assertEqual(scrape.fetch_batch(["Gone"], fake), {})


class GamesTests(unittest.TestCase):
    def setUp(self):
        self.pages = scrape.parse_revisions(fixture())

    def test_is_game_and_clean(self):
        t = self.pages["Sample Game"]["text"]
        self.assertTrue(games.is_game("Sample Game", t))
        self.assertFalse(games.is_game("Sample Game/Strategy", t, {"Sample Game"}))
        self.assertFalse(games.is_game("Capcom", "A company."))
        c = games.clean(t)
        self.assertNotIn("<ref>", c)
        self.assertNotIn("File:", c)
        self.assertIn("Three bombs", c)

    def test_slash_title_with_no_parent_is_not_a_subpage(self):
        self.assertTrue(games.is_game("F/A", "{{GameInfobox}}", {"F/A"}))
        self.assertTrue(games.is_subpage("Foo/Strategy", {"Foo"}))
        self.assertFalse(games.is_game("Foo/Strategy", "{{GameInfobox}}", {"Foo"}))

    def test_url_is_percent_encoded(self):
        self.assertEqual(games.url("Märchen Adventure Cotton 100%"),
                         "https://shmups.wiki/library/M%C3%A4rchen_Adventure_Cotton_100%25")
        self.assertEqual(games.url("1941: Counter Attack"), "https://shmups.wiki/library/1941:_Counter_Attack")

    def test_subpages_appended_but_not_video_index(self):
        p = dict(self.pages)
        p["Sample Game/Strategy"] = {"text": "Tip."}
        p["Sample Game/Video Index"] = {"text": "links"}
        txt = games.game_input("Sample Game", p)
        self.assertIn("SUBPAGE: Sample Game/Strategy", txt)
        self.assertNotIn("links", txt)


def valid():
    f = {n: {"v": "x", "s": "Sec", "t": [sorted(build.VOCAB[n])[0]]} for n in build.VOCAB}
    for n in build.FREE:
        f[n] = {"v": "x", "s": "Sec", "t": []}
    return {"article_quality": "full", "fields": f}


class BuildTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(build.validate(valid()), [])

    def test_rejects_unknown_tag_and_uncited_fact(self):
        o = valid()
        o["fields"]["bombs"]["t"] = ["nuke"]
        o["fields"]["lives"]["s"] = ""
        bad = build.validate(o)
        self.assertEqual(len(bad), 2, bad)

    def test_text_and_tags_must_agree_about_not_stated(self):
        o = valid()
        o["fields"]["rank"] = {"v": "not stated; rank rises later", "s": "Loops", "t": ["not_stated"]}
        self.assertTrue(build.validate(o))
        o["fields"]["rank"] = {"v": "Rank rises later", "s": "Loops", "t": ["not_stated"]}
        self.assertTrue(build.validate(o))
        o["fields"]["platform"] = {"v": "not stated; PC", "s": "", "t": []}
        self.assertTrue(build.validate(o))

    def test_unstated_is_counted_by_tag(self):
        o = valid()
        o["fields"]["rank"] = {"v": "not stated", "s": "", "t": ["not_stated"]}
        g = [{"id": "a", "title": "A", "source_url": "u"}]
        v = build.compute(g, {"a": dict(o, article_quality="full")})
        self.assertEqual(v["rank__unstated"], 1)
        self.assertEqual(v["lives__unstated"], 0)

    def test_every_tag_is_defined_in_schema(self):
        with open(os.path.join(build.SURVEY, "SCHEMA.md")) as f:
            text = f.read()
        for field, tags in build.VOCAB.items():
            for t in tags | {build.NONE_TAG[field]}:
                self.assertIn("`%s`" % t, text, field)

    def test_summary_template_rejects_unknown_names(self):
        g = [{"id": "a", "title": "A", "source_url": "u"}]
        ex = {"a": valid()}
        self.assertIn("1 games", build.render_summary(g, ex, "{n_games} games"))
        with self.assertRaises(KeyError):
            build.render_summary(g, ex, "{nope}")

    def test_not_stated(self):
        o = valid()
        o["fields"]["rank"] = {"v": "not stated", "s": "", "t": ["not_stated"]}
        self.assertEqual(build.validate(o), [])
        o["fields"]["rank"]["t"] = ["static"]
        self.assertTrue(build.validate(o))

    def test_csv_rows_and_stats(self):
        g = [{"id": "a", "title": "A", "source_url": "u"}]
        ex = {"a": valid()}
        r = list(build.rows(g, ex))
        self.assertEqual(len(r[0]), len(r[1]))
        self.assertIn("| lives | 1 | 0 (0%; full articles 0%) |", build.stats_md(g, ex))


if __name__ == "__main__":
    unittest.main()

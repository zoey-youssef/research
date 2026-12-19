"""The experiments' results pages: page.json, body.html's placeholders, the site and its clips."""

import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import tempfile
from unittest import mock

from kb import exppage
from kb.repo import Repo
from kb.tests import fixtures
from kb.tests.helpers import RepoTest

DIR = "experiments/%s" % fixtures.EXP
META = DIR + "/page/page.json"
BODY = DIR + "/page/body.html"
RESULTS = """# Results

## Runs

Some text first.

| Run | Time | Cells `n` |
|---|---|---|
| `small` | 1.25 [1.10, 1.40] | 1,000 |
| large | 9.5 (0.3) | 20,000 |
| twice | 1 | 1 |
| twice | 2 | 2 |
| bare | | 5 |

| Run | Other |
|---|---|
| small | 7 |

## Empty

Nothing here.

It ran on 2026-01-03, and `small` took 1,234.5 steps. It won 5 of 9, then 6 of 9.
"""
FILES = {"a-first.mp4": b"first video", "a-first.jpg": b"poster", "b-first.mp4": b"second video",
         "a-last.mp4": b"third video"}
TEXT = """<header>
<h1>Grids & cells</h1>
{{play first}}
<div class="clips">{{clips first}}</div>
</header>
<section><p>It took <b>{{cell results.md | Runs | small | Time}}</b> s.</p>
<div class="clips">{{clips last}}</div></section>
"""


def meta():
    def clip(clip_id, group):
        return {"id": clip_id, "group": group, "title": "Arm " + clip_id[0], "run": "Seed 1",
                "caption": 'It "wins" <b>here</b>.'}
    return {"title": "Grids: how fast?", "summary": "A grid, timed & filmed.", "release": "media-grid-v1",
            "clips": [clip("a-first", "first"), clip("b-first", "first"), clip("a-last", "last")],
            "files": {n: {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in FILES.items()}}


class NumbersTest(RepoTest):
    def cell(self, *args):
        return exppage.table_cell(RESULTS, *args)

    def test_cells(self):
        self.assertEqual(self.cell("Runs", "small", "Time"), "1.25")
        self.assertEqual(self.cell("Runs", "`large`", "Time"), "9.5")
        self.assertEqual(self.cell("Runs", "large", "Cells n"), "20,000")

    def test_cells_that_are_missing_or_ambiguous(self):
        for args, why in ((("Walks", "small", "Time"), "0 headings"), (("Empty", "small", "Time"), "no table"),
                          (("Runs", "medium", "Time"), "0 rows"), (("Runs", "twice", "Time"), "2 rows"),
                          (("Runs", "small", "Other"), "0 columns"), (("Runs", "bare", "Time"), "an empty cell")):
            with self.subTest(args), self.assertRaisesRegex(ValueError, why):
                self.cell(*args)

    def test_numbers_in_text(self):
        for pattern, want in (("ran on <>, and", "2026-01-03"), ("`small` took <> steps", "1,234.5"),
                              ("It won <> of 9", "5"), ("then <> of", "6"), ("steps. It won <>", "5")):
            with self.subTest(pattern):
                self.assertEqual(exppage.find_number(RESULTS, pattern), want)

    def test_numbers_that_are_missing_ambiguous_or_cut(self):
        for pattern, why in (("<> of 9", "there 2 times"), ("took <> hours", "there 0 times"),
                             ("took 1,<> steps", "there 0 times"), ("took <>.5 steps", "there 0 times"),
                             ("took steps", "needs one"), ("<> <>", "needs one"), (" <> ", "no text")):
            with self.subTest(pattern), self.assertRaisesRegex(ValueError, why):
                exppage.find_number(RESULTS, pattern)


class ResultsPageTest(RepoTest):
    def setUp(self):
        super().setUp()
        self.site = os.path.join(tempfile.mkdtemp(prefix="kbsite-"), "site")
        self.addCleanup(shutil.rmtree, os.path.dirname(self.site))
        self.clips = os.path.join(self.site, "experiments", fixtures.EXP, "clips")
        self.write(DIR + "/plan.md", fixtures.plan())
        self.write(DIR + "/results.json", fixtures.results())
        self.write(DIR + "/results.md", RESULTS)
        self.write(BODY, TEXT)
        self.write_meta(meta())

    def write_meta(self, value):
        self.write(META, json.dumps(value))

    def put(self, names=FILES):
        os.makedirs(self.clips, exist_ok=True)
        for name in names:
            pathlib.Path(self.clips, name).write_bytes(FILES[name])

    def build(self):
        """Builds the site: (the index, the results page, stderr)."""
        code, out, err = self.cli("browse", "--site", self.site)
        self.assertEqual(code, 0, err)
        self.assertEqual(out, os.path.join(self.site, "index.html") + "\n")
        return (pathlib.Path(self.site, "index.html").read_text(encoding="utf-8"),
                pathlib.Path(self.site, "experiments", fixtures.EXP, "index.html").read_text(encoding="utf-8"), err)

    def page_errors(self):
        return [m for m in self.messages() if "EXP Results pages" in m]

    # The site

    def test_index_links_the_page_first_in_the_experiments_section(self):
        self.write("experiments/2026-01-01-no-page/plan.md", fixtures.plan("2026-01-01-no-page"))
        index, _, _ = self.build()
        section = index.split('<section id="experiments">', 1)[1].split("</section>", 1)[0]
        href = "experiments/%s/index.html" % fixtures.EXP
        self.assertTrue(section.startswith(
            '<h2>Experiments</h2><a class="results-page" href="%s"><span class="title">Grids: how fast?</span>'
            '<span class="sub">A grid, timed &amp; filmed.</span></a><div class="exp" ' % href), section[:300])
        self.assertEqual(section.count('class="results-page"'), 1)
        self.assertEqual(section.count('<a href="%s">results page</a>' % href), 1)
        self.assertIn("2 experiments", index)

    def test_out_is_one_file_without_links_to_pages_it_does_not_write(self):
        path = os.path.join(os.path.dirname(self.site), "kb.html")
        self.assertEqual(self.cli("browse", "--out", path)[0], 0)
        self.assertNotIn('href="experiments/', pathlib.Path(path).read_text(encoding="utf-8"))
        self.assertEqual(os.listdir(os.path.dirname(path)), ["kb.html"])

    def test_page_with_its_clips(self):
        self.put()
        _, page, err = self.build()
        self.assertEqual(err, "")
        self.assertIn("<title>Grids: how fast?</title>", page)
        self.assertIn("<b>1.25</b> s.", page)
        self.assertIn('<a href="../../index.html#experiments">', page)
        self.assertIn('<button type="button" data-play="first" data-count="both" hidden>Play both</button>', page)
        self.assertIn('<video data-group="first" src="clips/a-first.mp4" poster="clips/a-first.jpg" controls muted '
                      'loop playsinline preload="none" aria-label="Arm a, Seed 1: It &quot;wins&quot; '
                      '&lt;b&gt;here&lt;/b&gt;."></video><figcaption><b>Arm a</b><span>Seed 1</span>'
                      'It &quot;wins&quot; &lt;b&gt;here&lt;/b&gt;.</figcaption>', page)
        self.assertIn('src="clips/b-first.mp4" controls', page)  # no poster listed
        self.assertNotIn('class="noclip"', page)
        self.assertNotIn('<p class="note"', page)
        self.assertNotIn("{{", page)
        # Self-contained: everything it loads is a clip beside it.
        loads = re.findall(r'(?:src|poster|href)="([^"]+)"', page)
        self.assertEqual([u for u in loads if not u.startswith("clips/")], ["../../index.html#experiments"])
        for marker in ("<link", "@import", "url(", "//"):
            self.assertNotIn(marker, re.sub(r"\n\s*// .*", "", page))
        self.assertEqual(page, self.build()[1])

    def test_page_without_its_clips_says_so(self):
        _, page, err = self.build()
        self.assertIn("4 of 4 clip files missing", err)
        self.assertIn("kb.py media --site %s" % self.site, err)
        self.assertIn('<p class="note" role="note">3 of this page\'s 3 clips aren\'t in this build.', page)
        self.assertEqual(page.count('<div class="noclip">'), 3)
        self.assertIn("<figcaption><b>Arm a</b>", page)
        self.assertNotIn("<video", page)
        self.assertNotIn("<button", page)

    def test_page_with_some_clips(self):
        self.put(["a-first.mp4", "a-last.mp4"])
        _, page, err = self.build()
        self.assertIn("2 of 4 clip files missing", err)
        self.assertIn("1 of this page's 3 clips aren't", page)
        self.assertEqual(page.count("<video"), 2)
        self.assertNotIn("poster=", page)
        self.assertNotIn("<button", page)

    def test_a_clip_that_is_not_the_listed_one_stops_the_build(self):
        self.put()
        pathlib.Path(self.clips, "b-first.mp4").write_bytes(b"second videO")
        code, _, err = self.cli("browse", "--site", self.site)
        self.assertEqual(code, 1)
        self.assertIn("b-first.mp4 isn't the file", err)
        self.assertFalse(os.path.exists(os.path.join(self.site, "index.html")))

    def test_a_wrong_page_stops_the_build_and_fails_the_check(self):
        self.edit(BODY, "| small |", "| medium |")
        code, _, err = self.cli("browse", "--site", self.site)
        self.assertEqual(code, 1)
        self.assertIn("%s:6: {{cell results.md | Runs | medium | Time}}: 0 rows 'medium' under 'Runs'" % BODY, err)
        self.assertError("0 rows 'medium' under 'Runs' (EXP Results pages)", path=BODY + ":6")

    def test_page_without_media(self):
        self.write_meta({"title": "T", "summary": "S"})
        self.write(BODY, "<header><h1>T</h1></header>\n")
        self.assertEqual(self.page_errors(), [])
        _, page, err = self.build()
        self.assertEqual(err, "")
        self.assertNotIn('<p class="note"', page)
        self.assertEqual(self.cli("media", "--site", self.site), (0, "", ""))

    # The check

    def test_a_good_page_passes(self):
        self.assertEqual(self.page_errors(), [])

    def test_manifest_errors(self):
        def drop(key):
            return lambda m: m.pop(key)

        def put(*path):
            def change(m):
                for k in path[:-2]:
                    m = m[k]
                m[path[-2]] = path[-1]
            return change

        sha = {"bytes": 1, "sha256": "0" * 64}
        for change, why in (
                (drop("title"), "title must be a non-empty text"),
                (put("summary", " "), "summary must be a non-empty text"),
                (put("video", "x"), "unknown key video"),
                (drop("release"), "release must be a tag"),
                (put("release", "v1/../x"), "release must be a tag"),
                (drop("clips"), "clips must be a non-empty list"),
                (drop("files"), "files must be an object"),
                (put("clips", 0, "note", "x"), "clips[0] must have exactly the keys"),
                (put("clips", 0, "caption", ""), "clips[0].caption must be"),
                (put("clips", 1, "group", "A b"), "clips[1].group must be lowercase"),
                (put("clips", 1, "id", "a-first"), "two clips have the id a-first"),
                (put("clips", 1, "id", "c-first"), "files has no c-first.mp4"),
                (put("files", "a-first.zip", sha), "'a-first.zip' is not <clip id>.mp4 or <clip id>.jpg"),
                (put("files", "../a-first.mp4", sha), "'../a-first.mp4' is not"),
                (put("files", "c.mp4", sha), "c.mp4 belongs to no clip"),
                (put("files", "a-first.mp4", "bytes", True), "a-first.mp4 needs bytes"),
                (put("files", "a-first.mp4", "bytes", 0), "a-first.mp4 needs bytes"),
                (put("files", "a-first.mp4", "sha256", "0" * 63), "a-first.mp4 needs bytes"),
                (put("files", "a-first.mp4", "url", "x"), "a-first.mp4 needs bytes")):
            m = meta()
            change(m)
            self.write_meta(m)
            with self.subTest(why):
                self.assertError(why, path=META)
        self.write(META, "{")
        self.assertError("not valid JSON", path=META)
        self.write(META, "[]")
        self.assertError("must be an object", path=META)

    def test_body_errors(self):
        for text, why in (
                ("{{clips first}}", "{{clips last}} must be there once, not 0 times"),
                (TEXT + "{{clips last}}", "{{clips last}} must be there once, not 2 times"),
                (TEXT + "{{clips other}}", "no clips in the group 'other'"),
                (TEXT + "{{value results.json | x}}", "not a placeholder this page knows"),
                (TEXT + "{{cell results.md | Runs}}", "not a placeholder this page knows"),
                (TEXT + "{{find ../x.md | a <>}}", "is not a .md file in the experiment's directory"),
                (TEXT + "{{find other.md | a <>}}", "can't read other.md"),
                (TEXT + "{{find results.md | took <> hours}}", "is there 0 times"),
                (TEXT + "{{find results.md", "a stray {{"),
                (TEXT + "}}", "a stray }}")):
            self.write(BODY, text)
            with self.subTest(why):
                self.assertError(why, path=BODY)

    def test_markup_that_is_refused(self):
        for markup, why in (
                ("<script>x()</script>", "<script> isn't allowed"),
                ('<img src="x.png">', "<img> isn't allowed"),
                ('<svg onload="x()">', "<svg> isn't allowed"),
                ("<SCRIPT>", "not a plain tag"),
                ("<!DOCTYPE html>", "not a plain tag"),
                ("<!--> <p>x</p> -->", "not a plain tag"),
                ("2 < 3", "not a plain tag"),
                ('<p title=">" onclick="x()">', "not a plain tag"),
                ("<a/onclick=x()>", "not a plain tag"),
                ('<p class="x"onclick="x()">', "not a plain tag"),
                ("<a href='#' onclick='x()'>", "not a plain tag"),
                ('<p onclick="x()">', "the attribute onclick isn't allowed"),
                ('<p\nstyle="background:url(x)">', "the attribute style isn't allowed"),
                ('<a href="javascript:x()">', "neither https:// nor relative"),
                ('<a href=" javascript:x()">', "neither https:// nor relative"),
                ('<a href="java&#115;cript&#58;x()">', "neither https:// nor relative"),
                ('<a href="//evil.example/x">', "neither https:// nor relative"),
                ('<a href="http://evil.example/x">', "neither https:// nor relative"),
                ('<a href="data:text/html,x">', "neither https:// nor relative")):
            self.write(BODY, TEXT + markup)
            with self.subTest(markup):
                self.assertError(why, path=BODY + ":8")

    def test_markup_that_is_allowed(self):
        self.write(BODY, TEXT + """<!-- A note: a <b> in a comment -->
<div class="scroll" role="region" tabindex="0" aria-label="Table: a"><table><tr class="on"><td
  colspan="2">a &lt; b<br></td></tr></table></div>
<p><a href="https://example.org/a?b=1&amp;c=2">x</a> <a href="../x/index.html#e">y</a> <a href="#z">z</a></p>
""")
        self.assertEqual(self.page_errors(), [])

    def test_only_a_done_experiment_and_only_the_two_files(self):
        self.write(DIR + "/page/a-first.mp4", "video")
        self.assertError("clips go in the release", path=DIR + "/page/a-first.mp4")
        os.remove(self.path(DIR + "/page/a-first.mp4"))
        os.remove(self.path(BODY))
        self.assertError("can't be read", path=BODY)
        self.write(BODY, TEXT)
        self.write(DIR + "/plan.md", fixtures.plan(status="approved"))
        self.assertError("only a done experiment", path=META)

    def test_two_pages_with_one_release(self):
        other = "2026-01-04-again"
        shutil.copytree(self.path(DIR), self.path("experiments/" + other))
        self.write("experiments/%s/plan.md" % other, fixtures.plan(other))
        self.assertError("%s already uses the release media-grid-v1" % fixtures.EXP,
                         path="experiments/%s/page/page.json" % other)

    # The download

    def media(self, files=FILES):
        """`kb.py media` against a release on disk that holds `files`."""
        releases = tempfile.mkdtemp(prefix="kbreleases-")
        self.addCleanup(shutil.rmtree, releases)
        os.mkdir(os.path.join(releases, "media-grid-v1"))
        for name, data in files.items():
            pathlib.Path(releases, "media-grid-v1", name).write_bytes(data)
        with mock.patch.object(exppage, "RELEASES", pathlib.Path(releases).as_uri()), \
                mock.patch.object(exppage.time, "sleep") as self.slept:
            return self.cli("media", "--site", self.site)

    def test_download_then_build(self):
        self.put(["a-last.mp4"])
        code, out, err = self.media()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual([line.split()[0] for line in out.splitlines()],
                         ["downloaded", "downloaded", "kept", "downloaded"])
        self.assertEqual(sorted(os.listdir(self.clips)), sorted(FILES))
        self.assertEqual(self.build()[2], "")

    def test_a_wrong_file_on_disk_is_downloaded_again(self):
        self.put()
        pathlib.Path(self.clips, "a-first.mp4").write_bytes(b"old")
        self.assertEqual(self.media()[0], 0)
        self.assertEqual(pathlib.Path(self.clips, "a-first.mp4").read_bytes(), FILES["a-first.mp4"])

    def test_a_missing_or_changed_asset_fails(self):
        for change, why in (({"a-first.mp4": None}, "a-first.mp4"),
                            ({"a-first.mp4": b"first videO"}, "a-first.mp4: not the file page.json lists"),
                            ({"a-first.mp4": b"first video and more"}, "not the file page.json lists"),
                            ({"a-first.mp4": b"first"}, "not the file page.json lists")):
            files = {n: b for n, b in dict(FILES, **change).items() if b is not None}
            with self.subTest(why):
                code, _, err = self.media(files)
                self.assertEqual(code, 1)
                self.assertIn(why, err)
                self.assertEqual(self.slept.call_count, exppage.ATTEMPTS - 1)
                self.assertNotIn("a-first.mp4", " ".join(os.listdir(self.clips)))

    def test_a_not_found_asset_is_not_tried_again(self):
        calls = []

        def not_found(url, timeout):
            calls.append(url)
            raise exppage.urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO())

        with mock.patch.object(exppage.urllib.request, "urlopen", not_found):
            code, _, err = self.media()
        self.assertEqual(code, 1)
        self.assertEqual(len(calls), 1)
        self.assertIn("404", err)

    def test_a_server_error_is_tried_again(self):
        real, calls = exppage.urllib.request.urlopen, []

        def busy_once(url, timeout):
            calls.append(url)
            if len(calls) == 1:
                raise exppage.urllib.error.HTTPError(url, 503, "Service Unavailable", {}, io.BytesIO())
            return real(url, timeout=timeout)

        with mock.patch.object(exppage.urllib.request, "urlopen", busy_once):
            code, _, err = self.media()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(calls[0], calls[1])
        self.assertEqual(len(calls), len(FILES) + 1)
        self.assertEqual(self.slept.call_count, 1)

"""Results pages: experiments/<id>/page/, published by `kb.py browse --site` as one HTML page per
experiment (docs/experiments.md, "Results pages").

`page.json` holds the title, the summary, the clips with their captions, and the clips' files
with their checksums; `body.html` holds the page's text. A number from the results is written in
the body as a placeholder that names its place in a results file, and is filled in here, so the
page can't differ from the results. The clips are assets of a GitHub release, never committed:
`kb.py media` downloads them into the site and checks them.
"""

import hashlib
import html
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request

from .compat import table_cells
from .index import has_results
from .repo import read_text

PAGE_DIR = "page"
META = "page.json"
BODY = "body.html"
RELEASES = "https://github.com/zoey-youssef/research/releases/download"
ATTEMPTS = 3
TIMEOUT_S = 60

META_KEYS = ("title", "summary")
MEDIA_KEYS = ("release", "clips", "files")  # all or none
CLIP_KEYS = ("id", "group", "title", "run", "caption")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\Z")
RELEASE_RE = re.compile(r"^media-[a-z0-9]+(?:-[a-z0-9]+)*-v[0-9]+\Z")
# Only video and poster frames: nothing else (a ROM, say) can be listed, so nothing else is fetched.
FILE_RE = re.compile(r"^([a-z0-9]+(?:-[a-z0-9]+)*)\.(mp4|jpg)\Z")
SHA256_RE = re.compile(r"^[0-9a-f]{64}\Z")

_PLACEHOLDER_RE = re.compile(r"\{\{(.*?)\}\}", re.S)
_HOLE = "<>"
_NUMBER = r"(?<![0-9.,])([0-9](?:[0-9.,-]*[0-9])?)(?![0-9]|[.,][0-9])"
_HEADING_RE = re.compile(r"^#+\s+(.*?)\s*$")
_INTERVAL_RE = re.compile(r"\s*(?:\[[^\[\]]*\]|\([^()]*\))$")
_RULE_CELL_RE = re.compile(r"^:?-+:?$")
# What a body may hold. Everything else is refused, so nothing in it can load, run or restyle
# anything. The syntax is strict (double quotes, no `<` or `>` in a value) so that a browser
# can't read a tag differently from this check.
TAGS = frozenset("a b br code dd div dl dt em footer h1 h2 h3 header i li ol p section span strong sub sup "
                 "table tbody td th thead tr ul".split())
ATTRIBUTES = frozenset("aria-label class colspan href id role rowspan scope tabindex".split())
_COMMENT_RE = re.compile(r"<!--(?!-?>)(?:(?!--).)*-->", re.S)
_TAG_RE = re.compile(r'</?([a-z][a-z0-9]*)((?:\s+[a-z-]+="[^"<>]*")*)\s*>')
_ATTRIBUTE_RE = re.compile(r'([a-z-]+)="([^"]*)"')
_HREF_RE = re.compile(r"(?:https://[^\s]+|[A-Za-z0-9._/-]*(?:#[A-Za-z0-9._-]+)?)\Z")
_COUNTS = {2: "both", 3: "all three", 4: "all four", 5: "all five", 6: "all six"}


class PageError(Exception):
    """A page that can't be built: the file (relative to the repository), its line and why."""

    def __init__(self, path, line, message):
        super().__init__("%s:%d: %s" % (path, line, message))
        self.path, self.line, self.message = path, line, message


class MediaError(Exception):
    pass


def esc(text):
    return html.escape(text, quote=True)


# Numbers from the results ----------------------------------------------------------------


def _plain(cell):
    return cell.replace("`", "").strip()


def table_cell(text, heading, row, column):
    """The cell of the first table under `heading`, by its row's first cell and its column's
    header, without backticks or a trailing interval or error in brackets. ValueError says what
    is missing or ambiguous."""
    lines = text.split("\n")
    starts = [i for i, line in enumerate(lines)
              if _HEADING_RE.match(line) and _plain(_HEADING_RE.match(line).group(1)) == _plain(heading)]
    if len(starts) != 1:
        raise ValueError("%d headings %r" % (len(starts), heading))
    rows = []
    for line in lines[starts[0] + 1:]:
        if line.startswith("|"):
            rows.append([_plain(c) for c in table_cells(line)])
        elif rows or _HEADING_RE.match(line):
            break
    if len(rows) < 3 or not all(_RULE_CELL_RE.match(c) for c in rows[1]):
        raise ValueError("no table under %r" % heading)
    columns = [i for i, c in enumerate(rows[0]) if c == _plain(column)]
    if len(columns) != 1:
        raise ValueError("%d columns %r under %r" % (len(columns), column, heading))
    found = [r for r in rows[2:] if r[0] == _plain(row)]
    if len(found) != 1:
        raise ValueError("%d rows %r under %r" % (len(found), row, heading))
    value = _INTERVAL_RE.sub("", found[0][columns[0]]) if columns[0] < len(found[0]) else ""
    if not value:
        raise ValueError("an empty cell: %r, %r under %r" % (row, column, heading))
    return value


def find_number(text, pattern):
    """The number at `<>` in `pattern`, whose other text occurs, as typed, exactly once."""
    if pattern.count(_HOLE) != 1:
        raise ValueError("%r needs one %s where the number is" % (pattern, _HOLE))
    before, after = pattern.split(_HOLE)
    if not (before + after).strip():
        raise ValueError("%r has no text around the number" % pattern)
    hits = re.findall(re.escape(before) + _NUMBER + re.escape(after), text)
    if len(hits) != 1:
        raise ValueError("%r is there %d times" % (pattern, len(hits)))
    return hits[0]


def markup_error(text):
    """(offset, why) of the first markup in `text` that a body may not hold, or None."""
    pos = text.find("<")
    while pos >= 0:
        m = _COMMENT_RE.match(text, pos)
        if m is None:
            m = _TAG_RE.match(text, pos)
            if m is None:
                return pos, "not a plain tag (lowercase, attributes in double quotes; write &lt; for a <)"
            if m.group(1) not in TAGS:
                return pos, "<%s> isn't allowed" % m.group(1)
            for name, value in _ATTRIBUTE_RE.findall(m.group(2)):
                if name not in ATTRIBUTES:
                    return pos, "the attribute %s isn't allowed" % name
                if name == "href" and (value.startswith("//") or not _HREF_RE.match(value)):
                    return pos, "the link %r is neither https:// nor relative" % value
        pos = text.find("<", m.end())
    return None


# The page --------------------------------------------------------------------------------


def has_page(root, exp):
    return os.path.isdir(os.path.join(root, exp.dir, PAGE_DIR))


class ExpPage:
    """An experiment's results page. Building it raises PageError when page.json is wrong;
    `body(clips_dir)` raises it when the text is."""

    def __init__(self, root, exp):
        self.root, self.exp = root, exp
        self.dir = os.path.join(exp.dir, PAGE_DIR)
        self.meta_path = os.path.join(self.dir, META)
        self.body_path = os.path.join(self.dir, BODY)
        self._sources = {}
        if exp.status != "done" or not has_results(exp):
            raise PageError(self.meta_path, 0, "only a done experiment with results.json has a results page")
        extra = sorted(set(os.listdir(os.path.join(root, self.dir))) - {META, BODY, ".DS_Store"})
        if extra:
            raise PageError(os.path.join(self.dir, extra[0]), 0,
                            "page/ holds only %s and %s; clips go in the release" % (META, BODY))
        try:
            self.meta = json.loads(self._read(self.meta_path))
        except ValueError as e:
            raise PageError(self.meta_path, getattr(e, "lineno", 0), "not valid JSON: %s" % e)
        self.source = self._read(self.body_path)
        self._check_meta()
        self.title, self.summary = self.meta["title"], self.meta["summary"]
        self.release = self.meta.get("release")
        self.clips = self.meta.get("clips", [])
        self.files = self.meta.get("files", {})

    def _read(self, rel):
        try:
            return read_text(os.path.join(self.root, rel))
        except (OSError, UnicodeDecodeError) as e:
            raise PageError(rel, 0, "can't be read: %s" % (getattr(e, "strerror", None) or e))

    def _check_meta(self):
        def bad(message):
            raise PageError(self.meta_path, 0, message)

        def texts(where, d, keys):
            for k in keys:
                if not isinstance(d.get(k), str) or not d[k].strip():
                    bad("%s%s must be a non-empty text" % (where, k))

        meta = self.meta
        if not isinstance(meta, dict):
            bad("must be an object")
        unknown = sorted(set(meta) - set(META_KEYS) - set(MEDIA_KEYS))
        if unknown:
            bad("unknown key %s" % unknown[0])
        texts("", meta, META_KEYS)
        if not any(k in meta for k in MEDIA_KEYS):
            return
        if not isinstance(meta.get("release"), str) or not RELEASE_RE.match(meta["release"]):
            bad("release must be a tag media-<slug>-v<n>")
        clips, files = meta.get("clips"), meta.get("files")
        if not isinstance(clips, list) or not clips:
            bad("clips must be a non-empty list")
        if not isinstance(files, dict):
            bad("files must be an object")
        ids = set()
        for i, clip in enumerate(clips):
            where = "clips[%d]." % i
            if not isinstance(clip, dict) or set(clip) != set(CLIP_KEYS):
                bad("clips[%d] must have exactly the keys %s" % (i, ", ".join(CLIP_KEYS)))
            texts(where, clip, CLIP_KEYS)
            for k in ("id", "group"):
                if not SLUG_RE.match(clip[k]):
                    bad("%s%s must be lowercase kebab-case" % (where, k))
            if clip["id"] in ids:
                bad("two clips have the id %s" % clip["id"])
            ids.add(clip["id"])
            if clip["id"] + ".mp4" not in files:
                bad("files has no %s.mp4" % clip["id"])
        for name, entry in files.items():
            m = FILE_RE.match(name)
            if not m:
                bad("files: %r is not <clip id>.mp4 or <clip id>.jpg" % name)
            if m.group(1) not in ids:
                bad("files: %s belongs to no clip" % name)
            if (not isinstance(entry, dict) or set(entry) != {"bytes", "sha256"}
                    or type(entry["bytes"]) is not int or entry["bytes"] < 1
                    or not isinstance(entry["sha256"], str) or not SHA256_RE.match(entry["sha256"])):
                bad("files: %s needs bytes (1 or more) and sha256 (64 hex digits)" % name)

    def _results_text(self, name):
        """The text of a .md file of the experiment, by its path in the experiment's directory."""
        if name not in self._sources:
            parts = name.split("/")
            if not name.endswith(".md") or "\\" in name or any(p in ("", ".", "..") for p in parts):
                raise ValueError("%r is not a .md file in the experiment's directory" % name)
            try:
                self._sources[name] = read_text(os.path.join(self.root, self.exp.dir, *parts))
            except (OSError, UnicodeDecodeError):
                raise ValueError("can't read %s" % name)
        return self._sources[name]

    def body(self, clips_dir=None):
        """body.html with its placeholders filled in. Clips whose files aren't in `clips_dir`
        show a note in their place."""
        groups = []

        def fill(m):
            line = self.source.count("\n", 0, m.start()) + 1
            kind, _, rest = " ".join(m.group(1).split()).partition(" ")
            args = [a.strip() for a in rest.split("|")]
            try:
                if kind == "cell" and len(args) == 4:
                    return esc(table_cell(self._results_text(args[0]), *args[1:]))
                if kind == "find" and len(args) == 2:
                    return esc(find_number(self._results_text(args[0]), args[1]))
                if kind in ("clips", "play") and len(args) == 1:
                    clips = [c for c in self.clips if c["group"] == args[0]]
                    if not clips:
                        raise ValueError("page.json has no clips in the group %r" % args[0])
                    if kind == "play":
                        return self._play_html(args[0], clips, clips_dir)
                    groups.append(args[0])
                    return "".join(self._clip_html(c, clips_dir) for c in clips)
                raise ValueError("not a placeholder this page knows")
            except ValueError as e:
                raise PageError(self.body_path, line, "{{%s}}: %s" % (m.group(1).strip(), e))

        text = _PLACEHOLDER_RE.sub(lambda m: "\n" * m.group(0).count("\n"), self.source)
        wrong = markup_error(text)
        if wrong:
            raise PageError(self.body_path, text.count("\n", 0, wrong[0]) + 1, "%s: %r" % (
                wrong[1], " ".join(text[wrong[0]:wrong[0] + 60].split())))
        for mark in ("{{", "}}"):
            if mark in text:
                raise PageError(self.body_path, text.count("\n", 0, text.index(mark)) + 1, "a stray %s" % mark)
        out = _PLACEHOLDER_RE.sub(fill, self.source)
        for group in sorted({c["group"] for c in self.clips}):
            if groups.count(group) != 1:
                raise PageError(self.body_path, 0, "{{clips %s}} must be there once, not %d times"
                                % (group, groups.count(group)))
        return out

    def _has(self, clips_dir, name):
        return clips_dir is not None and name in self.files and os.path.isfile(os.path.join(clips_dir, name))

    def _play_html(self, group, clips, clips_dir):
        """The button that plays a group's clips together; the script shows it."""
        if len(clips) < 2 or not all(self._has(clips_dir, c["id"] + ".mp4") for c in clips):
            return ""
        count = _COUNTS.get(len(clips), "all %d" % len(clips))
        return '<button type="button" data-play="%s" data-count="%s" hidden>Play %s</button>' % (
            esc(group), esc(count), esc(count))

    def _clip_html(self, clip, clips_dir):
        name = clip["id"] + ".mp4"
        if self._has(clips_dir, name):
            poster = clip["id"] + ".jpg"
            media = ('<video data-group="%s" src="clips/%s"%s controls muted loop playsinline preload="none" '
                     'aria-label="%s"></video>' % (
                         esc(clip["group"]), esc(name),
                         ' poster="clips/%s"' % esc(poster) if self._has(clips_dir, poster) else "",
                         esc("%s, %s: %s" % (clip["title"], clip["run"], clip["caption"]))))
        else:
            media = '<div class="noclip">This clip isn\'t in this build.</div>'
        return "<figure>%s<figcaption><b>%s</b><span>%s</span>%s</figcaption></figure>" % (
            media, esc(clip["title"]), esc(clip["run"]), esc(clip["caption"]))

    def render(self, clips_dir=None):
        missing = [c["id"] for c in self.clips if not self._has(clips_dir, c["id"] + ".mp4")]
        note = ""
        if missing:
            note = ('<p class="note" role="note">%d of this page\'s %d clips aren\'t in this build. '
                    '<code>python3 kb.py media --site &lt;dir&gt;</code> downloads them; then build it again.</p>'
                    % (len(missing), len(self.clips)))
        return TEMPLATE % {"title": esc(self.title), "summary": esc(self.summary), "css": CSS, "js": JS,
                           "note": note, "body": self.body(clips_dir).strip()}


def pages(repo):
    """The results pages, newest experiment first. Raises PageError at the first that is wrong."""
    return [ExpPage(repo.root, repo.experiments[k]) for k in sorted(repo.experiments, reverse=True)
            if has_page(repo.root, repo.experiments[k])]


def check(ck):
    """`kb.py check` of every results page: its manifest, its markup and its placeholders."""
    releases = {}
    for exp in ck.repo.experiments.values():
        if not has_page(ck.repo.root, exp):
            continue
        try:
            page = ExpPage(ck.repo.root, exp)
            page.body()
            if page.release and releases.setdefault(page.release, exp.id) != exp.id:
                raise PageError(page.meta_path, 0, "%s already uses the release %s"
                                % (releases[page.release], page.release))
        except PageError as e:
            ck.error(e.path, e.line, "%s (EXP Results pages)" % e.message)


# The site --------------------------------------------------------------------------------


def page_href(exp_id):
    """A page's address from the site's index.html; it names the file, so it also opens from disk."""
    return "experiments/%s/index.html" % exp_id


def clips_dir(site, page):
    return os.path.join(site, "experiments", page.exp.id, "clips")


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _matches(path, entry):
    return os.path.getsize(path) == entry["bytes"] and _sha256(path) == entry["sha256"]


def write_site(repo, site, index_html):
    """Writes the site and returns [(page, the files of its clips that are missing)]. A file that
    is there but isn't the one page.json lists is a MediaError, raised before anything is written."""
    built = []
    for page in pages(repo):
        where = clips_dir(site, page)
        missing = []
        for name in sorted(page.files):
            path = os.path.join(where, name)
            if not os.path.isfile(path):
                missing.append(name)
            elif not _matches(path, page.files[name]):
                raise MediaError("%s isn't the file %s lists" % (path, page.meta_path))
        built.append((page, missing, page.render(where)))
    os.makedirs(site, exist_ok=True)
    with open(os.path.join(site, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)
    for page, _, text in built:
        path = os.path.join(site, *page_href(page.exp.id).split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    return [(page, missing) for page, missing, _ in built]


def _download(url, path, entry):
    """Downloads `url` to `path`, which appears only once its size and checksum are right."""
    part = path + ".part"
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_S) as r, open(part, "wb") as f:
                left = entry["bytes"] + 1  # one byte more, to see a file that is too long
                while left > 0:
                    block = r.read(min(1 << 20, left))
                    if not block:
                        break
                    f.write(block)
                    left -= len(block)
            if _matches(part, entry):
                os.replace(part, path)
                return
            error = "not the file page.json lists (its size or sha256 differs)"
        except (OSError, http.client.HTTPException) as e:
            error = str(e)
            if isinstance(e, urllib.error.HTTPError) and e.code < 500 and e.code not in (408, 429):
                break
        if attempt < ATTEMPTS:
            time.sleep(attempt)
    if os.path.exists(part):
        os.remove(part)
    raise MediaError("%s: %s" % (url, error))


def fetch(repo, site):
    """Puts every page's clips into the site, keeping files that are already right, and yields a
    line per file. Raises MediaError at the first that can't be had as page.json lists it."""
    for page in pages(repo):
        where = clips_dir(site, page)
        for name in sorted(page.files):
            path, entry = os.path.join(where, name), page.files[name]
            if os.path.isfile(path) and _matches(path, entry):
                yield "kept %s" % path
                continue
            os.makedirs(where, exist_ok=True)
            _download("%s/%s/%s" % (RELEASES, page.release, name), path, entry)
            yield "downloaded %s" % path


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="description" content="%(summary)s">
<title>%(title)s</title>
<style>%(css)s</style>
</head>
<body>
<nav><a href="../../index.html#experiments">Knowledge base</a></nav>
%(note)s
%(body)s
<script>%(js)s</script>
</body>
</html>
"""

# The classes a body uses are listed in docs/experiments.md, "Results pages". The dark palette
# follows the system setting.
CSS = """
:root{--bg:#fff;--ink:#17201d;--soft:#4d5a55;--line:#cfd8d4;--teal:#245b5b;--pale:#e2eeec;--hot:#c8390f}
@media (prefers-color-scheme:dark){:root{--bg:#151a17;--ink:#eef2ee;--soft:#aebbb4;--line:#36423d;
--teal:#1d4747;--pale:#1e2a28;--hot:#ff7a4d}}
*{box-sizing:border-box;min-width:0}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);overflow-x:clip;
font:17px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",sans-serif}
h1,h2,h3{line-height:1.1;margin:0;letter-spacing:-.015em;text-wrap:balance}
h1{font-size:clamp(32px,5vw,52px);max-width:20ch}h2{font-size:clamp(26px,3.4vw,36px)}h3{font-size:20px}
p{margin:0;max-width:68ch}a{color:inherit;text-underline-offset:3px}
code{font:.9em ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
nav,.note,section,header,footer{padding:clamp(32px,5vw,64px) max(16px,calc((100vw - 1200px)/2))}
@media (max-width:1260px){nav,.note,section,header,footer{padding-inline:max(16px,4vw)}}
nav,.note{padding-block:12px;font-size:15px;max-width:none}
nav{background:var(--teal);color:#fff}
nav a{display:inline-block;padding:6px 0}
.note{background:#ffd9c9;color:#4a1200}
section>*+*,header>*+*,footer>*+*{margin-top:18px}
header{background:var(--teal);color:#fff;padding-top:24px}
.pale{background:var(--pale)}
.clips{display:grid;gap:22px 18px;grid-template-columns:repeat(4,minmax(0,1fr));margin-top:26px}
.two{grid-template-columns:repeat(2,minmax(0,300px)) minmax(0,1fr);align-items:start}
.two>div>*+*{margin-top:18px}
figure{margin:0}
video,.noclip{display:block;width:100%;aspect-ratio:7/10;background:#000;border-radius:4px}
.noclip{display:grid;place-items:center;padding:12px;text-align:center;font-size:15px;color:#ddd}
figcaption{font-size:15px;line-height:1.45;margin-top:9px}figcaption b{display:block;font-size:16px}
figcaption span{display:block;opacity:.85;margin-bottom:5px}
@media (max-width:1000px){.clips{grid-template-columns:repeat(2,minmax(0,1fr))}.two>div{grid-column:1/-1}}
@media (max-width:480px){.clips{gap:20px 12px}figcaption{font-size:14px}}
button{font:inherit;font-size:16px;font-weight:600;min-height:44px;padding:8px 18px;border:0;border-radius:4px;
background:#ffd9c9;color:#4a1200;cursor:pointer}
:focus-visible{outline:3px solid #ff8a5e;outline-offset:3px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:10px 14px 10px 0;border-bottom:1px solid var(--line);text-align:right;vertical-align:top}
th:first-child,td:first-child{text-align:left}thead th{font-size:14px;color:var(--soft);vertical-align:bottom}
td strong{font-size:20px}tr.on td,tr.on th{color:var(--hot)}
.src{font-size:14px;color:var(--soft)}
dl{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 40px;margin-bottom:0}
dt{font-weight:700}dd{margin:0}
ul{margin-bottom:0;padding-left:20px;max-width:70ch}li+li{margin-top:8px}
.read{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}
.read b{display:block;font-size:40px;line-height:1.1;letter-spacing:-.015em}
@media (max-width:640px){table{font-size:14px}th,td{padding-right:8px}td strong{font-size:16px}
dl,.read{grid-template-columns:minmax(0,1fr)}}
"""

JS = """
(function(){
function videos(b){return Array.prototype.slice.call(document.querySelectorAll('video[data-group="'+b.dataset.play+'"]'));}
Array.prototype.forEach.call(document.querySelectorAll('button[data-play]'),function(b){
  var vs=videos(b);
  // The label follows the clips, which can also be started and stopped one by one.
  function label(){b.textContent=(vs.some(function(v){return !v.paused;})?'Pause ':'Play ')+b.dataset.count;}
  vs.forEach(function(v){v.addEventListener('play',label);v.addEventListener('pause',label);});
  b.addEventListener('click',function(){
    var start=vs.every(function(v){return v.paused;});
    vs.forEach(function(v){if(start){v.currentTime=0;v.play().catch(function(){});}else v.pause();});
  });
  b.hidden=false;
});
})();
"""

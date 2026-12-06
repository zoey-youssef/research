"""Premises (docs/kb-use.md, "Premises"): the `## Premises` section of a plan, what it takes as
given, each premise resting on a claim link or on a `prior:`. `kb.py premises <file>` lints any
markdown file against the KB of the repo kb.py lives in; `kb.py check` requires the section in
proposed experiment plans dated on or after PREMISES_FROM."""

import re

from . import corpus, results
from .related import format_hit
from .model import valid_date

# Proposed experiment plans whose id date is on or after this must hold the section and pass
# the lint (docs/kb-contracts.md, contract 8). None: the rule is not in force yet. A rule is in
# force from the day its check exists.
PREMISES_FROM = "2026-12-06"
SECTION = "## Premises"
_ITEM_RE = re.compile(r"^- P([0-9]+): (\S.*)$")
CLAIM_LINK_RE = re.compile(r"\[\[([a-z0-9_]+)#C([0-9]+)\]\]")
PRIOR_RE = re.compile(r"\(prior: ([^()\s][^()]*)\)")
_CODE_RE = re.compile(r"`[^`]*`")
HOME = "(docs/kb-use.md, Premises)"


class Premise:
    """`- P<n>: <statement> ...`: `claims` is the list of full claim ids it links, with the
    number as an integer (`[[x#C01]]` is `x#C1`, as `kb.py check` reads links), in link order
    without repeats; `prior` the text of its `(prior: <why>)` or None."""

    def __init__(self, num, line, text):
        self.num = num
        self.line = line
        self.text = text
        bare = _CODE_RE.sub("", text)
        self.claims = _unique(["%s#C%d" % (pid, int(n)) for pid, n in CLAIM_LINK_RE.findall(bare)])
        prior = PRIOR_RE.search(bare)
        self.prior = prior.group(1).strip() if prior else None


def parse(text):
    """(section line or None, [Premise], [(line, message)]) for a markdown file's text."""
    lines = text.split("\n")
    start = None
    in_fence = False
    in_comment = False
    body = []
    fenced = []  # problems for code blocks inside the section
    for i, line in enumerate(lines):
        if line.startswith("```"):
            in_fence = not in_fence
            if in_fence and start is not None:
                fenced.append((i + 1, "a code block is not a premise: the section holds only "
                               "premises %s" % HOME))
            continue
        if in_fence:
            continue
        if start is None:
            if line.rstrip() == SECTION:
                start = i + 1
            continue
        if line.startswith("## "):
            break
        s = line.strip()
        if in_comment or s.startswith("<!--"):  # an HTML comment, which may span lines
            in_comment = not s.endswith("-->")
            continue
        if s:
            body.append((i + 1, line))
    if start is None:
        return None, [], [(0, "no `## Premises` section %s" % HOME)]
    problems = []
    items = []
    for n, line in body:
        if items and line[:1] in (" ", "\t") and not line.lstrip().startswith("- "):
            items[-1] = (items[-1][0], items[-1][1].rstrip() + " " + line.strip())
        else:
            items.append((n, line))
    premises = []
    for n, line in items:
        m = _ITEM_RE.match(line)
        if not m:
            problems.append((n, "not a premise: expected `- P<n>: <statement> ...` %s" % HOME))
            continue
        premise = Premise(int(m.group(1)), n, m.group(2).rstrip())
        expected = len(premises) + 1
        if premise.num != expected:
            problems.append((n, "P%d is out of order: premises are P1, P2, ... in order, with none "
                             "missing (expected P%d)" % (premise.num, expected)))
        if not premise.claims and premise.prior is None:
            problems.append((n, "P%d rests on nothing: link the claim it rests on ([[id#C<n>]]) or "
                             "write (prior: <why>) %s" % (premise.num, HOME)))
        premises.append(premise)
    problems = sorted(problems + fenced)
    if not premises and not problems:
        problems.append((start, "## Premises is empty: a plan takes something as given %s" % HOME))
    return start, premises, problems


CHECKING = "(docs/kb-use.md, Checking a claim against our setting)"


class Cited:
    """What a premise's claim links resolve to: `errors` and `warnings` are (line, message)
    lists, and, when `with_records`, `records[i]` the corpus.Record of each live claim premise i
    cites, in link order (`kb.py check` needs only the errors and warnings)."""

    def __init__(self, repo, premises, latest=None, with_records=True):
        self.errors = []
        self.warnings = []
        self.records = []
        if not any(p.claims for p in premises):
            self.records = [[] for _ in premises]
            return
        by_id = {r.id: r for r in corpus.records(repo)} if with_records else {}
        if latest is None:
            latest = results.latest_verdicts(repo)
        for p in premises:
            found = []
            for full in p.claims:
                record = self._resolve(repo, p, full, by_id, latest)
                if record is not None:
                    found.append(record)
            self.records.append(found)

    def _resolve(self, repo, p, full, by_id, latest):
        """The claim's Record (None without records), or None after recording why it can't
        be cited. Withdrawn claims are found through the note model: they are not corpus
        records."""
        paper_id, num = full.split("#C")
        num = int(num)
        note = repo.note(paper_id)
        claim = note.claims.get(num) if note is not None else None
        if claim is None:
            reason = "no note %s" % paper_id if note is None else "%s has no C%d" % (paper_id, num)
            self.errors.append((p.line, "P%d: link [[%s]] doesn't resolve: %s %s" % (p.num, full, reason, HOME)))
            return None
        if claim.withdrawn:
            self.errors.append((p.line, "P%d cites [[%s]], which is withdrawn (%s): cite the claim that "
                                "replaces it %s" % (p.num, full, claim.why, HOME)))
            return None
        if note.status == "skimmed":
            self.warnings.append((p.line, "P%d cites [[%s]] of a skimmed note: its conditions are "
                                  "unrecorded, so ask for a full reading before resting on it %s"
                                  % (p.num, full, CHECKING)))
        verdict = latest.get(full)
        if verdict and verdict[2] == "contradicts":
            self.warnings.append((p.line, "P%d cites [[%s]], whose latest verdict is contradicts (%s): "
                                  "say why our case differs %s" % (p.num, full, verdict[1], CHECKING)))
        return by_id.get(full)


def _unique(items):
    seen = set()
    return [x for x in items if not (x in seen or seen.add(x))]


def lint(repo, path):
    """(exit code, lines to print) for `kb.py premises <path>`, with claim links resolved
    against `repo`. Raises OSError or UnicodeDecodeError when the file can't be read (exit 2)."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    _, premises, problems = parse(text)
    cited = Cited(repo, premises)
    errors = problems + cited.errors
    # By line; at one line, format problems, then link errors, then warnings.
    found = sorted(errors + [(n, "warning: " + m) for n, m in cited.warnings], key=lambda x: x[0])
    out = ["%s:%d: %s" % (path, n, message) if n else "%s: %s" % (path, message) for n, message in found]
    for p, records in zip(premises, cited.records):
        out.append("P%d: %s" % (p.num, p.text))
        for r in records:
            out.append("  " + format_hit(r))
            if r.assumptions is None:
                out.append("    not read yet")
            for label, a_text in r.assumptions or []:
                out.append("    %s: %s" % (label, a_text))
        if p.prior is not None:
            out.append("  prior: %s" % p.prior)
    out.append("%d premise(s), %d error(s), %d warning(s)" % (len(premises), len(errors), len(cited.warnings)))
    return (1 if errors else 0), out


def in_force(exp_id):
    """Whether an experiment id falls on or after the cut-over. An id whose date isn't a real
    date counts as on or after it, so nothing escapes the rule by a malformed id."""
    if PREMISES_FROM is None:
        return False
    date = exp_id[:10]
    return not valid_date(date) or date >= PREMISES_FROM


def check_plans(checker):
    """`kb.py check`'s Premises rule (docs/experiments.md, "Premises"): a `proposed` plan whose
    id date is on or after PREMISES_FROM holds the section and passes the lint, its errors
    reported as errors and its warnings as warnings at the plan's lines. Approved, done and
    abandoned plans, and older ones, are history and exempt."""
    for exp_id in sorted(checker.repo.experiments):
        plan = checker.repo.experiments[exp_id].plan
        if plan is None or plan.status != "proposed" or not in_force(exp_id):
            continue
        _, premises, problems = parse(plan.text)
        cited = Cited(checker.repo, premises, getattr(checker, "latest", None), with_records=False)
        for n, message in sorted(problems + cited.errors, key=lambda x: x[0]):
            checker.error(plan.path, n, message)
        for n, message in cited.warnings:
            checker.warn(plan.path, n, message)

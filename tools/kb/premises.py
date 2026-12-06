"""Premises (docs/kb-use.md, "Premises"): the `## Premises` section of a plan, what it takes as
given, each premise resting on a claim link or on a `prior:`. `kb.py premises <file>` lints any
markdown file; `kb.py check` will require the section in new proposed experiment plans."""

import re

from .stub import NotBuilt

# Proposed experiment plans whose id date is on or after this must hold the section. None:
# the rule is not in force yet. A rule is in force from the day its check exists.
PREMISES_FROM = None
SECTION = "## Premises"
_ITEM_RE = re.compile(r"^- P([0-9]+): (\S.*)$")
CLAIM_LINK_RE = re.compile(r"\[\[([a-z0-9_]+)#C([0-9]+)\]\]")
PRIOR_RE = re.compile(r"\(prior: ([^()\s][^()]*)\)")
_CODE_RE = re.compile(r"`[^`]*`")
HOME = "(docs/kb-use.md, Premises)"


class Premise:
    """`- P<n>: <statement> ...`: `claims` is the list of full claim ids it links, `prior`
    the text of its `(prior: <why>)` or None."""

    def __init__(self, num, line, text):
        self.num = num
        self.line = line
        self.text = text
        bare = _CODE_RE.sub("", text)
        self.claims = ["%s#C%s" % m for m in CLAIM_LINK_RE.findall(bare)]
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


def lint(repo, path):
    """(exit code, lines to print) for `kb.py premises <path>`. Raises OSError or
    UnicodeDecodeError when the file can't be read (exit 2), and NotBuilt when a premise links
    a claim: an unresolved link must not pass."""
    # TODO(K3): resolve every claim link against `repo` (the note model, not the corpus):
    # an error for a link that doesn't resolve or names a withdrawn claim; a warning for a
    # claim of a `skimmed` note and for one whose latest verdict is `contradicts`. Print, under
    # each premise, each cited claim in related.format_hit's line format indented by two
    # spaces, and under it each of its assumptions as `    A<n>: <text>` (`    not read yet`
    # when unrecorded), which is what a reviewer checks against our setting. Then the NotBuilt
    # below and its seam tests go.
    with open(path, encoding="utf-8") as f:
        text = f.read()
    _, premises, problems = parse(text)
    out = ["%s:%d: %s" % (path, n, message) if n else "%s: %s" % (path, message) for n, message in problems]
    if any(p.claims for p in premises):
        error = NotBuilt("premises link resolution", "K3")
        error.lines = out  # the format problems found before stopping
        raise error
    if not problems:
        for p in premises:
            out.append("P%d: %s" % (p.num, p.text))
            out.append("  prior: %s" % p.prior)
    out.append("%d premise(s), %d error(s), 0 warning(s)" % (len(premises), len(problems)))
    return (1 if problems else 0), out


def check_plans(checker):
    """`kb.py check`'s Premises rule for experiment plans."""
    # TODO(K3): once link resolution exists, set PREMISES_FROM to the merge date and require
    # the section here: for each experiment whose plan is `proposed` and whose id date is on
    # or after PREMISES_FROM, report parse()'s problems and the link errors at the plan's
    # lines (approved, done and abandoned plans, and older ones, are history and exempt).
    if PREMISES_FROM is None:
        return
    raise NotBuilt("the Premises check of proposed plans", "K3")

"""Command-line interface of `kb.py`."""

import argparse
import os
import sys

from . import browse, check, claims, exppage, index, new, premises, primers, questions, related, search, show
from .model import AREA_SLUGS
from .repo import Repo

DEFAULT_BASE = "origin/main"


def repo_root():
    """The repository root: the directory holding kb.py."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main(argv=None, root=None, out=None):
    out = out or sys.stdout
    root = root or repo_root()
    return _main(argv, root, out)


def _positive(flag, value, command):
    """Whether a count flag is 1 or more; prints the error otherwise."""
    if value >= 1:
        return True
    print("kb.py %s: %s is 1 or more, not %d" % (command, flag, value), file=sys.stderr)
    return False


def _main(argv, root, out):
    p = argparse.ArgumentParser(prog="kb.py", description="Check, index and search the knowledge base.")
    sub = p.add_subparsers(dest="command")
    sub.required = True
    pc = sub.add_parser("check", help="validate notes, topics and experiments")
    pc.add_argument("--base", default=DEFAULT_BASE,
                    help="the ref ids must stay stable against (default %s; `none` skips)" % DEFAULT_BASE)
    pi = sub.add_parser("index", help="regenerate INDEX.md, the area pages and the notes' Experiments blocks")
    pi.add_argument("--check", action="store_true", help="exit 1 when they are stale; write nothing")
    pn = sub.add_parser("new", help="scaffold a note, plan, primer or question page from templates/")
    pn.add_argument("kind", choices=("paper", "experiment", "primer", "question"))
    pn.add_argument("name", help="the paper id, the experiment slug, the area slug or the question page id")
    pt = sub.add_parser("stamp", help="record what a primer or question page is written against, as it is now")
    pt.add_argument("target", help="an area slug (its primer) or a question page id")
    pr = sub.add_parser("related", help="the claims most related to a text query or to a claim")
    pr.add_argument("query", nargs="*", help="words, or one claim id <id>#C<n>; or give --note instead")
    pr.add_argument("--limit", type=int, help="hits to print (default %d; %d per claim with --note)"
                    % (related.DEFAULT_LIMIT, related.NOTE_LIMIT))
    pr.add_argument("--area", help="only hits whose note has this area or area2")
    pr.add_argument("--status", help="only hits whose note has this status")
    pr.add_argument("--note", help="a note id, in place of the query: each of its claims' hits")
    pl = sub.add_parser("claims", help="a markdown evidence table of the claims most related to a query")
    pl.add_argument("query", nargs="+", help="words, or one claim id <id>#C<n>")
    pl.add_argument("--limit", type=int, default=claims.DEFAULT_LIMIT,
                    help="rows to print (default %d)" % claims.DEFAULT_LIMIT)
    pp = sub.add_parser("pairs", help="candidate pairs of claims for a contradiction sweep")
    pp.add_argument("--since", help="only pairs with a claim of a note read on or after this date")
    pp.add_argument("--limit", type=int, default=related.PAIRS_LIMIT,
                    help="hits taken per claim (default %d)" % related.PAIRS_LIMIT)
    pp.add_argument("--max", type=int, default=related.PAIRS_MAX,
                    help="pairs printed (default %d)" % related.PAIRS_MAX)
    pp.add_argument("--cap", type=int, default=related.PAIRS_CAP,
                    help="pairs kept per pair of notes (default %d)" % related.PAIRS_CAP)
    pm = sub.add_parser("premises", help="lint the `## Premises` section of a markdown file")
    pm.add_argument("file", help="any markdown file, in or outside the repo")
    ps = sub.add_parser("search", help="lines containing every term")
    ps.add_argument("query", nargs="+")
    ps.add_argument("--tag")
    ps.add_argument("--status")
    ps.add_argument("--limit", type=int, default=search.DEFAULT_LIMIT, help="0 for no limit")
    pw = sub.add_parser("show", help="a note's frontmatter, outline, claims and backlinks")
    pw.add_argument("id")
    pb = sub.add_parser("browse", help="write the KB as HTML for reading: one page, or the whole site")
    to = pb.add_mutually_exclusive_group(required=True)
    to.add_argument("--out", help="write one self-contained HTML file, without the experiments' results pages "
                                  "(keep it out of the repo, or don't commit it)")
    to.add_argument("--site", help="write the site into this directory: index.html and a page per experiment "
                                   "that has a results page, with the clips `kb.py media` put there")
    pd = sub.add_parser("media", help="download the results pages' clips into a site directory and check them")
    pd.add_argument("--site", required=True, help="the directory `kb.py browse --site` writes")
    args = p.parse_args(argv)

    if args.command == "new":
        try:
            if args.kind == "paper":
                path = new.new_paper(root, args.name)
            elif args.kind == "experiment":
                path = new.new_experiment(root, args.name)
            elif args.kind == "question":
                path = new.new_question(root, args.name)  # stamped once written, not here
            else:
                path = new.new_primer(root, args.name)
                primers.stamp(Repo(root), args.name)  # nothing to clear in a new primer
        except new.NewError as e:
            print("kb.py new: %s" % e, file=sys.stderr)
            return 1
        print(path, file=out)
        return 0

    repo = Repo(root)
    if args.command == "stamp":
        try:
            # An area slug is never a question page's id, so the target names one page.
            if args.target in AREA_SLUGS or args.target not in repo.questions:
                if args.target not in AREA_SLUGS:
                    raise ValueError("%r is neither an area slug nor a question page (kb/questions/%s.md)"
                                     % (args.target, args.target))
                path, cleared = primers.stamp(repo, args.target)
            else:
                path, cleared = questions.stamp(repo, args.target)
        except ValueError as e:
            print("kb.py stamp: %s" % e, file=sys.stderr)
            return 1
        # What the writer is accepting as read, so it shows and can go in the commit message.
        for message in cleared:
            print("cleared: %s" % message, file=out)
        print(path, file=out)
        return 0
    if args.command == "check":
        base = None if args.base in ("", "none") else args.base
        issues = check.run(repo, base)
        for i in issues:
            print(i, file=out)
        errors = sum(1 for i in issues if i.level == "error")
        warnings = len(issues) - errors
        print("%d error(s), %d warning(s)" % (errors, warnings), file=out)
        return 1 if errors else 0
    if args.command == "index":
        changes = index.stale(repo)
        if args.check:
            for path, _ in changes:
                print("stale: %s" % path, file=out)
            return 1 if changes else 0
        index.write(repo, changes)
        for path, text in changes:
            print("%s %s" % ("wrote" if text is not None else "removed", path), file=out)
        return 0
    if args.command == "search":
        if args.limit < 0:
            print("kb.py search: --limit is 0 (no limit) or more, not %d" % args.limit, file=sys.stderr)
            return 2
        hits = search.search(repo, " ".join(args.query), args.tag, args.status, args.limit or None)
        for h in hits:
            print(search.format_hit(h), file=out)
        return 0
    if args.command in ("related", "claims"):
        query = " ".join(args.query)
        try:
            if args.command == "related":
                if bool(args.query) == (args.note is not None):
                    print("kb.py related: give a query or --note <id>%s"
                          % (", not both" if args.query else ""), file=sys.stderr)
                    return 2
                if args.limit is not None and not _positive("--limit", args.limit, "related"):
                    return 2
                lines = related.related(repo, query or None, args.limit, args.area, args.status, args.note)
            else:
                if not _positive("--limit", args.limit, "claims"):
                    return 2
                lines = claims.table(repo, query, args.limit)
        except related.QueryError as e:
            print("kb.py %s: %s" % (args.command, e), file=sys.stderr)
            return 2
        print("\n".join(lines), file=out)
        return 0
    if args.command == "pairs":
        if not (_positive("--limit", args.limit, "pairs") and _positive("--max", args.max, "pairs")
                and _positive("--cap", args.cap, "pairs")):
            return 2
        try:
            lines = related.pairs(repo, args.since, args.limit, args.max, args.cap)
        except related.QueryError as e:
            print("kb.py pairs: %s" % e, file=sys.stderr)
            return 2
        print("\n".join(lines), file=out)
        return 0
    if args.command == "premises":
        try:
            code, lines = premises.lint(repo, args.file)
        except (OSError, UnicodeDecodeError) as e:
            print("kb.py premises: %s: %s" % (args.file, e), file=sys.stderr)
            return 2
        print("\n".join(lines), file=out)
        return code
    if args.command == "show":
        lines = show.show(repo, args.id)
        if lines is None:
            print("kb.py show: no note, topic or question page %s" % args.id, file=sys.stderr)
            return 1
        print("\n".join(lines), file=out)
        return 0
    if args.command == "browse":
        try:
            if args.site is not None:
                for page, missing in browse.write_site(repo, args.site):
                    if missing:
                        print("kb.py browse: %s: %d of %d clip files missing, so the page says so; `kb.py media "
                              "--site %s` downloads them" % (page.exp.id, len(missing), len(page.files), args.site),
                              file=sys.stderr)
            else:
                with open(args.out, "w", encoding="utf-8") as f:
                    f.write(browse.render(repo))
        except (OSError, exppage.PageError, exppage.MediaError) as e:
            print("kb.py browse: %s" % e, file=sys.stderr)
            return 1
        print(args.out if args.site is None else os.path.join(args.site, "index.html"), file=out)
        return 0
    if args.command == "media":
        try:
            for line in exppage.fetch(repo, args.site):
                print(line, file=out)
        except (OSError, exppage.PageError, exppage.MediaError) as e:
            print("kb.py media: %s" % e, file=sys.stderr)
            return 1
        return 0
    return 2

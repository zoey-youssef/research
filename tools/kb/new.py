"""`kb.py new`: scaffolds a paper note, an experiment (plan and runnable scaffold), an area
primer or a question page from templates/."""

import datetime
import os
import shutil

from .model import AREAS, AREA_SLUGS, EXPERIMENT_ID_RE, PAPER_ID_RE, TOPIC_ID_RE
from .repo import EXPERIMENTS_DIR, PAPERS_DIR, PRIMERS_DIR, QUESTIONS_DIR, TEMPLATES_DIR, TOPICS_DIR, read_text


class NewError(Exception):
    pass


def _fill_id(template, new_id):
    lines = template.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("id: "):
            lines[i] = "id: " + new_id
            break
    else:
        raise NewError("the template has no `id:` line")
    return "\n".join(lines)


def _write_new(path, text):
    if os.path.exists(path):
        raise NewError("%s already exists" % path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def new_paper(root, paper_id):
    """Writes kb/papers/<id>.md; returns its path relative to the root."""
    if not PAPER_ID_RE.match(paper_id) or paper_id.startswith("_"):
        raise NewError("%r is not a paper id <firstauthor><year><keyword> (lowercase ASCII)" % paper_id)
    rel = os.path.join(PAPERS_DIR, paper_id + ".md")
    text = _fill_id(read_text(os.path.join(root, TEMPLATES_DIR, "paper-note.md")), paper_id)
    _write_new(os.path.join(root, rel), text)
    return rel


def new_experiment(root, slug, today=None):
    """Writes experiments/<today>-<slug>/: plan.md from templates/experiment-plan.md, and the
    scaffold in templates/experiment/ (run.sh, src/main.py on lib/gthrun, requirements.txt;
    docs/experiments.md, "Starting an experiment"). Returns plan.md's path relative to the root."""
    today = today or datetime.date.today().isoformat()
    exp_id = "%s-%s" % (today, slug)
    if not EXPERIMENT_ID_RE.match(exp_id):
        raise NewError("%r is not a slug (lowercase kebab-case)" % slug)
    exp_dir = os.path.join(EXPERIMENTS_DIR, exp_id)
    if os.path.exists(os.path.join(root, exp_dir)):
        raise NewError("%s already exists" % exp_dir)
    text = _fill_id(read_text(os.path.join(root, TEMPLATES_DIR, "experiment-plan.md")), exp_id)
    scaffold = os.path.join(root, TEMPLATES_DIR, "experiment")
    if not os.path.isfile(os.path.join(scaffold, "run.sh")):
        raise NewError("%s has no run.sh" % os.path.join(TEMPLATES_DIR, "experiment"))
    rel = os.path.join(exp_dir, "plan.md")
    _write_new(os.path.join(root, rel), text)
    for top, dirs, files in os.walk(scaffold):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            src = os.path.join(top, name)
            dst = os.path.join(root, exp_dir, os.path.relpath(src, scaffold))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            shutil.copymode(src, dst)  # run.sh stays executable
    return rel


def new_primer(root, slug, today=None):
    """Writes kb/primers/<area>.md (without its written-against block, which `kb.py stamp`
    adds); returns its path relative to the root."""
    if slug not in AREA_SLUGS:
        raise NewError("%r is not an area slug (docs/knowledge-base.md, Research areas)" % slug)
    rel = os.path.join(PRIMERS_DIR, slug + ".md")
    text = _fill_id(read_text(os.path.join(root, TEMPLATES_DIR, "primer.md")), slug)
    name = dict(AREAS)[slug]
    text = text.replace("<area name>", name).replace("<YYYY-MM-DD>", today or datetime.date.today().isoformat())
    _write_new(os.path.join(root, rel), text)
    return rel


def new_question(root, slug, today=None):
    """Writes kb/questions/<slug>.md (without its written-against block: `kb.py stamp <slug>`
    adds it once the page is written); returns its path relative to the root."""
    if not TOPIC_ID_RE.match(slug):
        raise NewError("%r is not a question page id (lowercase kebab-case)" % slug)
    if slug in AREA_SLUGS:
        raise NewError("%r is an area slug; a question page needs another id" % slug)
    for rel_dir in (PAPERS_DIR, TOPICS_DIR):
        if os.path.exists(os.path.join(root, rel_dir, slug + ".md")):
            raise NewError("%r is already the id of %s" % (slug, os.path.join(rel_dir, slug + ".md")))
    rel = os.path.join(QUESTIONS_DIR, slug + ".md")
    text = _fill_id(read_text(os.path.join(root, TEMPLATES_DIR, "question.md")), slug)
    text = text.replace("<YYYY-MM-DD>", today or datetime.date.today().isoformat())
    _write_new(os.path.join(root, rel), text)
    return rel

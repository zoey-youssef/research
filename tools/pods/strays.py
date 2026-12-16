"""`strays`: pods on the account that the list doesn't expect. It needs nothing but the list and a
read-only key, so it can watch from another machine than the one `run` is on."""

import datetime
import re

from .joblist import STOP_SLACK_S

TIME_RE = re.compile(r"(\d{4}-\d\d-\d\d)[Tt ](\d\d:\d\d:\d\d)(?:\.\d+)?(Z|z|[+-]\d\d:\d\d)\Z")


def parse_time(text):
    """Seconds since 1970 for an RFC 3339 time, or None."""
    m = TIME_RE.match(text or "")
    if not m:
        return None
    zone = "+00:00" if m.group(3) in "Zz" else m.group(3)
    return datetime.datetime.fromisoformat("%sT%s%s" % (m.group(1), m.group(2), zone)).timestamp()


def find(lst, pods, now):
    """[(pod, why)] for the pods of the account (`Api.list_pods`) that shouldn't be there."""
    out, per_job = [], {}
    live = [p for p in pods if p["status"] != "TERMINATED"]
    for p in live:
        job = lst.job_of_pod(p.get("name") or "")
        born = parse_time(p.get("createdAt"))
        if job is None:
            why = "not one of this list's"
        elif p["status"] in ("EXITED", "ERROR"):
            why = "stopped (%s), but not deleted" % p["status"]
        elif born is None:
            why = "its age can't be read"
        elif now - born > lst.lifetime_s(job) + STOP_SLACK_S:
            why = "%.1f hours old, over the %.1f it may live" % ((now - born) / 3600, lst.lifetime_s(job) / 3600)
        else:
            why = None
            per_job.setdefault(job.name, []).append(p)
        if why:
            out.append((p, why))
    for name, ps in per_job.items():
        if len(ps) > 1:
            out += [(p, "job %s has %d pods" % (name, len(ps))) for p in ps]
    expected = sum(len(ps) for ps in per_job.values())
    if expected > lst.max_pods and not out:
        out += [(p, "%d pods, over the list's %d" % (expected, lst.max_pods)) for ps in per_job.values() for p in ps]
    return out

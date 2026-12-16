"""`strays`: pods on the account that the list doesn't expect. It needs nothing but the list and a
read-only key, so it can watch from another machine than the one `run` is on."""

from .provider import GONE, STOPPED


def find(lst, pods, now):
    """[(pod, why)] for the pods of the account (`Account.list`) that shouldn't be there."""
    out, per_job = [], {}
    live = [p for p in pods if p.state != GONE]
    for p in live:
        job = lst.job_of_pod(p.name)
        if job is None:
            why = "not one of this list's"
        elif p.state == STOPPED:
            why = "stopped (%s), but not deleted" % p.said
        elif p.made is None:
            why = "its age can't be read"
        elif now - p.made > lst.lifetime_s(job) + lst.provider.stop_slack_s:
            why = "%.1f hours old, over the %.1f it may live" % ((now - p.made) / 3600, lst.lifetime_s(job) / 3600)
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

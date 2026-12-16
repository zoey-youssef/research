"""What the list has spent and may still spend.

Runpod's billing record is the truth but lags, so each pod counts as the larger of its record and
our own estimate: its price and its disk, from the moment we asked for it until the moment we saw
it gone."""

import datetime

from .joblist import STOP_SLACK_S


def rfc3339(t):
    return datetime.datetime.fromtimestamp(int(t), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def spent(lst, pod, now):
    end = pod["ended"] if pod["ended"] is not None else now
    return max(lst.rate(pod["price"]) * max(0.0, end - pod["opened"]) / 3600.0, pod["billed"])


def committed(lst, pod, now):
    """The most this pod can come to: for a live one, up to Runpod's own stop."""
    if pod["ended"] is not None:
        return spent(lst, pod, now)
    return max(lst.rate(pod["price"]) * (max(now, pod["stop_at"] + STOP_SLACK_S) - pod["opened"]) / 3600.0, spent(lst, pod, now))


def totals(lst, state, now):
    """(spent, committed) over the list's pods, in dollars."""
    return (sum(spent(lst, p, now) for p in state["pods"]), sum(committed(lst, p, now) for p in state["pods"]))


def new_pod_cost(lst, job):
    return lst.rate(lst.pod.max_price) * (lst.lifetime_s(job) + STOP_SLACK_S) / 3600.0


def refusal(lst, state, job, now, balance):
    """Why a pod for `job` may not be started now, or None. The credit must cover the pods that
    are running as well, because at $0 Runpod deletes every pod and its data with it."""
    used, promised = totals(lst, state, now)
    new = new_pod_cost(lst, job)
    if promised + new > lst.cap_usd:
        return ("the cap: $%.2f spent, $%.2f with what the running pods may still cost, and this pod could cost $%.2f, "
                "over the cap of $%.2f" % (used, promised, new, lst.cap_usd))
    if promised - used + new > balance:
        return ("the credit: $%.2f is left on the account, the running pods may still cost $%.2f and this pod $%.2f"
                % (balance, promised - used, new))
    return None


def read_billing(api, state):
    """{pod id: dollars} for the list's pods, or {} before the first one."""
    if not state["pods"]:
        return {}
    ids = {p["id"] for p in state["pods"]}
    return {k: v for k, v in api.pod_billing(rfc3339(min(p["opened"] for p in state["pods"]))).items() if k in ids}

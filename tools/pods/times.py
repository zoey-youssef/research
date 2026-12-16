"""RFC 3339 times, as the services and `status` write them."""

import datetime
import re

TIME_RE = re.compile(r"(\d{4}-\d\d-\d\d)[Tt ](\d\d:\d\d:\d\d)(?:\.\d+)?(Z|z|[+-]\d\d:\d\d)\Z")


def rfc3339(t):
    return datetime.datetime.fromtimestamp(int(t), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(text):
    """Seconds since 1970 for an RFC 3339 time, or None, also for one that can't be, such as month 0."""
    m = TIME_RE.match(text) if isinstance(text, str) else None
    if not m:
        return None
    zone = "+00:00" if m.group(3) in "Zz" else m.group(3)
    try:
        return datetime.datetime.fromisoformat("%sT%s%s" % (m.group(1), m.group(2), zone)).timestamp()
    except (ValueError, OverflowError):
        return None

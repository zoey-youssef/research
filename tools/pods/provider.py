"""The one interface between this tool and a company that rents out GPU machines (docs/pods.md,
"Providers"). Everything that only one company does is in its module, `providers/<name>.py`, whose
`PROVIDER` is a `Provider`. The rest of the tool sees `Machine` records and the two errors below,
and never a field or a status of the company's own."""

import importlib
import os
import pkgutil
from typing import NamedTuple, Optional

HERE = os.path.dirname(os.path.abspath(__file__))

# What the tool's safety rests on. A provider says for each how it is met, by the service itself or
# by a replacement that its module brings. One that can't say it isn't used at all: see `find`.
GUARANTEES = {
    "ends": "a machine is deleted at the end of its timer, and costs nothing after its stop time, with nobody left to ask for it",
    "once": "a create that is repeated with its key, within a time that the provider states, never makes a second machine",
    "money": "a machine's real price, what was billed and the account's balance can be read",
    "deleted": "whether a deleted machine is really gone can be read",
    "private": "only machines in the company's own data centres are rented, never a stranger's",
}

# A machine's state. STARTING is also any state that the module doesn't know: it waits.
STARTING, RUNNING, STOPPED, GONE = "starting", "running", "stopped", "gone"
DEAD = (STOPPED, GONE)  # what was on it is lost


class Machine(NamedTuple):
    id: str
    name: str  # "" if it has none
    state: str
    said: str  # the provider's own word for the state, for messages
    price: Optional[float]  # dollars an hour, what `Provider.rate` adds not included; None if it doesn't say
    made: Optional[float]  # when, in seconds since 1970, or None
    ssh: Optional[dict]  # {"host", "port", "username"} once it has an address
    raw: dict  # the provider's own answer. Only its module reads it


class ProviderError(ValueError):
    """The provider can't be used."""


class KeyFileError(Exception):
    """The file with the account's key can't be used. Never says what is in it."""


class Refused(Exception):
    """The provider answered, and the answer is no."""

    later = False  # to a create: no such machine is free now, so asking again later may work
    used = False  # to a repeated create: its key made a machine, which is gone since


class NoAnswer(Exception):
    """No usable answer (no network, a timeout, a busy service, an answer of another shape). For a
    create or a delete this says nothing about whether it happened."""


class Provider:
    """What can be said and checked without the account's key."""

    name = None  # in the job list and the state; the module's name
    title = None  # in messages
    guarantees = {}  # a key of GUARANTEES -> how it is met
    fields = ()  # the fields of the job list's `pod` that are this provider's own
    repeat_s = None  # how long after the first create a repeat with its key is sure to make no second machine
    stop_slack_s = None  # how long after its stop time a machine may still be up, or be billed for

    def bad_fields(self, own):
        """What is wrong with `fields`, given as a dict, or None."""
        raise NotImplementedError

    def rate(self, price, disk_gb):
        """Dollars per hour for a machine at `price`, with everything else that is billed."""
        raise NotImplementedError

    def request(self, spec, name, public_key, timer_s, stop_at):
        """The request for a machine like `spec` (joblist.PodSpec; `spec.own` holds `fields`), as
        JSON: it is saved before it is sent, so that a repeat is the same. The machine runs an ssh
        server that lets `public_key` in, and is deleted `timer_s` after its start. From `stop_at` on
        it costs nothing, whatever state it is in."""
        raise NotImplementedError

    def ours(self, machine, opened, stop_at):
        """Whether a listed machine with the name of ours is what our create made, asked for at
        `opened` with this stop time, and not another run's of the same list."""
        raise NotImplementedError

    def wrong(self, spec, machine, opened, stop_at, now):
        """Why the machine isn't the one that was asked for, or None. Its record must confirm the
        guarantees, the price, and whatever else of `spec` it shows. For what it doesn't show, only
        the request was made (a module says which parts those are).
        Checked before any of our files go there."""
        raise NotImplementedError

    def connect(self, key_file):
        """The `Account` whose key is in this file, or KeyFileError. Sends nothing."""
        raise NotImplementedError


class Account:
    """The calls. Each raises Refused or NoAnswer, and nothing else for anything the service does."""

    def redact(self, text):
        """`text` without the key, for everything that is printed or saved."""
        raise NotImplementedError

    def create(self, request, key):
        """Asks once for the machine, never again by itself, and returns it. The same `request` and
        `key` return the same machine, for `repeat_s` after the first time, and later may make
        another. Once the machine is gone they are Refused, with `used`, within the same time."""
        raise NotImplementedError

    def get(self, machine_id):
        """The machine, or None if there is none of that id."""
        raise NotImplementedError

    def list(self):
        """Every machine on the account, whoever made it. All of them, or NoAnswer: never a part."""
        raise NotImplementedError

    def delete(self, machine_id):
        """Asks for it. Only `get` and `list` say whether it happened."""
        raise NotImplementedError

    def balance(self):
        """Dollars left on the account."""
        raise NotImplementedError

    def billed(self, since):
        """{machine id: dollars billed since then (seconds since 1970)}. It may lag."""
        raise NotImplementedError


def names():
    return sorted(m.name for m in pkgutil.iter_modules([os.path.join(HERE, "providers")]))


def find(name):
    """The provider of that name, or ProviderError if there is none or it isn't safe to use."""
    if name not in names():
        raise ProviderError("provider must be one of %s, not %r" % (", ".join(names()), name))
    p = importlib.import_module("%s.providers.%s" % (__package__, name)).PROVIDER
    for g, text in GUARANTEES.items():
        if not p.guarantees.get(g):
            raise ProviderError("provider %s can't be used, as it doesn't guarantee this: %s" % (name, text))
    return p

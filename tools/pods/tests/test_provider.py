"""What every provider must prove (docs/pods.md, "Providers"): the guarantees of provider.py, call by
call, through its module and its stand-in. What `run` makes of them is in the other files."""

import json
import os
import re
import socket
import time
import unittest
from unittest import mock

from pods import provider
from pods.provider import DEAD, GUARANTEES, RUNNING, STOPPED, Machine, NoAnswer, Refused
from pods.tests.cloud import OPS, WRONG
from pods.tests.support import HERE, KEY, NAME, PROVIDER, SLOW, CloudTest, StandIn, job, run_args

TOOL = os.path.dirname(HERE)


class TestFind(CloudTest):
    def test_a_provider_without_a_guarantee_is_not_used(self):
        """Whichever it leaves out, or says nothing about, and for every command. Nothing is sent."""
        self.write([job()])
        key = os.path.join(self.d, "api-key")
        for g in GUARANTEES:
            for rest in ({k: v for k, v in PROVIDER.guarantees.items() if k != g}, dict(PROVIDER.guarantees, **{g: ""}), dict(PROVIDER.guarantees, **{g: None})):
                with self.subTest(g=g, rest=rest), mock.patch.object(type(PROVIDER), "guarantees", rest):
                    with self.assertRaises(provider.ProviderError):
                        provider.find(NAME)
                    for argv in (run_args(self.d), run_args(self.d, "--stop"), ["status", self.lst], ["strays", self.lst, "--api-key-file", key]):
                        self.assertEqual(self.cli(argv), 2)
                        self.assertIn("it doesn't guarantee this: " + GUARANTEES[g], self.out)
        self.assertEqual(self.cloud.requests, [])

    def test_every_module(self):
        for name in provider.names():
            with self.subTest(name=name):
                p = provider.find(name)
                self.assertEqual(p.name, name)
                self.assertEqual(set(p.guarantees), set(GUARANTEES))
                self.assertTrue(p.title and p.stop_slack_s > 0 and p.repeat_s > 3600)
                self.assertTrue(os.path.exists(os.path.join(HERE, "stand_ins", name + ".py")), "no stand-in, so it was never tested")

    def test_only_its_module_knows_a_provider(self):
        for f in sorted(os.listdir(TOOL)):
            if f.endswith(".py"):
                with open(os.path.join(TOOL, f), encoding="utf-8") as g:
                    self.assertIsNone(re.search("|".join(provider.names()), g.read(), re.I), f)

    def test_the_stand_in_is_whole(self):
        self.assertEqual(set(StandIn.WRONG), set(WRONG))
        self.assertEqual(set(StandIn.OWN), set(PROVIDER.fields))


class TestStandIn(CloudTest):
    def test_a_request_cut_off_by_a_kill_never_happened(self):
        with socket.create_connection(("127.0.0.1", self.cloud.server.server_address[1])) as c:
            c.sendall(b"POST /x HTTP/1.1\r\nHost: x\r\nContent-Length: 9\r\n\r\n{")
            c.shutdown(socket.SHUT_WR)
            self.assertEqual(c.recv(1), b"")  # closed, without an answer
        self.assertEqual((self.cloud.requests, self.cloud.errors), ([], []))


class TestAccount(CloudTest):
    def setUp(self):
        super().setUp()
        self.lst = self.write([job()])
        self.account = StandIn.connect(os.path.join(self.d, "api-key"), self.cloud.url)

    def ask(self, name="test-one-1", key="k", timer_s=900, stop_in=1000):
        """Asks for a machine as `run` does: the request has been through the state file."""
        self.opened, self.stop_at = time.time(), time.time() + stop_in
        self.request = json.loads(json.dumps(PROVIDER.request(self.lst.pod, name, "ssh-ed25519 AAAAfake", timer_s, self.stop_at)))
        return self.account.create(self.request, key)

    def until(self, ready):
        end = time.time() + 20 * SLOW
        while not ready():
            self.assertLess(time.time(), end)
            time.sleep(0.05)

    def test_the_record(self):
        made = self.ask()
        self.until(lambda: self.account.get(made.id).state == RUNNING)
        m = self.account.get(made.id)
        self.assertIsInstance(m, Machine)
        self.assertEqual((m.id, m.name, m.price), (made.id, "test-one-1", self.cloud.price))
        self.assertAlmostEqual(m.made, self.opened, delta=5)
        self.assertEqual(m.ssh, self.cloud.address(self.cloud.pods[m.id]))
        self.assertTrue(m.said)

    # "ends"

    def test_it_is_gone_after_its_timer(self):
        m = self.ask(timer_s=1)
        self.until(lambda: self.account.get(m.id) is None)
        self.assertEqual((self.account.list(), self.cloud.calls.count("delete")), ([], 0))

    def test_it_is_dead_after_its_stop_time(self):
        m = self.ask(stop_in=2)
        self.until(lambda: (self.account.get(m.id) or m._replace(state=STOPPED)).state in DEAD)
        self.assertEqual(self.cloud.calls.count("delete"), 0)
        for left in self.account.list():
            self.assertTrue(PROVIDER.ours(left, self.opened, self.stop_at))  # still known as ours

    # "once"

    def test_the_same_request_is_the_same_machine(self):
        m = self.ask()
        self.assertEqual([self.account.create(self.request, "k").id for _ in range(3)], [m.id] * 3)
        self.assertEqual(self.cloud.made, [m.id])
        self.assertNotEqual(self.ask(key="k2").id, m.id)

    def test_the_same_request_once_it_is_gone(self):
        self.account.delete(self.ask().id)
        with self.assertRaises(Refused) as c:
            self.account.create(self.request, "k")
        self.assertTrue(c.exception.used)
        self.assertEqual(len(self.cloud.made), 1)

    def test_a_create_is_sent_once(self):
        """Only the caller may repeat it: it saves that it asks before each time."""
        for what in ("busy", "drop before", "drop after"):
            self.cloud.fault("create", 1, what)
            before = self.cloud.calls.count("create")
            with self.subTest(what=what), self.assertRaises(NoAnswer):
                self.ask(key=what)
            self.assertEqual(self.cloud.calls.count("create"), before + 1)

    # "money"

    def test_money(self):
        m = self.ask()
        self.cloud.balance, self.cloud.billed = 12.5, {m.id: 0.75}
        self.assertEqual(self.account.balance(), 12.5)
        self.assertEqual(self.account.billed(self.opened), {m.id: 0.75})
        self.assertGreaterEqual(PROVIDER.rate(m.price, 40), m.price)

    # "deleted"

    def test_deleted(self):
        m = self.ask()
        self.cloud.fault("delete", 1, "ignored")
        self.account.delete(m.id)  # a yes, and nothing happened
        self.assertEqual((self.account.get(m.id).id, [x.id for x in self.account.list()]), (m.id, [m.id]))
        self.account.delete(m.id)
        self.assertEqual((self.account.get(m.id), self.account.list()), (None, []))

    def test_every_machine_is_listed(self):
        ids = [self.cloud.add("m%d" % i) for i in range(7)]
        self.assertEqual(sorted(m.id for m in self.account.list()), ids)

    # "private", and everything else that was asked for

    def test_what_is_not_as_asked_for(self):
        m = self.ask()
        wrong = lambda m: PROVIDER.wrong(self.lst.pod, m, self.opened, self.stop_at, time.time())  # noqa: E731
        self.assertIsNone(wrong(self.account.get(m.id)))
        for k in WRONG:
            self.cloud.answer = StandIn.WRONG[k]
            self.assertTrue(wrong(self.account.get(m.id)), k)

    def test_ours(self):
        m = self.ask()
        self.assertTrue(PROVIDER.ours(m, self.opened, self.stop_at))
        self.assertFalse(PROVIDER.ours(m, self.opened - 900, self.stop_at - 900))
        self.cloud.stop(m.id)
        m = self.account.get(m.id)
        self.assertTrue(m is None or PROVIDER.ours(m, self.opened, self.stop_at))

    # The two errors.

    def test_errors(self):
        m = self.ask()
        calls = {"create": lambda: self.account.create(self.request, "k"), "get": lambda: self.account.get(m.id), "list": self.account.list,
                 "delete": lambda: self.account.delete(m.id), "balance": self.account.balance, "billed": lambda: self.account.billed(self.opened)}
        self.assertEqual(set(calls), set(OPS))
        for op, f in calls.items():
            for what, want in (("busy", NoAnswer), ("drop before", NoAnswer), (("refused", "no, " + KEY), Refused)):
                with self.subTest(op=op, what=what):
                    self.cloud.fault(op, self.cloud.TRIES, what)
                    with self.assertRaises(want) as c:
                        f()
                    self.assertNotIn(KEY, str(c.exception) + repr(c.exception) + repr(vars(c.exception)))
                    self.cloud.faults = []
                    if want is Refused:
                        self.assertFalse(c.exception.later or c.exception.used)
        self.cloud.fault("create", 1, "no machine")
        with self.assertRaises(Refused) as c:
            self.ask(key="another")
        self.assertTrue(c.exception.later)
        self.assertFalse(c.exception.used)

    def test_redact(self):
        self.assertNotIn(KEY, self.account.redact("a %s b" % KEY))
        self.assertNotIn(KEY, repr(self.account))


if __name__ == "__main__":
    unittest.main()

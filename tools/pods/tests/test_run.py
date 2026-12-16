"""`run` against the stand-in: the plan's list of failures, and the money rules."""

import json
import os
import threading
import time
import unittest

from pods import money
from pods import state as S
from pods.tests.cloud import KEY, POD_KEY
from pods.tests.support import SLOW, CloudTest, job


class TestNormal(CloudTest):
    def test_one_job(self):
        self.write([job()])
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(self.steps(), [0, 1, 2, 3, 4])
        self.assertIn("hello from attempt 1", self.result("one", "logs/stdout-1.log"))
        self.assertEqual(len(self.cloud.made), 1)
        self.assertEqual(self.cloud.pods, {})
        self.assertTrue(self.cloud.deletes[0][1]["one"] > 0, "deleted before its results were here")
        self.assertTrue(os.path.isdir(os.path.join(self.d, "list", "jobs", "one", "output", "sub", "empty")))
        self.assertFalse([n for n in os.listdir(os.path.join(self.d, "list", "jobs", "one")) if n.endswith(".tar")])

    def test_what_is_asked_of_runpod(self):
        lst = self.write([job(hours=2)])
        before = time.time()
        self.assertEqual(self.run_list(), 0, self.out)
        b = next(json.loads(r[2]) for r in self.cloud.requests if r[0] == "POST")
        self.assertEqual(b["cloud"], "SECURE")
        self.assertEqual(b["restarts"], {"policy": "NEVER", "terminateOnExit": True})
        self.assertEqual(b["env"], {"PUBLIC_KEY": "ssh-ed25519 AAAAfake"})  # and not someone@some-machine
        self.assertEqual(b["ports"], ["22/tcp"])
        self.assertNotIn("mounts", b)
        self.assertEqual(b["entrypoint"], ["/usr/bin/env", "-u", "RUNPOD_API_KEY", "/bin/bash", "-c"])
        self.assertIn("sleep 10800;", b["cmd"][0])  # 1.5 times 2 hours
        from pods.times import parse_time
        self.assertAlmostEqual(parse_time(b["stopAt"]), before + lst.lifetime_s(lst.jobs[0]), delta=20)

    def test_two_jobs_at_once(self):
        self.write([job("one", ["20", "--step-s", "0.1"]), job("two", ["20", "--step-s", "0.1"]), job("three", ["2"])])
        most = [0]
        add = self.cloud.add

        def counting(*a, **k):
            r = add(*a, **k)
            most[0] = max(most[0], len(self.cloud.pods))
            return r

        self.cloud.add = counting
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(most[0], 2)  # both at once, and never a third
        self.assertEqual(len(self.cloud.made), 3)
        for n, k in (("one", 20), ("two", 20), ("three", 2)):
            self.assertEqual(self.steps(n), list(range(k)))

    def test_a_job_that_fails_is_brought_back_and_not_run_again(self):
        self.write([job(args=["3", "--exit", "7"])])
        self.assertEqual(self.run_list(), 1, self.out)
        self.assertEqual(self.state()["jobs"]["one"]["exit_code"], 7)
        self.assertEqual(self.steps(), [0, 1, 2])
        self.assertEqual((len(self.cloud.made), self.cloud.pods), (1, {}))
        self.assertEqual(self.run_list(), 1)  # again: nothing is started
        self.assertEqual(len(self.cloud.made), 1)

    def test_a_command_that_does_not_exist(self):
        self.write([job(command=["no-such-program"])])
        self.assertEqual(self.run_list(), 1, self.out)
        self.assertEqual(self.state()["jobs"]["one"]["exit_code"], 127)
        self.assertIn("didn't start", self.result("one", "logs/stderr-1.log"))


class TestLost(CloudTest):
    def test_a_pod_that_never_starts(self):
        self.write([job()], start_minutes=0.01)
        self.cloud.boot_s = 60
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertEqual(len(self.cloud.made), 2)  # the first and its one replacement
        self.assertEqual(self.cloud.pods, {})
        self.assertIn("out of replacements", self.state()["jobs"]["one"]["why"])

    def when(self, ready, act):
        """Does `act` once, as soon as `ready()`, from another thread."""
        def go():
            end = time.time() + 60
            while time.time() < end:
                try:
                    if ready():
                        return act()
                except (OSError, ValueError, KeyError, IndexError, TypeError):
                    pass
                time.sleep(0.01)
        t = threading.Thread(target=go, daemon=True)
        t.start()
        self.addCleanup(t.join, 5)

    def copied(self):
        return self.state()["jobs"]["one"]["copy"]["n"] >= 2

    def lost_midway(self, act, others=()):
        self.write([job(args=["40", "--step-s", "0.1"])] + list(others), copy_minutes=0.01)
        self.when(lambda: self.state()["jobs"]["one"]["copy"] and self.copied(), act)
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(len(self.cloud.made), 2 + len(others))
        self.assertEqual(self.cloud.pods, {})
        self.assertEqual(self.steps(), list(range(40)))
        attempts = self.result("one", "output/attempts.txt").splitlines()
        self.assertEqual(attempts[0], "1 start from 0")
        self.assertRegex(attempts[1], r"^2 resume from [1-9]")  # from the last copy, not from nothing
        self.assertIn("hello from attempt 1", self.result("one", "logs/stdout-1.log"))

    def test_lost_midway_gone(self):
        self.lost_midway(lambda: self.cloud.lose("pod0001"))

    def test_lost_midway_stopped(self):
        self.lost_midway(lambda: self.cloud.stop("pod0001"))

    def test_lost_midway_unreachable(self):
        def cut():
            self.cloud.ports[self.port_of("one")] = "nowhere"  # Runpod says RUNNING, ssh doesn't answer
        self.lost_midway(cut, [job("two", ["150", "--step-s", "0.1"])])
        first = self.state()["pods"][[p["job"] for p in self.state()["pods"]].index("one")]
        self.assertEqual((first["name"], first["lost"]), ("test-one-1", True))
        self.assertIn(first["id"], [d[0] for d in self.cloud.deletes])
        self.assertNotIn("two: its pod doesn't answer", self.out)

    def test_lost_midway_unreachable_in_the_other_order(self):  # review 2, M4
        self.created_late("one")
        self.test_lost_midway_unreachable()
        self.assertNotEqual(self.pod_of("one"), "pod0001")

    def test_out_of_replacements(self):
        self.write([job(args=["400", "--step-s", "0.1"])], replacements=0, copy_minutes=0.01)
        self.when(lambda: self.copied(), lambda: self.cloud.lose("pod0001"))
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertEqual((len(self.cloud.made), self.cloud.pods), (1, {}))
        js = self.state()["jobs"]["one"]
        self.assertEqual(js["status"], "interrupted")
        self.assertTrue(os.path.exists(os.path.join(self.d, "list", "jobs", "one", "copy-%d.tar" % js["copy"]["n"])))

    def test_short_outage_loses_nothing(self):
        self.write([job(args=["10", "--step-s", "0.1"])], unreachable_minutes=1)
        self.when(lambda: self.state()["pods"][0]["phase"] == "running", lambda: self.cloud.fault("ssh", 5))
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertIn("doesn't answer", self.out)
        self.assertEqual(len(self.cloud.made), 1)

    def test_no_network_here_is_not_a_lost_pod(self):
        # Neither ssh nor Runpod answers, for longer than unreachable_minutes (0.6 s).
        self.write([job(args=["10", "--step-s", "0.1"])])

        def cut():
            self.cloud.fault("ssh", 4)
            self.cloud.fault("GET /v2/pods/id", 16, "drop before")  # 4 looks, each tried 4 times
        self.when(lambda: self.state()["pods"][0]["phase"] == "running", cut)
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(len(self.cloud.made), 1)

    def test_died_without_an_exit_code_resumes_on_the_same_pod(self):
        self.write([job(args=["6", "--die-first"])])
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(len(self.cloud.made), 1)
        self.assertEqual(self.result("one", "output/attempts.txt").splitlines(), ["1 start from 0", "2 resume from 4"])

    def test_exit_75_gets_another_machine(self):
        self.write([job(args=["6", "--exit-first", "75"])])
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(len(self.cloud.made), 2)
        self.assertEqual(self.result("one", "output/attempts.txt").splitlines(), ["1 start from 0", "2 resume from 6"])

    def test_not_what_was_asked_for(self):
        for wrong in ({"cloud": "COMMUNITY"}, {"cost": 0.31}, {"gpu": {"id": "NVIDIA RTX A5000", "vcpuCount": 4, "memory": 25}},
                      {"mounts": {"persistent": {"size": 20, "path": "/workspace"}}}, {"restarts": {"policy": "ALWAYS", "terminateOnExit": False}}):
            with self.subTest(wrong=wrong):
                self.setUp()
                self.write([job()], replacements=0)
                self.cloud.answer = wrong
                self.assertEqual(self.run_list(), 3, self.out)
                self.assertEqual((len(self.cloud.made), self.cloud.pods), (1, {}))
                self.assertIn("not what was asked for", self.out)
                self.assertNotIn("started", self.out)


class TestCopies(CloudTest):
    def stays_until_safe(self, op, what):
        self.write([job()])
        pods_seen = []
        self.cloud.fault(op, 3, what)
        take = self.cloud.take

        def spy(o):
            r = take(o)
            if o == op and r:
                pods_seen.append((len(self.cloud.pods), len(self.cloud.deletes)))
            return r

        self.cloud.take = spy
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(pods_seen, [(1, 0)] * 3)  # still there at each failure
        self.assertIn("THE RESULTS ARE NOT SAFE YET", self.out)
        self.assertEqual(self.steps(), [0, 1, 2, 3, 4])
        self.assertTrue(self.cloud.deletes[0][1]["one"] > 0)

    def test_copy_fails(self):
        self.stays_until_safe("scp-get", "fail")

    def test_copy_has_a_wrong_hash(self):
        self.stays_until_safe("scp-get", "corrupt")

    def test_copy_is_cut_short(self):
        self.stays_until_safe("scp-get", "short")

    def test_snapshot_fails_on_the_pod(self):
        self.stays_until_safe("agent-snapshot", "fail")

    def test_a_copy_that_never_works_never_deletes(self):
        # Until the pod's own timer ends it: only Runpod's side may remove it.
        self.write([job(hours=4 * SLOW / 1.5 / 3600)], replacements=0)  # a 4 s timer
        self.cloud.fault("scp-get", 10 ** 6, "fail")
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertEqual(self.cloud.deletes, [])
        self.assertIn("NOT SAFE", self.out)

    def test_uploads_are_checked_and_repeated(self):
        self.write([job()])
        self.cloud.fault("scp-put", 1, "fail")
        self.cloud.fault("scp-put", 3, "corrupt")  # agent.py, job.json or the input, whichever comes
        code = self.run_list()
        self.assertEqual(code, 0, self.out)
        self.assertEqual(self.steps(), [0, 1, 2, 3, 4])

    def test_a_lost_answer_to_start_does_not_start_twice(self):
        self.write([job(args=["10", "--step-s", "0.05"])], unreachable_minutes=1)
        self.cloud.fault("agent-start", 1, "lost answer")
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(self.result("one", "output/attempts.txt").splitlines(), ["1 start from 0"])

    def test_changed_input_is_refused_for_a_replacement(self):
        self.write([job(args=["6", "--exit-first", "75"])])

        def change():
            with open(os.path.join(self.d, "job.py"), "a") as f:
                f.write("# changed\n")
            return self.safe_now()
        self.cloud.on_delete = change
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertIn("inputs changed", self.out)
        self.assertEqual((len(self.cloud.made), self.cloud.pods), (1, {}))


class TestDelete(CloudTest):
    def test_a_delete_that_fails_is_repeated(self):
        for what in ((500, "oops"), (403, "no"), "drop before", "drop after", "ignored"):
            with self.subTest(what=what):
                self.setUp()
                self.write([job()])
                self.cloud.fault("DELETE /v2/pods/id", 2, what)
                self.assertEqual(self.run_list(), 0, self.out)
                self.assertEqual(self.cloud.pods, {})

    def test_a_pod_that_stays_is_reported(self):
        self.write([job()])
        self.cloud.fault("DELETE /v2/pods/id", 10 ** 6, "ignored")
        self.assertEqual(self.run_list(), 4, self.out)
        self.assertIn("POD NOT DELETED", self.out)
        self.assertIn("PODS MAY STILL BE BILLING", self.out)
        self.assertEqual(self.bytes_in_copy(), 10)  # 5 steps
        self.cloud.faults = []
        self.assertEqual(self.run_list(), 0, self.out)  # run again: it finishes the job
        self.assertEqual(self.cloud.pods, {})
        self.assertEqual(len(self.cloud.made), 1)

    def bytes_in_copy(self):
        return self.safe_now()["one"]


class TestCreate(CloudTest):
    def test_lost_answers_make_one_pod(self):
        self.write([job()])
        self.cloud.fault("POST /v2/pods", 1, "drop after")
        self.cloud.fault("POST /v2/pods", 1, (503, "busy"))
        self.cloud.fault("POST /v2/pods", 1, "drop before")
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(len(self.cloud.made), 1)

    def test_made_and_gone_before_we_heard(self):
        self.write([job()])
        self.cloud.fault("POST /v2/pods", 1, "drop after")
        add = self.cloud.add

        def add_then_lose(*a, **k):
            r = add(*a, **k)
            if len(self.cloud.made) == 1:
                threading.Timer(0.02, self.cloud.lose, (r,)).start()
            return r
        self.cloud.add = add_then_lose
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual((len(self.cloud.made), self.cloud.pods), (2, {}))
        pods = self.state()["pods"]
        self.assertEqual([(p["lost"], bool(p["ended"])) for p in pods], [(True, True), (False, True)])  # the first counts, as lost and as spent

    def test_a_refusal_after_a_lost_answer_finds_the_pod(self):
        # The first request made the pod; its repeat is refused, as it may be once stopAt is past.
        self.write([job()])
        self.cloud.fault("POST /v2/pods", 1, "drop after")
        self.cloud.fault("POST /v2/pods", 1, (400, "stopAt is in the past"))
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual((len(self.cloud.made), self.cloud.pods), (1, {}))

    def test_no_machine_free_waits(self):
        self.write([job()])
        self.cloud.fault("POST /v2/pods", 3, (400, "no capacity"))
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(len(self.cloud.made), 1)

    def test_no_machine_free_gives_up(self):
        self.write([job()], gpu_wait_minutes=0.005)
        self.cloud.fault("POST /v2/pods", 10 ** 6, (400, "no capacity"))
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertIn("no capacity", self.state()["jobs"]["one"]["why"])
        self.assertEqual(self.cloud.made, [])

    def test_refusals_stop_at_once(self):
        for status in (401, 402, 403, 422):
            with self.subTest(status=status):
                self.setUp()
                self.write([job("one"), job("two")], max_pods=1)
                self.cloud.fault("POST /v2/pods", 10 ** 6, (status, "no"))
                self.assertEqual(self.run_list(), 3, self.out)
                self.assertLessEqual(sum(r[0] == "POST" for r in self.cloud.requests), 2)

    def test_a_pod_the_state_does_not_know(self):
        self.write([job()])
        self.cloud.add("test-one-1")
        self.assertEqual(self.run_list(), 2, self.out)
        self.assertIn("doesn't know it", self.out)
        self.assertEqual(len(self.cloud.pods), 1)  # not ours to delete: it may hold results

    def test_other_pods_are_left_alone(self):
        self.write([job()])
        other = self.cloud.add("someone-elses")
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(list(self.cloud.pods), [other])

    def test_two_runs_at_once_are_refused(self):
        self.write([job()])
        os.mkdir(os.path.join(self.d, "list"))
        lock = S.RunLock(os.path.join(self.d, "list", "lock"))
        self.assertEqual(self.run_list(), 2)
        self.assertIn("another `run`", self.out)
        lock.close()
        self.assertEqual(self.run_list(), 0, self.out)

    def test_another_providers_state_is_refused(self):
        self.write([job()])
        self.assertEqual(self.run_list(), 0, self.out)
        state = self.state()
        for live, code in ((False, 2), (True, 4)):  # 4: its pod may still be billing, over there
            state["provider"], state["pods"][0]["phase"] = "other", "running" if live else "gone"
            S.write_json(os.path.join(self.d, "list", "state.json"), state)
            for argv in ((), ("--stop",)):
                self.assertEqual(self.run_list(*argv), code, self.out)
                self.assertIn("pods at the provider 'other'", self.out)
            self.assertEqual(self.cli(["status", self.lst]), 2)
            self.assertIn("pods at the provider 'other'", self.out)
        self.assertEqual(self.state(), state)
        self.assertEqual(len(self.cloud.made), 1)

    def test_a_changed_job_is_refused(self):
        self.write([job()])
        self.assertEqual(self.run_list(), 0, self.out)
        self.write([job(args=["9"])])
        self.assertEqual(self.run_list(), 2)
        self.assertIn("another name", self.out)


class TestMoney(CloudTest):
    def test_the_cap_before_the_first_pod(self):
        self.write([job(hours=20)], cap_usd=9)  # 31.5 h at $0.31 is over $9
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertEqual(self.cloud.made, [])
        self.assertIn("the cap", self.state()["jobs"]["one"]["why"])

    def test_the_cap_holds_a_second_pod_back_until_the_first_is_cheaper_than_feared(self):
        lst = self.write([job("one", ["10", "--step-s", "0.05"], hours=10), job("two", hours=10)])
        one = money.new_pod_cost(lst, lst.jobs[0])
        self.write([job("one", ["10", "--step-s", "0.05"], hours=10), job("two", hours=10)], cap_usd=1.5 * one)
        most = [0]
        add = self.cloud.add

        def counting(*a, **k):
            r = add(*a, **k)
            most[0] = max(most[0], len(self.cloud.pods))
            return r
        self.cloud.add = counting
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual((most[0], len(self.cloud.made)), (1, 2))

    def test_what_lost_pods_cost_counts(self):
        lst = self.write([job(args=["6", "--exit-first", "75"], hours=10)])
        self.write([job(args=["6", "--exit-first", "75"], hours=10)], cap_usd=1.5 * money.new_pod_cost(lst, lst.jobs[0]))

        def bill():
            self.cloud.billed["pod0001"] = 0.6 * money.new_pod_cost(lst, lst.jobs[0])
            return self.safe_now()
        self.cloud.on_delete = bill
        code = self.run_list()
        self.assertEqual(code, 3, self.out)
        self.assertEqual((len(self.cloud.made), self.cloud.pods), (1, {}))

    def test_the_cap_while_running(self):
        # Runpod bills more than we counted: everything is copied back, then deleted.
        self.write([job(args=["1000", "--step-s", "0.05"])], cap_usd=5)
        self.cloud.billed["pod0001"] = 0.0

        def bill():
            while not self.cloud.made or time.time() < self.cloud.pods["pod0001"]["_born"] + 2:
                time.sleep(0.05)
            self.cloud.billed["pod0001"] = 5.1
        threading.Thread(target=bill, daemon=True).start()
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertIn("CAP", self.out)
        self.assertEqual((len(self.cloud.made), self.cloud.pods), (1, {}))
        self.assertTrue(self.cloud.deletes[0][1]["one"] > 0)
        self.assertEqual(self.state()["jobs"]["one"]["status"], "interrupted")

    def test_the_credit_must_cover_it(self):
        self.write([job(hours=10)])
        self.cloud.balance = 2.0
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertEqual(self.cloud.made, [])
        self.assertIn("the credit", self.out)

    def test_credit_that_cannot_be_read_starts_nothing(self):
        self.write([job()])
        self.cloud.fault("GET /v2/billing/balance", 10 ** 6, (403, "no billing scope"))
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertEqual(self.cloud.made, [])

    def test_over_its_time(self):
        self.write([job(args=["1000", "--step-s", "0.05"], hours=8 * SLOW / 3600)], start_minutes=0.02 * SLOW)  # a 12 s timer, and a tenth of it to copy
        self.assertEqual(self.run_list(), 1, self.out)
        self.assertIn("over its time", self.out)
        self.assertTrue(len(self.steps()) > 5)
        self.assertEqual((len(self.cloud.made), self.cloud.pods), (1, {}))

    def test_stop_then_go_on(self):
        self.write([job(args=["60", "--step-s", "0.05"])], replacements=0)
        t = threading.Thread(target=self.stop_soon, daemon=True)
        t.start()
        from pods import runner
        self.addCleanup(setattr, runner.Runner, "__init__", runner.Runner.__init__)
        init = runner.Runner.__init__

        def keep(r, *a, **k):
            init(r, *a, **k)
            self.runner = r
        runner.Runner.__init__ = keep
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertEqual((len(self.cloud.made), self.cloud.pods), (1, {}))
        self.assertEqual(self.run_list("--stop"), 3, self.out)
        self.assertEqual(len(self.cloud.made), 1)
        self.assertEqual(self.run_list(), 0, self.out)  # a stopped pod isn't a lost one
        self.assertEqual(len(self.cloud.made), 2)
        self.assertEqual(self.steps(), list(range(60)))

    def stop_soon(self):
        while True:
            try:
                if self.state()["pods"][0]["phase"] == "running":
                    time.sleep(0.5)
                    self.runner.stopping = "stopped with --stop"
                    return
            except (OSError, ValueError, IndexError, AttributeError, TypeError):
                pass
            time.sleep(0.02)


class TestKeys(CloudTest):
    def everything_we_wrote(self):
        for at, _, files in os.walk(os.path.join(self.d, "list")):
            for f in files:
                with open(os.path.join(at, f), "rb") as g:
                    yield f, g.read()

    def test_no_key_anywhere(self):
        self.write([job(args=["6", "--exit-first", "75"])])
        # Errors of every kind on the way, one of which repeats the key.
        self.cloud.fault("POST /v2/pods", 1, (503, "busy for " + KEY))
        self.cloud.fault("DELETE /v2/pods/id", 1, (403, "refused: " + KEY))
        self.cloud.fault("ssh", 1)
        seen = []
        from pods import remote
        call = remote.Remote._call

        def spy(cmd, timeout, cwd=None):
            seen.append(" ".join(cmd))
            return call(cmd, timeout, cwd)
        remote.Remote._call = staticmethod(spy)
        self.addCleanup(setattr, remote.Remote, "_call", staticmethod(call))
        self.assertEqual(self.run_list(), 0, self.out)
        out = self.out
        self.cli(["status", self.lst, "--api-key-file", os.path.join(self.d, "api-key")])
        texts = [("output", out.encode()), ("status", self.out.encode()), ("commands", "\n".join(seen).encode())]
        texts += list(self.everything_we_wrote())
        self.assertGreater(len(texts), 6)
        for name, text in texts:
            for secret in (KEY, POD_KEY, "PRIVATE-KEY-CONTENT", "some-machine"):
                self.assertNotIn(secret.encode(), text, name)
        self.assertNotIn("RUNPOD_API_KEY", json.loads(self.result("one", "output/env.json")))
        self.assertTrue(seen)

    def test_a_wrong_key(self):
        self.write([job()])
        with open(os.path.join(self.d, "api-key"), "w") as f:
            f.write("rpa_WRONGKEY\n")
        self.assertEqual(self.run_list(), 2)
        self.assertIn("401", self.out)
        self.assertNotIn("rpa_WRONGKEY", self.out)


if __name__ == "__main__":
    unittest.main()

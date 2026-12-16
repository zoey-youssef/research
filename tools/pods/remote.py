"""ssh and scp to one pod. The only place that starts them.

The user's ssh settings are ignored (`-F none`), so nothing in them can forward an agent or a
variable to a rented machine. A pod's host key is accepted once, kept in a file of its own, and
must stay the same after that."""

import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.join(HERE, "agent.py")
HOME = "pods-job"  # on the pod, in the login folder
CALL_S = 180
SLOWEST_BPS = 100e3  # a copy slower than this is hung: give up and start it again


class Unreachable(Exception):
    """ssh didn't get through. Says nothing about the pod's files or its job."""


class NotHere(Unreachable):
    """ssh can't work on this computer: the program doesn't start, or the key can't be read."""


class CopyFailed(Exception):
    """scp failed. Not the same as the pod being out of reach: a full disk here does it too."""


class AgentError(Exception):
    """The pod answered, and the command failed there."""


class Remote:
    def __init__(self, key_file, state_dir, ssh=("ssh",), scp=("scp",)):
        self.key_file = os.path.abspath(key_file)
        self.state_dir = os.path.abspath(state_dir)
        self.ssh, self.scp = list(ssh), list(scp)

    def known_hosts(self, pod):
        return os.path.join(self.state_dir, "known_hosts-" + pod["name"])

    def forget(self, pod):
        try:
            os.remove(self.known_hosts(pod))
        except OSError:
            pass

    def _options(self, pod):
        # Quoted because ssh splits these values at spaces; forward slashes work on Windows too.
        hosts = self.known_hosts(pod).replace("\\", "/")
        opts = ["BatchMode=yes", "IdentitiesOnly=yes", "IdentityAgent=none", "ForwardAgent=no", "ClearAllForwardings=yes",
                "PasswordAuthentication=no", "StrictHostKeyChecking=accept-new", 'UserKnownHostsFile="%s"' % hosts,
                "ConnectTimeout=20", "ServerAliveInterval=15", "ServerAliveCountMax=4", "LogLevel=ERROR"]
        return ["-F", "none", "-i", self.key_file] + [x for o in opts for x in ("-o", o)]

    @staticmethod
    def _target(pod):
        return "%s@%s" % (pod["ssh"]["username"], pod["ssh"]["host"])

    @staticmethod
    def _call(cmd, timeout, cwd=None):
        try:
            return subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise Unreachable("%s took over %d s" % (os.path.basename(cmd[0]), timeout)) from None
        except OSError as e:
            raise NotHere("%s didn't start: %s" % (os.path.basename(cmd[0]), e.strerror)) from None

    def command(self, pod, line, timeout=CALL_S):
        """Runs a fixed command line on the pod (no quoting: every word is the tool's own)."""
        r = self._call(self.ssh + self._options(pod) + ["-p", str(pod["ssh"]["port"]), self._target(pod), line], timeout)
        err = r.stderr.decode("utf-8", "replace").strip()[-300:]
        if r.returncode == 255:  # ssh's own failures; the agent never exits with it
            raise (Unreachable if os.access(self.key_file, os.R_OK) else NotHere)("ssh: %s" % err)
        if r.returncode != 0:
            raise AgentError("exit %d: %s" % (r.returncode, err))
        return r.stdout.decode("utf-8", "replace")

    def agent(self, pod, *args, timeout=CALL_S):
        out = self.command(pod, " ".join(["python3", HOME + "/agent.py"] + [str(a) for a in args]), timeout)
        try:
            return json.loads(out.strip().splitlines()[-1])
        except (IndexError, ValueError):
            raise AgentError("no answer from %s" % args[0]) from None

    def _scp(self, pod, src, dest, cwd, size):
        # Local names are relative to `cwd`, so a drive letter can't be read as a host name.
        cmd = self.scp + ["-q"] + self._options(pod) + ["-P", str(pod["ssh"]["port"]), src, dest]
        try:
            r = self._call(cmd, CALL_S + size / SLOWEST_BPS, cwd)
        except Unreachable as e:
            raise CopyFailed(str(e)) from None
        if r.returncode != 0:
            raise CopyFailed("scp: exit %d: %s" % (r.returncode, r.stderr.decode("utf-8", "replace").strip()[-300:]))

    def put(self, pod, local, rel):
        """Copies a local file to <HOME>/<rel>."""
        d, name = os.path.split(os.path.abspath(local))
        self._scp(pod, "./" + name, "%s:%s/%s" % (self._target(pod), HOME, rel), d, os.path.getsize(local))

    def get(self, pod, rel, local, size):
        d, name = os.path.split(os.path.abspath(local))
        self._scp(pod, "%s:%s/%s" % (self._target(pod), HOME, rel), "./" + name, d, size)

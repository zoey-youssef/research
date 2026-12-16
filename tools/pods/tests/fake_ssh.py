"""Stands in for `ssh` and `scp` (the first argument says which). A pod is a folder; its commands
run here, with the pod's folder as the login folder."""

import json
import os
import shlex
import shutil
import subprocess
import sys
import urllib.request


def ask(op, port):
    with urllib.request.urlopen("%s/_test/pod?op=%s&port=%s" % (os.environ["FAKE_CLOUD"], op, port), timeout=30) as r:
        return json.loads(r.read())


def main():
    which, args = sys.argv[1], sys.argv[2:]
    opts, rest = {}, []
    i = 0
    while i < len(args):
        if args[i] == "-q":
            i += 1
        elif args[i] in ("-F", "-i", "-p", "-P"):
            opts[args[i]] = args[i + 1]
            i += 2
        elif args[i] == "-o":
            k, v = args[i + 1].split("=", 1)
            opts[k] = v
            i += 2
        else:
            rest.append(args[i])
            i += 1
    assert opts["-F"] == "none" and opts["BatchMode"] == "yes" and opts["StrictHostKeyChecking"] == "accept-new", opts
    assert os.path.isfile(opts["-i"]) and "known_hosts-" in opts["UserKnownHostsFile"], opts
    if which == "ssh":
        d = ask("ssh", opts["-p"])
        if d["home"] is None or d["fault"]:
            sys.stderr.write("connection refused\n")
            return 255
        target, line = rest
        assert target == "root@127.0.0.1", target
        words = shlex.split(line)
        if words[:2] == ["mkdir", "-p"]:
            for w in words[2:]:
                os.makedirs(os.path.join(d["home"], w), exist_ok=True)
            return 0
        assert words[0] == "python3", words
        env = dict(os.environ, PODS_STALE_S="6", RUNPOD_API_KEY="rpa_PODSOWNKEY9876543210")
        fault = ask("agent-" + words[2], opts["-p"])["fault"]
        if fault == "fail":
            sys.stderr.write("disk full\n")
            return 1
        code = subprocess.run([sys.executable] + words[1:], cwd=d["home"], env=env).returncode
        return 255 if fault == "lost answer" else code
    d = ask("scp", opts["-P"])
    src, dest = rest
    op = "get" if ":" in src else "put"
    fault = d["fault"] or ask("scp-" + op, opts["-P"])["fault"]
    if d["home"] is None or fault == "fail":
        sys.stderr.write("lost connection\n")
        return 1
    src, dest = (os.path.join(d["home"], x.split(":", 1)[1]) if ":" in x else x for x in (src, dest))
    shutil.copyfile(src, dest)
    if fault == "corrupt":
        with open(dest, "r+b") as f:
            f.seek(os.path.getsize(dest) // 2)
            b = f.read(1)
            f.seek(-1, 1)
            f.write(bytes([b[0] ^ 1]))
    if fault == "short":
        with open(dest, "r+b") as f:
            f.truncate(os.path.getsize(dest) // 2)
    return 0


if __name__ == "__main__":
    sys.exit(main())

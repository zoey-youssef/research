"""Builds the harness's extension module from a local checkout, offline, and imports it."""

import glob
import importlib
import os
import shutil
import subprocess
import sys
import zipfile


def native(checkout, commit, folder, log=print):
    """`gtharness._native` of ``commit`` of the harness at ``checkout``, built once under ``folder``. Needs cargo, with the
    harness's crates cached: nothing is downloaded."""
    folder = os.path.join(folder, "harness-" + commit[:7])
    site = os.path.join(folder, "site")
    if not os.path.isdir(site):
        checkout = os.path.expanduser(checkout)
        if not os.path.isdir(os.path.join(checkout, ".git")):
            raise RuntimeError("no harness checkout at %s: set GTH_HARNESS_DIR" % checkout)
        log("building the harness at %s" % commit[:7])
        shutil.rmtree(folder, ignore_errors=True)
        src, wheels = os.path.join(folder, "src"), os.path.join(folder, "wheels")
        subprocess.run(["git", "clone", "--quiet", "--no-checkout", "--shared", checkout, src], check=True)
        subprocess.run(["git", "-C", src, "checkout", "--quiet", "--detach", commit], check=True)
        bin_ = os.path.dirname(sys.executable)
        env = {**os.environ, "CARGO_NET_OFFLINE": "true", "CARGO_TARGET_DIR": os.path.join(folder, "target"), "PATH": os.pathsep.join([bin_, os.path.expanduser("~/.cargo/bin"), os.environ["PATH"]])}
        got = subprocess.run([os.path.join(bin_, "maturin"), "build", "--quiet", "--release", "--locked", "--out", wheels, "--interpreter", sys.executable], cwd=src, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if got.returncode:
            raise RuntimeError("the harness didn't build (a crate missing from cargo's cache stops it, since the run downloads nothing):\n" + got.stdout[-3000:])
        (wheel,) = glob.glob(os.path.join(wheels, "*.whl"))
        with zipfile.ZipFile(wheel) as z:
            z.extractall(site + ".part")
        shutil.rmtree(os.path.join(folder, "target"))
        os.rename(site + ".part", site)
    if site not in sys.path:
        sys.path.append(site)
    return importlib.import_module("gtharness._native")

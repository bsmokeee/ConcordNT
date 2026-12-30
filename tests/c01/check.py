#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Capture on native Windows or compare C01 evidence offline."""
import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import tempfile

PIN = Path(__file__).with_name("expected.sha256").read_bytes()
EXPECTED = {
    "build.sha256": PIN,
    "events.out": (
        b"lifetime: NtClose=0 duplicate=live reopen=signaled last-close=2\r\n"
        b"rights: denied-set=5 denied-wait=5 set-wait-reset=ok\r\n"
        b"invalid: info=6 wait=6 NtClose=c0000008\r\n"
        b"inheritance: wait-only=preserved omitted=absent ready-go-done=ok\r\n"
    ),
    "events.err": b"", "events.exit": b"0\n", "events.files": b"",
    "unknown.out": b"", "unknown.err": b"unsupported case\r\n",
    "unknown.exit": b"64\n", "unknown.files": b"",
}


def verified(image):
    data = image.read_bytes()
    actual = hashlib.sha256(data).hexdigest().encode("ascii") + b"  c01.exe\n"
    if actual != PIN:
        raise ValueError("unexpected C01 image")
    return data


def capture(build, out):
    if os.name != "nt" or platform.machine().lower() != "amd64":
        raise ValueError("capture requires native x64 Windows")
    if ctypes.windll.shell32.IsUserAnAdmin():
        raise ValueError("use a standard account")
    root = os.environ["SystemRoot"]
    env = {"SystemRoot": root, "PATH": str(Path(root) / "System32")}
    with tempfile.TemporaryDirectory(prefix="c01-") as tmp:
        exe = Path(tmp) / "c01.exe"
        exe.write_bytes(verified(build / exe.name))
        out.mkdir()
        (out / "build.sha256").write_bytes(PIN)
        for case, args in (("events", []), ("unknown", ["unknown"])):
            work = exe.parent / case
            work.mkdir()
            verified(exe)
            run = subprocess.run([str(exe), *args], cwd=work, env=env, timeout=35,
                                 stdin=subprocess.DEVNULL, capture_output=True,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
            (out / f"{case}.out").write_bytes(run.stdout)
            (out / f"{case}.err").write_bytes(run.stderr)
            (out / f"{case}.exit").write_bytes(f"{run.returncode}\n".encode())
            (out / f"{case}.files").write_bytes(
                b"".join(p.name.encode() + b"\0" for p in sorted(work.iterdir())))
        verified(exe)
    print("Windows", platform.version())


def check(reference, wine=None):
    if wine is not None and wine.samefile(reference):
        raise ValueError("separate Windows and Wine captures required")
    failures = []
    for name, expected in EXPECTED.items():
        observed = (reference / name).read_bytes()
        if observed != expected:
            failures.append(f"{name} differs from expected Windows output")
        if wine is not None and (wine / name).read_bytes() != observed:
            failures.append(f"{name} differs between Wine and Windows")
    if failures:
        raise ValueError("\n".join(failures))
    print("PASS", "reference" if wine is None else "reference and Wine",
          "- event lifetime, rights, invalid handles, inheritance and unknown argument")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("windows", "compare"))
    cli.add_argument("first", type=Path, help="build directory or Windows capture")
    cli.add_argument("second", type=Path, help="new Windows capture or Wine capture")
    options = cli.parse_args()
    if options.mode == "windows":
        capture(options.first, options.second)
        check(options.second)
    else:
        check(options.first, options.second)

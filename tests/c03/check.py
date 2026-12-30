#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Capture on native Windows or compare C03 evidence offline."""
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
    "process.out": (
        b"memory: reserve=2 commit=1 write=ok recommit=zero bad-size=denied release=free\r\n"
        b"thread: tls=isolated ready=ok join-before-go=timeout exit=37\r\n"
        b"process: child=23 repeat-wait=signaled\r\n"
    ),
    "process.err": b"", "process.exit": b"0\n", "process.files": b"",
    "unknown.out": b"", "unknown.err": b"unsupported case\r\n",
    "unknown.exit": b"64\n", "unknown.files": b"",
}


def verified(image):
    if image.is_symlink() or not image.is_file():
        raise ValueError("expected a regular image")
    data = image.read_bytes()
    actual = hashlib.sha256(data).hexdigest().encode("ascii") + b"  c03.exe\n"
    if actual != PIN:
        raise ValueError("unexpected C03 image")
    return data


def capture(build, out):
    if os.name != "nt" or platform.machine().lower() != "amd64":
        raise ValueError("capture requires native x64 Windows")
    if ctypes.windll.shell32.IsUserAnAdmin():
        raise ValueError("use a standard account")
    root = os.environ["SystemRoot"]
    env = {"SystemRoot": root, "PATH": str(Path(root) / "System32")}
    with tempfile.TemporaryDirectory(prefix="c03-") as tmp:
        exe = Path(tmp) / "c03.exe"
        exe.write_bytes(verified(build / exe.name))
        out.mkdir()
        (out / "build.sha256").write_bytes(PIN)
        for case, args in (("process", []), ("unknown", ["unknown"])):
            work = exe.parent / case
            work.mkdir()
            verified(exe)
            run = subprocess.run([str(exe), *args], cwd=work, env=env, timeout=40,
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
    for directory in (reference, wine):
        if directory is None:
            continue
        if any(f.name not in EXPECTED or f.is_symlink() or not f.is_file()
               for f in directory.iterdir()):
            raise ValueError("unexpected capture entry")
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
          "- memory, TLS, waits, child exit and unknown argument")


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

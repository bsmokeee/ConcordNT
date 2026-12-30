#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Capture on native Windows or compare C04 evidence offline."""
import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import tempfile

PIN = Path(__file__).with_name("expected.sha256").read_bytes()
COMMON = {
    "build.sha256": PIN,
    "files.out": (
        b"relative-case=ok spelling=preserved\r\n"
        b"exclusive-reader=32\r\n"
        b"shared-writer=32\r\n"
        b"shared-reader=ok writer-after-close=ok\r\n"
        b"duplicate=80\r\n"
        b"missing-file=2\r\n"
        b"missing-parent=3\r\n"
        b"content=unchanged cleanup=ok\r\n"
    ),
    "files.err": b"", "files.exit": b"0\n", "files.files": b"",
}
PEER = {
    "peer.out": b"peer-read=ok\r\npeer-write=5\r\nprivate-read=5\r\n",
    "peer.err": b"", "peer.exit": b"0\n",
    "peer.files": b"private.dat\0public.dat\0",
}


def verified(image):
    if image.is_symlink() or not image.is_file():
        raise ValueError("expected a regular image")
    data = image.read_bytes()
    actual = hashlib.sha256(data).hexdigest().encode("ascii") + b"  c04.exe\n"
    if actual != PIN:
        raise ValueError("unexpected C04 image")
    return data


def capture(build, out):
    if os.name != "nt" or platform.machine().lower() != "amd64":
        raise ValueError("capture requires native x64 Windows")
    if ctypes.windll.shell32.IsUserAnAdmin():
        raise ValueError("use a standard account")
    root = os.environ["SystemRoot"]
    env = {"SystemRoot": root, "PATH": str(Path(root) / "System32")}
    with tempfile.TemporaryDirectory(prefix="c04-") as tmp:
        exe = Path(tmp) / "c04.exe"
        exe.write_bytes(verified(build / exe.name))
        out.mkdir()
        (out / "build.sha256").write_bytes(PIN)
        work = exe.parent / "files"
        work.mkdir()
        verified(exe)
        run = subprocess.run([str(exe)], cwd=work, env=env, timeout=40,
                             stdin=subprocess.DEVNULL, capture_output=True,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        (out / "files.out").write_bytes(run.stdout)
        (out / "files.err").write_bytes(run.stderr)
        (out / "files.exit").write_bytes(f"{run.returncode}\n".encode())
        (out / "files.files").write_bytes(
            b"".join(p.name.encode() + b"\0" for p in sorted(work.iterdir())))
        verified(exe)
    print("Windows", platform.version())


def check(directory, expected):
    entries = list(directory.iterdir())
    if ({p.name for p in entries} != set(expected)
            or any(p.is_symlink() or not p.is_file() for p in entries)):
        raise ValueError("unexpected or missing capture entries")
    for name, value in expected.items():
        if (directory / name).read_bytes() != value:
            raise ValueError(f"unexpected {name} in {directory}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("windows", "compare"))
    cli.add_argument("first", type=Path, help="build directory or Windows capture")
    cli.add_argument("second", type=Path, help="new Windows capture or Wine capture")
    options = cli.parse_args()
    if options.mode == "windows":
        capture(options.first, options.second)
        check(options.second, COMMON)
        print('PASS Windows path and sharing reference')
    else:
        if options.first.samefile(options.second):
            raise ValueError("separate Windows and Wine captures required")
        check(options.first, COMMON)
        check(options.second, COMMON | PEER)
        print("PASS Windows and Wine file cases, plus Wine peer checks")

#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Capture the exact B02 pair on Windows or compare two offline result sets."""
import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import tempfile

MANIFEST = Path(__file__).with_name("expected.sha256").read_bytes()
HASHES = {name: sha for sha, name in (line.split() for line in MANIFEST.decode("ascii").splitlines())}
if set(HASHES) != {"b02.exe", "b02-peer.dll"}:
    raise ValueError("invalid B02 manifest")
# Expected stdout, stderr and return code. Both target processes are PE programs.
CASES = {
    "imports": (b"mix present, missing export error 127\r\n", b"", 0),
    "relocation": (b"distinct bases, both initialized pointers resolved\r\n", b"", 0),
    "calling": (b"mixed call 0x400000011, changed stack argument rejected\r\n", b"", 0),
    "exception": (b"raised, handled with 14 and 37, resumed, removed\r\n", b"", 0),
    "tls": (b"child initially empty, child value local, parent value retained\r\n", b"", 0),
    "unknown": (b"", b"unsupported case\r\n", 64),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(data, name):
    require(hashlib.sha256(data).hexdigest() == HASHES[name], f"unexpected {name}")


def windows(build, out):
    require(os.name == "nt" and platform.machine().lower() == "amd64",
            "use a native x64 Windows reference")
    require(not ctypes.windll.shell32.IsUserAnAdmin(), "use an unprivileged account")
    root = os.environ["SystemRoot"]
    env = {"SystemRoot": root, "PATH": str(Path(root) / "System32")}
    with tempfile.TemporaryDirectory(prefix="b02-") as tmp:
        work = Path(tmp)
        for name in HASHES:
            data = (build / name).read_bytes()
            verify(data, name)
            (work / name).write_bytes(data)
        out.mkdir()
        (out / "pair.sha256").write_bytes(MANIFEST)
        for case in CASES:
            cwd = work / case
            cwd.mkdir()
            run = subprocess.run([str(work / "b02.exe"), case], cwd=cwd, env=env,
                                 stdin=subprocess.DEVNULL, capture_output=True,
                                 timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
            (out / f"{case}.out").write_bytes(run.stdout)
            (out / f"{case}.err").write_bytes(run.stderr)
            (out / f"{case}.exit").write_bytes(f"{run.returncode}\n".encode("ascii"))
            (out / f"{case}.files").write_bytes(
                b"".join(x.name.encode("utf-8") + b"\0" for x in sorted(cwd.iterdir())))
        for name in HASHES:
            verify((work / name).read_bytes(), name)
    print("Windows", platform.version())


def check(reference, candidate=None):
    expected = {"pair.sha256": MANIFEST}
    for case, (stdout, stderr, rc) in CASES.items():
        expected.update({f"{case}.out": stdout, f"{case}.err": stderr,
                         f"{case}.exit": f"{rc}\n".encode("ascii"), f"{case}.files": b""})
    roots = [reference] if candidate is None else [reference, candidate]
    if candidate is not None:
        require(not reference.samefile(candidate), "provide separate captures")
    for root in roots:
        missing = expected.keys() - {p.name for p in root.iterdir() if p.is_file()}
        require(not missing, f"{root.name}: missing {sorted(missing)}")
    problems = []
    for name, want in expected.items():
        actual = (reference / name).read_bytes()
        if actual != want:
            problems.append(f"Windows {name} differs from expected")
        if candidate is not None and (candidate / name).read_bytes() != actual:
            problems.append(f"Wine {name} differs from Windows")
    require(not problems, "\n".join(problems))
    print("PASS", "Windows vs Wine" if candidate is not None else "Windows",
          "- five ABI cases and one rejected command")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("windows", "compare"))
    parser.add_argument("first", type=Path, help="build directory or Windows capture")
    parser.add_argument("second", type=Path, help="new Windows capture or Wine capture")
    args = parser.parse_args()
    if args.action == "windows":
        windows(args.first, args.second)
        check(args.second)
    else:
        check(args.first, args.second)

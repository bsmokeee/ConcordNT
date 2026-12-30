#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""C02 native reference capture and comparison of private lab records."""
import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
import tempfile

PIN = Path(__file__).with_name("expected.sha256").read_bytes()
EXPECTED = (
    b"event manual=reset auto=one\r\n"
    b"semaphore overflow=refused tokens=2\r\n"
    b"mutex recursive=ok nonowner=refused handoff=ok\r\n"
    b"wait-all timeout=preserved success=consumed\r\n"
)
NAMES = ("event", "mutex", "semaphore")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    require(path.is_file() and not path.is_symlink(), f"invalid capture file {path}")
    return path.read_bytes()


def verified(exe):
    data = read(exe)
    require(hashlib.sha256(data).hexdigest().encode() + b"  c02.exe\n" == PIN, "unknown image")
    return data


def capture(build, out):
    require(os.name == "nt" and platform.machine().lower() == "amd64", "use native Windows x64")
    require(not ctypes.windll.shell32.IsUserAnAdmin(), "use a standard account")
    root = os.environ["SystemRoot"]
    env = {"SystemRoot": root, "PATH": str(Path(root) / "System32")}
    with tempfile.TemporaryDirectory(prefix="c02-") as tmp:
        exe = Path(tmp) / "c02.exe"
        exe.write_bytes(verified(build / exe.name))
        work = exe.parent / "work"
        work.mkdir()
        out.mkdir()
        (out / "build.sha256").write_bytes(PIN)
        for case, args in (("cases", []), ("timing", ["--measure"])):
            verified(exe)
            run = subprocess.run([str(exe), *args], cwd=work, env=env, timeout=60,
                                 stdin=subprocess.DEVNULL, capture_output=True,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
            (out / f"{case}.out").write_bytes(run.stdout)
            (out / f"{case}.err").write_bytes(run.stderr)
            (out / f"{case}.exit").write_bytes(f"{run.returncode}\n".encode())
        verified(exe)
        require(not any(work.iterdir()), "unexpected work files")
        (out / "leftovers").write_bytes(b"")
    print("Windows", platform.version())


def timings(data):
    lines = data.split(b"\r\n")
    require(len(lines) == 11 and not lines[-1], "bad timing record count")
    header = re.fullmatch(rb"frequency=([1-9]\d*) pairs=256", lines[0])
    require(header, "bad sample size or frequency")
    frequency = int(header[1])
    samples = {name: [] for name in NAMES}
    for i, line in enumerate(lines[1:-1]):
        name = NAMES[(i // 3 + i % 3) % 3]
        value = re.fullmatch(name.encode() + rb" ([1-9]\d*)", line)
        require(value, "missing, nonpositive or unordered timing sample")
        samples[name].append(int(value[1]))
    return {k: round(statistics.median(v) * 1e6 / (frequency * 256), 3)
            for k, v in samples.items()}


def outputs(path, traced):
    require(read(path / "build.sha256") == PIN, "capture pin differs")
    require(read(path / "leftovers") == b"", "unexpected work files")
    for name in (["trace"] if traced else []) + ["cases", "timing"]:
        require(read(path / f"{name}.exit") == b"0\n", f"{path}/{name} exit")
        require(read(path / f"{name}.err") == b"", f"{path}/{name} stderr")
        if name != "timing":
            require(read(path / f"{name}.out") == EXPECTED, f"{path}/{name} semantics")
    return timings(read(path / "timing.out"))


# x86-64 Linux UAPI request numbers. Parse the numeric half of strace -X verbose.
CREATE = {0x40084e80, 0x40084e84, 0x40084e87}  # semaphore, mutex, event
WAIT_ALL = 0xc0284e83
OPS = {0xc0044e81, 0xc0084e85, 0x80044e88, 0x80044e89, 0xc0284e82, WAIT_ALL}
REQUEST = re.compile(rb"^ioctl\((\d+), (0x[0-9a-fA-F]+)\b")
DEVICE = re.compile(rb'^openat\([^,]+, "/dev/ntsync", ')


def audit(directory, mode):
    probes = []
    seen = set()
    creation = False
    mixed = set()
    refused = set()
    for path in directory.glob("calls.*"):
        opened = {}
        successful = set()
        overflow = False
        wait_all = []
        for line in read(path).splitlines():
            if DEVICE.match(line):
                result = line.rsplit(b" = ", 1)[-1]
                probes.append(result)
                if result.isdigit():
                    opened[result] = set()
                continue
            match = REQUEST.match(line)
            if not match:
                continue
            fd, request = match[1], int(match[2], 16)
            if request & 0xff00 != 0x4e00:
                continue
            seen.add(request)
            result = line.rsplit(b" = ", 1)[-1]
            if result.isdigit():
                successful.add(request)
                if fd in opened:
                    opened[fd].add(request)
            if request == 0xc0044e81 and result.startswith(b"-1 EOVERFLOW "):
                overflow = True
            if request == 0xc0084e85 and result.startswith(b"-1 EPERM "):
                refused.add(path)
            if request == WAIT_ALL:
                wait_all.append((fd, result))
        if any(CREATE <= ops for ops in opened.values()):
            creation = True
        if OPS <= successful and overflow and len(wait_all) == 2:
            (first, timeout), (second, success) = wait_all
            if first == second and timeout.startswith(b"-1 ETIMEDOUT ") and success == b"0":
                mixed.add(path)
    require(probes, f"{mode}: no device probe")
    if mode == "fallback":
        require(all(p.startswith(b"-1 ENOENT ") for p in probes) and not seen,
                "expected missing device without NTSync requests")
    else:
        require(all(p.isdigit() for p in probes), "device open failed")
        require(creation and mixed and refused - mixed, "incomplete NTSync operation evidence")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="mode", required=True)
    windows = commands.add_parser("windows")
    windows.add_argument("build", type=Path)
    windows.add_argument("native", type=Path)
    compare = commands.add_parser("compare")
    for item in ("native", "fallback", "ntsync"):
        compare.add_argument(item, type=Path)
    args = cli.parse_args()
    if args.mode == "windows":
        capture(args.build, args.native)
    print("Windows us/pair", outputs(args.native, False))
    if args.mode == "compare":
        require(len({p.resolve() for p in (args.native, args.fallback, args.ntsync)}) == 3,
                "separate records required")
        for mode in ("fallback", "ntsync"):
            directory = getattr(args, mode)
            result = outputs(directory, True)
            audit(directory / "log", mode)
            print(mode, "us/pair", result)
        print("PASS C02 semantics, trace checks and timings")

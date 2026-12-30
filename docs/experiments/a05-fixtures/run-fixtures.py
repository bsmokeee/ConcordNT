#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent A05 research. Build only reviewed original sources, no downloads."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
EXPECT = json.loads((HERE / "expectations.json").read_text(encoding="utf-8"))
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TZ": "UTC", "SOURCE_DATE_EPOCH": "0"}
COMMON = ["-std=c17", "-O2", "-Wall", "-Wextra", "-Werror"]
ELF_FLAGS = COMMON + ["-fPIE", "-pie", "-Wl,-z,relro,-z,now"]
REPORT = {"scope": "A05 independent research; not ConcordNT conformance",
          "environment": {}, "builds": [], "console_observations": [],
          "gui_observations": [], "reference_windows": "NOT_RUN",
          "concordnt_runtime": "NOT_RUN"}
FAILED = False

def digest(data):
    return hashlib.sha256(data).hexdigest()

def run(args, cwd, data=b"", check=True):
    env = dict(ENV, HOME=str(cwd), TMPDIR=str(cwd))
    return subprocess.run(args, cwd=cwd, env=env, input=data, capture_output=True,
                          check=check, timeout=45)

def have(name):
    return shutil.which(name, path=ENV["PATH"]) is not None

def toolversion(name):
    return run([name, "--version"], HERE).stdout.decode("utf-8", "replace").splitlines()[0]

def inspect_elf(data):
    if len(data) < 64 or data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("Expected 64-bit little-endian ELF")
    kind, machine = struct.unpack_from("<HH", data, 16)
    if machine != 62 or kind not in (2, 3):
        raise ValueError("Expected x86-64 executable ELF")
    return {"format": "ELF64", "machine": machine, "type": kind}

def inspect_pe(data, subsystem):
    if len(data) < 64 or data[:2] != b"MZ":
        raise ValueError("Expected DOS header")
    offset = struct.unpack_from("<I", data, 60)[0]
    if offset > len(data) - 24 or data[offset:offset+4] != b"PE\0\0":
        raise ValueError("Expected PE signature")
    machine, sections, stamp, _, _, optional_size, flags = struct.unpack_from(
        "<HHIIIHH", data, offset + 4)
    optional = offset + 24
    if optional_size < 70 or optional + optional_size > len(data):
        raise ValueError("Missing PE optional header")
    magic = struct.unpack_from("<H", data, optional)[0]
    actual_subsystem = struct.unpack_from("<H", data, optional + 68)[0]
    if (machine, magic, actual_subsystem) != (0x8664, 0x20b, subsystem) or not flags & 2:
        raise ValueError("Expected x86-64 PE32+ executable of requested subsystem")
    return {"format": "PE32+", "machine": machine, "optional_magic": magic,
            "subsystem": actual_subsystem, "timestamp": stamp, "sections": sections}

def skip(name, reason):
    REPORT["builds"].append({"id": name, "status": "NOT_RUN", "reason": reason})

def build_pair(root, name, source, commands, artifact, inspect):
    global FAILED
    row = {"id": name, "status": "FAIL", "commands": commands,
           "source_sha256": digest((HERE / source).read_bytes()), "runs": []}
    REPORT["builds"].append(row)
    outputs = []
    try:
        for index in (1, 2):
            directory = root / f"{name}-{index}"
            directory.mkdir()
            shutil.copyfile(HERE / source, directory / source)
            logs = []
            for command in commands:
                result = run(command, directory, check=False)
                logs.append({"exit": result.returncode,
                             "stdout": result.stdout.decode("utf-8", "replace"),
                             "stderr": result.stderr.decode("utf-8", "replace")})
                if result.returncode:
                    raise RuntimeError("Build command failed")
            path = directory / artifact
            data = path.read_bytes()
            row["runs"].append({"run": index, "sha256": digest(data),
                                "header": inspect(data), "command_logs": logs})
            outputs.append((path, data))
        if outputs[0][1] != outputs[1][1]:
            raise ValueError("Build artifacts differ")
        row["status"] = "PASS"
        row["identical_bytes"] = True
        return outputs[0][0]
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        row["reason"] = str(exc).replace(str(root), "<BUILD_ROOT>")
        if "logs" in locals():
            row["last_command_logs"] = logs
        FAILED = True
        return None

def console_cases(root, executable):
    global FAILED
    for case in EXPECT["console_cases"]:
        directory = root / case["id"]
        directory.mkdir()
        row = {"id": case["id"], "target": "native-ELF", "status": "FAIL"}
        REPORT["console_observations"].append(row)
        try:
            result = run([str(executable), *case["argv"]], directory,
                         case["stdin"].encode("ascii"), check=False)
            files = sorted(item.name for item in directory.iterdir())
            actual = {"exit": result.returncode,
                      "stdout": result.stdout.decode("ascii").replace("\r\n", "\n"),
                      "stderr": result.stderr.decode("ascii").replace("\r\n", "\n"),
                      "files_after": files}
            row["expected"] = {key: case[key] for key in actual}
            row["observed"] = actual
            row["raw_stdout_hex"] = result.stdout.hex()
            row["raw_stderr_hex"] = result.stderr.hex()
            if actual != row["expected"]:
                raise ValueError("Observed behavior differs from fixture expectation")
            row["status"] = "PASS"
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            row["reason"] = str(exc).replace(str(root), "<BUILD_ROOT>")
            FAILED = True

def main():
    if platform.system() != "Linux" or platform.machine() != "x86_64" or os.geteuid() == 0:
        sys.exit("This research harness requires non-root x86-64 Linux.")
    REPORT["environment"] = {"uid": os.geteuid(), "machine": platform.machine(),
                             "kernel": platform.release(),
                             "python": platform.python_version(),
                             "tools": {name: toolversion(name) if have(name) else None
                                       for name in ("gcc", "as", "ld", "objcopy", "objdump",
                                                    "pkg-config", "x86_64-w64-mingw32-gcc")},
                             "wine_available": have("wine") or have("wine64")}
    REPORT["source_sha256"] = {name: digest((HERE/name).read_bytes())
                               for name in ("console.c", "gui-win.c", "gui-elf.c",
                                            "pe-format.S", "expectations.json", "run-fixtures.py")}
    with tempfile.TemporaryDirectory(prefix="a05-") as tmp:
        root = Path(tmp)
        if have("gcc"):
            exe = build_pair(root, "ELF-console", "console.c",
                             [["gcc", *ELF_FLAGS, "console.c", "-o", "console"]],
                             "console", inspect_elf)
            if exe:
                console_cases(root, exe)
        else:
            skip("ELF-console", "gcc absent")
        if all(have(name) for name in ("as", "ld", "objcopy", "objdump")):
            # Static format-only output is never launched. No Windows APIs or CRT.
            modes = run(["ld", "-V"], HERE).stdout.decode("ascii", "replace")
            if "i386pep" in modes:
                pe = build_pair(root, "PE-format-only", "pe-format.S",
                           [["as", "--64", "pe-format.S", "-o", "probe-elf.o"],
                            ["objcopy", "-O", "pe-x86-64", "probe-elf.o", "probe-coff.o"],
                            ["ld", "-mi386pep", "--subsystem", "console", "--no-insert-timestamp",
                             "-e", "fixture_entry", "probe-coff.o", "-o", "format.exe"]],
                           "format.exe", lambda data: inspect_pe(data, 3))
                if pe:
                    REPORT["pe_format_objdump"] = run(["objdump", "-f", pe.name], pe.parent).stdout.decode("ascii")
                    REPORT["pe_format_execution"] = "PROHIBITED_BY_FIXTURE_SCOPE"
            else:
                skip("PE-format-only", "i386pep emulation absent")
        else:
            skip("PE-format-only", "GNU assembler/linker/object tools absent")
        cross = "x86_64-w64-mingw32-gcc"
        if have(cross):
            build_pair(root, "PE-console", "console.c",
                       [[cross, *COMMON, "-Wl,--no-insert-timestamp", "console.c", "-o", "console.exe"]],
                       "console.exe", lambda data: inspect_pe(data, 3))
            build_pair(root, "PE-GUI", "gui-win.c",
                       [[cross, *COMMON, "-DUNICODE", "-D_UNICODE", "-municode", "-mwindows",
                         "-Wl,--no-insert-timestamp", "gui-win.c", "-o", "gui.exe", "-luser32", "-lgdi32"]],
                       "gui.exe", lambda data: inspect_pe(data, 2))
        else:
            skip("PE-console", "MinGW-w64 x86-64 compiler absent")
            skip("PE-GUI", "MinGW-w64 x86-64 compiler absent")
        if have("gcc") and have("pkg-config") and run(["pkg-config", "--exists", "x11"], HERE,
                                                       check=False).returncode == 0:
            flags = shlex.split(run(["pkg-config", "--cflags", "--libs", "x11"], HERE).stdout.decode())
            build_pair(root, "ELF-GUI", "gui-elf.c",
                       [["gcc", *ELF_FLAGS, "gui-elf.c", "-o", "gui", *flags]], "gui", inspect_elf)
        else:
            skip("ELF-GUI", "X11 development metadata or compiler absent")
        REPORT["gui_observations"] = [
            {"target": target, "status": "NOT_RUN", "reason": "manual authorized desktop validation required"}
            for target in ("native-ELF", "native-Windows", "ConcordNT-PE")]
    REPORT["result"] = "FAIL" if FAILED else "PARTIAL_LOCAL_RESEARCH_ONLY"
    print(json.dumps(REPORT, indent=2, sort_keys=True))
    return 1 if FAILED else 0

if __name__ == "__main__":
    sys.exit(main())

# SPDX-License-Identifier: MIT
"""Synthetic user-history acceptance cases in the disposable G03 guest."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import stat
import subprocess
import sys


home = Path("/home/a04/winelab")
tool = "/lab/g03/file-history"
assert __debug__ and sys.flags.isolated and os.getuid() == 1208 and Path.home() == home
assert "concordnt.g03=1" in Path("/proc/cmdline").read_text().split()
os.umask(0o077)
vault = home / ".concordnt-history"
dest = home / "Recovered"
docs = home / "Documents"
profiles = home / ".concordnt-apps"
live = {"Notes.txt": docs / "Notes.txt",
        "native.ini": profiles / "native-reader/active/config/native.ini",
        "windows.ini": profiles / "windows-reader/active/config/windows.ini"}
one = dict(zip(live, [b"First note\n", b"version=1\nzoom=80\n", b"version=1\nzoom=120\n"]))
two = dict(zip(live, [b"Newer note\n", b"version=1\nzoom=100\n", b"version=1\nzoom=140\n"]))


def command(*args, answer="", root=home, code=0, expect=""):
    result = subprocess.run([tool, *args], input=answer, text=True, timeout=45,
                            capture_output=True, env={**os.environ, "HOME": str(root)})
    output = result.stdout + result.stderr
    assert result.returncode == code and expect in output, (args, result.returncode, output)
    assert not any(s in output for s in ("First note", "Newer note", "zoom=", "EXCLUDED"))
    print(*args, "exit", code, output.strip().splitlines()[-1])
    return output


def private(path, mode):
    info = path.lstat()
    assert (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (1208, 1208, mode)
    assert stat.S_ISDIR(info.st_mode) if mode == 0o700 else stat.S_ISREG(info.st_mode)


def compare(folder, expected, backup=False):
    private(folder, 0o700)
    names = set(expected)
    if backup:
        names.add("manifest.json")
        private(folder / "manifest.json", 0o600)
        record = json.loads((folder / "manifest.json").read_bytes())
        assert record["revision"] == folder.name and record["format"] == 1
        assert record["uid"] == record["gid"] == 1208 and record["created_ns"] > 0
        assert record["files"] == [
            {"name": k, "size": len(v), "sha256": hashlib.sha256(v).hexdigest(), "mode": "0600"}
            for k, v in expected.items()]
        assert b"EXCLUDED" not in (folder / "manifest.json").read_bytes()
    assert {p.name for p in folder.iterdir()} == names
    for name, data in expected.items():
        private(folder / name, 0o600)
        assert (folder / name).read_bytes() == data


def update(data):
    for name, path in live.items():
        path.write_bytes(data[name])


def intact():
    for name, path in live.items():
        private(path, 0o600)
        assert path.read_bytes() == two[name]
    compare(vault / "r1", one, True)
    compare(vault / "r2", two, True)


def interrupt():
    # End a separate process after the real first file write and readback.
    # No failpoint in the tool. The normal cleanup handler cannot run.
    pid = os.fork()
    if not pid:
        cli = runpy.run_path(tool)
        original = cli["write"]

        def stop(path, data):
            original(path, data)
            os._exit(75)

        cli["publish"].__globals__["write"] = stop
        cli["publish"](dest / "Copy1", one)
        os._exit(76)
    assert os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 75
    pending, = dest.iterdir()
    assert pending.name.startswith(".pending-")
    compare(pending, {"Notes.txt": one["Notes.txt"]})
    print("PASS interrupted after first readback, only a private pending folder")


def late_collision():
    with subprocess.Popen([tool, "restore", "r1", "Taken"], text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as proc:
        for line in proc.stdout:
            if "Type restore" in line:
                break
        else:
            raise AssertionError("missing confirmation")
        (dest / "Taken").mkdir()
        _, err = proc.communicate("restore\n", timeout=30)
        assert proc.returncode == 1 and "already exists" in err
    compare(dest / "Taken", {})
    print("PASS new empty destination appeared during confirmation, preserved")


def no_space():
    tiny = Path("/home/a04/small")
    assert tiny.is_mount() and shutil.disk_usage(tiny).total == 128 * 1024
    (tiny / "Recovered").mkdir()
    (tiny / vault.name).mkdir()
    shutil.copytree(vault / "r1", tiny / vault.name / "r1")
    # Leave exactly one page, so the second staged payload cannot fit.
    (tiny / "filler").write_bytes(b"." * (shutil.disk_usage(tiny).free - 4096))
    assert shutil.disk_usage(tiny).free == 4096
    command("restore", "r1", "Full", root=tiny, answer="restore\n", code=1,
            expect="insufficient space")
    assert not list((tiny / "Recovered").iterdir())
    compare(tiny / vault.name / "r1", one, True)
    (tiny / "filler").unlink()
    command("restore", "r1", "Retry", root=tiny, answer="restore\n", expect="missing")
    compare(tiny / "Recovered/Retry", one)


def incompatible():
    # Well-formed, internally consistent revision from a different schema.
    copy = vault / "future"
    shutil.copytree(vault / "r1", copy)
    settings = b"version=2\nzoom=120\n"
    (copy / "windows.ini").write_bytes(settings)
    header = copy / "manifest.json"
    data = json.loads(header.read_bytes())
    data["revision"] = copy.name
    data["files"][2].update(size=len(settings), sha256=hashlib.sha256(settings).hexdigest())
    header.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n")
    command("restore", "future", "Unsupported", code=1, expect="unsupported settings")


for folder in (docs, vault, dest):
    folder.mkdir()
for path in (docs / "Unrelated", live["native.ini"].parent / "Other",
             profiles / "windows-reader/active/prefix/Unrelated"):
    path.write_text("EXCLUDED")
update(one)
command("save", "r1")
compare(vault / "r1", one, True)
interrupt()
update(two)
command("save", "r2")
intact()
command("save", "r1", code=1, expect="already exists")
preview = command("preview", "r1", "Copy1")
assert preview.count(" different") == 3 and preview.count("0600 1208:1208") == 3
assert "Recovered/Copy1" in preview
print(preview.strip())
command("restore", "r1", "Copy1", answer="no\n", code=2, expect="Cancelled")
assert not (dest / "Copy1").exists()
late_collision()
intact()
for revision, expected in [(1, one), (2, two)]:
    output = command("restore", f"r{revision}", f"Copy{revision}", answer="restore\n")
    assert output.count(" different" if revision == 1 else " same") == 3
    compare(dest / f"Copy{revision}", expected)
command("restore", "r1", "Copy2", answer="restore\n", code=1, expect="already exists")
no_space()
intact()

bad = vault / "r2/native.ini"
bad.unlink()
command("restore", "r2", "Missing", code=1, expect="incomplete")
bad.write_bytes(one["native.ini"])
command("restore", "r2", "Damaged", code=1, expect="integrity mismatch")
bad.write_bytes(two["native.ini"])
incompatible()
setting = live["native.ini"]
setting.write_bytes(two["native.ini"] + b"token=EXCLUDED\n")
command("save", "extra", code=1, expect="unsupported settings")
setting.write_bytes(two["native.ini"])
setting.chmod(0o644)
command("save", "public", code=1, expect="private owned regular")
setting.unlink()
setting.symlink_to(live["windows.ini"])
command("save", "linked", code=1, expect="private owned regular")
setting.unlink()
setting.write_bytes(two["native.ini"])
lock = os.open(profiles / "windows-reader", os.O_DIRECTORY)
fcntl.flock(lock, fcntl.LOCK_EX)
command("save", "busy", code=1, expect="application busy")
os.close(lock)
intact()
assert {f.name for f in vault.iterdir()} == {"r1", "r2", "future"}
assert len(list(dest.iterdir())) == 4
compare(dest / "Copy1", one)
compare(dest / "Copy2", two)
(home / "live.sha256").write_text("".join(
    f"{hashlib.sha256(two[name]).hexdigest()}  {path.relative_to(home)}\n"
    for name, path in live.items()))
print("PASS exact document and settings, uid/gid 1208, modes 0700/0600, newer originals intact")

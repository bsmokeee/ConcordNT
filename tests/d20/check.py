# SPDX-License-Identifier: MIT
"""Private D20 controller. Never enumerate a session or accept external PIDs."""
import ctypes as c
from functools import cache
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import tkinter as tk
from unittest.mock import patch

assert __debug__ and sys.flags.isolated and os.getuid() == 1208
assert "concordnt.d20=1" in Path("/proc/cmdline").read_text().split()
assert Path.cwd() == Path("/home/a04/winelab")
sys.path.insert(0, "/lab/d20")
import accounting as meter
from processes import Processes, cells


clock = c.CDLL("./reference.so").reference
clock.argtypes = [c.c_int, c.POINTER(c.c_longlong), c.POINTER(c.c_longlong)]
clock.restype = c.c_int
children = {}
pids = {}


def launch(role):
    env = os.environ.copy()
    if role == "editor":
        argv = [env["CONCORDNT_WINE_BIN"] + "/wine", str(Path("editor.exe").resolve()), role]
    else:
        argv = ["./game", role]
        env.pop("WINEPREFIX")
        env["XDG_CONFIG_HOME"] = env["GAME_CONFIG"]
        for k in ("XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME"):
            env.pop(k)
    child = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             text=True, env=env)
    children[role] = child
    pids[role] = child.pid


def send(key, word):
    stream = children[key].stdin
    stream.write(word + "\n")
    stream.flush()


def receive(key):
    answer = children[key].stdout.readline().strip()
    assert answer, key
    return answer


def exit_normally(key):
    send(key, "exit")
    assert children[key].wait(timeout=40) == 0
    del children[key]
    pids.pop(key, None)


def control():
    with patch.object(meter, "owned", return_value=False), \
            patch.object(meter, "read", side_effect=AssertionError("read unowned task")):
        blocked = meter.Task(pids["unknown"])
        assert blocked.sample() == meter.Sample("Inaccessible")
    reused = meter.Task(pids["game"])
    assert reused.sample().state == "Running"
    reused.start += 1  # deterministic changed generation, no PID churn required
    assert reused.sample() == meter.Sample("Exited") and reused.fd is None
    task = meter.Task(pids["game"])
    original = meter.read

    def missing(fd, field):
        if field == "smaps_rollup":
            raise PermissionError
        return original(fd, field)

    with patch.object(meter, "read", side_effect=missing):
        s = task.sample()
        assert cells(s) == ("Running", "—", "—")
        assert meter.group([s, meter.Sample("Running", pss=1)]).pss is None
    task.close()
    try:
        meter.Roster([("a", "A", "Shared", pids["service"]),
                      ("b", "B", "Shared", pids["service"])])
        raise AssertionError("counted shared service twice")
    except ValueError:
        pass
    print("PASS foreign-owner gate before counters, changed generation, missing PSS, duplicate service")


def reference():
    readings = {}
    for key, pid in pids.items():
        cpu, rss = c.c_longlong(), c.c_longlong()
        assert clock(pid, c.byref(cpu), c.byref(rss)) == 0, key
        readings[key] = cpu.value, rss.value
    return readings


def capture(roster, phase):
    before = reference()
    wall, cpu = time.monotonic_ns(), time.process_time_ns()
    data = roster.sample()
    cost = time.process_time_ns() - cpu
    elapsed = time.monotonic_ns() - wall
    after = reference()
    print("COST", phase, elapsed, cost)
    for key in pids:
        row = data[key]
        assert row.state == "Running" and 0 < row.pss <= row.rss
        print("RAW", phase, key, row.at, row.ticks, row.pss, row.rss,
              before[key][0], after[key][0], after[key][1])
    return before, data, after


def interval(roster, phase):
    begin, first, left = capture(roster, phase + "-start")
    time.sleep(1)
    right, last, end = capture(roster, phase + "-end")
    for key in pids:
        lo = right[key][0] - left[key][0]
        hi = end[key][0] - begin[key][0]
        ns = round((last[key].ticks - first[key].ticks) * 1e9 / meter.HZ)
        tolerance = 2 * 1e9 / meter.HZ
        assert 0 <= lo <= hi and lo - tolerance <= ns <= hi + tolerance, key
        if phase == "load" and key in ("game", "editor"):
            assert lo > 0 and ns > 0, key
        print("COMPARE", phase, key, ns, lo, hi, last[key].rss - end[key][1])
    total = meter.group([last["game"], last["child"]])
    if phase == "idle":
        assert total.pss == last["game"].pss + last["child"].pss
        assert total.cpu == last["game"].cpu + last["child"].cpu
    else:
        assert last["child"] == meter.Sample("Exited"), last["child"]
        assert total.state == "1 running"
        assert (total.pss, total.cpu) == (last["game"].pss, last["game"].cpu)
    print("PASS live-only group", phase, total.state)
    return last


def checkpoint():
    for k in ("game", "editor"):
        send(k, "once")
        assert int(receive(k)) == expected()


@cache
def expected():
    value = 197
    for _ in range(1000000):
        value = (value * 1664525 + 1013904223) & 0xffffffff
    return value


def walk(roster):
    root = tk.Tk()
    failures = []
    root.report_callback_exception = lambda kind, exc, tb: failures.append(str(exc))
    view = Processes(root, roster)
    root.update()
    tree = view.tree
    tree.focus_force()
    root.update()
    keys = list(view.rows)
    first = keys[0]
    tree.event_generate("<Right>")
    root.update()
    assert tree.item(first, "open")
    tree.event_generate("<Down>")
    root.update()
    assert tree.focus() == view.rows[first]["game"]
    tree.event_generate("<Left>")
    root.update()
    assert tree.focus() == first
    tree.event_generate("<Return>")
    root.update()
    assert not tree.item(first, "open")
    tree.event_generate("<Return>")
    root.update()
    assert tree.item(first, "open")
    signal = tk.BooleanVar(root, False)
    root.after(1250, signal.set, True)
    root.wait_variable(signal)
    assert view.count >= 2
    view.paused.set(True)
    view.schedule()
    assert view.timer is None
    count = view.count
    tree.event_generate("<F5>")
    root.update()
    assert view.count == count + 1 and tree.focus() == first and tree.item(first, "open")
    view.button.invoke()
    root.update()
    assert view.count == count + 2
    assert cells(view.last["leaver"]) == ("Exited", "—", "—")
    assert cells(view.last["denied"]) == ("Inaccessible", "—", "—")
    for parent, rows in view.rows.items():
        sample = meter.group([view.last[k] for k in rows])
        assert tree.item(parent, "values") == cells(sample)
    for widget in (view.button, view.info, tree):
        assert widget.winfo_ismapped() and widget.winfo_reqheight() > 0
    for column in ("#0", "state", "cpu", "memory"):
        assert tree.bbox(first, column)
    root.update()
    shutil.copyfile("/home/a04/frame/Xvfb_screen0", "/home/a04/rebuild/processes.xwd")
    assert not failures, failures
    print("PASS Tk", root.tk.call("info", "patchlevel"), "tree arrows Enter F5 timer pause button and focus")
    view.close()


def main():
    print("COUNTERS ticks_per_second", meter.HZ, "online_cpus", meter.CPUS)
    for key in ("service", "game", "editor", "unknown", "leaver"):
        launch(key)
    for key in children:
        line = receive(key)
        if key == "game":
            assert line.startswith("child ")
            pids["child"] = int(line.split()[1])
        else:
            assert line == "ready"
    assert Path("both.ready").exists()
    checkpoint()
    control()
    entries = [
        ("game", "Orbit", "Game", pids["game"]),
        ("child", "Orbit", "Short-lived helper", pids["child"]),
        ("editor", "Notes", "Windows editor", pids["editor"]),
        ("service", "Shared services", "Fixture coordinator", pids["service"]),
        ("unknown", "Unattributed", "Local worker", pids["unknown"]),
        ("leaver", "Gallery", "Temporary app", pids["leaver"]),
    ]
    # Record a separate denial on an original fixture, before any counters.
    launch("denied")
    assert receive("denied") == "ready"
    pid = pids.pop("denied")
    inode = os.stat(f"/proc/{pid}").st_ino
    entries.append(("denied", "Unavailable (simulated)", "Restricted fixture", pid))
    original = meter.owned
    with patch.object(meter, "owned",
                      side_effect=lambda fd: os.fstat(fd).st_ino != inode and original(fd)):
        roster = meter.Roster(entries)
    print("COST phase elapsed_ns sampler_cpu_ns")
    print("RAW phase role monotonic_ns ticks pss_KiB rss_KiB cpu_before_ns cpu_after_ns statm_KiB")
    print("COMPARE phase role sampled_cpu_ns lower_ns upper_ns end_rss_minus_statm_KiB")
    idle = interval(roster, "idle")
    assert idle["child"].state == idle["leaver"].state == "Running"
    exit_normally("leaver")
    send("game", "release")
    assert receive("game") == "released"
    del pids["child"]
    for key in ("game", "editor"):
        send(key, "load")
        assert receive(key) == "working"
    busy = interval(roster, "load")
    assert busy["child"] == busy["leaver"] == meter.Sample("Exited")
    Path("end.work").touch()
    for key in ("game", "editor"):
        done, result, count = receive(key).split()
        assert done == "done" and int(result) == expected() and int(count) >= 2
        print("PASS", key, "blocks", count, "checksum", result)
    walk(roster)
    checkpoint()
    for key in list(children):
        exit_normally(key)
    print("PASS matching control checksums before and after, normal fixture exits")


if __name__ == "__main__":
    main()

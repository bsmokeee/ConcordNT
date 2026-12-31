# SPDX-License-Identifier: MIT
"""Synthetic keyboard and lock checks on the guest's private display."""
import fcntl
import os
from pathlib import Path
import time
import tkinter as tk

import check_commands as app
from catalog import SPROUT
from native import PEBBLE
from tasks import PairDesktop

ui, keys = app.ui, app.task


def until(condition):
    deadline = time.monotonic() + 180
    while True:
        root.update()
        if keys.errors:
            raise keys.errors[0]
        if condition():
            return
        assert time.monotonic() < deadline, desk.status.get()
        time.sleep(.05)


def locked(pkg):
    fd = os.open(catalog.profile(pkg).parent, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except BlockingIOError:
        return True
    finally:
        os.close(fd)


def start(pkg):
    before = app.channels()
    ui.search(pkg)
    ui.key(desk.search, "Return")
    task = desk.tasks[pkg]
    ui.key(desk.search, "Return")
    assert desk.tasks[pkg] is task and "already" in desk.status.get()
    until(lambda: task.phase == "shown")
    assert task.button.winfo_viewable() and locked(pkg)
    assert app.channels() - before == {task.channel}
    return task


def cycle(task):
    for phase in ("hidden", "shown"):
        assert root.focus_get() == task.button
        keys.press("Return")
        until(lambda: task.phase == phase)
        assert task.button.cget("text").startswith("Show " if phase == "hidden" else "Hide ")
        assert root.focus_get() == task.button, (task.phase, root.focus_get())


def overlap(first, second, retired=None):
    a, b = start(first), start(second)
    if retired:
        desk.request(second, retired, close=True)
        assert not list(retired.channel.iterdir()) and not list(b.channel.iterdir())
        assert b.phase == "shown" and desk.tasks[second] is b
    assert a.channel != b.channel and len(desk.tasks) == 2
    assert locked(first) and locked(second)
    assert desk.remove.instate(["disabled"]) and desk.files.instate(["disabled"])
    desk.uninstall()
    desk.close()
    assert not desk.dialog and len(desk.tasks) == 2
    before = app.channels()
    ui.key(desk.search, "Return")
    assert desk.tasks[second] is b and app.channels() == before
    keys.press("t", 0x40)
    cycle(a)
    assert b.phase == "shown" and not list(b.channel.iterdir())
    keys.press("Right")
    cycle(b)
    assert a.phase == "shown" and not list(a.channel.iterdir())
    ui.key(a.stop, "space")
    until(lambda: first not in desk.tasks)
    assert not locked(first) and locked(second) and root.focus_get() == desk.search
    keys.press("t", 0x40)
    cycle(b)
    ui.key(b.stop, "space")
    until(lambda: not desk.tasks)
    assert not locked(second) and root.focus_get() == desk.search
    assert desk.remove.instate(["!disabled"]) and desk.files.instate(["!disabled"])
    assert app.channels() == before
    print("PASS pair", first.name, "then", second.name, "both locked, survivor responsive")
    return a


if __name__ == "__main__":
    app.guest()
    if not __debug__ or "concordnt.pair=1" not in Path("/proc/cmdline").read_text().split():
        raise SystemExit(2)
    catalog = app.catalog = app.NativeCatalog("/lab/d03/app-state")
    root = keys.root = ui.root = tk.Tk()
    keys.errors = []
    root.report_callback_exception = lambda kind, value, tb: keys.errors.append(value)
    ui.stamp = 1000
    desk = ui.desk = keys.desk = app.desk = PairDesktop(root, catalog)
    try:
        root.update()
        app.install()
        old_sprout = overlap(SPROUT, PEBBLE)
        overlap(PEBBLE, SPROUT, old_sprout)
        assert len(app.channels()) == 4 and not keys.errors
        for pkg in (SPROUT, PEBBLE):
            ui.search(pkg)
            ui.key(desk.remove, "space")
            ui.consent("Uninstalled " + pkg.name)
            assert not catalog.registered(pkg)
        print("PASS four launches, both removals")
    finally:
        # A failed assertion must not leave the peers waiting for their timers.
        for task in desk.tasks.values():
            (task.channel / "close").touch()
        desk.close()

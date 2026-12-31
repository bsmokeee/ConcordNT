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


class ObservedPair(PairDesktop):
    def watch(self, pkg, task, future):
        # Capture the first synchronous check, even if the process becomes
        # ready before Tk finishes handling the launch keystroke.
        if task.phase == "ready":
            opening.setdefault(task, self.recent.copy())
        super().watch(pkg, task, future)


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


def edit(task, request, reply):
    assert desk.tasks[PEBBLE] is task and task.phase == "shown"
    ack = task.channel / reply
    assert not ack.exists()
    (task.channel / request).touch(exist_ok=False)
    until(lambda: ack.exists() or desk.tasks.get(PEBBLE) is not task)
    assert desk.tasks.get(PEBBLE) is task and ack.exists(), desk.status.get()
    ack.unlink()


def toggle_note(task, phase):
    # As in ui.key, send the synthetic shortcut to the shell on bare Xvfb.
    desk.search.focus_force()
    root.update()
    keys.press("t", 0x40)
    assert root.focus_get() == task.button
    keys.press("Return")
    until(lambda: task.phase == phase)
    assert root.focus_get() == task.button and locked(PEBBLE)


def blocked_launch(editor):
    before = app.channels()
    history = desk.recent.copy()
    attempts = set(opening)
    fd = os.open(catalog.profile(SPROUT).parent, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        confirm(SPROUT, "Run", "Sprout")
        until(lambda: SPROUT not in desk.tasks)
        failed, = set(opening) - attempts
        assert failed.history == "Sprout" and not failed.button and not failed.stop
        assert not failed.channel.exists() and app.channels() == before
        assert desk.recent == history and desk.pending is None and desk.origin is None
        assert desk.status.get() == ("Sprout did not become ready. Check its app profile. "
                                     "Press Win+T to return to the taskbar.")
        assert desk.tasks == {PEBBLE: editor} and editor.phase == "hidden"
        assert locked(PEBBLE) and root.focus_get() == desk.search and not desk.dialog
        keys.press("t", 0x40)
        assert root.focus_get() == editor.button
        keys.press("Return")
        until(lambda: editor.phase == "shown")
        assert root.focus_get() == editor.button
    finally:
        os.close(fd)
    toggle_note(editor, "hidden")
    assert not locked(SPROUT) and desk.tasks == {PEBBLE: editor}
    assert app.channels() == before and desk.recent == history
    print("PASS blocked Sprout, no task or history, keyboard return to Pebble")


def overlap(first, second, retired=None):
    a = start(first)
    editing = first is PEBBLE and "concordnt.note=1" in Path("/proc/cmdline").read_text().split()
    if editing:
        edit(a, "edit", "edited")
        toggle_note(a, "hidden")
        blocked_launch(a)
    b = start(second)
    if editing:
        assert a.phase == "hidden" and locked(first) and locked(second)
        toggle_note(a, "shown")
        edit(a, "continue", "continued")
        assert desk.tasks[SPROUT] is b and b.phase == "shown"
        print("PASS unsaved note, same buffer, line 2 offset 10 to 11")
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


def confirm(pkg, route, value):
    panel = app.shortcut("r" if route == "Run" else "s")
    if route == "Run":
        panel.value.set(value)
        ui.key(panel.entry, "Return")
    else:
        panel.query.set(pkg.name[:3])
        root.update()
        assert panel.results.get(0, "end") == (pkg.name,)
        ui.key(panel.search, "Down")
        keys.press("Return")
    assert panel.modal and root.focus_get() == panel.decline
    assert panel.label.get().splitlines()[1] == catalog.target(pkg).name
    ui.key(panel.accept, "space")
    assert not desk.dialog


def routes(first, second, route):
    history = desk.recent.copy()
    before = app.channels()
    # Only the first app is pinned. Win+T must find it again after resync.
    ui.search(first)
    ui.key(desk.pin, "space")
    desk.sync()
    root.update()
    assert catalog.pinned(first) and not catalog.pinned(second)
    pin = desk.pins[first]
    keys.press("t", 0x40)
    assert root.focus_get() == pin
    keys.press("Return")
    a = desk.tasks[first]
    assert not pin.winfo_manager() and desk.recent == history
    until(lambda: a.phase == "shown")
    assert desk.recent == history and locked(first)

    # Submitting another spelling of the already-running app must not
    # reserve a new channel or leave pending history for the next app.
    confirm(first, "Run", first.name.upper())
    assert "already" in desk.status.get() and desk.tasks[first] is a
    assert desk.pending is None and desk.recent == history
    assert app.channels() - before == {a.channel}
    value = f'"{catalog.target(second).name}"' if route == "Run" else None
    confirm(second, route, value)
    b = desk.tasks[second]
    assert opening[b] == history and b.history == value
    until(lambda: b.phase == "shown")
    expected = [value] + history if value else history
    assert desk.recent == expected and locked(first) and locked(second)
    assert app.channels() - before == {a.channel, b.channel}
    assert not pin.winfo_manager() and a.button.winfo_viewable() and b.button.winfo_viewable()
    if route == "Run":
        ui.key(a.stop, "space")
        until(lambda: first not in desk.tasks)
    else:
        # Simulate the first peer exiting while the command panel still
        # remembers its button. No input is redirected through the grab.
        a.button.focus_force()
        root.update()
        keys.press("r", 0x40)
        panel = desk.panel
        assert panel.previous == a.button and root.focus_get() == panel.entry
        print("Run also retained the opening button", panel.origin == a.button)
        (a.channel / "close").touch(exist_ok=False)
        until(lambda: first not in desk.tasks)
        assert desk.dialog == panel.root and root.focus_get() == panel.entry
        assert not a.button.winfo_exists() and panel.previous == pin
        assert panel.origin.winfo_exists()
        keys.press("Escape")
        assert not desk.dialog and not keys.errors, (desk.dialog, keys.errors)
    assert root.focus_get() == pin and pin.winfo_viewable(), (root.focus_get(), pin)
    assert not locked(first) and locked(second)
    keys.press("Right")
    cycle(b)
    ui.key(b.stop, "space")
    until(lambda: not desk.tasks)
    assert root.focus_get() == desk.search and not locked(second)
    assert desk.recent == expected and desk.pending is None and not keys.errors
    ui.search(first)
    ui.key(desk.pin, "space")
    assert not catalog.pinned(first)
    print("PASS pin", first.name, "and", route, second.name, "history, return and survivor")


if __name__ == "__main__":
    app.guest()
    if not __debug__ or "concordnt.pair=1" not in Path("/proc/cmdline").read_text().split():
        raise SystemExit(2)
    catalog = app.catalog = app.NativeCatalog("/lab/d03/app-state")
    root = app.root = keys.root = ui.root = tk.Tk()
    keys.errors = []
    root.report_callback_exception = lambda kind, value, tb: keys.errors.append(value)
    ui.stamp = 1000
    opening = {}
    desk = ui.desk = keys.desk = app.desk = ObservedPair(root, catalog)
    try:
        root.update()
        app.install()
        old_sprout = overlap(SPROUT, PEBBLE)
        overlap(PEBBLE, SPROUT, old_sprout)
        assert len(app.channels()) == 4 and not keys.errors
        routes(SPROUT, PEBBLE, "Run")
        routes(PEBBLE, SPROUT, "Search")
        assert len(app.channels()) == 8 and not keys.errors
        for pkg in (SPROUT, PEBBLE):
            ui.search(pkg)
            ui.key(desk.remove, "space")
            ui.consent("Uninstalled " + pkg.name)
            assert not catalog.registered(pkg)
        print("PASS eight launches, both removals")
    finally:
        # A failed assertion must not leave the peers waiting for their timers.
        for task in desk.tasks.values():
            (task.channel / "close").touch()
        desk.close()

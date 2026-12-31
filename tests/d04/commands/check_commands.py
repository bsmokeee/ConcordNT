# SPDX-License-Identifier: MIT
"""Synthetic inputs for one private desktop session."""
from pathlib import Path
import sys
import tkinter as tk

sys.path[:0] = ["/lab/d03", "/lab/tests/d04", "/lab/tests/d04/taskbar",
                "/lab/tests/d04/pins", "/lab/tests/d04/native"]
import check as ui
from catalog import SPROUT, digest
from commands import CommandDesktop
from dispatch import guest
from native import NativeCatalog, PEBBLE
from shell import Shell
import workflow as task


def channels():
    # GTK and Wine also use XDG_RUNTIME_DIR. Count only the desktop's
    # per-launch directories, including any unexpected peer dispatch.
    return {path for pkg in desk.packages
            for path in (catalog.work / "runtime").glob(pkg.name + "-*") if path.is_dir()}


def shortcut(key):
    desk.search.focus_force()
    root.update()
    task.press(key, 0x40)
    panel = desk.panel
    assert desk.dialog == panel.root and bool(panel.run) == (key == "r")
    return panel


def decline_and_replace(pkg):
    before = channels()
    panel = shortcut("r")
    panel.value.set(pkg.name + " --extra")
    ui.key(panel.entry, "Return")
    assert panel.modal and not desk.busy.get()
    ui.key(panel.modal, "Escape")
    assert root.focus_get() == panel.entry
    panel.value.set(pkg.name)
    ui.key(panel.entry, "Return")
    assert root.focus_get() == panel.decline
    ui.key(panel.decline, "space")
    ui.key(panel.entry, "Return")
    target = catalog.target(pkg)
    parked = target.rename(target.with_suffix(".away"))
    try:
        target.write_bytes(b"changed")
        ui.key(panel.accept, "space")
        assert panel.modal and not desk.busy.get() and panel.value.get() == pkg.name
        ui.key(panel.modal, "Escape")
        ui.key(panel.entry, "Escape")
    finally:
        parked.replace(target)
    assert not desk.dialog and root.focus_get() == desk.search
    assert channels() == before and not desk.recent
    print("PASS argument, decline, changed target at consent and Escape focus")


def open_task(pkg, route):
    before = channels()
    history = desk.recent.copy()
    target = catalog.target(pkg)
    expected = (target.stat().st_ino, digest(target))
    if route == "Start":
        ui.search(pkg)
        ui.key(desk.search, "Return")
    else:
        panel = shortcut("s" if route == "Search" else "r")
        if route == "Search":
            panel.query.set(pkg.name[:3].lower())
            assert panel.results.get(0, "end") == (pkg.name,)
            ui.key(panel.search, "Down")
            assert root.focus_get() == panel.results
            task.press("Return")
        else:
            if pkg == PEBBLE:
                ui.key(panel.pick, "space")
                index = panel.files.get(0, "end").index(target.name)
                panel.files.selection_clear(0, "end")
                panel.files.selection_set(index)
                ui.key(panel.files, "Return")
                assert panel.value.get() == f'"{target.name}"'
            else:
                panel.value.set("sPrOuT.ExE")
            value = panel.value.get()
            ui.key(panel.entry, "Return")
        assert panel.modal and root.focus_get() == panel.decline
        assert panel.label.get().splitlines()[1] == target.name
        ui.key(panel.accept, "space")
    assert desk.busy.get() and not desk.dialog and desk.recent == history
    assert desk.find.instate(["disabled"]) and desk.run_button.instate(["disabled"])
    task.until(lambda: desk.sample is not None)
    assert desk.sample.cget("text") == "Hide " + pkg.name
    assert channels() - before == {desk.channel}
    assert (target.stat().st_ino, digest(target)) == expected
    if route == "Run":
        history.insert(0, value)
    assert desk.recent == history
    ui.key(desk.stop, "space")
    ui.wait("Closed " + pkg.name)
    assert desk.selected() == pkg.name and root.focus_get() == desk.search
    print("PASS", route, pkg.name, "one registered task, ready and focus returned")


def install():
    for pkg in (SPROUT, PEBBLE):
        ui.double_click(pkg.installer)
        ui.consent("Installed " + pkg.name)


def check():
    root.update()
    if "concordnt.command-scale=1" in Path("/proc/cmdline").read_text().split():
        # The two display runs share these exact guest installations.
        assert all(catalog.registered(pkg) for pkg in (SPROUT, PEBBLE))
    else:
        install()
    ui.key(desk.start, "space")
    assert Shell.resolve("Linux console") == "Linux console"
    decline_and_replace(PEBBLE)
    for pkg in (SPROUT, PEBBLE):
        for route in ("Start", "Search", "Run"):
            open_task(pkg, route)

    before = channels()
    history = desk.recent.copy()
    for pkg in (PEBBLE, SPROUT):
        ui.search(pkg)
        ui.key(desk.remove, "space")
        ui.consent("Uninstalled " + pkg.name)
        panel = shortcut("r")
        assert pkg.name not in panel.programs
        panel.entry.current(0 if pkg == PEBBLE else 1)
        ui.key(panel.entry, "Return")
        assert panel.modal and not desk.busy.get()
        ui.key(panel.modal, "Escape")
        ui.key(panel.entry, "Escape")
        assert channels() == before and desk.recent == history
    assert not task.errors, task.errors
    print("PASS both removed targets refused from history without a new task")


if __name__ == "__main__":
    guest()
    if not __debug__ or "concordnt.commands=1" not in Path("/proc/cmdline").read_text().split():
        raise SystemExit(2)
    catalog = NativeCatalog("/lab/d03/app-state")
    root = ui.root = task.root = tk.Tk()
    task.errors = []
    root.report_callback_exception = lambda kind, value, tb: task.errors.append(value)
    ui.stamp = 1000
    desk = ui.desk = task.desk = CommandDesktop(root, catalog)
    try:
        check()
    finally:
        desk.close()

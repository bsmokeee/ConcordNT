# SPDX-License-Identifier: MIT
"""Two successive shell processes in a single private guest home."""
import os
from pathlib import Path
import sys
import tkinter as tk

sys.path[:0] = ["/lab/d03", "/lab/tests/d04/taskbar"]
import check as ui
from catalog import NATIVE, ORBIT, PACKAGES, SPROUT
from pins import PinnedCatalog, PinnedDesktop
import workflow as task


def visible(*packages):
    root.update()
    assert not task.errors, task.errors
    assert [w for w in desk.bar.pack_slaves() if w in desk.pins.values()] == [
        desk.pins[p] for p in packages]
    for button in desk.bar.pack_slaves():
        assert button.winfo_viewable() and button.winfo_width() >= button.winfo_reqwidth()
    assert abs(2 * desk.bar.winfo_x() + desk.bar.winfo_width() - root.winfo_width()) <= 1


def save():
    visible()
    for pkg in PACKAGES:
        ui.double_click(pkg.installer)
        ui.consent("Installed " + pkg.name)
        (catalog.profile(pkg) / "data/note").write_text(pkg.name)
    ui.key(desk.start, "space")
    ui.choose(NATIVE)
    assert not desk.pin.winfo_manager()
    for pkg in PACKAGES:
        ui.search(pkg)
        assert desk.pin.cget("text") == "Pin to taskbar"
        ui.key(desk.pin, "Return")
        assert catalog.pinned(pkg)
        assert desk.pin.cget("text") == "Unpin from taskbar"
        assert root.focus_get() == desk.pin
    visible(*PACKAGES)
    print("PASS saved both installed pins without launching")


def refuse_changes():
    peer = catalog.marker(SPROUT)
    data = catalog.profile(ORBIT) / "data/note"
    path = catalog.marker(ORBIT)
    original = path.read_bytes()
    for invalid in (b"../sprout", b"sprout", None):
        path.unlink()
        if invalid is None:
            path.symlink_to(data)
        else:
            path.write_bytes(invalid)
        ui.key(desk.pins[ORBIT], "Return")
        assert not desk.busy.get() and not desk.channel
        visible(SPROUT)
        assert "Cannot" in desk.status.get()
        assert peer.read_bytes() == b"sprout" and data.read_text() == "Orbit"
        assert path.is_symlink() if invalid is None else path.read_bytes() == invalid
        path.unlink()
        path.write_bytes(original)
        desk.sync()
        visible(*PACKAGES)

    record = catalog.record(ORBIT)
    saved = record.rename(record.with_suffix(".away"))
    try:
        ui.key(desk.pins[ORBIT], "Return")
        assert not desk.busy.get() and not desk.channel
        visible(SPROUT)
        assert path.read_bytes() == original
    finally:
        saved.rename(record)
    assert not list((catalog.work / "runtime").glob("Orbit-*"))
    desk.sync()
    visible(*PACKAGES)
    print("PASS changed, foreign, indirect and unregistered pins refused before launch")


def activate(pkg):
    ui.key(desk.start, "space")
    task.press("t", 0x40)
    assert root.focus_get() == desk.pins[ORBIT]
    task.press("Left")
    assert root.focus_get() == desk.pins[SPROUT]
    if pkg == ORBIT:
        task.press("Right")
    assert root.focus_get() == desk.pins[pkg]
    task.press("Return")
    assert desk.busy.get() and desk.sample is None
    peer = SPROUT if pkg == ORBIT else ORBIT
    visible(peer)
    assert desk.pins[peer].instate(["disabled"])
    task.until(lambda: desk.sample is not None)
    visible(peer)
    assert desk.sample.cget("text") == "Hide " + pkg.name
    assert desk.sample.winfo_viewable()
    ui.key(desk.stop, "space")
    ui.wait("Closed " + pkg.name)
    visible(*PACKAGES)
    assert desk.sample is None and root.focus_get() == desk.pins[pkg]
    assert catalog.registered(pkg) and catalog.pinned(pkg)
    print("PASS", pkg.name, "Win+T, running task, close, pin and focus restored")


def use():
    visible(*PACKAGES)
    print("PASS second shell restored both pins")
    refuse_changes()
    for pkg in PACKAGES:
        activate(pkg)
    ui.search(SPROUT)
    ui.key(desk.pin, "Return")
    visible(ORBIT)
    assert catalog.registered(SPROUT) and not catalog.pinned(SPROUT)
    assert (catalog.profile(SPROUT) / "data/note").read_text() == SPROUT.name
    ui.key(desk.pin, "Return")
    visible(*PACKAGES)
    for pkg in PACKAGES:
        ui.search(pkg)
        ui.key(desk.remove, "space")
        ui.key(desk.dialog, "Escape")
        assert catalog.pinned(pkg) and catalog.registered(pkg)
        ui.key(desk.remove, "space")
        ui.consent("Uninstalled " + pkg.name)
        assert not catalog.pinned(pkg) and not catalog.registered(pkg)
        assert (catalog.profile(pkg, "removed") / "data/note").read_text() == pkg.name
        if pkg == ORBIT:
            visible(SPROUT)
            assert catalog.registered(SPROUT) and catalog.pinned(SPROUT)
    visible()
    assert catalog.applications() == [NATIVE] and not (Path.home() / ".wine").exists()
    print("PASS unpin, repin, cancelled removal and uninstall preserved peer and notes")


if __name__ == "__main__":
    if not __debug__ or os.getenv("DISPLAY") != ":77":
        raise SystemExit(2)
    catalog = PinnedCatalog("/lab/d03/app-state")
    root = ui.root = task.root = tk.Tk()
    task.errors = []
    root.report_callback_exception = lambda kind, value, tb: task.errors.append(value)
    ui.stamp = 1000
    desk = ui.desk = task.desk = PinnedDesktop(root, catalog)
    try:
        {"save": save, "use": use}[sys.argv[1]]()
    finally:
        desk.close()

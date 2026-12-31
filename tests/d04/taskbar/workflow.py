# SPDX-License-Identifier: MIT
"""Synthetic widget input only, on the guest's private Xvfb display."""
import os
from pathlib import Path
import sys
import time
import tkinter as tk

sys.path.insert(0, "/lab/d03")
import check as ui
from catalog import NATIVE, PACKAGES
from desktop_bar import SampleCatalog, Taskbar


def until(condition):
    limit = time.monotonic() + 180
    while True:
        root.update()
        if errors:
            raise errors[0]
        if condition():
            return
        if not desk.busy.get() or time.monotonic() >= limit:
            raise AssertionError(desk.status.get())
        time.sleep(.05)


def press(symbol, state=0):
    root.focus_get().event_generate("<KeyPress>", keysym=symbol, state=state)
    root.update()


def centered():
    for widget in desk.bar.winfo_children():
        assert widget.winfo_viewable() and widget.winfo_width() >= widget.winfo_reqwidth()
    assert abs(2 * desk.bar.winfo_x() + desk.bar.winfo_width() - root.winfo_width()) <= 1
    assert root.winfo_width() <= 1280 and root.winfo_height() <= 800


def taskbar_sizes():
    # Stress the widest pair of actions without scaling Wine or the X server.
    widths = []
    for percent in (100, 150):
        root.geometry("680x422+0+0" if percent == 100 else "1020x633+0+0")
        for w in desk.bar.winfo_children():
            w.configure(style="Task%d.TButton" % percent)
        root.update()
        centered()
        widths.append(desk.bar.winfo_width())
    assert widths[1] > widths[0]
    print("PASS taskbar widths at 14px and 21px", *widths)


def workflow():
    root.update()
    note = Path.home() / "keep.txt"
    note.write_text("outside profiles")
    for pkg in PACKAGES:
        ui.double_click(pkg.installer)
        assert root.focus_get().cget("text") == "Cancel"
        ui.key(desk.dialog, "Escape")
        assert not catalog.root.exists()
    for pkg in PACKAGES:
        ui.double_click(pkg.installer)
        ui.consent("Installed " + pkg.name)
        assert catalog.registered(pkg) and desk.sample is None
        (catalog.profile(pkg) / "data/note").write_text(pkg.name)
    assert catalog.applications() == [NATIVE] + [p.name for p in PACKAGES]
    print("PASS MSI and EXE decline, consent, registration without running buttons")

    ui.key(desk.start, "space")
    ui.choose(NATIVE)
    ui.key(desk.items, "Return")
    assert desk.info.winfo_viewable() and desk.native.winfo_viewable()
    centered()
    for pkg in PACKAGES:
        ui.search(pkg)
        target = catalog.target(pkg)
        parked = target.rename(target.with_suffix(".away"))
        try:
            ui.key(desk.search, "Return")
            ui.wait("Required file missing or indirect. Check the lab setup.")
            assert desk.sample is None and not desk.channel
        finally:
            parked.replace(target)

        ui.search(pkg)
        ui.key(desk.search, "Return")
        assert desk.busy.get() and desk.sample is None
        assert desk.status.get() == "Opening " + pkg.name + "..."
        until(lambda: desk.sample is not None)
        assert desk.status.get() == pkg.name + " is running."
        for w in (desk.remove, desk.open_button, desk.start, desk.files, desk.search):
            assert w.instate(["disabled"])
        assert desk.info.winfo_viewable()
        centered()
        channel = desk.channel
        ui.key(desk.search, "Return")
        assert desk.channel == channel
        press("t", 0x40)
        assert root.focus_get() == desk.native
        press("Return")
        assert not desk.info.winfo_viewable()
        press("Right")
        assert root.focus_get() == desk.sample
        press("Return")
        until(lambda: desk.hidden)
        assert desk.sample.cget("text") == "Show " + pkg.name
        assert root.focus_get() == desk.sample
        taskbar_sizes()
        press("Left")
        assert root.focus_get() == desk.native
        press("Return")
        assert desk.info.winfo_viewable() and root.focus_get() == desk.done
        press("t", 0x40)
        assert root.focus_get() == desk.native
        press("Left")
        assert root.focus_get() == desk.sample
        press("Return")
        until(lambda: not desk.hidden)
        assert desk.sample.cget("text") == "Hide " + pkg.name
        ui.key(desk.stop, "space")
        ui.wait("Closed " + pkg.name)
        assert not desk.sample and not desk.channel and not list(channel.iterdir())
        assert root.focus_get() == desk.search and desk.selected() == pkg.name
        assert desk.info.winfo_viewable()
        for w in desk.bar.winfo_children():
            w.configure(style="TButton")
        root.geometry("680x422+0+0")
        print("PASS", pkg.name, "missing target, pending, ready, Win+T, hide, restore, close, focus")

    ui.key(desk.done, "space")
    assert not desk.native and root.focus_get() == desk.start
    for pkg in PACKAGES:
        ui.search(pkg)
        ui.key(desk.remove, "space")
        ui.key(desk.dialog, "Escape")
        assert catalog.registered(pkg)
        ui.key(desk.remove, "space")
        ui.consent("Uninstalled " + pkg.name)
        archive = catalog.profile(pkg, "removed")
        relative = catalog.target(pkg).relative_to(catalog.profile(pkg))
        assert not (archive / relative).exists() and not catalog.profile(pkg).exists()
        assert (archive / "data/note").read_text() == pkg.name
        assert not (archive / "config/application.json").exists()
        assert pkg.name not in catalog.applications()
    assert catalog.applications() == [NATIVE]
    assert note.read_text() == "outside profiles" and not (Path.home() / ".wine").exists()
    assert not errors, errors
    print("PASS native close, removal consent, archived notes and unrelated file")


if __name__ == "__main__":
    if not __debug__ or os.getenv("DISPLAY") != ":77":
        raise SystemExit(2)
    catalog = SampleCatalog("/lab/d03/app-state")
    errors = []
    root = ui.root = tk.Tk()
    from tkinter import ttk
    for percent, pixels in ((100, 14), (150, 21)):
        ttk.Style().configure("Task%d.TButton" % percent, font=("DejaVu Sans", -pixels))
    root.report_callback_exception = lambda kind, value, tb: errors.append(value)
    ui.stamp = 1000
    desk = ui.desk = Taskbar(root, catalog)
    try:
        workflow()
    finally:
        desk.close()
    print("D04 taskbar checks passed")

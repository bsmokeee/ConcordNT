# SPDX-License-Identifier: MIT
"""Check the installed command desktop on two private guest displays."""
import sys
from pathlib import Path
import tkinter as tk
from tkinter import font

import check_commands as app
from catalog import NATIVE, SPROUT
from native import PEBBLE

ui, task = app.ui, app.task


def visible(widget):
    assert widget.winfo_viewable(), widget
    x, y = widget.winfo_rootx(), widget.winfo_rooty()
    w, h = widget.winfo_width(), widget.winfo_height()
    top = widget.winfo_toplevel()
    parent = widget
    while parent != top:
        parent = parent.master
        dx, dy = x - parent.winfo_rootx(), y - parent.winfo_rooty()
        assert 0 <= dx <= parent.winfo_width() - w, (widget, parent, dx, w)
        assert 0 <= dy <= parent.winfo_height() - h, (widget, parent, dy, h)
    assert 0 <= x <= widget.winfo_screenwidth() - w and 0 <= y <= widget.winfo_screenheight() - h
    if isinstance(widget, tk.Listbox):
        for row in range(widget.size()):
            left, upper, width, height = widget.bbox(row)
            assert 0 <= left <= w - width and 0 <= upper <= h - height, widget.get(row)
    else:
        assert w >= widget.winfo_reqwidth() and h >= widget.winfo_reqheight(), (
            widget, w, h, widget.winfo_reqwidth(), widget.winfo_reqheight())


def focus(target):
    assert root.focus_get() == target, (root.focus_get(), target)
    visible(target)


def press(key, target, state=0):
    task.press(key, state)
    focus(target)


def inspect(scale):
    root.update()
    assert desk.items.size() >= 2
    ui.key(desk.start, "space")
    desk.filter.set("Pebble")
    root.update()
    assert desk.selected() == PEBBLE.name
    for button in (desk.open_button, desk.pin, desk.find, desk.run_button, desk.remove):
        visible(button)
    desk.filter.set("")
    root.update()
    assert desk.items.get(0, "end") == (NATIVE, SPROUT.name, PEBBLE.name)
    visible(desk.items)
    buttons = desk.bar.pack_slaves()
    assert buttons == [desk.start, desk.files, desk.pins[SPROUT], desk.pins[PEBBLE]]
    for button in buttons:
        visible(button)
    assert abs(2 * desk.bar.winfo_rootx() + desk.bar.winfo_width() - root.winfo_width()) <= 1
    measured = font.Font(font=desk.items.cget("font")).measure("Sprout")
    # Start the key-only walk in the desktop search box. Do not redirect focus
    # between events. The installed list has two real, persisted taskbar pins.
    desk.search.focus_force()
    root.update()
    press("t", desk.pins[SPROUT], 0x40)
    press("Left", desk.pins[PEBBLE])
    press("Right", desk.pins[SPROUT])
    task.press("s", 0x40)
    panel = desk.panel
    focus(panel.search)
    panel.query.set("Peb")
    root.update()
    assert panel.results.get(0, "end") == (PEBBLE.name,)
    visible(panel.results)
    visible(panel.run_button)
    task.press("r", 0x40)
    focus(panel.entry)
    panel.value.set("Sprout")
    root.update()
    for button in (panel.ok, panel.cancel, panel.pick):
        visible(button)
    panel.entry.event_generate("<Alt-KeyPress-b>")
    root.update()
    focus(panel.files)
    assert set(panel.files.get(0, "end")) == {catalog.target(p).name for p in (SPROUT, PEBBLE)}
    press("Escape", panel.pick)
    assert panel.value.get() == "Sprout"
    press("Escape", panel.search)
    assert panel.query.get() == "Peb"
    press("Down", panel.results)
    task.press("Return")
    focus(panel.decline)
    visible(panel.accept)
    press("Escape", panel.search)
    press("Escape", desk.pins[SPROUT])
    assert not desk.dialog and not desk.recent and not app.channels() and not task.errors
    geometry = measured, desk.bar.winfo_width()
    print("PASS layout", size, scale, "text and bar px", *geometry, "pins, Browse, review, return")
    return geometry


if __name__ == "__main__":
    app.guest()
    if not __debug__ or "concordnt.command-scale=1" not in Path("/proc/cmdline").read_text().split():
        raise SystemExit(2)
    size = sys.argv[1]
    assert size in ("1280x720", "1920x1080")
    catalog = app.catalog = app.NativeCatalog("/lab/d03/app-state")
    for scale in (1, 1.5):
        root = ui.root = task.root = app.root = tk.Tk()
        assert size == f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}"
        task.errors = []
        root.report_callback_exception = lambda kind, value, tb: task.errors.append(value)
        ui.stamp = 1000
        desk = ui.desk = task.desk = app.desk = app.CommandDesktop(root, catalog, scale=scale)
        try:
            if size == "1280x720" and scale == 1:
                root.update()
                app.install()
                for pkg in (SPROUT, PEBBLE):
                    ui.search(pkg)
                    ui.key(desk.pin, "space")
                ui.key(desk.files, "space")
            geometry = inspect(scale)
            if scale == 1:
                baseline = geometry
            else:
                assert all(b > a for a, b in zip(baseline, geometry))
        finally:
            desk.close()

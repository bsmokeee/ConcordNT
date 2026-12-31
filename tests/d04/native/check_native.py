# SPDX-License-Identifier: MIT
"""Synthetic D04 input between the original two pin-check processes."""
import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk

sys.path[:0] = ["/lab/d03", "/lab/tests/d04/taskbar", "/lab/tests/d04/pins"]
import check as ui
from catalog import NATIVE, PACKAGES, SPROUT, digest
import check_pins as pins
from native import PEBBLE, NativeCatalog, NativeDesktop
import workflow as task


def peers():
    return [(catalog.record(pkg).read_bytes(), digest(catalog.target(pkg)),
             catalog.marker(pkg).read_bytes(), (catalog.profile(pkg) / "data/note").read_bytes())
            for pkg in PACKAGES]


def lock_probe():
    return subprocess.run([catalog.tool, "with", PEBBLE.key, "/usr/bin/true"],
                          capture_output=True, timeout=10)


def launch():
    task.press("t", 0x40)
    assert root.focus_get() == desk.pins[PACKAGES[0]]
    task.press("Left")
    assert root.focus_get() == desk.pins[PEBBLE]
    task.press("Return")
    assert desk.busy.get() and desk.sample is None
    task.until(lambda: desk.sample is not None)
    pins.visible(*PACKAGES)
    assert desk.sample.cget("text") == "Hide Pebble"
    blocked = lock_probe()
    assert blocked.returncode == 1 and b"app busy" in blocked.stderr
    ui.key(desk.sample, "Return")
    task.until(lambda: desk.hidden)
    ui.key(desk.sample, "Return")
    task.until(lambda: not desk.hidden)
    ui.key(desk.stop, "space")
    ui.wait("Closed Pebble")
    pins.visible(*PACKAGES, PEBBLE)
    assert root.focus_get() == desk.pins[PEBBLE]
    assert lock_probe().returncode == 0
    print("PASS native pin, GTK ready, competing lock refused, hide, restore, close and focus")


def remove(note):
    ui.search(PEBBLE)
    ui.key(desk.remove, "space")
    ui.consent("Uninstalled Pebble")
    archived = catalog.profile(PEBBLE, "removed")
    assert not catalog.registered(PEBBLE) and not catalog.pinned(PEBBLE)
    assert not catalog.profile(PEBBLE).exists()
    assert not (archived / "state/Pebble").exists()
    assert not (archived / "config/application.json").exists()
    assert (archived / "data/note").read_bytes() == note
    pins.visible(*PACKAGES)


def check():
    pins.visible(*PACKAGES)
    original = peers()
    root_path = catalog.profile(PEBBLE).parent
    source = catalog.work / PEBBLE.installer
    assert source.read_bytes()[:4] == b"\x7fELF"
    ui.double_click(PEBBLE.installer)
    assert root.focus_get().cget("text") == "Cancel"
    ui.key(desk.dialog, "Escape")
    assert not root_path.exists()
    ui.double_click(PEBBLE.installer)
    parked = source.rename(source.with_suffix(".away"))
    try:
        source.write_bytes(b"changed")
        ui.consent("The installation files changed. Nothing was run.")
        assert not root_path.exists()
    finally:
        parked.replace(source)
    print("PASS native decline and changed source stopped before profile creation")

    ui.double_click(PEBBLE.installer)
    ui.consent("Installed Pebble")
    assert catalog.applications() == [NATIVE, "Orbit", "Sprout", "Pebble"]
    assert digest(catalog.target(PEBBLE)) == digest(source)
    note = b"native note\n"
    data = catalog.profile(PEBBLE) / "data/note"
    data.write_bytes(note)
    ui.search(PEBBLE)
    ui.key(desk.pin, "Return")
    pins.visible(*PACKAGES, PEBBLE)
    parked = source.rename(source.with_suffix(".away"))
    try:
        launch()
    finally:
        parked.rename(source)

    ui.search(SPROUT)
    ui.key(desk.search, "Return")
    task.until(lambda: desk.sample is not None)
    pins.visible(PACKAGES[0], PEBBLE)
    assert desk.sample.cget("text") == "Hide Sprout"
    ui.key(desk.stop, "space")
    ui.wait("Closed Sprout")
    pins.visible(*PACKAGES, PEBBLE)
    print("PASS installed Win32 peer opened and closed in the mixed catalog")

    remove(note)
    assert peers() == original
    ui.key(desk.files, "space")
    ui.double_click(PEBBLE.installer)
    ui.consent("Installed Pebble")
    assert data.read_bytes() == note and catalog.registered(PEBBLE)
    assert not catalog.pinned(PEBBLE)
    remove(note)
    assert peers() == original and not (Path.home() / ".wine").exists()
    print("PASS native removal, restore and removal kept notes, peer records, images and pins")


if __name__ == "__main__":
    if not __debug__ or os.getenv("DISPLAY") != ":77" or os.getenv("D04_NATIVE") != "isolated":
        raise SystemExit(2)
    catalog = NativeCatalog("/lab/d03/app-state")
    root = ui.root = task.root = pins.root = tk.Tk()
    task.errors = []
    root.report_callback_exception = lambda kind, value, tb: task.errors.append(value)
    ui.stamp = 1000
    desk = ui.desk = task.desk = pins.desk = NativeDesktop(root, catalog)
    try:
        check()
    finally:
        desk.close()

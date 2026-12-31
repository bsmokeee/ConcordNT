# SPDX-License-Identifier: MIT
"""Exercise the visible D03 controls with local synthetic Tk events under Xvfb."""
from pathlib import Path
import sys
import tkinter as tk

from catalog import Catalog, NATIVE, ORBIT, SPROUT, PACKAGES
from desktop import Desktop


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def key(widget, name):
    widget.focus_force()
    root.update()
    widget.event_generate("<KeyPress-" + name + ">")
    if widget.winfo_exists():
        widget.event_generate("<KeyRelease-" + name + ">")
    root.update()


def choose(name):
    rows = desk.items.get(0, "end")
    index = rows.index(name)
    desk.items.selection_clear(0, "end")
    desk.items.selection_set(index)
    desk.items.activate(index)
    desk.items.event_generate("<<ListboxSelect>>")
    root.update()


def double_click(name):
    global stamp
    i = desk.items.get(0, "end").index(name)
    x, y, _, height = desk.items.bbox(i)
    stamp += 1000
    for _ in range(2):
        stamp += 80
        for kind in ("Press", "Release"):
            desk.items.event_generate("<Button" + kind + "-1>", x=x + 4, y=y + height // 2,
                                      time=stamp, rootx=100, rooty=100)
    root.update()
    require(desk.dialog and desk.dialog.title().startswith("Install "), name)


def wait(result):
    if desk.busy.get():
        root.wait_variable(desk.busy)
    require(desk.status.get() == result, (result, desk.status.get()))
    root.update()


def consent(result):
    require(desk.dialog is not None, "consent absent")
    key(desk.accept, "Return")
    wait(result)


def search(pkg):
    key(desk.start, "space")
    desk.search.insert(0, pkg.name.lower()[:3])
    root.update()
    require(desk.items.get(0, "end") == (pkg.name,), pkg.name)


def native():
    key(desk.start, "space")
    choose(NATIVE)
    require(desk.remove.instate(["disabled"]), "native entry offered for removal")
    key(desk.items, "Return")
    require(desk.dialog and desk.dialog.title() == NATIVE, "native app unavailable")
    key(desk.dialog, "Escape")


def check():
    root.update()
    home = Path.home()
    sentinel = home / "keep.txt"
    sentinel.write_text("outside both profiles")
    choose("Orbit.exe")
    key(desk.items, "Return")
    require("Unsupported" in desk.status.get() and not desk.dialog, "unknown installer")
    original = catalog.bin
    catalog.bin = catalog.work / "missing"
    choose(ORBIT.installer)
    key(desk.items, "Return")
    require("missing" in desk.status.get() and not desk.dialog, "missing dependency")
    catalog.bin = original
    for pkg in PACKAGES:
        double_click(pkg.installer)
        key(desk.dialog, "Escape")
        require(not desk.dialog and not catalog.root.exists(), "decline wrote a profile")
    print("Unsupported, missing runtime and both declines refused before profile creation")

    double_click(SPROUT.installer)
    setup = catalog.work / SPROUT.installer
    saved = setup.rename(catalog.work / "saved")
    try:
        setup.write_text("changed after consent prompt")
        consent("The installation files changed. Nothing was run.")
        require(not catalog.root.exists(), "altered input reached profile setup")
    finally:
        saved.replace(setup)
    for pkg in PACKAGES:
        double_click(pkg.installer)
        consent("Installed " + pkg.name)
        require(catalog.registered(pkg), "registration absent")
        note = catalog.profile(pkg) / "data" / "note"
        note.write_text(pkg.name)
    require(catalog.applications() == [NATIVE, ORBIT.name, SPROUT.name], "combined list")
    native()
    for pkg in PACKAGES:
        search(pkg)
        setup = catalog.work / pkg.installer
        saved = setup.rename(catalog.work / "saved")
        try:
            key(desk.search, "Return")
            wait("Closed " + pkg.name)
        finally:
            saved.replace(setup)
        print(pkg.name, "launched from search with setup absent")

    for pkg in PACKAGES:
        search(pkg)
        key(desk.remove, "space")
        key(desk.dialog, "Escape")
        require(catalog.registered(pkg), "declined removal changed state")
        key(desk.remove, "space")
        consent("Uninstalled " + pkg.name)
        archived = catalog.profile(pkg, "removed")
        relative = catalog.target(pkg).relative_to(catalog.profile(pkg))
        require(not (archived / relative).exists(), "archived program")
        require(not (archived / "config/application.json").exists(), "archived registration")
        require((archived / "data/note").read_text() == pkg.name, "data loss")
        require(not catalog.profile(pkg).exists(), "still active")
        require(pkg.name not in catalog.applications(), "still listed")
        if pkg == ORBIT:
            require(catalog.registered(SPROUT), "second install affected")
            require((catalog.profile(SPROUT) / "data/note").read_text() == "Sprout", "peer data")
        native()
        print(pkg.name, "removed with native entry and data preserved")

    for pkg in PACKAGES:
        key(desk.files, "space")
        choose(pkg.installer)
        key(desk.items, "Return")
        consent("Installed " + pkg.name)
        require((catalog.profile(pkg) / "data/note").read_text() == pkg.name, "restore data")
        search(pkg)
        key(desk.remove, "space")
        consent("Uninstalled " + pkg.name)
        print(pkg.name, "reinstalled with prior data and uninstalled again")

    require(catalog.applications() == [NATIVE], "unexpected application")
    require(sentinel.read_text() == "outside both profiles", "outside data changed")
    require(not (home / ".wine").exists(), "default Wine prefix created")
    print("D03 desktop checks passed")


if __name__ == "__main__":
    catalog = Catalog(sys.argv[1], automatic=True)
    stamp = 1000
    root = tk.Tk()
    desk = Desktop(root, catalog)
    try:
        check()
    finally:
        desk.close()

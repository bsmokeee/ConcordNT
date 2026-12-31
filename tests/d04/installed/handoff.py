# SPDX-License-Identifier: MIT
"""Run the original D13 GTK driver from Files with a live D04 Start catalog."""
from contextlib import contextmanager
import json
import os
import subprocess
import sys
import time
import tkinter as tk

sys.path[:0] = ["/lab/tests/d13", "/lab/d03", "/lab/tests/d04/taskbar"]
import check as ui
from catalog import NATIVE, PACKAGES, Refused, digest
from desktop_bar import Taskbar, SampleCatalog
from dispatch import HOME, FILES, WORK, STATE, guest


def explorer():
    # Only the isolated build contains the synthetic D13 UI driver.
    for command in (
        ["/home/a04/build/launch-ui", "--applications", FILES],
        ["/usr/bin/python3", "-B", "/lab/tests/d13/prepare.py", "check"],
    ):
        if subprocess.run(command, stdin=subprocess.DEVNULL).returncode:
            raise Refused("Explorer workflow incomplete. Check the guest log.")


class Installed(Taskbar):
    def __init__(self, root, catalog):
        self.initial = True
        super().__init__(root, catalog)
        self.initial = False

    def show_files(self):
        if self.initial:
            # Desktop starts on Files. Open Start instead, before any install.
            self.show_apps()
        elif not self.busy.get() and not self.dialog:
            self.root.withdraw()
            self.begin("Opening Explorer", "Explorer closed", explorer)

    def activity(self, *_):
        super().activity(*_)
        if not self.busy.get() and self.root.state() == "withdrawn":
            self.root.deiconify()
            self.search.focus_set()


def observed_files():
    entries = HOME / "data/applications"
    return {str(path): digest(path) for path in (
        HOME / "settings/concordnt/explorer.ini", HOME / "settings/mimeapps.list",
        HOME / "pins.json", *entries.iterdir())}


def identity(pkg):
    path = catalog.target(pkg)
    return path, path.stat().st_ino, digest(path), catalog.record(pkg).read_bytes()


def sources(pkg):
    paths = [catalog.work / pkg.installer, WORK / pkg.installer, FILES / pkg.installer]
    if pkg.payload != pkg.installer:
        paths += [catalog.work / pkg.payload, WORK / pkg.payload]
    return paths


@contextmanager
def without_setup(packages):
    paths = [path for pkg in packages for path in sources(pkg)]
    parked = []
    try:
        for path in paths:
            dest = path.with_suffix(".away")
            assert not dest.exists()
            parked.append((path, path.rename(dest)))
        yield paths
    finally:
        for path, dest in reversed(parked):
            dest.rename(path)


def serial(installed):
    for pkg in PACKAGES:
        ui.search(pkg)
        with without_setup((pkg,)) as paths:
            ui.key(desk.search, "Return")
            limit = time.monotonic() + 180
            while not desk.sample:
                root.update()
                if errors:
                    raise errors[0]
                assert desk.busy.get() and time.monotonic() < limit, desk.status.get()
                time.sleep(.05)
            assert desk.sample.winfo_viewable() and desk.sample.cget("text") == "Hide " + pkg.name
            assert identity(pkg) == installed[pkg]
            assert not any(path.exists() for path in paths)
            ui.key(desk.stop, "space")
            ui.wait("Closed " + pkg.name)
            assert not desk.sample and desk.selected() == pkg.name
            assert identity(pkg) == installed[pkg]
            print("PASS", pkg.name, "installed path, inode, bytes and record unchanged through close")


def handoff(launch):
    root.update()
    choices = observed_files()
    assert choices == json.loads((HOME / "choices.json").read_text())
    assert desk.items.get(0, "end") == (NATIVE,)
    desk.search.insert(0, "orb")
    root.update()
    assert not desk.selected() and not desk.sample
    ui.key(desk.files, "space")
    ui.wait("Explorer closed")
    assert desk.search.get() == "orb" and desk.items.get(0, "end") == ("Orbit",)
    assert desk.sample is None and root.winfo_viewable()
    assert observed_files() == choices
    assert catalog.applications() == [NATIVE, "Orbit", "Sprout"]
    installed = {p: identity(p) for p in PACKAGES}
    print("PASS same Start search changed from empty to Orbit after GTK installation")

    for pkg in PACKAGES:
        (catalog.profile(pkg) / "data/note").write_text(pkg.name)
    launch(installed)

    for pkg in PACKAGES:
        ui.search(pkg)
        ui.key(desk.remove, "space")
        ui.consent("Uninstalled " + pkg.name)
        archive = catalog.profile(pkg, "removed")
        assert (archive / "data/note").read_text() == pkg.name
        assert not (archive / catalog.target(pkg).relative_to(catalog.profile(pkg))).exists()
        assert not (archive / "config/application.json").exists()
        assert not catalog.profile(pkg).exists()
        assert not desk.selected()
        assert observed_files() == choices
    assert catalog.applications() == [NATIVE]
    assert not errors and not (HOME / ".wine").exists()
    print("PASS removal kept both notes, launcher policy and associations")


def main(desktop=Installed, provider=SampleCatalog, launch=serial):
    global catalog, desk, root, errors
    guest()
    if not __debug__:
        raise SystemExit(2)
    os.chdir(HOME / "d03")
    catalog = provider(STATE)
    pins = json.loads((HOME / "pins.json").read_text())
    assert all(pins[name] == value for name, value in catalog.inputs.items())
    root = ui.root = tk.Tk()
    errors = []
    root.report_callback_exception = lambda kind, value, tb: errors.append(value)
    desk = ui.desk = desktop(root, catalog)
    try:
        handoff(launch)
    finally:
        desk.close()


if __name__ == "__main__":
    main()

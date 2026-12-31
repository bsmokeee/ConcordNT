# SPDX-License-Identifier: MIT
"""One private preference per reviewed package, for the offline D04 guest."""
import os
from pathlib import Path
import stat
from tkinter import ttk

from catalog import Refused
from desktop_bar import SampleCatalog, Taskbar


class PinnedCatalog(SampleCatalog):
    @staticmethod
    def marker(pkg):
        return Path.home() / (".d04-pin-" + pkg.key)

    def pinned(self, pkg):
        path = self.marker(pkg)
        try:
            info = path.lstat()
        except FileNotFoundError:
            return False
        expected = pkg.key.encode("ascii")
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                info.st_uid != os.geteuid() or info.st_size != len(expected)
                or path.read_bytes() != expected):
            raise Refused("Invalid taskbar preference for " + pkg.name)
        return True

    def set_pin(self, pkg, desired):
        if not self.registered(pkg) or self.pinned(pkg) == desired:
            raise Refused("The app or pin changed. Check Start again.")
        if desired:
            with self.marker(pkg).open("xb") as output:
                output.write(pkg.key.encode("ascii"))
        else:
            self.marker(pkg).unlink()

    def change_package(self, pkg, install):
        super().change(pkg, install)

    def change(self, pkg, install):
        # A new installation must not inherit an orphaned shortcut. Change
        # preferences only after the operation succeeds. Leave malformed data alone.
        self.change_package(pkg, install)
        try:
            if self.pinned(pkg):
                self.marker(pkg).unlink()
        except (OSError, Refused):
            result = "Installed " if install else "Uninstalled "
            raise Refused(result + pkg.name + ". Check its taskbar preference.")


class PinnedDesktop(Taskbar):
    def __init__(self, root, catalog):
        self.pins = {}
        self.origin = None
        super().__init__(root, catalog)
        root.geometry("960x480")
        self.pin = ttk.Button(self.remove.master, command=self.toggle)
        self.pin.bind("<Return>", lambda _: self.pin.invoke())
        for pkg in self.packages:
            self.pins[pkg] = self.button(pkg.name, lambda p=pkg: self.launch_pin(p))
        self.sync()

    def sync(self):
        if self.busy.get():
            return
        for button in self.pins.values():
            button.pack_forget()
        previous = self.files
        for pkg, button in self.pins.items():
            try:
                show = self.catalog.pinned(pkg) and self.catalog.registered(pkg)
            except (OSError, ValueError, Refused):
                self.status.set("Cannot use the pin for " + pkg.name + ". Check the app and preference.")
                show = False
            if show:
                button.pack(side="left", padx=4, after=previous)
                previous = button
        self.actions()

    def actions(self, *_):
        super().actions()
        if not self.pins:  # D03's initial Files view
            return
        enabled = not self.busy.get() and not self.dialog
        for button in self.pins.values():
            button.configure(state="normal" if enabled else "disabled")
        self.choice = next((p for p in self.packages if self.apps and p.name == self.selected()), None)
        if not self.choice:
            self.pin.pack_forget()
            return
        self.adding = not self.pins[self.choice].winfo_manager()
        self.pin.configure(text="Pin to taskbar" if self.adding else "Unpin from taskbar",
                           state="normal" if enabled else "disabled")
        self.pin.pack(side="right", padx=4)

    def toggle(self):
        if self.choice and not self.busy.get() and not self.dialog:
            try:
                self.catalog.set_pin(self.choice, self.adding)
                self.status.set(("Pinned " if self.adding else "Unpinned ") + self.choice.name)
            except (OSError, ValueError, Refused) as error:
                self.status.set(str(error))
            self.sync()
            self.pin.focus_set()

    def launch_pin(self, pkg):
        if self.busy.get() or self.dialog:
            return
        try:
            if not self.catalog.pinned(pkg) or not self.catalog.registered(pkg):
                raise Refused("Unavailable task")
        except (OSError, ValueError, Refused):
            self.status.set("Cannot open " + pkg.name + ". Check the app and preference.")
            self.sync()
            self.start.focus_set()
            return
        self.show_apps()
        self.filter.set(pkg.name)
        if self.selected() == pkg.name:
            self.origin = self.pins[pkg]
            self.open()

    def activity(self, *_):
        super().activity()
        if self.busy.get() and self.channel:
            self.pins[self.pkg].pack_forget()
        elif not self.busy.get():
            self.sync()
            if self.origin:
                target = self.origin if self.origin.winfo_manager() else self.start
                self.root.after_idle(target.focus_set)
                self.origin = None

    def traverse(self, event):
        if not self.dialog:
            running = (self.native, self.sample)
            tasks = [w for w in self.bar.pack_slaves()
                     if (w in running or w in self.pins.values()) and w.instate(["!disabled"])]
            if tasks:
                current = self.root.focus_get()
                step = -1 if event.keysym == "Left" else 1
                index = tasks.index(current) + step if current in tasks else 0
                tasks[index % len(tasks)].focus_set()
        return "break"

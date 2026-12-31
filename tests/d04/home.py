# SPDX-License-Identifier: MIT
"""Opt-in D04 Home handoff for the isolated D13 guest."""
import subprocess
from tkinter import ttk

from shell import Shell
from dispatch import guest

HOME_PROVIDER = "/home/a04/build/open-home"
NAME = "Concord Explorer"


class HomeShell(Shell):
    def __init__(self, root, scale):
        super().__init__(root, scale)
        self.home_button = ttk.Button(self.run_button.master, text=NAME,
                                      command=self.open_home)
        self.home_button.pack(side="left", padx=self.px(6))
        self.search.bind("<Mod4-e>", self.home_key)
        root.bind("<Mod4-e>", self.home_key)

    def refresh(self, *_):
        super().refresh()
        if self.query.get().strip().lower() in NAME.lower():
            self.results.insert("end", NAME)
            if self.results.size() == 1:
                self.results.selection_set(0)
                self.results.activate(0)

    def home_key(self, _):
        if not self.run:
            self.open_home()
        return "break"

    def review(self, value):
        if value.strip(" ").lower() in ("explorer", NAME.lower()):
            self.open_home(value)
        else:
            super().review(value)

    def open_home(self, value=None):
        if self.modal or self.child or (self.run and value is None):
            return
        guest()
        origin = self.origin if self.run else self.root.focus_get() or self.search
        try:
            self.child = subprocess.Popen([HOME_PROVIDER], stdin=subprocess.DEVNULL)
        except OSError:
            self.error("The folder service is unavailable.")
            return
        self.status.set("Opening Home…")
        self.home_button.state(["disabled"])
        if self.run:
            self.entry.state(["disabled"])
            self.ok.state(["disabled"])

        def finish():
            code = self.child.poll()
            if code is None:
                self.root.after(80, finish)
                return
            self.child = None
            self.home_button.state(["!disabled"])
            if self.run:
                self.entry.state(["!disabled"])
                self.enable()
            if code:
                self.status.set("Home did not open successfully.")
                self.error("Concord Explorer is not the selected folder handler."
                           if code == 3 else "Cannot open Home. Check the Explorer installation.")
                return
            if self.run:
                # Installed panels share a live list with the task desktop.
                self.history[:] = [value] + [item for item in self.history if item != value][:7]
                self.close_run()
                if not self.root.winfo_exists():  # Direct Run also closed its panel.
                    return
            # Only this private Xvfb lab lacks a window manager. Preserve any
            # current Tk target if focus changed while the child was running.
            if self.root.focus_get() is None and self.root.winfo_viewable():
                origin.focus_force()
            self.status.set("Concord Explorer closed.")

        self.root.after(80, finish)

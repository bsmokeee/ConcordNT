# SPDX-License-Identifier: MIT
"""Private D04 task buttons for the cooperating D03 fixtures."""
import secrets
import tkinter as tk
from tkinter import ttk

from catalog import Catalog, NATIVE, PACKAGES
from desktop import Desktop


class SampleCatalog(Catalog):
    def wine(self, pkg, *args):
        # Catalog.launch still checks registration, binary, runtime and B03 lock.
        # No installer or registration check receives this argument.
        if args == (self.target(pkg),):
            args += ("--taskbar", self.ticket)
        super().wine(pkg, *args)


class Taskbar(Desktop):
    def __init__(self, root, catalog):
        super().__init__(root, catalog)
        self.native = self.sample = self.channel = None
        self.bar = self.start.master
        self.busy.trace_add("write", self.activity)
        for widget in (root, self.search):
            widget.bind("<Mod4-t>", self.traverse)

    def traverse(self, event):
        if self.dialog:
            return "break"
        tasks = [w for w in (self.native, self.sample) if w and w.instate(["!disabled"])]
        if tasks:
            current = self.root.focus_get()
            index = tasks.index(current) if current in tasks else -1
            step = -1 if event.keysym == "Left" else 1
            tasks[(index + step) % len(tasks)].focus_set()
        return "break"

    def button(self, label, action):
        button = ttk.Button(self.bar, text=label, command=action)
        button.pack(side="left", padx=4)
        for key in ("Left", "Right"):
            button.bind("<" + key + ">", self.traverse)
        button.bind("<Return>", lambda _: button.invoke())
        return button

    def open(self, event=None):
        name = self.selected()
        if not self.apps or self.busy.get() or self.dialog or not name:
            return super().open(event)
        if name == NATIVE:
            if self.native:
                self.show_native()
                return
            self.info = tk.Toplevel(self.root)
            self.info.title(NATIVE)
            self.info.geometry("+770+40")
            ttk.Label(self.info, text="Native Linux sample", padding=20).pack()
            self.done = ttk.Button(self.info, text="Close", command=self.close_native)
            self.done.pack(pady=10)
            self.info.protocol("WM_DELETE_WINDOW", self.close_native)
            self.info.bind("<Escape>", self.close_native)
            self.info.bind("<Mod4-t>", self.traverse)
            self.info.wait_visibility()
            self.native = self.button(NATIVE, self.toggle_native)
            self.show_native()
            return
        self.pkg = next(p for p in PACKAGES if p.name == name)
        self.catalog.ticket = secrets.token_hex(8)
        self.channel = self.catalog.work / "runtime" / (name + "-" + self.catalog.ticket)
        self.channel.mkdir(mode=0o700)
        super().open(event)
        self.await_window(self.channel, "ready")

    def show_native(self):
        self.info.deiconify()
        self.info.lift()
        self.done.focus_set()
        self.native.configure(text=NATIVE)

    def toggle_native(self):
        if self.info.winfo_viewable():
            self.info.withdraw()
            self.native.configure(text="Show " + NATIVE)
            self.native.focus_set()
        else:
            self.show_native()

    def close_native(self, event=None):
        self.info.destroy()
        self.native.destroy()
        self.native = None
        self.start.focus_set()

    def await_window(self, channel, signal):
        if channel != self.channel or (self.sample and self.stop.instate(['disabled'])):
            return
        ack = channel / signal
        if not ack.exists():
            self.root.after(50, self.await_window, channel, signal)
            return
        ack.unlink()
        name = self.pkg.name
        if not self.sample:
            self.sample = self.button(name, self.toggle_sample)
            self.stop = ttk.Button(self.bar, text="Close " + name, command=self.stop_sample)
            self.stop.pack(side="left", padx=4)
        self.hidden = signal == "hidden"
        self.sample.configure(text=("Show " if self.hidden else "Hide ") + name, state="normal")
        self.status.set(name + (" is hidden." if self.hidden else " is running."))

    def toggle_sample(self):
        self.sample.configure(state="disabled")
        (self.channel / ("restore" if self.hidden else "hide")).touch(exist_ok=False)
        self.await_window(self.channel, "visible" if self.hidden else "hidden")

    def stop_sample(self):
        self.sample.configure(state="disabled")
        self.stop.configure(state="disabled")
        self.status.set("Closing " + self.pkg.name + "...")
        (self.channel / "close").touch(exist_ok=False)

    def activity(self, *_):
        busy = self.busy.get()
        for w in (self.start, self.files, self.search):
            w.configure(state="disabled" if busy else "normal")
        if busy or not self.channel:
            return
        self.channel = None
        if self.sample:
            self.sample.destroy()
            self.stop.destroy()
            self.sample = None
        self.search.focus_set()

# SPDX-License-Identifier: MIT
"""Opt-in local search and Run for the installed D04 guest samples."""
import hashlib
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from catalog import Refused
from native import NativeDesktop
from shell import Shell, UNAVAILABLE


START_ICON = Path("/lab/prototypes/desktop/start.png")
START_DIGEST = "0ecc797ec422e094b5fa69fcb67522dd7261fc33552f739943ae4ada66556518"
INSTALLED_UNAVAILABLE = {**UNAVAILABLE, "ms-settings:": "Settings"}


def installed_name(text):
    value = text.strip(" ")
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value


def unavailable_tool(text):
    value = installed_name(text)
    if not value.isascii():
        return None
    value = value.lower()
    # Explorer has its own Home route in the paired desktop.
    for alias, title in INSTALLED_UNAVAILABLE.items():
        if alias != "explorer" and value in (alias, title.lower()):
            return title + " is unavailable in this session."
    return None


class InstalledSearch(Shell):
    def __init__(self, owner, direct):
        self.owner = owner
        self.direct = direct
        self.previous = owner.root.focus_get() or owner.start
        self.by_name = {p.name: p for p in owner.packages if owner.catalog.registered(p)}
        self.programs = {key: owner.catalog.target(p).name for key, p in self.by_name.items()}
        super().__init__(tk.Toplevel(owner.root), owner.scale)
        self.history = owner.recent
        self.root.transient(owner.root)
        self.root.bind("<Escape>", lambda _: self.close())
        self.root.grab_set()
        if direct:
            self.open_run()

    def browse_value(self, name):
        return f'"{name}"'

    def resolve(self, text):
        value = installed_name(text)
        for title, name in self.programs.items():
            if value.isascii() and value.lower() in (title.lower(), name.lower()):
                try:
                    if self.owner.catalog.registered(self.by_name[title]):
                        return title
                except (OSError, ValueError, Refused):
                    pass
                raise ValueError("The installed app changed. Check Start.")
        raise ValueError(unavailable_tool(text) or "No installed match. Check the name or browse the list.")

    def dismiss(self):
        super().dismiss()
        if not self.run and self.root.winfo_exists():
            self.root.grab_set()

    def close_run(self):
        super().close_run()
        if not self.run:
            if self.direct:
                self.close()
            else:
                self.root.grab_set()

    def close(self):
        if self.child or self.run or self.modal or self.owner.dialog is not self.root:
            return
        self.root.destroy()
        self.owner.dialog = None
        self.owner.actions()
        self.previous.focus_force()  # isolated Xvfb without a window manager

    def start(self, title, value):
        owner = self.owner
        if owner.dialog is not self.root or not self.modal or owner.busy.get():
            return
        self.dismiss()
        try:
            if self.resolve(value) != title:
                raise ValueError("The selection changed.")
        except ValueError as exc:
            self.error(str(exc))
            return
        from_run = bool(self.run)
        if from_run:
            super().close_run()
        self.close()
        owner.show_apps()
        owner.filter.set(title)
        if owner.selected() != title:
            owner.status.set("Check the installed apps in Start.")
            return
        owner.pending = value if from_run else None
        owner.open()


class CommandDesktop(NativeDesktop):
    panel_type = InstalledSearch

    def __init__(self, root, catalog, *, scale=None):
        if scale not in (None, 1, 1.5):
            raise ValueError("Unsupported lab scale")
        self.scale = 1 if scale is None else scale
        self.recent = []
        self.pending = None
        super().__init__(root, catalog)
        if scale is not None:
            # Match the command panels' pixel fonts. Neither the server DPI nor
            # the child applications change when the shell text size changes.
            root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")
            font = ("DejaVu Sans", -round(13 * scale))
            root.option_add("*Font", font)
            style = ttk.Style(root)
            style.theme_use("clam")
            style.configure(".", font=font)
            style.configure("TButton", padding=(round(6 * scale), round(4 * scale)))
            self.heading.configure(font=("DejaVu Sans", -round(19 * scale)))
            self.search.configure(font=font)
            self.items.configure(font=font)
            for widget in root.winfo_children():
                if isinstance(widget, tk.Label):
                    widget.configure(font=font, wraplength=round(530 * scale))
        try:
            with START_ICON.open("rb") as source:
                emblem = source.read(623102)  # Pinned length plus one rejects an appended byte.
        except OSError:
            emblem = b""
        self.set_emblem(emblem)
        self.find = ttk.Button(self.remove.master, text="Search apps", command=self.commands)
        self.run_button = ttk.Button(self.remove.master, text="Run…",
                                     command=lambda: self.commands(True))
        for button in (self.find, self.run_button):
            button.pack(side="left", padx=3)
        for target in (root, self.search):
            target.bind("<Mod4-s>", lambda _: self.commands())
            target.bind("<Mod4-r>", lambda _: self.commands(True))

    def set_emblem(self, data):
        # Keep the native button, its Start text and its keyboard bindings.
        self.start.configure(image="")
        self.emblem = None
        if hashlib.sha256(data).hexdigest() != START_DIGEST:
            return
        try:
            original = tk.PhotoImage(master=self.root, data=data, format="png")
            # Both divisors divide 1254 exactly, keeping the image square.
            step = 38 if self.scale == 1.5 else 57
            self.emblem = original.subsample(step, step)
            self.start.configure(image=self.emblem)
        except tk.TclError:
            self.emblem = None

    def commands(self, direct=False):
        if not self.busy.get() and not self.dialog:
            try:
                self.panel = self.panel_type(self, direct)
                self.dialog = self.panel.root
                self.actions()
            except (OSError, ValueError, Refused):
                self.status.set("Check the installed apps in Start.")
        return "break"

    def activity(self, *_):
        super().activity()
        for button in (self.find, self.run_button):
            button.configure(state="disabled" if self.busy.get() else "normal")
        if not self.busy.get():
            self.pending = None

    def await_window(self, channel, signal):
        super().await_window(channel, signal)
        if channel == self.channel and self.sample and signal == "ready" and self.pending:
            self.recent = [self.pending] + [s for s in self.recent if s != self.pending][:7]
            self.pending = None

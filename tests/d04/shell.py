# SPDX-License-Identifier: MIT
"""Run and desktop search for the two console entries in the offline D13 guest."""
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, "/lab/tests/d13")
from dispatch import FILES, HANDLERS, ROUTES, desktop, guest

PROVIDER = "/usr/libexec/concordnt/explorer-dispatch"
PROGRAMS = {HANDLERS[ids[0]]: name for name, (verb, _, ids) in ROUTES.items()
            if verb == "Run" and len(ids) == 1 and ids[0] in ("Linux", "Console")}
UNAVAILABLE = {
    "devmgmt.msc": "Device Manager", "ncpa.cpl": "Network Connections",
    "regedit": "Registry Editor", "control": "Control Panel",
    "explorer": "Concord Explorer", "taskmgr": "Task Manager",
}


def resolve(text):
    """Return a registered display name. Never interpret command lines."""
    value = text.strip(" ")
    if value.startswith('"') and value.endswith('"'):
        value = value[1:-1]
    for title, name in PROGRAMS.items():
        path = str(FILES / name)
        aliases = (title, name, "Z:" + path.replace("/", "\\"),
                   "%USERPROFILE%\\Files\\" + name)
        if value == path or value.isascii() and value.lower() in (a.lower() for a in aliases):
            return title
    for alias, title in UNAVAILABLE.items():
        if value.lower() in (alias, title.lower()):
            raise ValueError(title + " is unavailable in this session.")
    raise ValueError("No matching program. Check the name or browse the list.")


def command(title):
    name = PROGRAMS[title]
    verb, _, (handler,) = ROUTES[name]
    return [PROVIDER, verb, desktop(handler), str(FILES / name)]


class Shell:
    programs = PROGRAMS
    resolve = staticmethod(resolve)

    def __init__(self, root, scale):
        guest()
        self.root = root
        self.px = px = lambda n: round(n * scale)
        self.history = []
        self.run = self.modal = self.child = None
        self.status = tk.StringVar(value="Choose a program to review it before opening.")
        style = ttk.Style()
        style.theme_use("clam")
        font = ("DejaVu Sans", -px(13))
        root.option_add("*Font", font)
        root.option_add("*TCombobox*Listbox.font", font)
        self.font = font
        style.configure(".", font=font)
        style.configure("TButton", padding=(px(6), px(4)), background="#e1e1e1")
        style.map("TButton", background=[("pressed", "#cce4f7"), ("active", "#e5f1fb")],
                  bordercolor=[("focus", "#0067c0")])
        root.title("Desktop search")
        root.geometry(f"+{px(30)}+{px(40)}")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        p = tk.Frame(root, bg="white", padx=px(16), pady=px(12))
        p.pack(fill="both", expand=True)
        tk.Label(p, text="Search apps", font=("DejaVu Sans", -px(19)), bg="white",
                 fg="#1263a0").pack(anchor="w")
        self.query = tk.StringVar()
        self.search = ttk.Entry(p, font=font, width=43, textvariable=self.query)
        self.search.pack(fill="x", pady=px(8))
        self.results = self.listbox(p)
        self.results.pack(fill="x")
        self.query.trace_add("write", self.refresh)
        self.refresh()
        self.search.bind("<Down>", lambda _: self.select_first())
        self.search.bind("<Return>", lambda _: self.review(self.query.get()))
        self.results.bind("<Double-Button-1>", self.double_click)
        self.results.bind("<Return>", lambda _: self.open_result())
        bar = tk.Frame(p, bg="white")
        bar.pack(fill="x", pady=(px(10), 0))
        self.run_button = ttk.Button(bar, text="Run…", command=self.open_run)
        self.run_button.pack(side="left")
        ttk.Button(bar, text="Open", command=self.open_result).pack(side="right")
        tk.Label(root, anchor="w", textvariable=self.status, padx=px(14),
                 pady=px(8), wraplength=px(400)).pack(fill="x")
        self.search.bind("<Mod4-r>", self.shortcut)
        root.bind("<Mod4-r>", self.shortcut)
        root.bind("<Mod4-s>", lambda _: self.search.focus_set())
        self.search.focus_set()

    def shortcut(self, _):
        self.open_run()
        return "break"

    def close(self):
        if not (self.child or self.modal or self.run):
            self.root.destroy()

    def listbox(self, parent):
        return tk.Listbox(parent, height=3, exportselection=False, activestyle="dotbox",
                          selectbackground="#0067c0", borderwidth=1, relief="solid")

    def refresh(self, *_):
        self.results.delete(0, "end")
        query = self.query.get().strip().lower()
        for title, name in self.programs.items():
            if query in title.lower() or query in name.lower():
                self.results.insert("end", title)
        if self.results.size():
            self.results.selection_set(0)
            self.results.activate(0)

    def select_first(self):
        if self.results.size():
            self.results.focus_set()
        return "break"

    def double_click(self, event):
        index = self.results.nearest(event.y)
        bounds = self.results.bbox(index) if index >= 0 else None
        if bounds and bounds[1] <= event.y < bounds[1] + bounds[3]:
            self.review(self.results.get(index))

    def open_result(self):
        sel = self.results.curselection()
        self.review(self.results.get(sel[0]) if sel else self.query.get())

    def window(self, parent, title):
        w = tk.Toplevel(parent)
        w.title(title)
        w.transient(parent)
        w.resizable(False, False)
        w.geometry(f"+{parent.winfo_rootx()+self.px(20)}+{parent.winfo_rooty()+self.px(26)}")
        w.grab_set()
        return w

    def open_run(self):
        if self.run or self.child or self.modal:
            return
        px = self.px
        self.origin = self.root.focus_get() or self.search
        w = self.run = self.window(self.root, "Run")
        w.protocol("WM_DELETE_WINDOW", self.close_run)
        w.bind("<Escape>", lambda _: self.close_run())
        w.bind("<Alt-b>", lambda _: self.browse())
        panel = tk.Frame(w, bg="white", padx=px(14), pady=px(14))
        panel.pack(fill="x")
        panel.columnconfigure(1, weight=1)
        tk.Label(panel, text="Run", bg="white", fg="#125687",
                 font=("DejaVu Sans", -px(17))).grid(row=0, column=0, sticky="w")
        tk.Label(panel, text="Type a program name or choose a file from the local list.",
                 bg="white", wraplength=px(312), justify="left").grid(row=0, column=1, sticky="w")
        tk.Label(panel, text="Open:", underline=0, bg="white").grid(
            row=1, column=0, padx=(0, px(12)), pady=(px(14), 0))
        self.value = tk.StringVar(value=self.history[0] if self.history else "")
        self.entry = ttk.Combobox(panel, font=self.font, textvariable=self.value,
                                  values=self.history, width=35)
        self.entry.grid(row=1, column=1, sticky="ew", pady=(px(14), 0))
        self.entry.bind("<Return>", lambda _: self.ok.invoke())
        self.entry.bind("<F4>", self.open_history)
        w.bind("<Alt-o>", lambda _: self.edit())
        bar = ttk.Frame(w, padding=px(12))
        bar.pack(anchor="e")
        self.ok = ttk.Button(bar, text="OK", command=lambda: self.review(self.value.get()))
        self.cancel = ttk.Button(bar, text="Cancel", command=self.close_run)
        self.pick = ttk.Button(bar, text="Browse…", underline=0, command=self.browse)
        for button in (self.ok, self.cancel, self.pick):
            button.pack(side="left", padx=px(3))
        self.value.trace_add("write", self.enable)
        self.enable()
        self.edit()

    def open_history(self, event):
        # Reuse the native combobox list. Leave modified keys such as Alt+F4 alone.
        if event.state & ~0x12:  # allow Caps Lock and Num Lock on the lab display
            return
        if (self.run and not self.modal and not self.child and event.widget is self.entry
                and self.run.grab_current() == self.run and self.entry.cget("values")):
            self.entry.event_generate("<KeyPress-Down>")
        return "break"

    def enable(self, *_):
        self.ok.configure(state="normal" if self.value.get().strip() else "disabled")

    def edit(self):
        self.entry.focus_set()
        self.entry.selection_range(0, "end")

    def close_run(self):
        if self.modal or self.child or not self.run:
            return
        self.restore(self.run, self.origin)
        self.run = None

    @staticmethod
    def restore(window, target):
        # The private Xvfb display has no window manager to restore input focus.
        active = window.focus_get() is not None
        window.destroy()
        if active:
            target.focus_force()

    def popup(self, title, back):
        self.back = back
        self.modal = self.window(self.run or self.root, title)
        self.modal.protocol("WM_DELETE_WINDOW", self.dismiss)
        self.modal.bind("<Escape>", lambda _: self.dismiss())
        return self.modal

    def dismiss(self):
        if self.child or not self.modal:
            return
        self.restore(self.modal, self.back)
        self.modal = None
        if self.run:
            self.run.grab_set()

    def browse_value(self, name):
        return f'"{FILES / name}"'

    def choose_file(self, files, event=None):
        # A delayed callback must not use a replacement chooser's selection.
        if (not self.run or self.child or files is not self.files or self.modal is not files.master or
                not files.winfo_exists() or files.grab_current() is not self.modal):
            return "break"
        selected = files.curselection()
        if len(selected) != 1:
            return "break"
        if event is not None:
            # nearest() alone also returns the last row below the list.
            bounds = files.bbox(selected[0])
            if event.widget is not files or not bounds:
                return "break"
            x, y, width, height = bounds
            if not (x <= event.x < x + width and y <= event.y < y + height):
                return "break"
        name = files.get(selected[0])
        if name in self.programs.values():
            self.dismiss()
            self.value.set(self.browse_value(name))
            self.edit()
        return "break"

    def browse(self):
        if not self.run or self.modal or self.child:
            return
        w = self.popup("Browse", self.pick)
        files = self.files = self.listbox(w)
        files.configure(width=38)
        files.pack(padx=self.px(12), pady=self.px(12))
        files.insert("end", *self.programs.values())
        files.selection_set(0)
        files.activate(0)

        def choose(_=None):
            return self.choose_file(files)

        ttk.Button(w, text="Cancel", command=self.dismiss).pack(side="right", padx=self.px(10))
        ttk.Button(w, text="Open", command=choose).pack(side="right", pady=self.px(10))
        files.bind("<Return>", choose)
        files.bind("<Double-Button-1>", lambda event: self.choose_file(files, event))
        files.focus_set()

    def review(self, value):
        if self.modal or self.child:
            return
        try:
            title = self.resolve(value)
        except ValueError as exc:
            self.error(str(exc))
            return
        w = self.popup("Open program", self.entry if self.run else self.search)
        self.label = tk.StringVar(value=f"Open {title}?\n{self.programs[title]}\n"
                                 "It will run with your access to local files.")
        tk.Label(w, textvariable=self.label, justify="left", bg="white",
                 padx=self.px(18), pady=self.px(15)).pack(fill="x")
        self.decline = ttk.Button(w, text="Cancel", command=self.dismiss)
        self.decline.pack(side="right", padx=self.px(10), pady=self.px(10))
        self.accept = ttk.Button(w, text="Open", command=lambda: self.start(title, value))
        self.accept.pack(side="right")
        self.decline.focus_set()

    def error(self, message):
        w = self.popup("Run" if self.run else "Search", self.entry if self.run else self.search)
        tk.Label(w, text=message, wraplength=self.px(320), justify="left", bg="white",
                 padx=self.px(18), pady=self.px(15)).pack(fill="x")
        button = ttk.Button(w, text="OK", command=self.dismiss)
        button.pack(side="right", padx=self.px(10), pady=self.px(10))
        button.bind("<Return>", lambda _: self.dismiss() or "break")
        button.focus_set()

    def start(self, title, value):
        if self.child:
            return
        try:
            self.child = subprocess.Popen(command(title), stdin=subprocess.DEVNULL)
        except OSError:
            self.dismiss()
            self.error("The launch service is unavailable.")
            return
        self.label.set("Opening " + title + "…")
        self.accept.state(["disabled"])
        self.decline.state(["disabled"])

        def finish():
            code = self.child.poll()
            if code is None:
                self.root.after(80, finish)
                return
            self.child = None
            self.dismiss()
            if code:
                self.error("The program could not complete. Check the file and try again.")
                return
            if self.run:
                self.history = [value] + [item for item in self.history if item != value][:7]
                self.close_run()
            self.status.set(title + " finished.")

        self.root.after(80, finish)


if __name__ == "__main__":
    guest()
    window = tk.Tk()
    Shell(window, 1)
    window.mainloop()

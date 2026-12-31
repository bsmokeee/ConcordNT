# SPDX-License-Identifier: MIT
"""Processes tab for a launcher's explicitly registered local fixtures."""
import tkinter as tk
from tkinter import ttk

from accounting import group


def cells(sample):
    return (sample.state, "—" if sample.cpu is None else f"{sample.cpu:.1f}%",
            "—" if sample.pss is None else f"{sample.pss / 1024:.1f} MiB")


class Processes:
    def __init__(self, root, roster):
        self.root, self.roster = root, roster
        self.timer = None
        self.paused = tk.BooleanVar(root, False)
        self.count = 0
        root.title("Task Manager")
        root.geometry("760x458")
        root.minsize(640, 360)
        root.configure(bg="#f3f3f3")
        style = ttk.Style(root)
        style.theme_use("clam")
        font = ("DejaVu Sans", 10)
        root.option_add("*Font", font)
        style.configure(".", font=font, background="#f3f3f3", foreground="#202020")
        style.configure("Treeview", rowheight=28, background="white",
                        fieldbackground="white", borderwidth=0)
        style.map("Treeview", background=[("selected", "#cce8ff")],
                  foreground=[("selected", "#092744")])
        style.configure("Treeview.Heading", background="#fafafa", relief="flat",
                        padding=(8, 9), foreground="#414141")
        style.configure("TNotebook.Tab", padding=(12, 4))
        style.map("TNotebook.Tab", background=[("selected", "white")])
        style.configure("TButton", background="#e8e8e8", padding=(10, 4))
        style.map("TButton", background=[("active", "#ddebfb")])
        menu = tk.Menu(root, tearoff=False)
        view = tk.Menu(menu, tearoff=False)
        view.add_command(label="Refresh now", accelerator="F5", command=self.refresh)
        view.add_checkbutton(label="Pause updates", variable=self.paused, command=self.schedule)
        view.add_separator()
        view.add_command(label="Expand all", command=lambda: self.expand(True))
        view.add_command(label="Collapse all", command=lambda: self.expand(False))
        menu.add_cascade(label="View", underline=0, menu=view)
        root.configure(menu=menu)

        footer = ttk.Frame(root, padding=(12, 8))
        footer.pack(side="bottom", fill="x")
        self.info = ttk.Label(footer)
        self.info.pack(side="left")
        self.button = ttk.Button(footer, text="Refresh now", command=self.refresh)
        self.button.pack(side="right")
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True)
        panel = ttk.Frame(tabs)
        tabs.add(panel, text="Processes")
        self.tree = tree = ttk.Treeview(panel, columns=("state", "cpu", "memory"),
                                        selectmode="browse", takefocus=True)
        bar = ttk.Scrollbar(panel, command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        tree.pack(fill="both", expand=True)
        for key, name, width, anchor in [("#0", "Name", 272, "w"),
                                          ("state", "Status", 132, "w"),
                                          ("cpu", "CPU", 90, "e"),
                                          ("memory", "Memory (PSS)", 152, "e")]:
            tree.heading(key, text=name, anchor=anchor)
            tree.column(key, width=width, minwidth=width if key != "#0" else 205,
                        stretch=key == "#0", anchor=anchor)
        tree.tag_configure("app", foreground="#174f87")
        tree.tag_configure("child", foreground="#343434")
        self.rows = {}
        for title, members in roster.groups.items():
            parent = tree.insert("", "end", text=f" {title} ({len(members)})", tags=("app",))
            self.rows[parent] = {k: tree.insert(parent, "end", text=f" {name}", tags=("child",))
                                 for k, name in members.items()}
        first = next(iter(self.rows))
        tree.selection_set(first)
        tree.focus(first)
        tree.focus_set()
        tree.bind("<Return>", self.toggle)
        root.bind("<F5>", self.refresh)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def expand(self, opened):
        for parent in self.rows:
            self.tree.item(parent, open=opened)

    def toggle(self, event):
        item = self.tree.focus()
        if item in self.rows:
            self.tree.item(item, open=not self.tree.item(item, "open"))
        return "break"

    def refresh(self, event=None):
        self.last = self.roster.sample()
        self.count += 1
        for parent, members in self.rows.items():
            total = group([self.last[key] for key in members])
            self.tree.item(parent, values=cells(total))
            for key, child in members.items():
                self.tree.item(child, values=cells(self.last[key]))
        self.schedule()
        return "break"

    def schedule(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.timer = None
        if not self.paused.get():
            self.timer = self.root.after(1000, self.refresh)
        rate = "Paused" if self.paused.get() else "1 s refresh"
        self.info.configure(text=f"Test apps only     {rate}     — Unavailable     Sample {self.count}")

    def close(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.roster.close()
        self.root.destroy()

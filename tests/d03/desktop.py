# SPDX-License-Identifier: MIT
"""D03 sample file manager and per-user application list for the offline guest."""
from concurrent.futures import ThreadPoolExecutor
import sys
import tkinter as tk
from tkinter import ttk

from catalog import Catalog, NATIVE, PACKAGES, Refused


class Desktop:
    packages = PACKAGES
    setup_suffixes = (".msi", ".exe")

    def __init__(self, root, catalog):
        self.root = root
        self.catalog = catalog
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.busy = tk.BooleanVar(value=False)
        self.dialog = None
        root.title("ConcordNT")
        root.geometry("680x422")
        root.minsize(560, 330)
        root.configure(background="white")
        root.option_add("*Font", "{DejaVu Sans} 10")
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.status = tk.StringVar(value="Choose a setup file to review it.")
        taskbar = tk.Frame(root, bg="#edf2f8", pady=6)
        taskbar.pack(side="bottom", fill="x")
        center = tk.Frame(taskbar, bg="#edf2f8")
        center.pack()
        self.start = ttk.Button(center, text="Start", command=self.show_apps)
        self.start.pack(side="left", padx=4)
        self.files = ttk.Button(center, text="Files", command=self.show_files)
        self.files.pack(side="left", padx=4)
        tk.Label(root, textvariable=self.status, relief="groove", anchor="w",
                 padx=14, pady=6, wraplength=530).pack(side="bottom", fill="x")
        pane = tk.Frame(root, bg="white", padx=18, pady=12)
        pane.pack(fill="both", expand=True)
        self.heading = tk.Label(pane, font=("DejaVu Sans", 15), fg="#174980", bg="white")
        self.heading.pack(anchor="w", pady=(0, 8))
        self.filter = tk.StringVar()
        self.search = ttk.Entry(pane, textvariable=self.filter)
        self.filter.trace_add("write", self.refresh)
        self.search.bind("<Return>", self.open)
        self.search.bind("<Down>", lambda _: self.items.focus_set())
        footer = tk.Frame(pane, bg="white")
        footer.pack(side="bottom", fill="x", pady=(10, 0))
        self.open_button = ttk.Button(footer, text="Open", command=self.open)
        self.open_button.pack(side="right")
        self.remove = ttk.Button(footer, text="Uninstall", command=self.uninstall)
        self.items = tk.Listbox(pane, exportselection=False, activestyle="dotbox",
                                borderwidth=1, selectbackground="#1267ad")
        self.items.pack(fill="both", expand=True)
        self.items.bind("<Return>", self.open)
        self.items.bind("<Double-Button-1>", self.double_click)
        self.items.bind("<<ListboxSelect>>", self.actions)
        root.bind("<Escape>", self.escape)
        self.show_files()

    def close(self):
        if not self.busy.get():
            self.worker.shutdown(wait=False)
            self.root.destroy()

    def escape(self, event):
        if self.dialog:
            self.dismiss()
        elif self.apps and not self.busy.get():
            self.show_files()

    def show_files(self):
        if self.busy.get() or self.dialog:
            return
        self.apps = False
        self.heading.configure(text="File Explorer    /    Sample files")
        self.search.pack_forget()
        self.remove.pack_forget()
        self.refresh()
        self.items.focus_set()

    def show_apps(self):
        if self.busy.get() or self.dialog:
            return
        self.apps = True
        self.heading.configure(text="Start    /    Search all apps")
        self.search.pack(before=self.items, fill="x", pady=(0, 8))
        self.remove.pack(side="right", padx=8)
        self.filter.set("")
        self.search.focus_set()

    def refresh(self, *_):
        if self.busy.get():
            return
        self.items.delete(0, "end")
        try:
            if self.apps:
                names = [n for n in self.catalog.applications()
                         if self.filter.get().casefold() in n.casefold()]
            else:
                names = sorted(p.name for p in self.catalog.work.iterdir()
                               if p.suffix.lower() in self.setup_suffixes)
            for name in names:
                self.items.insert("end", name)
            if names:
                self.items.selection_set(0)
                self.items.activate(0)
        except (OSError, ValueError, Refused) as exc:
            self.status.set(str(exc))
        self.actions()

    def selected(self):
        selection = self.items.curselection()
        return self.items.get(selection[0]) if selection else None

    def actions(self, *_):
        selected = self.selected()
        enabled = bool(selected and not self.busy.get() and not self.dialog)
        self.open_button.configure(state="normal" if enabled else "disabled")
        allow = enabled and self.apps and selected != NATIVE
        self.remove.configure(state="normal" if allow else "disabled")

    def double_click(self, event):
        i = self.items.nearest(event.y)
        box = self.items.bbox(i) if i >= 0 else None
        if box and box[1] <= event.y < box[1] + box[3]:
            self.items.selection_clear(0, "end")
            self.items.selection_set(i)
            self.open()
        return "break"

    def open(self, event=None):
        name = self.selected()
        if not name or self.busy.get() or self.dialog:
            return
        if self.apps:
            if name == NATIVE:
                self.popup("Lab information", "This native Linux sample runs in the offline guest.")
            else:
                pkg = next(p for p in self.packages if p.name == name)
                self.begin("Opening " + name, "Closed " + name, self.catalog.launch, pkg)
        else:
            try:
                pkg = self.catalog.supported(name)
            except (OSError, Refused) as exc:
                self.status.set(str(exc))
                return
            self.ask(pkg, True)

    def uninstall(self):
        if self.apps and not self.busy.get() and not self.dialog:
            for pkg in self.packages:
                if pkg.name == self.selected():
                    self.ask(pkg, False)

    def ask(self, pkg, install):
        action = "Install" if install else "Uninstall"
        message = ("Run " + pkg.installer + " for this account? This local sample runs "
                   "with your access to guest files. No administrator rights are requested."
                   if install else "Remove " + pkg.name + " from your apps? "
                   "Your stored data will be kept for reinstallation.")
        result = ("Installed " if install else "Uninstalled ") + pkg.name
        self.popup(action + " " + pkg.name, message, action,
                   lambda: self.begin(action + " in progress", result,
                                      self.catalog.change, pkg, install))

    def popup(self, title, message, action=None, callback=None):
        dialog = self.dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.protocol("WM_DELETE_WINDOW", self.dismiss)
        dialog.bind("<Escape>", lambda _: self.dismiss())
        tk.Label(dialog, text=message, wraplength=360, justify="left",
                 padx=20, pady=18, bg="white").pack(fill="x")
        row = ttk.Frame(dialog, padding=10)
        row.pack(fill="x")
        cancel = ttk.Button(row, text="Cancel" if callback else "Close", command=self.dismiss)
        cancel.pack(side="right")
        cancel.bind("<Return>", lambda _: self.dismiss())
        if callback:
            def accept():
                self.dismiss()
                callback()
            self.accept = ttk.Button(row, text=action, command=accept)
            self.accept.pack(side="right", padx=8)
            self.accept.bind("<Return>", lambda _: accept())
        dialog.grab_set()
        cancel.focus_set()
        self.actions()

    def dismiss(self):
        if not self.dialog:
            return
        self.dialog.destroy()
        self.dialog = None
        self.items.focus_set()
        self.actions()

    def begin(self, progress, result, task, *args):
        self.status.set(progress + "...")
        self.busy.set(True)
        self.actions()
        job = self.worker.submit(task, *args)

        def finish():
            if not job.done():
                self.root.after(100, finish)
                return
            try:
                job.result()
                self.status.set(result)
            except (OSError, ValueError, Refused) as exc:
                self.status.set(str(exc))
            finally:
                self.busy.set(False)
                self.refresh()

        self.root.after(100, finish)


if __name__ == "__main__":
    catalog = Catalog(sys.argv[1])
    window = tk.Tk()
    Desktop(window, catalog)
    window.mainloop()

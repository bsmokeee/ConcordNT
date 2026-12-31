# SPDX-License-Identifier: MIT
"""Local window selection for the private paired desktop."""
import tkinter as tk


class WindowSwitcher(tk.Toplevel):
    def __init__(self, owner, event):
        super().__init__(owner.root)
        self.withdraw()
        self.overrideredirect(True)
        self.title("Switch windows")
        self.owner = owner
        self.origin = owner.root.focus_get()
        self.sticky = bool(event.state & 0x04)
        # Freeze identities, not taskbar positions. No client content is read.
        self.rows = [(pkg, task, task.requests) for pkg, task in owner.switch_order]
        self.cards = []
        owner.dialog = self
        owner.actions()
        pad = round(8 * owner.scale)
        dark = "#24272b"
        self.configure(bg=dark, padx=pad, pady=pad)
        self.caption = tk.Label(self, bg=dark, fg="white", anchor="w",
                                font=("DejaVu Sans", -round(13 * owner.scale)))
        self.caption.grid(row=0, columnspan=len(self.rows), sticky="ew", padx=pad, pady=(0, pad))
        for i, (pkg, task, _) in enumerate(self.rows):
            state = "Hidden" if task.phase == "hidden" else "Open"
            card = tk.Button(self, text=f"{pkg.name}\n{state}", width=17, height=4, takefocus=False,
                             font=("DejaVu Sans", -round(15 * owner.scale)), fg="white",
                             activebackground="#005a9e", activeforeground="white", relief="flat",
                             borderwidth=0, highlightthickness=round(2 * owner.scale),
                             command=lambda index=i: self.finish(index))
            card.grid(row=1, column=i, padx=pad)
            self.cards.append(card)
        self.select(-1 if event.state & 1 else 0)
        self.bindtags((str(self),))
        self.bind("<KeyPress>", self.press)
        self.bind("<KeyRelease>", self.release)
        self.bind("<FocusOut>", lambda _: self.finish(restore=False))
        self.bind("<ButtonPress-1>", self.outside)
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_reqwidth()) // 2
        y = (self.winfo_screenheight() - self.winfo_reqheight()) // 2
        self.geometry(f"+{x}+{y}")
        self.deiconify()
        self.update_idletasks()
        self.grab_set()
        self.focus_force()

    def select(self, index):
        self.index = index % len(self.cards)
        pkg = self.rows[self.index][0]
        self.caption.configure(text=f"{self.index + 1} of {len(self.cards)}    {pkg.name}")
        for i, card in enumerate(self.cards):
            active = i == self.index
            card.configure(bg="#005a9e" if active else "#41464c",
                           highlightbackground="white" if active else "#41464c")

    def press(self, event):
        key = event.keysym
        if key == "Escape":
            self.finish()
        elif key in ("Return", "KP_Enter", "space"):
            self.finish(self.index)
        elif key in ("Tab", "ISO_Left_Tab", "Left", "Right", "Up", "Down"):
            backwards = key in ("Left", "Up", "ISO_Left_Tab") or (key == "Tab" and event.state & 1)
            self.select(self.index + (-1 if backwards else 1))
        return "break"

    def release(self, event):
        if not self.sticky and event.keysym in ("Alt_L", "Alt_R"):
            self.finish(self.index)
        return "break"

    def outside(self, event):
        if not (0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height()):
            self.finish()

    def finish(self, index=None, *, restore=True):
        owner = self.owner
        if owner.dialog is not self:
            return
        owned = self.grab_current() is self and self.focus_get() is self
        if self.grab_current() is self:
            self.grab_release()
        owner.dialog = None
        self.destroy()
        owner.actions()
        if not owned or not restore:
            return
        source = self.origin
        if not source or not source.winfo_exists() or not source.winfo_viewable():
            source = owner.search
        source.focus_force()
        if index is not None:
            pkg, task, requests = self.rows[index]
            if owner.tasks.get(pkg) is task and task.requests == requests:
                owner.request(pkg, task, activate=True, allow_restore=True)

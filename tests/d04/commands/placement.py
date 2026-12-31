# SPDX-License-Identifier: MIT
"""Keyboard geometry preview in the private installed desktop. No client pixels."""
import tkinter as tk


class Placement(tk.Toplevel):
    def __init__(self, owner, pkg, task, mode, rect, commit):
        super().__init__(owner.root)
        self.withdraw()
        self.overrideredirect(True)
        self.title(mode + " " + pkg.name)
        self.owner, self.task, self.commit = owner, task, commit
        self.mode, self.original, self.rect = mode, rect, rect
        self.edges = {}
        self.area = owner.work_area()
        owner.dialog = self
        owner.actions()

        pad = round(10 * owner.scale)
        font = ("DejaVu Sans", -round(13 * owner.scale))
        self.configure(bg="white", padx=pad, pady=pad, highlightthickness=1,
                       highlightbackground="#0078d4")
        tk.Label(self, text=self.title(), bg="white", fg="#153858", anchor="w",
                 font=(*font, "bold")).pack(fill="x")
        _, _, width, height = self.area
        self.ratio = min(0.5, 330 * owner.scale / width, 180 * owner.scale / height)
        self.view = tk.Canvas(self, width=round(width * self.ratio), height=round(height * self.ratio),
                              highlightthickness=0, bg="#e1eaf2")
        self.view.pack(pady=pad)
        self.box = self.view.create_rectangle(0, 0, 0, 0, outline="#003366", fill="#a0cfee", width=2)
        self.reading = tk.Label(self, bg="white", fg="#161616", font=font)
        self.reading.pack()
        tk.Label(self, text="Arrows adjust    Ctrl for 1 px    Enter applies    Esc cancels",
                 bg="white", fg="#454545", font=font).pack(pady=(pad, 0))
        self.draw()
        self.bindtags((str(self),))
        self.bind("<KeyPress>", self.press)
        self.bind("<FocusOut>", lambda _: self.finish(restore=False))
        self.update_idletasks()
        self.geometry(f"+{(width - self.winfo_reqwidth()) // 2}+{(height - self.winfo_reqheight()) // 2}")
        self.deiconify()
        self.update_idletasks()
        self.grab_set()
        self.focus_force()

    def draw(self):
        x, y, w, h = self.rect
        self.view.coords(self.box, *(n * self.ratio for n in (x, y, x + w, y + h)))
        self.reading.configure(text=f"Position  {x}, {y}      Size  {w} × {h} px")

    def press(self, event):
        key = event.keysym
        if key == "Escape":
            self.finish()
            return "break"
        if event.state & ~(0x02 | 0x04 | 0x10):
            return "break"
        if key in ("Return", "KP_Enter"):
            self.finish(apply=True)
        elif key in ("Left", "Right", "Up", "Down"):
            step = 1 if event.state & 4 else 8
            axis = int(key in ("Up", "Down"))
            delta = -step if key in ("Left", "Up") else step
            rect = list(self.rect)
            limit = self.area[axis + 2]
            start, length = rect[axis], rect[axis + 2]
            if self.mode == "Move":
                rect[axis] = min(limit - length, max(0, start + delta))
            else:
                # The first arrow per axis picks the edge. Reverse to shrink.
                minimum = min(self.original[axis + 2], (200, 120)[axis])
                if self.edges.setdefault(axis, delta < 0):
                    pos = min(start + length - minimum, max(0, start + delta))
                    rect[axis], rect[axis + 2] = pos, length + start - pos
                else:
                    rect[axis + 2] = min(limit - start, max(minimum, length + delta))
            self.rect = tuple(rect)
            self.draw()
        return "break"

    def finish(self, *, apply=False, restore=True):
        if self.owner.dialog is not self:
            return
        grabbed = self.grab_current() is self
        owned = grabbed and self.focus_get() is self
        if grabbed:
            self.grab_release()
        self.owner.dialog = None
        self.destroy()
        self.owner.actions()
        if owned and restore:
            self.task.button.focus_force()
            if apply and self.rect != self.original and self.area == self.owner.work_area():
                self.owner.root.after_idle(self.commit, self.rect)

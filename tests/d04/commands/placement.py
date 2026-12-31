# SPDX-License-Identifier: MIT
"""Geometry preview in the private installed desktop. No client pixels."""
import tkinter as tk
from tkinter import ttk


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
        self.drag = None
        self.handles = {}
        if mode == "Size":
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    if i or j:
                        self.handles[i, j] = self.view.create_rectangle(
                            0, 0, 0, 0, fill="white", outline="#003366", width=2)
        self.view.bind("<ButtonPress-1>", self.begin_drag)
        self.view.bind("<B1-Motion>", self.drag_to)
        self.view.bind("<ButtonRelease-1>", self.end_drag)
        self.view.bind("<Motion>", self.hover)
        self.reading = tk.Label(self, bg="white", fg="#161616", font=font)
        self.reading.pack()
        tk.Label(self, text="Arrows adjust    Ctrl for 1 px    Enter applies    Esc cancels",
                 bg="white", fg="#454545", font=font).pack(pady=(pad, 0))
        controls = tk.Frame(self, bg="white")
        controls.pack(fill="x", pady=(pad, 0))
        hint = "Drag the window" if mode == "Move" else "Drag a handle"
        tk.Label(controls, text=hint, bg="white", fg="#153858", font=font).pack(side="left")
        self.cancel = ttk.Button(controls, text="Cancel", width=8, takefocus=False,
                                 command=self.finish)
        self.apply = ttk.Button(controls, text="Apply", width=8, takefocus=False,
                                command=lambda: self.finish(apply=True))
        self.cancel.pack(side="right")
        self.apply.pack(side="right", padx=pad)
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

        radius = round(4 * self.owner.scale)
        for (i, j), handle in self.handles.items():
            # Keep the whole handle inside the diagram even at a screen edge.
            dx = (x + (i + 1) * w / 2) * self.ratio
            dy = (y + (j + 1) * h / 2) * self.ratio
            cx = max(radius + 1, min(dx, self.area[2] * self.ratio - radius - 1))
            cy = max(radius + 1, min(dy, self.area[3] * self.ratio - radius - 1))
            self.view.coords(handle, cx - radius, cy - radius, cx + radius, cy + radius)

    def hit(self, event):
        for edges, item in self.handles.items() or [((0, 0), self.box)]:
            left, top, right, bottom = self.view.coords(item)
            if left <= event.x <= right and top <= event.y <= bottom:
                return edges
        return None

    def hover(self, event):
        hit = self.hit(event)
        cursors = {(0, 0): "fleur", (-1, -1): "top_left_corner", (1, -1): "top_right_corner",
                   (-1, 1): "bottom_left_corner", (1, 1): "bottom_right_corner"}
        cursor = ""
        if hit is not None:
            cursor = cursors.get(hit, "sb_h_double_arrow" if hit[0] else "sb_v_double_arrow")
        self.view.configure(cursor=cursor)

    def begin_drag(self, event):
        hit = self.hit(event)
        if hit is not None and self.grab_current() is self and self.focus_get() is self:
            self.drag = event.x, event.y, hit, self.rect

    def drag_to(self, event):
        if self.drag is None:
            return
        x, y, edges, original = self.drag
        # Always measure from the press. A trip past an edge and back must
        # neither accumulate rounding error nor lose the original offset.
        rect = list(original)
        for axis, offset in enumerate((event.x - x, event.y - y)):
            if self.mode == "Move" or edges[axis]:
                self.adjust(rect, axis, round(offset / self.ratio), edges[axis] < 0)
        self.rect = tuple(rect)
        self.draw()

    def end_drag(self, event):
        self.drag_to(event)
        self.drag = None
        self.hover(event)

    def adjust(self, rect, axis, delta, near):
        limit = self.area[axis + 2]
        start, length = rect[axis], rect[axis + 2]
        if self.mode == "Move":
            rect[axis] = min(limit - length, max(0, start + delta))
        else:
            minimum = min(self.original[axis + 2], (200, 120)[axis])
            if near:
                pos = min(start + length - minimum, max(0, start + delta))
                rect[axis], rect[axis + 2] = pos, length + start - pos
            else:
                rect[axis + 2] = min(limit - start, max(minimum, length + delta))

    def press(self, event):
        key = event.keysym
        if key == "Escape":
            self.finish()
            return "break"
        if self.drag is not None or event.state & ~(0x02 | 0x04 | 0x10):
            return "break"
        if key in ("Return", "KP_Enter"):
            self.finish(apply=True)
        elif key in ("Left", "Right", "Up", "Down"):
            step = 1 if event.state & 4 else 8
            axis = int(key in ("Up", "Down"))
            delta = -step if key in ("Left", "Up") else step
            rect = list(self.rect)
            # The first arrow per axis picks the edge. Reverse to shrink.
            self.adjust(rect, axis, delta, self.edges.setdefault(axis, delta < 0))
            self.rect = tuple(rect)
            self.draw()
        return "break"

    def finish(self, *, apply=False, restore=True):
        if self.owner.dialog is not self or (apply and self.drag is not None):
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

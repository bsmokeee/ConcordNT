# SPDX-License-Identifier: MIT
"""Session-only notifications and simulated sound controls for the paired desktop."""
import tkinter as tk
from tkinter import ttk


class Notices:
    def __init__(self, owner):
        self.owner = owner
        self.messages = []
        self.quiet = tk.BooleanVar(value=False)
        # These two examples live only in this guest's desktop session.
        self.output = 0
        self.levels = [tk.IntVar(value=54), tk.IntVar(value=54)]
        self.muted = [tk.BooleanVar(value=False) for _ in self.levels]
        self.timeout = None
        self.banner = tk.Label(owner.heading.master, bg="#005a9e", fg="white",
                               font=("DejaVu Sans", -round(13 * owner.scale)), padx=8)
        # Draw a small speech bubble. A second square marks new notices.
        side = round(12 * owner.scale)
        self.image = tk.PhotoImage(width=side, height=side)
        ttk.Style(owner.root).configure("Notice.Bar.TButton", padding=0)
        self.button = ttk.Button(owner.bar.master, text="Notifications", image=self.image,
                                 style="Notice.Bar.TButton", width=0, command=self.open)
        self.button.bind("<Return>", lambda _: self.button.invoke())
        self.indicate(False)

    def layout(self, *_):
        owner = self.owner
        edge = owner.desktop_button
        width = round(20 * owner.scale)
        if edge.winfo_x() - owner.bar.winfo_x() - owner.bar.winfo_width() >= width + 2:
            self.button.place(in_=edge, anchor="ne", x=-2, width=width,
                              relheight=1, bordermode="ignore")
        else:
            self.button.place_forget()  # Win+A still works in a crowded bar.

    def indicate(self, unread):
        ink = "#17324b"
        n = self.image.width()
        self.image.blank()
        self.image.put(ink, to=(1, 1, n - 1, n - 3))
        self.image.put(ink, to=(3, n - 3, 5, n))
        if unread:
            self.image.put("#edf2f8", to=(n // 2, n // 2, n, n))
            self.image.put("#005a9e", to=(n // 2 + 1, n // 2 + 1, n, n))

    def hide(self):
        if self.timeout is not None:
            self.owner.root.after_cancel(self.timeout)
            self.timeout = None
        self.banner.place_forget()

    def ready(self, pkg):
        self.hide()
        self.messages = [pkg.name + " is ready.", *self.messages[:4]]
        self.indicate(True)
        if not self.quiet.get() and not self.owner.dialog:
            self.banner.configure(text=self.messages[0])
            self.banner.place(relx=1, anchor="ne")
            self.timeout = self.owner.root.after(5000, self.hide)

    def open(self, event=None):
        if self.owner.switch_ready() and (not event or not event.state & ~(0x40 | 0x02 | 0x10)):
            self.hide()
            Center(self)
        return "break"


class Flyout(tk.Toplevel):
    """Local taskbar panels share focus, placement and dismissal."""

    def __init__(self, owner):
        super().__init__(owner.root)
        self.withdraw()
        self.overrideredirect(True)
        self.owner = owner
        self.origin = owner.root.focus_get()
        owner.dialog = self
        owner.actions()

    def show(self, initial):
        owner = self.owner
        self.bind("<Escape>", self.finish)
        self.bind("<ButtonPress-1>", self.outside)
        self.update_idletasks()
        x = owner.root.winfo_rootx() + owner.root.winfo_width() - self.winfo_reqwidth()
        y = owner.bar.master.winfo_rooty() - self.winfo_reqheight()
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.deiconify()
        self.update_idletasks()
        self.grab_set()
        initial.focus_force()

    def outside(self, event):
        x, y = event.x_root - self.winfo_rootx(), event.y_root - self.winfo_rooty()
        if not (0 <= x < self.winfo_width() and 0 <= y < self.winfo_height()):
            self.finish()

    def finish(self, event=None):
        owner = self.owner
        if owner.dialog is not self:
            return
        owned = self.grab_current() is self
        if owned:
            self.grab_release()
        owner.dialog = None
        self.destroy()
        owner.actions()
        if owned:
            origin = self.origin
            if not origin or not origin.winfo_exists() or not origin.winfo_viewable():
                origin = owner.start
            origin.focus_force()
        return "break"


class SoundButton(ttk.Button):
    """Use only the space left of the clock after the other controls fit."""

    def __init__(self, owner):
        self.owner = owner
        self.mark = tk.PhotoImage(width=round(14 * owner.scale), height=round(14 * owner.scale))
        super().__init__(owner.bar.master, text="Sound", image=self.mark,
                         style="Notice.Bar.TButton", width=0, command=self.open)
        self.indicate(False)
        self.bind("<Return>", self.open)
        clock = owner.clock.button
        self.lower(clock)
        owner.bar.bind("<Configure>", self.layout, add=True)
        for key in ("<Map>", "<Unmap>", "<Configure>"):
            clock.bind(key, self.layout, add=True)

    def indicate(self, muted):
        # Original speaker cone with two waves or a cross.
        self.mark.blank()
        size = self.mark.width()
        for y in range(size):
            for x in range(size):
                u, v = 14 * x // size, 14 * y // size
                d = abs(v - 7)
                cone = (u < 3 and d <= 2) or (3 <= u <= 6 and d < u)
                if muted:
                    mark = 9 <= u <= 13 and d == abs(u - 11)
                else:
                    mark = (u == 9 and d <= 2) or (u == 12 and d <= 4)
                if cone or mark:
                    self.mark.put("#17324b", to=(x, y))

    def layout(self, *_):
        group, clock = self.owner.bar, self.owner.clock.button
        width = round(24 * self.owner.scale)
        gap = clock.winfo_x() - group.winfo_x() - group.winfo_width()
        if clock.winfo_viewable() and gap >= width + 4:
            self.place(in_=clock, anchor="ne", x=-2, width=width, relheight=1, bordermode="ignore")
        else:
            self.place_forget()

    def open(self, event=None):
        if self.instate(["!disabled"]) and self.winfo_viewable() and self.owner.switch_ready():
            SoundFlyout(self.owner)
        return "break"


class SoundFlyout(Flyout):
    def __init__(self, owner):
        super().__init__(owner)
        self.title("Sound")
        pad = round(12 * owner.scale)
        self.configure(bg="#24272b", padx=pad, pady=pad)
        self.sound = SoundPreview(self, owner.notices)
        self.sound.pack(fill="x")
        self.close = ttk.Button(self, text="Close", command=self.finish)
        self.close.pack(fill="x", pady=(pad, 0))
        self.close.bind("<Return>", self.finish)
        self.show(self.sound.level)


class SoundPreview(tk.Frame):
    """Choose a simulated output without opening any audio endpoint."""

    def __init__(self, parent, notices):
        super().__init__(parent, bg="#24272b")
        self.notices = notices
        font = ("DejaVu Sans", -round(14 * notices.owner.scale))
        self.title = tk.Label(self, text="Sound output (simulated)", anchor="w",
                              font=font, bg=self["bg"], fg="white")
        self.title.pack(fill="x")
        self.outputs = tk.Listbox(self, height=2, exportselection=False, selectmode="browse",
                                  bg="#373b41", fg="white", font=font, highlightcolor="white",
                                  selectbackground="#005a9e", selectforeground="white",
                                  activestyle="underline", takefocus=True)
        self.outputs.insert("end", "Speakers", "Headphones")
        self.outputs.selection_set(notices.output)
        self.outputs.activate(notices.output)
        self.outputs.pack(fill="x")
        self.level = tk.Scale(self, from_=0, to=100, orient="horizontal",
                              variable=notices.levels[notices.output], takefocus=True,
                              font=font, bg=self["bg"], fg="white", highlightcolor="white",
                              troughcolor="#707880", activebackground="#005a9e")
        self.level.pack(fill="x")
        self.mute = ttk.Checkbutton(self, text="Mute output", variable=notices.muted[notices.output],
                                    command=self.label_volume)
        self.mute.pack(fill="x")
        self.mute.bind("<Return>", self.toggle_mute)
        self.label_volume()
        self.outputs.bind("<<ListboxSelect>>", self.select_output)

    def toggle_mute(self, event):
        self.mute.invoke()
        return "break"

    def label_volume(self):
        muted = self.notices.muted[self.notices.output].get()
        self.level.configure(label="Volume (muted)" if muted else "Volume")
        self.notices.owner.sound.indicate(muted)

    def select_output(self, event):
        selection = self.outputs.curselection()
        if not selection:
            self.outputs.selection_set(self.notices.output)
            return
        self.notices.output, = selection
        self.level.configure(variable=self.notices.levels[self.notices.output])
        self.mute.configure(variable=self.notices.muted[self.notices.output])
        self.label_volume()


class Center(Flyout):
    def __init__(self, notices):
        owner = notices.owner
        super().__init__(owner)
        self.notices = notices
        pad = round(12 * owner.scale)
        dark = "#24272b"
        self.configure(bg=dark, padx=pad, pady=pad)
        tk.Label(self, text="Action center", bg=dark, fg="white", anchor="w",
                 font=("DejaVu Sans", -round(18 * owner.scale))).pack(fill="x")
        self.history = tk.Listbox(self, width=28, height=5, exportselection=False,
                                  bg="#373b41", fg="white", disabledforeground="white",
                                  selectbackground="#005a9e", selectforeground="white",
                                  highlightcolor="white", activestyle="underline",
                                  font=("DejaVu Sans", -round(14 * owner.scale)))
        self.history.pack(fill="x", pady=pad)
        self.history.bind("<Delete>", self.dismiss_one)
        self.quiet = ttk.Checkbutton(self, text="Quiet hours", variable=notices.quiet)
        self.dismiss = ttk.Button(self, text="Dismiss selected", command=self.dismiss_one)
        self.clear = ttk.Button(self, text="Clear all", command=self.clear_all)
        self.sound = SoundPreview(self, notices)
        self.close = ttk.Button(self, text="Close", command=self.finish)
        for control in (self.quiet, self.dismiss, self.clear, self.close):
            control.pack(fill="x", pady=3)
            control.bind("<Return>", lambda event: event.widget.invoke())
        self.sound.pack(fill="x", before=self.close, pady=3)
        self.refresh()
        self.bind("<Mod4-a>", self.finish)
        self.show(self.quiet)
        notices.indicate(False)

    def refresh(self, index=0):
        rows = self.history
        rows.configure(state="normal")
        rows.delete(0, "end")
        messages = self.notices.messages
        if messages:
            rows.insert("end", *messages)
            index = min(index, len(messages) - 1)
            rows.selection_set(index)
            rows.activate(index)
            rows.selection_anchor(index)
        else:
            rows.insert("end", "No new notifications")
            rows.configure(state="disabled")
        for control in (self.dismiss, self.clear):
            control.configure(state="normal" if messages else "disabled")

    def dismiss_one(self, event=None):
        # Two launches can have identical text. Remove the selected occurrence.
        selection = self.history.curselection()
        if self.notices.messages and selection:
            index = selection[0]
            del self.notices.messages[index]
            self.refresh(index)
            target = self.history if self.notices.messages else self.quiet
            target.focus_set()
        return "break"

    def clear_all(self):
        self.notices.messages.clear()
        self.refresh()
        self.quiet.focus_set()

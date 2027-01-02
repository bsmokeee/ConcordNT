# SPDX-License-Identifier: MIT
"""Read-only calendar for the private installed desktop."""
from calendar import monthrange
from datetime import date, datetime
import tkinter as tk
from tkinter import ttk

from notices import Flyout


SHORTCUT = "<Mod4-Mod1-d>"


class Clock:
    def __init__(self, owner):
        self.owner = owner
        ttk.Style(owner.root).configure("Clock.Bar.TButton", padding=0)
        self.button = ttk.Button(owner.bar.master, style="Clock.Bar.TButton", width=6,
                                 command=self.open)
        self.button.bind("<Return>", lambda _: self.button.invoke())
        notice = owner.notices.button
        self.button.lower(notice)
        owner.bar.bind("<Configure>", self.layout, add=True)
        for key in ("<Map>", "<Unmap>", "<Configure>"):
            notice.bind(key, self.layout, add=True)
        self.tick()

    def tick(self):
        now = datetime.now()
        self.button.configure(text=now.strftime("%H:%M\n%d/%m"))
        panel = self.owner.dialog
        if isinstance(panel, CalendarPanel):
            panel.update_time(now)
        delay = (60 - now.second) * 1000 - now.microsecond // 1000
        self.owner.root.after(delay, self.tick)

    def layout(self, *_):
        group, notice = self.owner.bar, self.owner.notices.button
        # The notification button can unmap during shell destruction.
        if not group.winfo_exists():
            return
        gap = notice.winfo_x() - group.winfo_x() - group.winfo_width()
        if notice.winfo_viewable() and gap >= self.button.winfo_reqwidth() + 2:
            self.button.place(in_=notice, anchor="ne", x=-2, relheight=1, bordermode="ignore")
        else:
            self.button.place_forget()

    def open(self, event=None):
        if self.owner.switch_ready() and (not event or not event.state & ~(0x48 | 0x02 | 0x10)):
            CalendarPanel(self.owner)
        return "break"


class CalendarPanel(Flyout):
    def __init__(self, owner):
        super().__init__(owner)
        self.title("Calendar")
        pad = round(10 * owner.scale)
        dark = "#24272b"
        face = ("DejaVu Sans", -round(14 * owner.scale))
        self.configure(bg=dark, padx=pad, pady=pad)
        self.time = tk.Label(self, bg=dark, fg="white", anchor="w", font=face)
        self.time.grid(row=0, columnspan=6, sticky="ew")
        self.close = ttk.Button(self, text="Close", width=6, command=self.finish)
        self.close.grid(row=0, column=6)
        self.date_label = tk.Label(self, bg=dark, fg="white", anchor="w", font=face)
        self.date_label.grid(row=1, columnspan=7, sticky="ew", pady=pad)
        self.back = ttk.Button(self, text="Previous", command=lambda: self.month(-1))
        self.today = ttk.Button(self, text="Today", command=lambda: self.select(date.today()))
        self.next = ttk.Button(self, text="Next", command=lambda: self.month(1))
        for start, span, button in ((0, 2, self.back), (2, 3, self.today), (5, 2, self.next)):
            button.grid(row=2, column=start, columnspan=span, sticky="ew")
        for button in (self.close, self.back, self.today, self.next):
            button.bind("<Return>", lambda event: event.widget.invoke())
        for col, text in enumerate(("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")):
            tk.Label(self, text=text, bg=dark, fg="#b9d9f3", font=face).grid(row=3, column=col, pady=pad)
        self.days = []
        for i in range(42):
            cell = tk.Button(self, font=face, width=3, bg=dark, fg="white", relief="flat",
                             highlightbackground=dark, highlightcolor="white", highlightthickness=2,
                             command=lambda n=i: self.select(self.dates[n]))
            cell.grid(row=4 + i // 7, column=i % 7, sticky="nsew")
            self.days.append(cell)
        for key, step in (("Left", -1), ("Right", 1), ("Up", -7), ("Down", 7)):
            self.bind("<" + key + ">", lambda _, n=step: self.move(n))
        self.bind("<Prior>", lambda _: self.month(-1))
        self.bind("<Next>", lambda _: self.month(1))
        self.bind("<Home>", lambda _: self.select(date.today()))
        self.bind(SHORTCUT, self.finish)
        now = datetime.now()
        self.update_time(now)
        self.select(now.date(), focus=False)
        self.show(self.active)

    def update_time(self, now):
        self.time.configure(text=now.strftime("%H:%M   %a %d %b %Y"))

    def select(self, value, *, focus=True):
        self.selected = value
        self.date_label.configure(text=value.strftime("%A, %d %B %Y"))
        offset, count = monthrange(value.year, value.month)
        self.dates = [None] * 42
        for day in range(1, count + 1):
            self.dates[offset + day - 1] = value.replace(day=day)
        for cell, current in zip(self.days, self.dates):
            chosen = current == value
            cell.configure(text=current.day if current else "", state="normal" if current else "disabled",
                           takefocus=chosen, bg="#005a9e" if chosen else "#24272b")
        self.active = self.days[offset + value.day - 1]
        if focus:
            self.active.focus_set()
        return "break"

    def move(self, days):
        ordinal = self.selected.toordinal() + days
        if 1 <= ordinal <= date.max.toordinal():
            self.select(date.fromordinal(ordinal))
        return "break"

    def month(self, step):
        year, month = divmod(self.selected.year * 12 + self.selected.month - 1 + step, 12)
        if 1 <= year <= 9999:
            day = min(self.selected.day, monthrange(year, month + 1)[1])
            self.select(date(year, month + 1, day))
        return "break"

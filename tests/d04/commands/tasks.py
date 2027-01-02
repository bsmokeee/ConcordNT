# SPDX-License-Identifier: MIT
"""Two simultaneous installed applications in the private D04 guest."""
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from dataclasses import dataclass
from pathlib import Path
import secrets
import stat
import subprocess
import tkinter as tk
from tkinter import ttk

from catalog import ORBIT, SPROUT, Refused
from commands import INSTALLED_UNAVAILABLE, CommandDesktop, InstalledSearch, installed_name, unavailable_tool
from native import PEBBLE
from placement import Placement
from switcher import WindowSwitcher


TASK_LIMIT = 2
NO_SELECTION = "Choose an installed app for this lab."
SWITCHING = ("revealing", "activating")
NUMBER_KEYS = tuple(f"<Mod4-KeyPress-{digit}>" for digit in "1234567890")
MINIMIZE_KEYS = ("<Mod4-m>", "<Mod4-M>")
STATUS_KEYS = ("<Mod4-b>", "<Mod4-B>")
VIEW_KEYS = ("<Mod4-Tab>", "<Mod4-ISO_Left_Tab>")
TOOL_KEYS = ("<Mod4-i>", "<Mod4-I>", "<Control-Shift-Escape>")


def bind_run_edits(panel):
    """Keep at most 32 text changes in this Open field, separate from Run history."""
    field, value = panel.entry, panel.value
    field.configure(exportselection=False)
    edits = []
    pending = None
    index = -1

    def record():
        nonlocal index, pending
        pending = None
        text = value.get()
        if len(text) > 512:
            edits.clear()
            index = -1
        elif index < 0 or text != edits[index]:
            del edits[index + 1:]
            edits.append(text)
            del edits[:-33]
            index = len(edits) - 1

    def flush(_=None):
        if pending is not None:
            field.after_cancel(pending)
            record()

    def changed(*_):
        nonlocal pending
        # Replacing a selection can write twice during one Tk key event.
        if pending is None:
            pending = field.after_idle(record)

    def edit(event):
        nonlocal index
        if (event.state & ~0x12 != 0x04 or panel.modal or panel.child or
                panel.owner.dialog is not panel.root or panel.entry is not field or
                field.grab_current() is not panel.run or field.focus_get() is not field or
                not field.instate(("!disabled", "!readonly"))):
            return "break"
        flush()
        key = event.keysym.lower()
        if key == "a":
            field.selection_range(0, "end")
            field.icursor("end")
        else:
            target = index + (-1 if key == "z" else 1)
            if 0 <= target < len(edits):
                index = target
                value.set(edits[index])
                field.selection_clear()
                field.icursor("end")
                field.xview_moveto(1.0)
        return "break"

    def discard(_):
        value.trace_remove("write", trace)
        if pending is not None:
            field.after_cancel(pending)
        edits.clear()

    record()
    trace = value.trace_add("write", changed)
    field.bind("<Destroy>", discard, add=True)
    field.bind("<KeyPress>", flush, add=True)
    for letter in "aAzZyY":
        field.bind(f"<Control-{letter}>", edit)


@dataclass(eq=False)
class Task:
    channel: Path
    history: str | None
    from_pin: bool
    phase: str = "ready"
    keyboard_return: ttk.Button | None = None
    hidden_for: "Task | None" = None
    button: ttk.Button | None = None
    stop: ttk.Button | None = None
    mark: tk.Frame | None = None
    requests: int = 0
    unsnapped: tuple[int, tuple[int, int, int, int]] | None = None
    editor_window: int | None = None
    editor_close: bool = False


class PairDesktop(CommandDesktop):
    def __init__(self, root, catalog, *, scale=1):
        self.tasks = {}
        self.posted_menu = None
        self.switch_order = []
        self.last_switch = None
        self.hint_task = None
        self.hint_anchor = None
        self.desktop_hidden = set()
        self.minimized = set()
        self.desktop_button = None
        self.view_button = None
        self.search_button = None
        self.notices = None
        self.clock = None
        self.status_origin = None
        self.home_origin = None
        self.start_return = None
        self.ready_names = []
        self.start_pins = []
        self.recent_button = None
        self.contrast_restore = None
        self.home_title = None
        self.home_button = None
        self.return_home = False
        super().__init__(root, catalog, scale=scale)
        self.launchers = ThreadPoolExecutor(max_workers=TASK_LIMIT)

    def enable_home(self):
        from dispatch import guest
        from home import HOME_PROVIDER, NAME, HomeShell
        from calendar_panel import Clock, SHORTCUT
        from notices import MoreButton, Notices, SoundButton

        # Keep installed-app resolution and consent. The Home layer adds
        # only its fixed aliases, search result and button before Shell.
        class InstalledHome(InstalledSearch, HomeShell):
            def __init__(self, owner, direct):
                super().__init__(owner, direct)
                self.bind_enter(self.search)
                # Swallow shell shortcuts before Tk can type through a modal grab.
                for field in (self.search, self.results):
                    field.bind("<Mod4-x>", "break")
                    field.bind("<Mod4-d>", "break")
                    field.bind("<Mod4-a>", "break")
                    field.bind(SHORTCUT, "break")
                    for key in NUMBER_KEYS + MINIMIZE_KEYS + STATUS_KEYS + VIEW_KEYS + TOOL_KEYS:
                        field.bind(key, "break")

            def open_run(self):
                if self.run:
                    return
                super().open_run()
                if self.run:
                    bind_run_edits(self)
                    self.bind_enter(self.entry)
                    self.entry.bind("<Mod4-x>", "break")
                    self.entry.bind("<Mod4-d>", "break")
                    self.entry.bind("<Mod4-a>", "break")
                    self.entry.bind(SHORTCUT, "break")
                    for key in NUMBER_KEYS + MINIMIZE_KEYS + STATUS_KEYS + VIEW_KEYS + TOOL_KEYS:
                        self.entry.bind(key, "break")

            def search_selection(self):
                return self.query.get(), self.results.get(0, "end"), self.results.curselection()

            def resolve(self, text):
                # Both installers use Local AppData. Match the entire alias
                # without expanding environment variables or opening a path.
                value = installed_name(text)
                if value.isascii():
                    for pkg in (SPROUT, ORBIT):
                        name = pkg.name + ".exe"
                        if (value.lower() == ("%localappdata%\\" + name.lower()) and
                                self.by_name.get(pkg.name) == pkg and self.programs[pkg.name] == name):
                            return super().resolve(name)
                return super().resolve(text)

            def bind_enter(self, field):
                for key in ("<Return>", "<KP_Enter>"):
                    field.bind(key, self.enter_command)

            def enter_command(self, event):
                field = self.entry if self.run else self.search
                if (event.state & ~(0x02 | 0x10) or self.child or self.modal or
                        self.owner.dialog is not self.root or event.widget is not field or
                        self.root.focus_get() is not field or
                        self.root.grab_current() is not (self.run or self.root)):
                    return "break"
                if self.run:
                    self.ok.invoke()
                    return "break"
                text, rows, selected = self.search_selection()
                # Only complete a plain name prefix on one highlighted installed
                # result. Keep file names, arguments and Home on the exact path.
                prefix = text.strip(" ")
                if (prefix.isascii() and prefix.isalnum() and len(rows) == 1 and
                        selected == (0,) and rows[0] in self.by_name and
                        rows[0].lower().startswith(prefix.lower())):
                    text = rows[0]
                self.review(text)
                return "break"

            def start(self, title, value):
                if (not self.modal or self.child or self.owner.busy.get() or
                        self.owner.dialog is not self.root or self.accept.master is not self.modal or
                        self.root.grab_current() is not self.modal or
                        self.modal.master is not (self.run or self.root)):
                    return
                changed = (self.value.get() != value if self.run else
                           self.search_selection() != self.launch_selection)
                if changed or self.by_name[title] in self.owner.tasks:
                    source = "Run" if self.run else "Search"
                    self.dismiss()
                    self.error(f"The window or selection changed. Check {source} again.")
                    return
                super().start(title, value)

            def review(self, value):
                owner = self.owner
                if self.modal or self.child or owner.dialog is not self.root:
                    return
                if not self.run:
                    self.launch_selection = self.search_selection()
                if not owner.tasks:
                    return super().review(value)
                try:
                    title = self.resolve(value)
                except ValueError:
                    # Home has its own aliases outside the installed catalog.
                    return super().review(value)
                pkg = self.by_name[title]
                task = owner.tasks.get(pkg)
                if not task:
                    return super().review(value)
                run = self.run
                source = "Run" if run else "Search"
                phase, requests = task.phase, task.requests
                if phase not in ("shown", "hidden"):
                    self.error(f"The window is changing. Try {source} again.")
                    return

                def selection():
                    if run:
                        return self.value.get()
                    return self.search_selection()

                original = value if run else selection()
                action = "Restore and switch" if phase == "hidden" else "Switch"
                modal = self.popup("Switch to a running app", self.entry if run else self.search)

                def switch():
                    if (self.modal is not modal or owner.dialog is not self.root or
                            self.root.grab_current() is not modal or self.child or self.run is not run):
                        return
                    self.dismiss()
                    try:
                        if (self.resolve(value) != title or selection() != original or
                                owner.tasks.get(pkg) is not task or
                                (task.phase, task.requests) != (phase, requests)):
                            raise ValueError(f"The window or selection changed. Check {source} again.")
                    except ValueError as exc:
                        self.error(str(exc))
                        return
                    if run:
                        self.close_run()
                    # A direct Win+R closes its parent too. Nested Run leaves Search open.
                    if owner.dialog is self.root:
                        self.close()
                    owner.request(pkg, task, activate=True, allow_restore=True)

                self.label = tk.StringVar(value=f"{action} to {title}?\n{self.programs[title]}")
                tk.Label(modal, textvariable=self.label, justify="left", bg="white",
                         padx=self.px(18), pady=self.px(15)).pack(fill="x")
                self.decline = ttk.Button(modal, text="Cancel", command=self.dismiss)
                self.decline.pack(side="right", padx=self.px(10), pady=self.px(10))
                self.accept = ttk.Button(modal, text=action, command=switch)
                self.accept.pack(side="right")
                self.decline.focus_set()

            def window(self, parent, title):
                window = super().window(parent, title)
                # Ctrl+Escape must not fall through to a dialog's Escape.
                window.bind("<Control-Escape>", "break")
                window.bind("<Mod1-Tab>", "break")
                window.bind("<Mod1-ISO_Left_Tab>", "break")
                for key in VIEW_KEYS:
                    window.bind(key, "break")
                return window

        self.panel_type = InstalledHome

        def launch():
            try:
                code = subprocess.run([HOME_PROVIDER], stdin=subprocess.DEVNULL).returncode
            except OSError as error:
                raise Refused("The folder service is unavailable.") from error
            if code == 3:
                raise Refused("Concord Explorer is not the selected folder handler.")
            if code:
                raise Refused("Cannot open Home. Check the Explorer installation.")

        def home_key(_):
            if not self.dialog and not self.busy.get():
                guest()
                self.home_origin = self.root.focus_get() or self.search
                self.return_home = self.apps and self.selected() == self.home_title
                self.begin("Opening Home", "Concord Explorer closed", launch)
            return "break"

        self.home_title = NAME
        self.open_home = home_key
        self.home_button = self.button(NAME, lambda: home_key(None))
        self.footer_choice = self.footer_press = None
        self.open_button.configure(command=self.footer_open)
        self.open_button.bind("<ButtonPress-1>", self.footer_down)
        self.open_button.bind("<ButtonRelease-1>", self.footer_up)
        for key in ("<Return>", "<KP_Enter>", "<space>"):
            self.open_button.bind(key, self.footer_key)
        self.update_footer()
        self.home_button.pack(before=self.files)
        # Tab follows sibling stacking order, independently of pack order.
        self.home_button.tkraise(self.start)
        # Keep the black two-pixel ring distinct from Clam's dotted inset
        # without changing layout, the label or the transparent emblem.
        edge = [("focus", "!disabled", "#000000")]
        ttk.Style(self.root).map("Bar.TButton", bordercolor=edge, lightcolor=edge, darkcolor=edge,
                                 focuscolor=[("focus", "!disabled", "#356e96")])
        for button in (self.start, self.home_button, self.files, *self.pins.values()):
            button.configure(style="Bar.TButton")
        for key in ("<Return>", "<KP_Enter>"):
            self.items.bind(key, self.open_row)
            self.search.bind(key, self.filter_key)
        self.search.bind("<Down>", self.filter_key)
        button = self.contrast_button = ttk.Button(
            self.items.master, text="High contrast   Ctrl+Alt+H", style="Bar.TButton",
            command=self.preview_contrast)
        button.place(relx=1, anchor="ne")
        button.lower(self.items)  # Shift+Tab from either list, without changing the bar exits.
        recent = self.recent_button = ttk.Button(self.items.master, text="Recent apps", width=0, style="Bar.TButton")
        pinned = self.pinned_button = ttk.Button(self.items.master, text="Pinned", width=0, style="Bar.TButton")
        recent.lower(button)
        pinned.lower(recent)
        for control in (recent, pinned):
            control.configure(command=lambda w=control: self.show_names(w))
            for key in ("<Return>", "<KP_Enter>", "<space>"):
                control.bind(key, lambda e: self.show_names(e.widget, e))
        self.update_names()
        for key in ("<Return>", "<KP_Enter>", "<space>"):
            button.bind(key, self.preview_contrast)
        for target in (self.search, self.items, button):
            target.bind("<Control-Mod1-h>", self.preview_contrast)
        for key in ("<ButtonRelease-3>", "<Shift-F10>", "<Menu>"):
            self.items.bind(key, self.item_links)
            for pkg, button in self.pins.items():
                button.bind(key, lambda _, p=pkg: self.pin_links(p))
        # Keep the full Close action name on the button and in its hint.
        # The two diagonals leave room for the clock beside paired tasks.
        side = round(12 * self.scale)
        stroke = round(2 * self.scale)
        self.close_mark = tk.PhotoImage(width=side, height=side)
        for x in range(1, side - 1):
            for y in (x, side - 1 - x):
                top = max(0, y - stroke // 2)
                self.close_mark.put("#17324b", to=(x, top, x + 1, min(side, top + stroke)))
        # Draw two overlapping windows at the same scale as the Close icon.
        self.view_mark = tk.PhotoImage(width=side, height=side)
        offset = side // 3
        self.view_mark.put("#345574", to=(0, 0, side - offset, side - offset))
        self.view_mark.put("#edf2f8", to=(offset - 1, offset - 1, side, side))
        self.view_mark.put("#005a9e", to=(offset, offset, side, side))
        self.view_button = ttk.Button(self.bar, text="Task View", style="Bar.TButton",
                                      image=self.view_mark, width=0, command=self.task_view)
        self.view_button.pack(side="left", padx=2, before=self.home_button)
        self.view_button.tkraise(self.start)

        # Draw the lens and handle locally. Search uses the same catalog,
        # confirmation and opener as the installed Win+S route.
        self.search_mark = tk.PhotoImage(width=side, height=side)
        center = (side - stroke) // 2
        for x in range(2 * center + 1):
            for y in range(2 * center + 1):
                distance = (x - center) ** 2 + (y - center) ** 2
                if (center - stroke) ** 2 < distance <= center ** 2:
                    self.search_mark.put("#17324b", to=(x, y))
        for x in range(center + center // 2, side - stroke + 1):
            self.search_mark.put("#17324b", to=(x, x, x + stroke, x + stroke))
        self.search_button = ttk.Button(self.bar, text="Search", style="Bar.TButton",
                                        image=self.search_mark, width=0, command=self.bar_search)
        self.search_button.pack(side="left", padx=2, before=self.view_button)
        self.search_button.tkraise(self.start)
        # An original tabbed folder with a dark rim and a gold front pocket.
        self.folder_mark = tk.PhotoImage(width=side, height=side)
        rim, tab = max(1, stroke // 2), side // 6
        self.folder_mark.put("#17324b", to=(0, 0, side // 2, 2 * tab))
        self.folder_mark.put("#17324b", to=(0, tab, side, side - rim))
        self.folder_mark.put("#f6c452", to=(rim, rim, side // 2 - rim, 2 * tab))
        self.folder_mark.put("#f6c452", to=(rim, tab + rim, side - rim, side - 2 * rim))
        self.folder_mark.put("#17324b", to=(rim, 2 * tab, side - rim, 2 * tab + rim))
        self.home_button.configure(image=self.folder_mark, width=0)

        # Wrap long action names above the icon without widening the button
        # or adding a Tab stop. Scale the line length with the shell font.
        self.icon_hint = ttk.Label(self.root, padding=5, relief="solid", borderwidth=1,
                                   wraplength=round(260 * self.scale), takefocus=False)
        self.icon_target = None
        self.icon_keys = {self.search_button: "Win+S", self.view_button: "Win+Tab", self.home_button: "Win+E"}
        for button in self.icon_keys:
            for event in ("Enter", "Leave", "FocusIn", "FocusOut"):
                button.bind(f"<{event}>", self.icon_cue)
            button.bind("<Escape>", self.dismiss_icon)
        # Anchor outside the centered group. The line is original artwork,
        # with the full action name on the button and in its visible hint.
        self.edge_mark = tk.PhotoImage(width=round(5 * self.scale), height=round(16 * self.scale))
        x = self.edge_mark.width() // 2
        self.edge_mark.put("#345574", to=(x, 0, x + round(self.scale), self.edge_mark.height()))
        self.notices = Notices(self)
        self.desktop_button = ttk.Button(self.bar.master, text="Show desktop", style="Bar.TButton",
                                         image=self.edge_mark, width=0, command=self.show_desktop)
        self.desktop_button.place(relx=1, anchor="ne", relheight=1, bordermode="ignore")
        self.bar.bind("<Configure>", self.notices.layout, add=True)
        self.desktop_button.bind("<Configure>", self.notices.layout, add=True)
        self.clock = Clock(self)
        self.sound = SoundButton(self)
        self.more = MoreButton(self)
        self.icon_keys[self.sound] = "Win+B, Left"
        self.icon_keys[self.more] = "Win+B, Left twice"
        for button in (self.sound, self.more):
            for event in ("Enter", "Leave", "FocusIn", "FocusOut"):
                button.bind(f"<{event}>", self.icon_cue)
        # Keep the Win+B clock entry, then cycle right in visible order.
        self.status_buttons = (self.clock.button, self.notices.button, self.more, self.sound)
        self.root.bind("<FocusIn>", self.status_leave, add=True)
        for button in self.status_buttons:
            for key in ("<Left>", "<Right>"):
                button.bind(key, self.status_key)
            button.bind("<FocusOut>", self.status_leave, add=True)
            button.bind("<Unmap>", self.status_leave, add=True)
        self.desktop_hint = ttk.Label(self.root, padding=5, relief="solid", borderwidth=1)
        self.task_hint = ttk.Label(self.root, padding=6, relief="solid", borderwidth=1,
                                   anchor="center", justify="center", takefocus=False)
        self.edge_hover = False
        for event in ("Enter", "Leave", "FocusIn", "FocusOut"):
            self.desktop_button.bind(f"<{event}>", self.edge_hint)
        self.desktop_button.bind("<Escape>", lambda _: self.desktop_hint.place_forget() or "break")
        self.update_edge()
        self.files.configure(text="Setup files")
        if not self.apps:
            self.heading.configure(text="Setup files    /    Samples")

        def start_key(event):
            # Leave Shift, Alt and Super combinations out of this shortcut.
            if not event.state & (0x01 | 0x08 | 0x40):
                self.start.invoke()
            return "break"

        def activate(event):
            event.widget.invoke()
            return "break"

        for target in (self.root, self.search):
            target.bind("<Mod4-e>", home_key)
        for target in (self.root, self.search, self.items):
            target.bind("<Control-Escape>", start_key)
            target.bind("<Mod4-x>", self.quick_links)
            target.bind("<Mod4-d>", self.show_desktop)
            target.bind("<Mod4-a>", self.notices.open)
            target.bind(SHORTCUT, self.clock.open)
            for key in STATUS_KEYS:
                target.bind(key, self.status_key)
            for key in MINIMIZE_KEYS:
                target.bind(key, self.minimize_all)
            for key in NUMBER_KEYS:
                target.bind(key, self.number_key)
            for key in ("<Mod1-Tab>", "<Mod1-ISO_Left_Tab>"):
                target.bind(key, self.switch_windows)
            for key in VIEW_KEYS:
                target.bind(key, self.task_view)
        # A widget Escape binding runs before the shell's Ctrl+Escape.
        for button in (*self.icon_keys, self.desktop_button):
            button.bind("<Control-Escape>", start_key)
        # Handle the more specific chord before widget Escape or Entry editing.
        for target in (self.root, self.search, self.items, *self.icon_keys, self.desktop_button):
            for key in TOOL_KEYS:
                target.bind(key, self.tool_key)
        self.start.bind("<ButtonRelease-3>", self.quick_links)
        for button in (self.start, self.files, self.desktop_button, self.view_button, self.search_button):
            button.bind("<Return>", activate)

    def tool_key(self, event):
        alias, modifiers = ("taskmgr", 0x05) if event.keysym == "Escape" else ("ms-settings:", 0x40)
        if event.state & ~(0x02 | 0x10) == modifiers and self.switch_ready():
            self.status.set(unavailable_tool(alias))
        return "break"

    def status_choices(self):
        return [w for w in self.status_buttons if w.winfo_viewable() and w.instate(["!disabled"])]

    def status_key(self, event):
        enter = event.keysym in ("b", "B")
        allowed = 0x02 | 0x10 | (0x40 if enter else 0)
        if event.state & ~allowed or not self.switch_ready():
            return "break"
        choices = self.status_choices()
        current = self.root.focus_get()
        if choices and enter:
            if current not in self.status_buttons:
                self.status_origin = current
            choices[0].focus_set()
        elif current in choices:
            step = -1 if event.keysym == "Left" else 1
            choices[(choices.index(current) + step) % len(choices)].focus_set()
        return "break"

    def status_leave(self, event):
        # Resolve focus after the next control or local flyout takes it.
        if self.status_origin:
            self.root.after_idle(self.status_check)

    def status_check(self):
        if not self.status_origin or getattr(self.dialog, "origin", None) in self.status_buttons:
            return
        current = self.root.focus_get()
        if current not in self.status_buttons:
            self.status_origin = None
        elif not current.winfo_viewable() and self.switch_ready():
            choices = self.status_choices()
            if choices:
                choices[0].focus_set()
            else:
                self.status_return()

    def status_return(self):
        target, self.status_origin = self.status_origin, None
        if (not target.winfo_exists() or not target.winfo_viewable() or
                (isinstance(target, ttk.Widget) and target.instate(["disabled"]))):
            target = self.start
        target.focus_set()

    def switch_ready(self):
        return (not self.dialog and not self.busy.get() and not self.root.grab_current() and
                all(t.phase in ("shown", "hidden") for t in self.tasks.values()))

    def bar_search(self):
        if self.switch_ready():
            self.commands()

    def task_view(self, event=None):
        state = event.state if event else 0
        if self.switch_order and self.switch_ready() and not state & ~(0x40 | 0x01 | 0x02 | 0x10):
            WindowSwitcher(self, state, overview=True)
        return "break"

    def switch_windows(self, event):
        if (self.switch_order and self.switch_ready() and
                not event.state & ~(0x01 | 0x02 | 0x04 | 0x08 | 0x10)):
            WindowSwitcher(self, event.state)
        return "break"

    def cycle_window(self, event, pkg, source):
        if (event.state & ~(0x08 | 0x02 | 0x10) or not self.switch_ready() or
                self.tasks.get(pkg) is not source or source.phase != "shown" or
                self.root.focus_get() is not source.button):
            return "break"
        # In this pair there is at most one other window in opening order.
        # Keep minimized windows hidden and leave Alt+Tab's chooser closed.
        for other, peer in self.tasks.items():
            if peer is not source and peer.phase == "shown":
                self.request(other, peer, activate=True)
                break
        return "break"

    def snap(self, event, pkg, task):
        if not event.state & ~(0x40 | 0x02 | 0x10):
            self.position(pkg, task, event.keysym, minimize_if_restored=True)
        return "break"

    def work_area(self):
        return 0, 0, self.root.winfo_screenwidth(), self.bar.master.winfo_rooty()

    def editor_ready(self, task):
        """Remember the focused editor and place it below a sole Start result."""
        from guest_focus import geometry, place

        if not self.home_button or self.tasks.get(PEBBLE) is not task or task.phase != "shown":
            return
        current = geometry(self.root, PEBBLE, opening=True)
        if not current:
            return
        window, (x, y, width, height) = current
        task.editor_window = window
        rows = self.items
        if (not self.apps or not self.switch_ready() or len(self.tasks) != 1 or
                task.unsnapped or task.from_pin or task.history or
                self.root.focus_get() not in (None, self.search, rows) or not rows.winfo_viewable() or
                rows.get(0, "end") != (PEBBLE.name,) or self.selected() != PEBBLE.name):
            return
        box = rows.bbox(0)
        if not box:
            return
        # Bare Xvfb leaves this fixture at the origin. Respect any other
        # placement and never shrink the client to make it fit.
        top = box[1] + box[3]
        # Keep the editor close to the name and clear of the list center.
        gap = 16
        if (x or y or rows.winfo_width() < width + 2 * gap or
                rows.winfo_height() - top < height + 2 * gap):
            return
        rect = rows.winfo_rootx() + gap, rows.winfo_rooty() + top + gap, width, height
        if not place(self.root, PEBBLE, window, rect, opening=True):
            self.status.set("Could not confirm placement for Pebble.")

    def editor_taskbar(self, task):
        """Consume a one-way focus request from the trusted guest editor."""
        marker = task.channel / "taskbar"
        try:
            info = marker.lstat()
            marker.unlink()
        except FileNotFoundError:
            return
        except OSError:
            # A failed handoff must not become a deferred focus request.
            task.editor_window = None
            return
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size:
            return
        # After Keep editing Tk can remember the invoking Close button.
        # Only the original editor with actual X focus can request the bar.
        focus = self.root.focus_get()
        if (not self.home_button or not task.editor_window or self.tasks.get(PEBBLE) is not task or
                task.phase != "shown" or not self.switch_ready() or
                (focus is not None and not (task.editor_close and focus == task.stop))):
            return
        from guest_focus import focused_note

        choices = self.taskbar_choices()
        if (choices and choices[0].winfo_viewable() and focused_note(self.root) == task.editor_window):
            choices[0].focus_force()

    def client_close_press(self, event, pkg, task):
        # Bare Xvfb has no window manager to move focus on a taskbar click.
        # Leave the actual Close decision to the button's normal release.
        if (event.widget is not task.stop or event.send_event or event.state & ~(0x02 | 0x10) or
                self.tasks.get(pkg) is not task or task.phase != "shown" or
                not self.switch_ready() or self.root.focus_get() is not None or
                not task.stop.instate(["!disabled"]) or not task.stop.winfo_viewable() or
                self.root.winfo_containing(event.x_root, event.y_root) is not task.stop):
            return
        from guest_focus import focused_note, focused_windows_fixture

        if pkg is PEBBLE and task.editor_window and focused_note(self.root) == task.editor_window:
            task.stop.focus_force()
        elif len(self.tasks) == 1 and focused_windows_fixture(self.root, pkg):
            task.stop.focus_force()

    def position(self, pkg, task, direction, *, preview=None, minimize_if_restored=False):
        from guest_focus import geometry, place

        if (not self.switch_ready() or self.tasks.get(pkg) is not task or
                task.phase != "shown" or self.root.focus_get() is not task.button):
            return
        restoring = direction == "Down"
        if restoring and not task.unsnapped:
            # Only Win+Down can minimize here. A deferred menu Restore
            # must still do nothing if another action restored it first.
            if minimize_if_restored:
                self.request(pkg, task)
            return
        current = geometry(self.root, pkg)
        if not current or (task.unsnapped and task.unsnapped[0] != current[0]):
            self.status.set("Cannot identify the window for " + pkg.name + ".")
            return
        if preview:
            prior, rect = preview
            x, y, w, h = rect
            _, _, width, height = self.work_area()
            if prior != current or not (0 <= x < x + w <= width and 0 <= y < y + h <= height):
                self.status.set("Window changed. Reopen the window menu.")
                return
        elif restoring:
            rect = task.unsnapped[1]
        elif direction == "Up":
            rect = self.work_area()
        else:
            _, _, width, height = self.work_area()
            mid = width // 2
            x, size = (0, mid) if direction == "Left" else (mid, width - mid)
            rect = (x, 0, size, height)
        # Keep the first position across snap, maximize and failed confirmation.
        if task.unsnapped is None:
            task.unsnapped = current
        if not place(self.root, pkg, current[0], rect):
            self.status.set("Could not confirm placement for " + pkg.name + ".")
        elif restoring:
            task.unsnapped = None
            self.status.set("Restored position for " + pkg.name + ".")
        elif preview:
            self.status.set("Updated the bounds of " + pkg.name + ".")
        elif direction == "Up":
            self.status.set("Maximized " + pkg.name + ".")
        else:
            self.status.set("Placed " + pkg.name + " on the " + direction.lower() + ".")

    def number_key(self, event):
        # Mod4 plus optional Caps Lock and Num Lock. Keep disabled slots in
        # their places and never count Start, Setup files or Close controls.
        if (event.state & ~(0x40 | 0x02 | 0x10) or event.keysym not in "1234567890" or
                not self.switch_ready()):
            return "break"
        running = {task.button: (pkg, task) for pkg, task in self.tasks.items()}
        slots = [w for w in self.bar.pack_slaves()
                 if w == self.home_button or w in self.pins.values() or w in running]
        index = (int(event.keysym) - 1) % 10
        if index < len(slots):
            button = slots[index]
            if button.winfo_viewable() and button.instate(["!disabled"]):
                if button in running:
                    self.request(*running[button], activate=True, allow_restore=True)
                else:
                    button.invoke()
        return "break"

    def quick_links(self, event):
        def unavailable(letter, alias):
            label = INSTALLED_UNAVAILABLE[alias] + " (unavailable)"
            return letter, label, lambda: self.status.set(unavailable_tool(alias))

        return self.bar_menu(self.start, (
            ("E", self.home_title, self.home_button.invoke),
            ("S", "Search", self.commands),
            ("R", "Run…", lambda: self.commands(True)),
            unavailable("M", "devmgmt.msc"),
            unavailable("W", "ncpa.cpl"),
            unavailable("T", "taskmgr"),
            unavailable("N", "ms-settings:"),
            ("D", "Desktop", self.show_desktop),
        ))

    def update_names(self):
        button = self.recent_button
        if button is None:
            return
        if not self.apps:
            self.pinned_button.place_forget()
            button.place_forget()
            return
        if not button.winfo_manager():
            button.place(relx=.5, x=4, anchor="nw")
            self.pinned_button.place(relx=.5, x=-4, anchor="ne")
        for widget, names in ((button, self.ready_names), (self.pinned_button, self.start_pins)):
            enabled = names and not self.dialog and not self.busy.get()
            widget.configure(state="normal" if enabled else "disabled")

    def show_names(self, button, event=None):
        if (not self.apps or not self.switch_ready() or not button.winfo_viewable() or
                button.instate(["disabled"]) or (event is not None and
                (event.state & ~(0x02 | 0x10) or self.root.focus_get() is not button))):
            return "break"

        # The three installed fixtures have unique initials. Keep command
        # history, document names and client-supplied text out of this menu.
        pinned = button is self.pinned_button
        kind = "Pinned" if pinned else "Recent"

        def registered():
            apps = {p.name: p for p in self.packages}
            source = self.start_pins if pinned else self.ready_names
            try:
                return [name for name in source if name in apps and
                        self.catalog.registered(apps[name])]
            except (OSError, ValueError, Refused):
                return []

        names = registered()
        if not names:
            self.status.set(f"No {kind.lower()} apps are available. Check the installation in Start.")
            return "break"
        original = self.filter.get(), self.selected()

        def choose(name):
            if (not self.apps or not self.switch_ready() or self.root.focus_get() is not button or
                    (self.filter.get(), self.selected()) != original):
                return
            if registered() != names:
                self.status.set(f"{kind} apps changed. Check the installation in Start.")
                return
            self.filter.set(name)
            self.search.icursor("end")
            if self.items.get(0, "end") == (name,) and self.selected() == name:
                self.items.focus_set()
            else:
                self.search.focus_set()

        links = [(name[0], name, lambda n=name: choose(n)) for name in names]
        return self.bar_menu(button, links, require_focus=True, position=(0, button.winfo_height() + 4))

    def preview_contrast(self, event=None):
        button = self.contrast_button
        if not self.switch_ready() or not button.winfo_viewable() or button.instate(["disabled"]):
            return "break"
        if event is not None:
            required = 0x0c if event.keysym.lower() == "h" else 0
            if (event.state & ~(0x02 | 0x10) != required or event.widget is not self.root.focus_get()
                    or not event.widget.winfo_viewable()):
                return "break"
        if self.contrast_restore:
            self.restore_contrast()
            return "break"

        # Change only the shared selection pane. Keep the same widgets,
        # including the Entry's insertion point and the Listbox's active row.
        ink, paper, focus, selection = "#ffffff", "#000000", "#00ffff", "#ffff00"
        style = ttk.Style(self.root)
        style.configure("Preview.TEntry", foreground=ink, fieldbackground=paper, insertcolor=ink)
        style.map("Preview.TEntry", bordercolor=[("focus", focus)],
                  lightcolor=[("focus", focus)], darkcolor=[("focus", focus)],
                  selectbackground=[("!disabled", selection)], selectforeground=[("!disabled", paper)])
        edge = [("focus", focus), ("!focus", ink)]
        style.map("Preview.TButton", background=[("!disabled", paper)], foreground=[("!disabled", ink)],
                  bordercolor=edge, lightcolor=edge, darkcolor=edge, focuscolor=[("focus", focus)])
        changes = {
            button: dict(style="Preview.TButton", text="Restore colors   Ctrl+Alt+H"),
            self.recent_button: dict(style="Preview.TButton"),
            self.pinned_button: dict(style="Preview.TButton"),
            self.items.master: dict(background=paper),
            self.heading: dict(background=paper, foreground=ink),
            self.search: dict(style="Preview.TEntry"),
            self.items: dict(background=paper, foreground=ink, selectbackground=selection,
                             selectforeground=paper, highlightcolor=focus, highlightbackground=ink),
        }
        self.contrast_restore = {w: {k: w.cget(k) for k in options} for w, options in changes.items()}
        for widget, options in changes.items():
            widget.configure(**options)
        return "break"

    def restore_contrast(self):
        for widget, options in self.contrast_restore.items():
            widget.configure(**options)
        self.contrast_restore = None

    def filter_key(self, event):
        if (event.state & ~(0x02 | 0x10) or not self.apps or self.dialog or self.busy.get() or
                event.widget is not self.search or self.root.focus_get() is not self.search or
                not self.search.winfo_viewable() or self.root.grab_current()):
            return "break"
        if event.keysym == "Down":
            if self.items.curselection():
                self.items.focus_set()
        else:
            # Open also explains unavailable tools and duplicate launches.
            self.open(event)
        return "break"

    def open_row(self, event):
        rows = self.items
        if (not event.state & ~(0x02 | 0x10) and self.switch_ready() and
                event.widget is rows and self.root.focus_get() is rows and
                rows.winfo_viewable() and len(rows.curselection()) == 1):
            self.activate_row()
        return "break"

    def activate_row(self):
        if self.apps:
            for pkg, task in self.tasks.items():
                if pkg.name == self.selected():
                    if self.choice == pkg:
                        self.request(pkg, task, activate=True, allow_restore=True)
                    return
        self.open()

    def update_footer(self):
        if not self.home_button:
            return
        name = self.selected()
        task = self.tasks.get(self.choice) if self.apps else None
        label = "Open"
        if task:
            label = "Restore and switch" if task.phase == "hidden" else "Switch to"
        choice = None
        if (name and not self.dialog and not self.busy.get() and
                all(t.phase in ("shown", "hidden") for t in self.tasks.values())):
            choice = (self.apps, name, task, task.requests if task else None)
        # A selection round trip must invalidate a held press even if the
        # button text and the current app are the same again at release.
        if choice != self.footer_choice:
            self.footer_choice = choice
        self.open_button.configure(text=label, state="normal" if choice else "disabled")

    def footer_down(self, event):
        self.footer_press = self.footer_choice if self.switch_ready() else None

    def footer_up(self, event):
        choice, self.footer_press = self.footer_press, None
        if choice is None or choice is not self.footer_choice:
            self.open_button.state(["!pressed"])
            return "break"

    def footer_key(self, event):
        if (not event.state & ~(0x02 | 0x10) and self.root.focus_get() is self.open_button and
                self.open_button.instate(["!pressed"])):
            self.open_button.invoke()
        return "break"

    def footer_open(self):
        displayed = self.footer_choice
        self.update_footer()
        if displayed and displayed is self.footer_choice and self.switch_ready():
            self.activate_row()

    def double_click(self, event):
        if not self.home_button or not self.apps:
            return super().double_click(event)
        if (not event.state & ~(0x02 | 0x10) and self.switch_ready() and
                self.select_pointer_row(event) is not None):
            self.activate_row()
        return "break"

    def select_pointer_row(self, event):
        rows = self.items
        index = rows.nearest(event.y)
        box = rows.bbox(index) if index >= 0 else None
        if (not box or not 0 <= event.x < rows.winfo_width() or
                not 0 <= event.y < rows.winfo_height() or
                not box[1] <= event.y < box[1] + box[3]):
            return None
        rows.selection_clear(0, "end")
        rows.selection_set(index)
        rows.activate(index)
        self.actions()
        return index

    def item_links(self, event):
        rows = self.items
        if not self.apps or not self.switch_ready():
            return "break"
        pointer = event.type == tk.EventType.ButtonRelease
        if pointer:
            index = self.select_pointer_row(event)
            if index is None:
                return "break"
        elif rows.curselection() and self.root.focus_get() is rows:
            index = rows.curselection()[0]
            rows.see(index)
        else:
            return "break"
        pkg, box = self.choice, rows.bbox(index)
        task = self.tasks.get(pkg)
        if not pkg or not box or (task is None and len(self.tasks) >= TASK_LIMIT):
            return "break"
        x, y, _, height = box
        position = (event.x if pointer else x, y + height)

        def peers():
            return [(app, client, client.phase, client.requests) for app, client in self.tasks.items()]

        original, adding = peers(), self.adding

        def current():
            # A hide and restore can leave the same label and visibility.
            return (self.apps and self.switch_ready() and self.root.focus_get() is rows and
                    rows.curselection() == (index,) and self.selected() == pkg.name and
                    self.choice == pkg and peers() == original)

        pins = self.start_pins.copy()
        pinned = pkg.name in pins
        pin_label = "Unpin from Start" if pinned else "Pin to Start"

        def pin_start():
            if pins != self.start_pins:
                return
            if pinned:
                self.start_pins.remove(pkg.name)
            else:
                self.start_pins.append(pkg.name)
            self.update_names()
            self.status.set(("Unpinned from Start" if pinned else "Pinned to Start") + " · " + pkg.name)

        if task is not None:
            def switch():
                if current() and self.tasks.get(pkg) is task:
                    self.request(pkg, task, activate=True, allow_restore=True)

            def pin_running():
                if not current() or self.tasks.get(pkg) is not task:
                    return
                try:
                    registered = self.catalog.registered(pkg)
                except (OSError, ValueError, Refused):
                    registered = False
                if registered:
                    pin_start()
                else:
                    self.status.set("Check the app in Start again.")

            label = "Switch to" if task.phase == "shown" else "Restore and switch"
            links = [("S", label, switch), ("T", pin_label, pin_running)]
            return self.bar_menu(rows, links, require_focus=True, position=position)

        def choose(action):
            if not current() or self.adding != adding:
                return
            try:
                if not self.catalog.registered(pkg) or self.catalog.pinned(pkg) == adding:
                    raise Refused("App or pin changed.")
            except (OSError, ValueError, Refused):
                self.status.set("Check the app and pin in Start again.")
                self.sync()
                return
            action()

        links = [("O", "Open", lambda: choose(self.open))]
        if not self.tasks:
            label = "Pin to taskbar" if adding else "Unpin from taskbar"
            links.extend([("S", pin_label, lambda: choose(pin_start)),
                          ("P", label, lambda: choose(self.toggle)),
                          ("U", "Uninstall", lambda: choose(self.uninstall))])
        return self.bar_menu(rows, links, require_focus=True, position=position)

    def pin_links(self, pkg):
        button = self.pins[pkg]

        def available():
            return (self.switch_ready() and pkg not in self.tasks and
                    button.winfo_viewable() and button.instate(["!disabled"]))

        if not available():
            return "break"

        def choose(*, unpin=False):
            if not available():
                return
            if not unpin:
                self.launch_pin(pkg)
            elif not self.tasks:
                # The selected Start row can refer to a different app. Remove
                # only this pin and never toggle a vanished preference back on.
                try:
                    self.catalog.set_pin(pkg, False)
                    self.status.set("Unpinned " + pkg.name)
                except (OSError, ValueError, Refused):
                    self.status.set("Cannot unpin " + pkg.name + ". Check the app and preference.")
                self.sync()
                if not button.winfo_manager():
                    self.start.focus_set()

        links = [("O", "Open", choose)]
        if not self.tasks:
            links.append(("U", "Unpin from taskbar", lambda: choose(unpin=True)))
        return self.bar_menu(button, links, require_focus=True)

    def task_links(self, pkg, task):
        phase, requests = task.phase, task.requests
        if self.tasks.get(pkg) is not task or phase not in ("shown", "hidden"):
            return "break"

        def choose(*, close=False, activate=False):
            # A hide and restore can leave the same task in the same phase.
            if self.tasks.get(pkg) is task and task.phase == phase and task.requests == requests:
                self.request(pkg, task, close=close, activate=activate)

        if phase == "shown":
            links = [("H", "Hide window", choose), ("S", "Switch to", lambda: choose(activate=True))]
        else:
            links = [("R", "Restore window", choose)]
        links.append(("C", "Close window", lambda: choose(close=True)))
        return self.bar_menu(task.button, links)

    def window_menu(self, event, pkg, task):
        from guest_focus import geometry

        if (event.state & ~(0x08 | 0x02 | 0x10) or not self.switch_ready() or
                self.tasks.get(pkg) is not task or self.root.focus_get() is not task.button):
            return "break"
        phase, requests = task.phase, task.requests

        def choose(action, rect=None):
            if (self.tasks.get(pkg) is not task or task.phase != phase or task.requests != requests or
                    self.root.focus_get() is not task.button or not self.switch_ready()):
                return
            if rect is not None:
                self.position(pkg, task, action, preview=(current, rect))
            elif action in ("Move", "Size"):
                if geometry(self.root, pkg) == current:
                    Placement(self, pkg, task, action, current[1], lambda new: choose(action, new))
            elif action in ("Up", "Down"):
                self.position(pkg, task, action)
            else:
                self.request(pkg, task, close=action == "Close")

        links = []
        if phase == "hidden":
            links.append(("R", "Restore", lambda: choose("Show")))
        else:
            current = geometry(self.root, pkg)
            movable = current and (not task.unsnapped or task.unsnapped[0] == current[0])
            if movable and task.unsnapped:
                links.append(("R", "Restore", lambda: choose("Down")))
            if movable and current[1] != self.work_area():
                x, y, w, h = current[1]
                _, _, width, height = self.work_area()
                if 0 <= x < x + w <= width and 0 <= y < y + h <= height:
                    links.extend([("M", "Move", lambda: choose("Move")),
                                  ("S", "Size", lambda: choose("Size"))])
            links.append(("N", "Minimize", lambda: choose("Hide")))
            if movable and current[1] != self.work_area():
                links.append(("X", "Maximize", lambda: choose("Up")))
        links.append(("C", "Close", lambda: choose("Close")))
        return self.bar_menu(task.button, links, require_focus=True)

    def bar_menu(self, anchor, links, *, require_focus=False, position=None):
        if self.dialog or self.busy.get() or self.root.grab_current():
            return "break"
        origin = anchor if position is not None else self.root.focus_get() or self.start
        menu = tk.Menu(self.root, tearoff=False, activebackground="#003366",
                       activeforeground="white", font=("DejaVu Sans", -round(13 * self.scale)))
        # Own only a local grab. Tk's normal popup bindings can grab globally.
        menu.bindtags((str(menu),))
        self.dialog = menu

        def finish(action=None):
            if self.dialog is not menu:
                return "break"
            self.posted_menu = None
            grabbed = menu.grab_current() is menu
            owned = grabbed and (not require_focus or self.root.focus_get() is menu)
            if grabbed:
                menu.grab_release()
            menu.destroy()
            self.dialog = None
            self.actions()
            if owned:
                target = origin if origin.winfo_exists() and origin.winfo_viewable() else self.start
                target.focus_force()
                if action and not self.busy.get():
                    if require_focus:
                        # Let Tk deliver focus to the opener before rechecking it.
                        self.root.after_idle(action)
                    else:
                        action()
            return "break"

        self.posted_menu = anchor, finish
        for letter, label, action in links:
            menu.add_command(label=label, underline=label.upper().index(letter),
                             command=lambda run=action: finish(run))

        def access(key):
            # Accept plain letters, including Caps Lock or Num Lock on X11.
            if key.state & ~(0x02 | 0x10):
                return
            for index, (letter, _, _) in enumerate(links):
                if key.keysym.upper() == letter:
                    menu.invoke(index)
                    return

        menu.bind("<KeyPress>", access)

        def move(key):
            step = 1 if key.keysym == "Down" else -1
            menu.activate((menu.index("active") + step) % len(links))

        def point(click):
            if 0 <= click.x < menu.winfo_width() and 0 <= click.y < menu.winfo_height():
                index = menu.index(f"@{click.y}")
                if index is not None:
                    menu.activate(index)
                    if click.type == tk.EventType.ButtonRelease:
                        menu.invoke(index)
                    return
            if click.type == tk.EventType.ButtonRelease:
                finish()

        for key in ("Up", "Down"):
            menu.bind(f"<{key}>", move)
        for key in ("Return", "space"):
            menu.bind(f"<{key}>", lambda _: menu.invoke("active"))
        menu.bind("<Escape>", lambda _: finish())
        menu.bind("<Motion>", point)
        menu.bind("<ButtonRelease-1>", point)
        menu.bind("<ButtonRelease-3>", lambda _: finish())
        self.actions()
        menu.update_idletasks()
        dx, dy = position if position is not None else (0, -menu.winfo_reqheight() - 4)
        x = min(anchor.winfo_rootx() + dx, self.root.winfo_screenwidth() - menu.winfo_reqwidth())
        y = min(anchor.winfo_rooty() + dy, self.root.winfo_screenheight() - menu.winfo_reqheight())
        menu.post(max(0, x), max(0, y))
        menu.grab_set()
        menu.focus_force()
        menu.activate(0)
        return "break"

    def refresh(self, *_):
        if self.busy.get():
            return
        restore = self.return_home and self.selected() == self.home_title
        self.return_home = False
        super().refresh()
        if self.apps and (self.ready_names or self.start_pins):
            # A filtered-out name says nothing about registration. Retire
            # only missing entries that this search would otherwise show.
            query = self.filter.get().casefold()
            rows = self.items.get(0, "end")
            for names in (self.ready_names, self.start_pins):
                names[:] = [n for n in names if query not in n.casefold() or n in rows]
            self.update_names()
        # A shell shortcut belongs in Start only. Leave the package catalog
        # untouched so it cannot become an installer, pin or removal target.
        if self.apps and self.home_title and self.filter.get().casefold() in self.home_title.casefold():
            self.items.insert("end", self.home_title)
            if restore or self.items.size() == 1:
                self.items.selection_clear(0, "end")
                self.items.selection_set("end")
                self.items.activate("end")
                self.items.see("end")
                self.actions()
        # Retire only the missing-selection hint once editing restores a result.
        if (self.apps and self.status.get() == NO_SELECTION and self.selected() and
                self.root.focus_get() == self.search):
            self.status.set("Search installed apps.")

    def activity(self, *_):
        super().activity()
        if self.home_origin is not None and not self.busy.get():
            origin, self.home_origin = self.home_origin, None
            # Bare Xvfb has no window manager to restore the opener. A task
            # may already have closed or focus may have moved elsewhere.
            if not self.dialog and self.root.focus_get() is None:
                if origin.winfo_exists() and origin.winfo_viewable():
                    origin.focus_force()

    def close(self):
        if self.dialog:
            return
        if self.tasks:
            self.status.set("Close the running apps first.")
        elif not self.busy.get():
            self.launchers.shutdown(wait=False)
            super().close()

    def actions(self, *_):
        super().actions()
        self.update_names()
        self.update_footer()
        if self.home_button:
            self.home_button.configure(state="disabled" if self.dialog or self.busy.get() else "normal")
            self.contrast_button.configure(state="disabled" if self.dialog or self.busy.get() else "normal")
        self.update_edge()
        if self.notices:
            state = "disabled" if self.dialog or self.busy.get() else "normal"
            for button in self.status_buttons:
                button.configure(state=state)
            if self.dialog:
                self.notices.hide()
        if self.home_button:
            if self.dialog:
                self.dialog.bind("<Control-Escape>", "break")
            if self.apps and self.selected() == self.home_title:
                self.remove.state(["disabled"])
        if self.tasks:
            for button in (self.pin, self.remove, self.files):
                button.state(["disabled"])

    def show_apps(self):
        if self.home_button and not self.dialog and not self.busy.get():
            source = self.root.focus_get()
            if source not in (self.search, self.items):
                self.start_return = None
                for task in self.tasks.values():
                    if task.button and task.button is source:
                        self.start_return = task, self.filter.get(), self.selected()
                        break
        super().show_apps()

    def escape(self, event):
        if (self.contrast_restore and event.widget in (self.search, self.items, self.contrast_button) and
                not event.state & ~(0x02 | 0x10) and self.switch_ready()):
            self.restore_contrast()
            return "break"
        if self.status_origin and event.widget in self.status_buttons and not self.dialog:
            self.status_return()
            return "break"
        if self.hint_task and not self.dialog:
            self.hide_task_hint()
            return "break"
        if not self.start_return or self.dialog or self.busy.get() or not self.apps:
            return super().escape(event)
        task, query, row = self.start_return
        self.start_return = None
        self.filter.set(query)
        rows = self.items.get(0, "end")
        if row in rows:
            index = rows.index(row)
            self.items.selection_clear(0, "end")
            self.items.selection_set(index)
            self.items.activate(index)
            self.items.see(index)
            self.actions()
        # A replacement task can have the same name. Return only to the
        # original task, never to a peer or its Close button.
        target = self.start
        if (task in self.tasks.values() and task.button.winfo_exists() and
                task.button.winfo_viewable() and task.button.instate(["!disabled"])):
            target = task.button
        target.focus_set()
        return "break"

    def show_files(self):
        if not self.tasks:
            super().show_files()
            if self.home_button and not self.apps:
                self.heading.configure(text="Setup files    /    Samples")

    def ask(self, pkg, install):
        if self.tasks:
            return
        super().ask(pkg, install)
        if not self.home_button:
            return

        # Override the inherited Return bindings on this prompt only.
        dialog = self.dialog

        def choose(event):
            if (not event.state & ~(0x02 | 0x10) and self.dialog is dialog and
                    not self.busy.get() and not self.tasks and
                    self.root.focus_get() is event.widget and
                    self.root.grab_current() is dialog and dialog.grab_status() == "local"):
                event.widget.invoke()
            return "break"

        for button in self.accept.master.winfo_children():
            if isinstance(button, ttk.Button):
                button.bind("<Return>", choose)
                button.bind("<KP_Enter>", choose)

    def dismiss(self):
        dialog = self.dialog
        accept = getattr(self, "accept", None)
        focus = self.root.focus_get() if self.home_button and dialog else None
        owned = (focus is not None and focus.winfo_toplevel() == dialog and
                 self.root.grab_current() == dialog and accept is not None and
                 accept.winfo_exists() and accept.winfo_toplevel() == dialog)
        super().dismiss()
        if owned:
            # A mouse click can leave focus on Cancel even when the other
            # button was clicked. Restore the list for either owned choice
            # before a worker starts or Tk remembers focus without X focus.
            if (focus.master is accept.master and self.switch_ready() and not self.tasks and
                    self.items.winfo_viewable() and self.root.focus_get() in (None, self.items)):
                self.items.focus_force()
                return
            # Bare Xvfb can lose focus while destroying the prompt. Let a
            # pending install, another dialog or the user's next choice win.
            def return_to_list():
                if (self.switch_ready() and not self.tasks and self.items.winfo_viewable() and
                        self.root.focus_get() is None):
                    self.items.focus_force()

            self.root.after_idle(return_to_list)

    def toggle(self):
        if not self.tasks:
            super().toggle()

    def sync(self):
        super().sync()
        for pkg in self.tasks:
            self.pins[pkg].pack_forget()

    def open(self, event=None):
        if self.dialog or self.busy.get():
            return
        if not self.apps:
            if not self.tasks:
                super().open(event)
            return
        pkg = next((p for p in self.packages if p.name == self.selected()), None)
        history, origin = self.pending, self.origin
        self.pending = self.origin = None
        if self.home_title and self.selected() == self.home_title:
            return self.open_home(event)
        if pkg is None:
            self.status.set(unavailable_tool(self.filter.get()) or NO_SELECTION)
            return
        if pkg in self.tasks:
            self.status.set(pkg.name + " is already open or starting.")
            return
        # The executor queues excess work. Count starting and closing tasks
        # too, so a refused app cannot launch later as a worker becomes free.
        if len(self.tasks) >= TASK_LIMIT:
            self.status.set("Close one of the two open apps first.")
            return
        # Freeze this launch's ticket separately. The shared catalog retains
        # the original measured inputs and never receives a mutable ticket.
        worker = copy(self.catalog)
        worker.ticket = secrets.token_hex(8)
        channel = worker.work / "runtime" / (pkg.name + "-" + worker.ticket)
        try:
            channel.mkdir(mode=0o700)
        except OSError:
            self.status.set("Cannot prepare a private task.")
            return
        self.start_return = None
        task = self.tasks[pkg] = Task(channel, history, origin is self.pins[pkg])
        self.sync()
        self.status.set("Opening " + pkg.name)
        future = self.launchers.submit(worker.launch, pkg)
        self.watch(pkg, task, future)

    def dismiss_icon(self, event=None):
        self.icon_hint.place_forget()
        self.icon_target = None
        return "break"

    def icon_cue(self, event):
        button = event.widget
        if event.type in (tk.EventType.Enter, tk.EventType.FocusIn):
            if button.instate(["disabled"]):
                return
            self.icon_target = button
            key = self.icon_keys[button]
            self.icon_hint.configure(text=button.cget("text") + " (" + key + ")")
            self.icon_hint.place(in_=button, relx=0.5, y=-8, anchor="s", bordermode="ignore")
            self.icon_hint.lift()
        elif self.icon_target is button and (event.type == tk.EventType.FocusOut or
                                             self.root.focus_get() is not button):
            self.dismiss_icon()

    def edge_hint(self, event=None):
        if event and event.type in (tk.EventType.Enter, tk.EventType.Leave):
            self.edge_hover = event.type == tk.EventType.Enter
        if self.desktop_button.instate(["!disabled"]) and (
                self.edge_hover or self.root.focus_get() == self.desktop_button):
            self.desktop_hint.configure(text=self.desktop_button.cget("text") + " (Win+D)")
            self.desktop_hint.place(in_=self.bar.master, relx=1, x=-4, y=-4,
                                    anchor="se", bordermode="ignore")
            self.desktop_hint.lift()
        else:
            self.desktop_hint.place_forget()

    def desktop_ready(self):
        # Never queue a second request while either client is starting,
        # changing visibility or closing.
        return (not self.dialog and not self.busy.get() and
                all(t.phase in ("shown", "hidden") for t in self.tasks.values()) and
                (bool(self.desktop_hidden) or any(t.phase == "shown" for t in self.tasks.values())))

    def hide_task_hint(self):
        self.hint_task = self.hint_anchor = None
        self.task_hint.place_forget()

    def task_cue(self, event, pkg, task):
        if self.tasks.get(pkg) is not task:
            return
        if event.type in (tk.EventType.Enter, tk.EventType.FocusIn):
            self.hint_task, self.hint_anchor = task, event.widget
            self.task_marks()
        elif self.hint_anchor is event.widget and (event.type == tk.EventType.FocusOut or
                                                  self.root.focus_get() is not event.widget):
            self.hide_task_hint()

    def task_marks(self):
        if self.dialog or self.busy.get() or self.root.grab_current():
            self.hide_task_hint()
        for pkg, task in self.tasks.items():
            if task.mark is None:
                continue
            if task.phase not in ("shown", "hidden"):
                task.mark.place_forget()
                if self.hint_task is task:
                    self.hide_task_hint()
                continue
            # Show only what the shell observed. A successful Switch to is
            # historical, and a newly ready task is not a confirmed switch.
            recent = task is self.last_switch
            hidden = task.phase == "hidden"
            width = 7 if hidden else 24 if recent else 15
            task.mark.configure(bg="#0067b8" if recent and not hidden else "#46586c")
            task.mark.place(in_=task.button, anchor="n", relx=0.5, rely=1, y=1,
                            width=round(width * self.scale), height=round(2 * self.scale),
                            bordermode="ignore")
            if self.hint_task is task:
                state = "Hidden" if hidden else "Running"
                text = f"{pkg.name} · {state}" + ("\nLast switched to" if recent else "")
                if self.hint_anchor is task.stop:
                    text = task.stop.cget("text")
                self.task_hint.configure(text=text)
                self.task_hint.place(in_=self.hint_anchor, anchor="s", relx=0.5, y=-8, bordermode="ignore")
                self.task_hint.lift()

    def update_edge(self):
        if self.desktop_button:
            ready = self.switch_ready()
            self.search_button.configure(state="normal" if ready else "disabled")
            self.view_button.configure(state="normal" if self.switch_order and ready else "disabled")
            if self.icon_target and self.icon_target.instate(["disabled"]):
                self.dismiss_icon()
            self.task_marks()
            self.desktop_button.configure(text="Restore windows" if self.desktop_hidden else "Show desktop",
                                          state="normal" if self.desktop_ready() else "disabled")
            self.edge_hint()

    def show_desktop(self, event=None):
        if not self.desktop_ready() or self.root.grab_current():
            return "break"
        self.group_visibility(self.desktop_hidden, restore=bool(self.desktop_hidden))
        return "break"

    def minimize_all(self, event):
        # Shift chooses undo even under Caps Lock. Ctrl and Alt are separate shortcuts.
        if self.switch_ready() and not event.state & ~(0x40 | 0x01 | 0x02 | 0x10):
            self.group_visibility(self.minimized, restore=bool(event.state & 0x01))
        return "break"

    def minimize_others(self, event, pkg, keep):
        if (event.state & ~(0x40 | 0x02 | 0x10) or not self.switch_ready() or
                self.tasks.get(pkg) is not keep or keep.phase != "shown" or
                self.root.focus_get() is not keep.button):
            return "break"
        # The paired shell has at most one peer. Only this same window
        # can undo the hide it requested, even if its app exits and returns.
        for other, peer in self.tasks.items():
            if peer is keep:
                continue
            if peer.phase == "shown":
                self.request(other, peer)
                if peer.phase == "hiding":
                    peer.hidden_for = keep
            elif peer.hidden_for is keep:
                self.request(other, peer)
                if peer.phase == "restoring":
                    peer.keyboard_return = keep.button
        return "break"

    def group_visibility(self, group, *, restore):
        # Win+D and Win+M each remember only the windows they hid. Repeating
        # Win+M adds any newly visible windows without toggling the rest.
        for pkg, task in self.tasks.items():
            if restore:
                if task in group and task.phase == "hidden":
                    self.request(pkg, task)
            elif task.phase == "shown":
                self.request(pkg, task)
                if task.phase == "hiding":
                    group.add(task)

    @staticmethod
    def send_request(task, signal, phase):
        try:
            (task.channel / signal).touch(exist_ok=False)
        except OSError:
            return False
        task.phase = phase
        task.requests += 1
        return True

    def request(self, pkg, task, close=False, *, activate=False, allow_restore=False):
        if self.tasks.get(pkg) is not task or task.phase not in ("shown", "hidden"):
            return
        if any(t.phase in SWITCHING for t in self.tasks.values()):
            return
        if activate:
            if not self.home_button or close or not self.switch_ready():
                return
            if task.phase == "hidden":
                if not allow_restore:
                    return
                signal, phase = "restore", "revealing"
            else:
                signal, phase = "activate", "activating"
        elif close:
            signal, phase = "close", "closing"
        elif task.phase == "shown":
            signal, phase = "hide", "hiding"
        else:
            signal, phase = "restore", "restoring"
        if not self.send_request(task, signal, phase):
            self.status.set("Cannot send task request.")
            return
        task.editor_close = bool(close and pkg is PEBBLE and task.editor_window and
                                 task.stop and self.root.focus_get() == task.stop)
        # Manual actions supersede the shortcut for this exact window.
        self.desktop_hidden.discard(task)
        self.minimized.discard(task)
        task.hidden_for = None
        task.keyboard_return = task.button if not activate and self.root.focus_get() == task.button else None
        if activate:
            self.busy.set(True)
            self.actions()
        else:
            self.update_footer()
        task.button.state(["disabled"])
        task.stop.state(["disabled"])
        self.update_edge()

    def watch(self, pkg, task, future):
        if self.tasks.get(pkg) is not task:
            return
        if future.done():
            return_from_editor = False
            try:
                future.result()
                self.status.set("Closed " + pkg.name)
                return_from_editor = (pkg is PEBBLE and task.editor_close and task.phase == "closing" and
                                      self.root.focus_get() in (None, task.stop))
            except (OSError, ValueError, Refused) as exc:
                self.status.set(str(exc))
            self.desktop_hidden.discard(task)
            self.minimized.discard(task)
            del self.tasks[pkg]
            for peer in self.tasks.values():
                if peer.hidden_for is task:
                    peer.hidden_for = None
            if task is self.last_switch:
                self.last_switch = None
            if task is self.hint_task:
                self.hide_task_hint()
            if task.mark:
                task.mark.destroy()
            if (pkg, task) in self.switch_order:
                self.switch_order.remove((pkg, task))
                if isinstance(self.dialog, WindowSwitcher):
                    self.dialog.finish()
            if isinstance(self.dialog, Placement) and self.dialog.task is task:
                self.dialog.finish()
            if task.phase in SWITCHING:
                self.busy.set(False)
            if task.button:
                if self.posted_menu:
                    anchor, finish = self.posted_menu
                    if anchor is task.button:
                        finish()
                task.button.destroy()
                task.stop.destroy()
            self.files.state(["!disabled"])
            self.sync()
            if task.phase == "ready":
                # This worker exited before a usable window was confirmed.
                # Never show exception paths or touch a peer's channel.
                try:
                    task.channel.rmdir()
                except OSError:
                    pass  # Leave any unconsumed signals in the private guest.
                message = pkg.name + " did not become ready. Check its app profile."
                if any(peer.phase in ("shown", "hidden") for peer in self.tasks.values()):
                    message += " Press Win+T to return to the taskbar."
                self.status.set(message)
            pin = self.pins[pkg]
            target = pin if task.from_pin and pin.winfo_manager() else self.search
            panel = getattr(self, "panel", None)
            if not self.dialog:
                target.focus_set()
                # After Discard the X server can revert to the screen while
                # Tk already reports Search. Never take focus from a client.
                if (return_from_editor and target is self.search and self.home_button and
                        not task.history and not task.from_pin and not self.tasks and self.apps and
                        self.switch_ready() and self.items.size() == 1 and self.selected() == PEBBLE.name and
                        target.winfo_viewable() and self.root.focus_get() in (None, target)):
                    from guest_focus import desktop_focus

                    if desktop_focus(self.root) == "screen":
                        target.focus_force()
            elif panel and self.dialog is panel.root and task.button:
                # Direct Win+R can capture the opener twice before Search maps.
                # Keep the grab. Return inside Search first, then to the shell.
                retiring = (task.button, task.stop)
                if panel.run and panel.origin in retiring:
                    panel.origin = panel.search
                if panel.previous in retiring:
                    panel.previous = target
            return
        if self.home_button and pkg is PEBBLE:
            self.editor_taskbar(task)
        signal = {"ready": "ready", "hiding": "hidden", "restoring": "visible",
                  "revealing": "visible"}.get(task.phase)
        if pkg is PEBBLE and task.phase == "closing":
            # Pebble can decline the close and show its existing window.
            # As with restore, the client acknowledges only after mapping.
            signal = "kept"
        if task.phase == "activating":
            signal = "inactive" if (task.channel / "inactive").exists() else "active"
        if signal and (task.channel / signal).exists():
            (task.channel / signal).unlink()
            if task.phase == "revealing":
                # Keep the reservation through both acknowledgements. Use
                # this same task even if a peer exit changed the bar order.
                if (not self.dialog and not self.root.grab_current() and
                        self.send_request(task, "activate", "activating")):
                    self.root.after(50, self.watch, pkg, task, future)
                    return
                self.busy.set(False)
                signal = "restored_only"
            if signal == "ready":
                if self.home_button:
                    self.ready_names = [pkg.name] + [n for n in self.ready_names if n != pkg.name]
                    self.update_names()
                    self.switch_order.insert(0, (pkg, task))
                    self.notices.ready(pkg)
                task.button = self.button(pkg.name, lambda: self.request(pkg, task))
                task.stop = ttk.Button(self.bar, text="Close " + pkg.name,
                                       command=lambda: self.request(pkg, task, True))
                if self.home_button:
                    task.button.configure(style="Bar.TButton")
                    task.stop.configure(style="Bar.TButton", image=self.close_mark, width=0)
                    if pkg is PEBBLE or pkg is SPROUT or pkg is ORBIT:
                        task.stop.bind("<ButtonPress-1>", lambda e: self.client_close_press(e, pkg, task))
                    task.mark = tk.Frame(self.bar.master, takefocus=False)
                    for event in ("Enter", "Leave", "FocusIn", "FocusOut"):
                        for control in (task.button, task.stop):
                            control.bind(f"<{event}>", lambda e: self.task_cue(e, pkg, task))
                    task.button.bind("<Mod1-space>", lambda event: self.window_menu(event, pkg, task))
                    task.button.bind("<Mod1-Escape>", lambda event: self.cycle_window(event, pkg, task))
                    task.button.bind("<Mod4-Home>", lambda event: self.minimize_others(event, pkg, task))
                    for key in ("<Mod4-Left>", "<Mod4-Right>", "<Mod4-Up>", "<Mod4-Down>"):
                        task.button.bind(key, lambda event: self.snap(event, pkg, task))
                    for key in ("<ButtonRelease-3>", "<Shift-F10>", "<Menu>"):
                        task.button.bind(key, lambda _: self.task_links(pkg, task))
                task.stop.pack(side="left", padx=(0, 4) if self.home_button else 4)
                if task.history:
                    self.recent[:] = [task.history] + [v for v in self.recent if v != task.history][:7]
            task.phase = "hidden" if signal == "hidden" else "shown"
            task.button.configure(text=("Show " if task.phase == "hidden" else "Hide ") + pkg.name,
                                  state="normal")
            task.stop.state(["!disabled"])
            self.update_edge()
            # A restored client may take X focus on this private display
            # without a window manager. Keep keyboard task traversal local.
            target = task.keyboard_return
            task.keyboard_return = None
            if (target and target.winfo_exists() and target.instate(["!disabled"]) and
                    not self.dialog and not self.root.grab_current() and
                    self.root.focus_get() in (None, target)):
                target.focus_force()
            if signal in ("active", "inactive"):
                self.busy.set(False)
                from guest_focus import handoff
                if signal == "active" and (self.root.focus_get() is None or handoff(self.root, pkg)):
                    self.switch_order.remove((pkg, task))
                    self.switch_order.insert(0, (pkg, task))
                    self.last_switch = task
                    self.task_marks()
                    self.status.set("Switched to " + pkg.name)
                elif signal == "inactive":
                    self.status.set(pkg.name + " did not report focus.")
                else:
                    self.status.set("Focus stayed in the shell instead of " + pkg.name + ".")
            elif signal == "restored_only":
                self.status.set("Restored " + pkg.name + " but could not request focus.")
            else:
                self.status.set(pkg.name + " is " + task.phase + ".")
            if signal == "ready" and pkg is PEBBLE:
                self.editor_ready(task)
            self.update_footer()
        self.root.after(50, self.watch, pkg, task, future)

    def taskbar_choices(self):
        choices = [w for w in self.bar.pack_slaves()
                   if w.instate(["!disabled"]) and
                   (w in self.pins.values() or any(t.button == w for t in self.tasks.values()))]
        # Keep Win+T on the first pin or running app. The fixed Explorer
        # shortcut sits to its left, wrapping after the last task.
        if self.home_button and self.home_button.instate(["!disabled"]):
            choices.append(self.home_button)
        return choices

    def traverse(self, event):
        if not self.dialog:
            choices = self.taskbar_choices()
            if choices:
                current = self.root.focus_get()
                step = -1 if event.keysym == "Left" else 1
                index = choices.index(current) + step if current in choices else 0
                choices[index % len(choices)].focus_set()
        return "break"

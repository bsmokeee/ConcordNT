# SPDX-License-Identifier: MIT
"""Synthetic keyboard, pointer and lock checks on the guest's private display."""
import fcntl
import os
import sys
from pathlib import Path
import time
import tkinter as tk
from tkinter import ttk

import check_commands as app
from check_scale import visible
from catalog import ORBIT, SPROUT
from native import PEBBLE
from tasks import PairDesktop

ui, keys = app.ui, app.task
SPROUT_ALIAS = r'%localappdata%\sPrOuT.ExE'
ORBIT_ALIAS = r'"%LOCALAPPDATA%\Orbit.exe"'


class ObservedPair(PairDesktop):
    def watch(self, pkg, task, future):
        # Capture the first synchronous check, even if the process becomes
        # ready before Tk finishes handling the launch keystroke.
        if task.phase == "ready":
            opening.setdefault(task, self.recent.copy())
        super().watch(pkg, task, future)


def until(condition):
    deadline = time.monotonic() + 180
    while True:
        root.update()
        if keys.errors:
            raise keys.errors[0]
        if condition():
            return
        assert time.monotonic() < deadline, desk.status.get()
        time.sleep(.05)


def locked(pkg):
    fd = os.open(catalog.profile(pkg).parent, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except BlockingIOError:
        return True
    finally:
        os.close(fd)


def open_row(pkg):
    rows = desk.items
    assert root.focus_get() == rows and not desk.tasks and not desk.dialog
    name = pkg.name if desk.apps else pkg.installer
    index = rows.get(0, "end").index(name)
    history, channels = desk.recent.copy(), app.channels()
    rows.selection_clear(0, "end")
    for key in ("Return", "KP_Enter"):
        keys.press(key)
        assert not desk.selected() and not desk.tasks and not desk.dialog and not desk.busy.get()
    keys.press("Home", 0x04)  # Ctrl+Home selects the first row.
    for _ in range(index):
        keys.press("Down")
    assert desk.selected() == name and rows.index("active") == index
    for key in ("Return", "KP_Enter"):
        for modifiers in (0x01, 0x04, 0x08, 0x40):
            keys.press(key, modifiers)
            assert not desk.tasks and not desk.dialog and not desk.busy.get()
        rows.grab_set()
        keys.press(key)
        assert root.grab_current() == rows and not desk.tasks and not desk.dialog
        rows.grab_release()
    assert root.focus_get() == rows and desk.selected() == name and not desk.busy.get()
    assert desk.recent == history and app.channels() == channels and not keys.errors
    key = "Return" if pkg == PEBBLE else "KP_Enter"
    print("PASS list guarded", "Start" if desk.apps else "Setup", key, pkg.name)
    keys.press(key, 0x12 if desk.apps else 0)


def start_filtered(pkg):
    field = desk.search
    ui.key(desk.start, "space")
    assert root.focus_get() == field and not field.get()
    prefix = pkg.name[:3].lower()
    for letter in prefix + "x":
        keys.press(letter)
    assert not desk.items.size() and field.get() == prefix + "x"

    def snapshot():
        return (field.get(), field.index("insert"), desk.selected(), desk.status.get(),
                desk.tasks.copy(), app.channels(), desk.recent.copy())

    for key in ("Down", "Return", "KP_Enter"):
        keys.press(key)
        assert root.focus_get() == field and field.get() == prefix + "x"
        assert not desk.items.size() and pkg not in desk.tasks and not desk.dialog
        if key != "Down":
            assert desk.status.get() == "Choose an installed app for this lab."
    keys.press("BackSpace")
    assert field.get() == prefix and desk.items.get(0, "end") == (pkg.name,)
    assert desk.selected() == pkg.name and field.index("insert") == len(prefix)
    assert desk.status.get() == "Search installed apps."
    before = snapshot()
    for key in ("Down", "Return", "KP_Enter"):
        for modifiers in (0x01, 0x04, 0x08, 0x40):
            keys.press(key, modifiers)
            assert root.focus_get() == field and snapshot() == before
        field.grab_set()
        keys.press(key)
        assert root.grab_current() == field and root.focus_get() == field and snapshot() == before
        field.grab_release()
    assert not desk.dialog and not keys.errors
    key = "KP_Enter" if pkg == PEBBLE else "Return"
    print("PASS Start filter corrected, modifiers and grab refused", key, pkg.name)
    keys.press(key, 0x12)


def start(pkg, *, context=False, from_list=False):
    before = app.channels()
    direct = desk.home_button and not context and not from_list
    if not direct:
        ui.search(pkg)
    if direct:
        start_filtered(pkg)
    elif context:
        item_menu(pkg, ["Open"])
        keys.press("u")
        keys.press("p")
        assert desk.dialog and not catalog.pinned(pkg)
        keys.press("o")
        assert not desk.dialog and not root.grab_current()
        print("PASS Start row Open only beside a running client", pkg.name)
    elif from_list:
        assert root.focus_get() == desk.search
        keys.press("Down")
        open_row(pkg)
    else:
        ui.key(desk.search, "Return")
    task = desk.tasks[pkg]
    ui.key(desk.search, "Return")
    assert desk.tasks[pkg] is task and "already" in desk.status.get()
    until(lambda: task.phase == "shown")
    assert task.button.winfo_viewable() and locked(pkg)
    assert app.channels() - before == {task.channel}
    return task


def check_start():
    button = desk.start
    side = 33 if enlarged else 22

    def activate():
        root.update()
        assert desk.start is button and button.cget("text") == "Start"
        visible(button)
        ui.key(button, "space")
        assert desk.apps and root.focus_get() == desk.search
        ui.key(desk.files, "space")
        assert not desk.apps and not desk.tasks and not desk.recent

    def check_image():
        image = desk.emblem
        assert image and image.width() == image.height() == side
        assert image.transparency_get(0, 0) and image.transparency_get(side - 1, side - 1)
        assert not image.transparency_get(side // 2, side // 2)
        assert root.tk.splitlist(button.cget("image")) == (str(image),)
        activate()

    check_image()
    data = Path("/lab/prototypes/desktop/start.png").read_bytes()
    for refused in (b"", data[:-1] + bytes([data[-1] ^ 1])):
        desk.set_emblem(refused)
        assert desk.emblem is None and not button.cget("image")
        activate()
    desk.set_emblem(data)
    check_image()
    print("PASS transparent Start", side, "px, text fallback and keyboard return")


def check_bar(*tasks, pin=None, tab=False):
    buttons = [desk.start, desk.files]
    if desk.home_button:
        buttons[1:1] = [desk.search_button, desk.view_button, desk.home_button]
        assert desk.search_button.instate(["!disabled"])
        assert desk.view_button.instate(["!disabled" if tasks else "disabled"])
        assert desk.home_button.winfo_width() == desk.search_button.winfo_width()
    if pin is not None:
        buttons.append(pin)
    for task in tasks:
        buttons.extend((task.button, task.stop))
    assert desk.bar.pack_slaves() == buttons
    visible(desk.bar)
    assert abs(2 * desk.bar.winfo_rootx() + desk.bar.winfo_width() - root.winfo_width()) <= 1
    previous = desk.bar.winfo_rootx()
    for button in buttons:
        visible(button)
        assert previous <= button.winfo_rootx(), button.cget("text")
        previous = button.winfo_rootx() + button.winfo_width()

    if desk.home_button:
        edge = desk.desktop_button
        visible(edge)
        gap = edge.winfo_rootx() - desk.bar.winfo_rootx() - desk.bar.winfo_width()
        assert gap > 0 and edge.winfo_rootx() + edge.winfo_width() == root.winfo_screenwidth()
        assert edge.winfo_rooty() + edge.winfo_height() == root.winfo_screenheight()
        assert edge.instate(["!disabled"]) == any(task.phase == "shown" for task in tasks)
        assert edge.cget("text") == "Show desktop"
        print("PASS desktop edge width and gap px", edge.winfo_width(), gap)
        notice = desk.notices.button
        visible(notice)
        assert previous <= notice.winfo_rootx()
        assert notice.winfo_rootx() + notice.winfo_width() + 2 == edge.winfo_rootx()
        print("PASS notification width and gap", notice.winfo_width(), gap)
        clock = desk.clock.button
        space = notice.winfo_rootx() - desk.bar.winfo_rootx() - desk.bar.winfo_width()
        fits = space >= clock.winfo_reqwidth() + 2
        assert bool(clock.winfo_viewable()) == fits, (space, clock.winfo_reqwidth())
        if display_mode:
            assert fits, (space, clock.winfo_reqwidth())
        if fits:
            visible(clock)
            assert previous <= clock.winfo_rootx()
            assert clock.winfo_rootx() + clock.winfo_width() + 2 == notice.winfo_rootx()
        print("PASS clock layout", int(fits), clock.winfo_reqwidth(), space, int(tab))
        speaker = desk.sound
        room = space - clock.winfo_width() - 2
        width = round(24 * desk.scale)
        assert bool(speaker.winfo_viewable()) == (fits and room >= width + 4)
        if display_mode:
            visible(speaker)
            assert speaker.winfo_width() == width and previous <= speaker.winfo_rootx() - 2
            assert speaker.winfo_rootx() + width + 2 == clock.winfo_rootx()
            print("PASS Sound width and room", width, room)
        room -= width + 2
        assert bool(desk.more.winfo_viewable()) == (speaker.winfo_viewable() and room >= width + 4)
        if display_mode:
            visible(desk.more)
            assert desk.more.winfo_width() == width and previous <= desk.more.winfo_rootx() - 2
            assert desk.more.winfo_rootx() + width + 2 == speaker.winfo_rootx()
            print("PASS More icons width and room", width, room)

    if display_mode:
        # Check the group against the display as well as its parent. Include
        # the MSI and restored-pin layouts outside the two launch orders.
        assert f"{root.winfo_width()}x{root.winfo_height()}" == size
        left = desk.bar.winfo_rootx()
        right = root.winfo_screenwidth() - left - desk.bar.winfo_width()
        assert min(left, right) >= 0 and abs(left - right) <= 1
        print("PASS", display_mode, "bar", len(buttons), "buttons, margins px", left, right)

    if tab and desk.home_button:
        # Walk from outside the bar to the other side and back. Use the
        # measured layout as the oracle, independent of Tk's focus order.
        origin = root.focus_get()
        assert origin and desk.files.instate(["disabled" if tasks else "!disabled"])
        stops = [button for button in (*buttons, desk.more, speaker, clock, notice, edge)
                 if button.winfo_viewable() and button.instate(["!disabled"])]
        desk.items.focus_set()
        root.update()
        assert root.focus_get() == desk.items
        for button in stops:
            keys.press("Tab")
            assert root.focus_get() == button, (button, root.focus_get())
        keys.press("Tab")
        assert root.focus_get() == (desk.search if desk.apps else desk.open_button)
        for button in reversed(stops):
            keys.press("Tab", 1)
            assert root.focus_get() == button, (button, root.focus_get())
        keys.press("Tab", 1)
        assert root.focus_get() == desk.items
        origin.focus_set()
        root.update()
        assert root.focus_get() == origin and not desk.dialog and not desk.busy.get()
        labels = ["Clock" if b is clock else b.cget("text") for b in stops]
        print("PASS Tab and reverse, both exits,", " / ".join(labels))


def check_long_hints():
    # German display strings only. Keep the installed actions and keys.
    labels = (
        (desk.search_button, "Auf diesem Computer nach installierten Anwendungen, Dateien und Einstellungen suchen", "Win+S"),
        (desk.view_button, "Alle geöffneten Fenster anzeigen und zwischen den laufenden Anwendungen wechseln", "Win+Tab"),
        (desk.home_button, "Den persönlichen Ordner mit Dateien und Unterordnern in Concord Explorer öffnen", "Win+E"),
    )
    origin, hint = root.focus_get(), desk.icon_hint
    originals = {button: button.cget("text") for button, _, _ in labels}

    def snapshot():
        return (app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected(),
                [(task, task.requests, task.phase) for task in desk.tasks.values()],
                [(w, w.winfo_rootx(), w.winfo_width()) for w in desk.bar.pack_slaves()])

    before = snapshot()
    desk.start.focus_set()
    root.update()
    for button, label, shortcut in labels:
        button.configure(text=label)
    root.update()
    assert snapshot() == before

    def check(button, label, shortcut):
        visible(hint)
        assert desk.icon_target == button and hint.cget("text") == f"{label} ({shortcut})"
        assert hint.winfo_rooty() + hint.winfo_height() < button.winfo_rooty()

    for button, label, shortcut in labels:
        keys.press("Tab")
        assert root.focus_get() == button
        # Reproduce the previous single line with the same font and anchor.
        wrap = hint.cget("wraplength")
        hint.configure(wraplength=0)
        root.update_idletasks()
        left, width, height = hint.winfo_rootx(), hint.winfo_width(), hint.winfo_height()
        hint.configure(wraplength=wrap)
        root.update_idletasks()
        check(button, label, shortcut)
        assert hint.winfo_height() > height and hint.winfo_width() < width
        if display_mode == "compact" and enlarged and button == desk.search_button:
            assert left < 0
        print("PASS German hint", shortcut, "single x/w", left, width,
              "wrapped x/w/h", hint.winfo_rootx(), hint.winfo_width(), hint.winfo_height())
        keys.press("Escape")
        assert root.focus_get() == button and not hint.winfo_ismapped()
    keys.press("Tab")
    assert root.focus_get() == origin
    for row in reversed(labels):
        keys.press("Tab", 1)
        assert root.focus_get() == row[0]
        check(*row)
    keys.press("Tab", 1)
    assert root.focus_get() == desk.start and not hint.winfo_ismapped()
    for row in labels:
        row[0].event_generate("<Enter>", x=8, y=8)
        root.update()
        check(*row)
        row[0].event_generate("<Leave>", x=-1, y=-1)
        root.update()
        assert root.focus_get() == desk.start and not hint.winfo_ismapped()
    keys.press("Tab")
    keys.press("Return")
    assert root.grab_current() == desk.panel.root and root.focus_get() == desk.panel.search
    keys.press("Escape")
    assert root.focus_get() == desk.search_button and not desk.dialog and not root.grab_current()
    assert snapshot() == before
    for button, original in originals.items():
        button.configure(text=original)
    origin.focus_set()
    root.update()
    assert root.focus_get() == origin and not hint.winfo_ismapped() and snapshot() == before
    print("PASS German icon labels, Tab and reverse, Escape, hover and Search return")


def cycle(task):
    for phase in ("hidden", "shown"):
        assert root.focus_get() == task.button
        keys.press("Return")
        until(lambda: task.phase == phase)
        assert task.button.cget("text").startswith("Show " if phase == "hidden" else "Hide ")
        assert root.focus_get() == task.button, (task.phase, root.focus_get())
        visible(task.button)
        visible(task.stop)


def edit(task, request, reply):
    assert desk.tasks[PEBBLE] is task and task.phase == "shown"
    ack = task.channel / reply
    assert not ack.exists()
    (task.channel / request).touch(exist_ok=False)
    until(lambda: ack.exists() or desk.tasks.get(PEBBLE) is not task)
    assert desk.tasks.get(PEBBLE) is task and ack.exists(), desk.status.get()
    ack.unlink()


def check_editor_focus(editor, target):
    from guest_focus import focused_note

    # After a modal grab Tk may remember the invoking Close button even
    # though the server has already returned keyboard focus to the editor.
    assert root.focus_get() in (None, editor.stop) and desk.switch_ready()
    assert target and focused_note(root) == target, "Expected the original editor"


def type_in_note(editor, peer, target):
    from guest_focus import note_key

    assert desk.tasks == {PEBBLE: editor, SPROUT: peer}
    check_editor_focus(editor, target)
    before = app.channels(), desk.recent.copy(), editor.requests, peer.requests
    edit(editor, "continue", "typing")
    stray = []
    watch = editor.stop.bind("<KeyPress>", lambda _: stray.append(True), add=True)
    for step, reply in enumerate(("typed", "erased", "continued"), 1):
        assert not list(editor.channel.iterdir())
        check_editor_focus(editor, target)
        note_key(target, step)
        ack = editor.channel / reply
        deadline = time.monotonic() + 15
        until(lambda: ack.exists() or desk.tasks.get(PEBBLE) is not editor or
              time.monotonic() >= deadline)
        assert desk.tasks == {PEBBLE: editor, SPROUT: peer} and ack.is_file(), reply
        ack.unlink()
        check_editor_focus(editor, target)
        assert not stray and not list(peer.channel.iterdir())
        assert editor.phase == peer.phase == "shown" and locked(PEBBLE) and locked(SPROUT)
    editor.stop.unbind("<KeyPress>", watch)
    assert (app.channels(), desk.recent, editor.requests, peer.requests) == before
    editor.button.focus_force()
    root.update()
    assert root.focus_get() == editor.button
    print("PASS focused editor typed, Backspace, retyped, offsets 10 11 10 11, Sprout untouched")


def decide_close(editor, peer, number, action):
    before = app.channels(), desk.recent.copy(), editor.requests, peer.requests
    window = None
    if desk.home_button:
        from guest_focus import answer_note, focused_note, geometry
        if number == 1:
            editor.button.focus_force()
            root.update()
            try:
                answer_note(root, number)
            except RuntimeError as error:
                assert str(error) == "Could not focus the Pebble question"
            else:
                raise AssertionError("Accepted a missing question")
            assert root.focus_get() == editor.button
            print("PASS Pebble keyboard refused without question")
        # Take the same taskbar focus as ui.key before the question maps.
        editor.stop.focus_force()
        root.update()
        window, _ = geometry(root, PEBBLE)
    ui.key(editor.stop, "space")
    question = editor.channel / f"question-{number}"
    until(lambda: question.exists() or desk.tasks.get(PEBBLE) is not editor)
    assert desk.tasks == {PEBBLE: editor, SPROUT: peer} and question.is_file()
    question.unlink()
    assert editor.phase == "closing" and peer.phase == "shown"
    assert editor.button.instate(["disabled"]) and editor.stop.instate(["disabled"])
    assert locked(PEBBLE) and locked(SPROUT)
    editor.stop.invoke()
    desk.request(PEBBLE, editor, close=True)
    assert editor.requests == before[2] + 1 and not list(editor.channel.iterdir())
    if number == 2:
        stale = editor.channel / "discard-1"
        stale.touch(exist_ok=False)
    if desk.home_button:
        assert not focused_note(root), "Editor input allowed with an outstanding question"
        answer_note(root, number)
    else:
        (editor.channel / f"{action}-{number}").touch(exist_ok=False)
    until(lambda: editor.phase != "closing" or desk.tasks.get(PEBBLE) is not editor)
    if desk.home_button and action != "discard":
        check_editor_focus(editor, window)
        print("PASS editor regained focus after", action)
    elif desk.home_button:
        # After exit, honor the shell's own focus_set destination. Bare
        # Xvfb needs the application focus transfer a WM normally supplies.
        target = root.focus_lastfor()
        target.focus_force()
        root.update()
        assert root.focus_get() == target
    assert desk.tasks.get(SPROUT) is peer and locked(SPROUT) and peer.phase == "shown"
    assert not list(peer.channel.iterdir())
    assert (app.channels(), desk.recent, editor.requests - 1, peer.requests) == before
    if action == "discard":
        assert PEBBLE not in desk.tasks and not locked(PEBBLE)
    else:
        assert desk.tasks[PEBBLE] is editor and editor.phase == "shown" and locked(PEBBLE)
        assert editor.button.instate(["!disabled"]) and editor.stop.instate(["!disabled"])
        if number == 2:
            assert stale.is_file()
            stale.unlink()
        assert not list(editor.channel.iterdir())
    print("PASS Pebble close decision", number, action, "one request, Sprout untouched")
    return window


def toggle_note(task, phase):
    # As in ui.key, send the synthetic shortcut to the shell on bare Xvfb.
    desk.search.focus_force()
    root.update()
    keys.press("t", 0x40)
    assert root.focus_get() == task.button
    keys.press("Return")
    until(lambda: task.phase == phase)
    assert root.focus_get() == task.button and locked(PEBBLE)


def blocked_launch(editor):
    before = app.channels()
    history = desk.recent.copy()
    attempts = set(opening)
    fd = os.open(catalog.profile(SPROUT).parent, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        confirm(SPROUT, "Run", "Sprout")
        until(lambda: SPROUT not in desk.tasks)
        failed, = set(opening) - attempts
        assert failed.history == "Sprout" and not failed.button and not failed.stop
        assert not failed.channel.exists() and app.channels() == before
        assert desk.recent == history and desk.pending is None and desk.origin is None
        assert desk.status.get() == ("Sprout did not become ready. Check its app profile. "
                                     "Press Win+T to return to the taskbar.")
        assert desk.tasks == {PEBBLE: editor} and editor.phase == "hidden"
        assert locked(PEBBLE) and root.focus_get() == desk.search and not desk.dialog
        check_bar(editor)
        visible(desk.search)
        status, = [w for w in root.winfo_children() if isinstance(w, tk.Label)
                   and str(w.cget("textvariable")) == str(desk.status)]
        visible(status)
        keys.press("t", 0x40)
        assert root.focus_get() == editor.button
        keys.press("Return")
        until(lambda: editor.phase == "shown")
        assert root.focus_get() == editor.button
    finally:
        os.close(fd)
    toggle_note(editor, "hidden")
    assert not locked(SPROUT) and desk.tasks == {PEBBLE: editor}
    assert app.channels() == before and desk.recent == history
    print("PASS blocked Sprout, no task or history, keyboard return to Pebble")


def pixel_tools():
    """Read our own mapped widgets on the private 24-bit Xvfb."""
    app.guest()
    from ctypes import CDLL, c_char_p, c_int, c_uint, c_ulong, c_void_p

    lib = CDLL("libX11.so.6")

    def function(name, result, *arguments):
        call = getattr(lib, name)
        call.restype, call.argtypes = result, arguments
        return call

    connect = function("XOpenDisplay", c_void_p, c_char_p)
    get_image = function("XGetImage", c_void_p, c_void_p, c_ulong, c_int, c_int,
                         c_uint, c_uint, c_ulong, c_int)
    pixel = function("XGetPixel", c_ulong, c_void_p, c_int, c_int)
    destroy = function("XDestroyImage", c_int, c_void_p)
    close = function("XCloseDisplay", c_int, c_void_p)
    return connect, get_image, pixel, destroy, close


def check_cues(steps, *, status=False):
    connect, get_image, pixel, destroy, close = pixel_tools()

    def outside(button):
        # The centered buttons have a gutter above them. The status
        # buttons fill the bar height but have space on their left.
        x = button.winfo_rootx() + (-1 if status else button.winfo_width() // 2)
        y = button.winfo_rooty() + (button.winfo_height() // 2 if status else -1)
        frame = root.winfo_containing(x, y)
        assert frame in (desk.bar, desk.bar.master) and frame.winfo_depth() == 24, (button, frame)
        left, top = x - frame.winfo_rootx(), y - frame.winfo_rooty()
        assert 0 <= left < frame.winfo_width() and 0 <= top < frame.winfo_height()
        image = get_image(display, frame.winfo_id(), left, top, 1, 1, 0xffffff, 2)
        assert image
        try:
            return pixel(image, 0, 0)
        finally:
            destroy(image)

    def sample(button, *, focused=False):
        assert isinstance(button, ttk.Button)
        if status:
            assert button.master is desk.bar.master
            assert button in (*desk.status_buttons, desk.desktop_button)
        else:
            assert button.master is desk.bar
        assert button.winfo_depth() == 24 and button.instate(["!disabled", "!active", "!pressed"]), (
            button.cget("text"), button.state(), button.winfo_depth())
        visible(button)
        w, h = button.winfo_width(), button.winfo_height()
        x, y = button.winfo_rootx(), button.winfo_rooty()
        px, py = button.winfo_pointerxy()
        assert not (x <= px < x + w and y <= py < y + h)
        # ZPixmap of this widget only. Retain neither images nor screen data.
        image = get_image(display, button.winfo_id(), 0, 0, w, h, 0xffffff, 2)
        assert image
        try:
            edge = [pixel(image, i, j) for j in (0, 1, h - 2, h - 1) for i in range(4, w - 4)]
            edge.extend(pixel(image, i, j) for i in (0, 1, w - 2, w - 1) for j in range(4, h - 4))
            # The clock can advance between the two samples.
            center = [] if button is desk.clock.button else [
                pixel(image, i, h // 2) for i in range(6, w - 6)]
            if focused:
                # Immediately inside the two border lines, along the
                # same straight runs. Exclude the same four-pixel corners.
                inside = [pixel(image, i, j) for j in (2, h - 3) for i in range(4, w - 4)]
                inside.extend(pixel(image, i, j) for i in (2, w - 3) for j in range(4, h - 4))
                return (x, y, w, h, center), edge, inside
            return (x, y, w, h, center), edge
        finally:
            destroy(image)

    def luminance(color):
        def linear(channel):
            v = channel / 255
            return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
        r, g, b = (linear(color >> shift & 255) for shift in (16, 8, 0))
        return .2126 * r + .7152 * g + .0722 * b

    origin = root.focus_get()
    assert origin and all(button != origin for button, _ in steps)
    display = connect(b":77")
    assert display
    try:
        idle = {button: sample(button) for button, _ in steps}
        for button, key in steps:
            if key:
                keys.press(*key)
            else:
                button.focus_set()
                root.update()
            assert root.focus_get() == button
            geometry, edge, inside = sample(button, focused=True)
            before, plain = idle[button]
            assert geometry == before and set(edge) == {0x000000}, (button, set(edge))
            ratio = (.05 + min(map(luminance, set(plain)))) / (.05 + luminance(edge[0]))
            assert ratio >= 7
            for other in idle:
                if other != button:
                    assert sample(other) == idle[other]
            name = "Clock" if button is desk.clock.button else button.cget("text")
            print("PASS status focus border" if status else "PASS focus border",
                  name, len(edge), "pixels, minimum", round(ratio, 2))
            bar = outside(button)
            assert len(inside) * 2 == len(edge)
            inner = min(set(inside), key=luminance)
            # The focused border was checked above against pure black.
            inner_ratio = (luminance(inner) + .05) / .05
            outer_ratio = (luminance(bar) + .05) / .05
            assert min(inner_ratio, outer_ratio) >= 3, (name, hex(inner), hex(bar))
            print(f"PASS adjacent focus {name} {len(inside)} inside {inner:06x} {inner_ratio:.2f}"
                  f" bar {bar:06x} {outer_ratio:.2f}")
        origin.focus_set()
        root.update()
        assert root.focus_get() == origin and all(sample(b) == idle[b] for b in idle)
    finally:
        close(display)


def item_menu(pkg, labels, *, pointer=False):
    rows = desk.items
    index = rows.get(0, "end").index(pkg.name)
    if pointer:
        _, y, _, height = rows.bbox(index)
        rows.event_generate("<ButtonRelease-3>", x=rows.winfo_width() - 8, y=y + height // 2)
        root.update()
    else:
        rows.focus_force()
        root.update()
        keys.press("F10", 1)
    assert desk.choice == pkg and rows.curselection() == (index,)
    menu = desk.dialog
    assert isinstance(menu, tk.Menu) and root.grab_current() == root.focus_get() == menu
    assert menu.grab_status() == "local" and menu.index("active") == 0
    assert [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)] == labels
    assert 0 <= menu.winfo_rootx() <= root.winfo_screenwidth() - menu.winfo_width()
    _, y, _, height = rows.bbox(index)
    assert rows.winfo_rooty() + y + height <= menu.winfo_rooty()
    assert menu.winfo_rooty() + menu.winfo_height() <= root.winfo_screenheight()


def setup_buttons(pkg, action):
    dialog, accept, cancel = desk.dialog, desk.accept, root.focus_get()
    assert dialog.title() == f"{action} {pkg.name}"
    assert dialog.grab_status() == "local" and root.grab_current() == dialog
    assert cancel is not None and cancel.master == accept.master and cancel.cget("text") == "Cancel", cancel
    assert accept.winfo_toplevel() == dialog and accept.cget("text") == action
    visible(cancel)
    visible(accept)
    keys.press("Tab")
    assert root.focus_get() == accept and root.grab_current() == dialog
    return cancel


def setup_change(pkg, *, install):
    action = "Install" if install else "Uninstall"
    if not desk.home_button:
        if install:
            ui.double_click(pkg.installer)
        else:
            ui.key(desk.remove, "space")
        ui.consent(f"{action}ed {pkg.name}")
        return

    def prompt():
        if install:
            ui.double_click(pkg.installer)
        elif pkg == ORBIT:
            item_menu(pkg, ["Open", "Pin to Start", "Pin to taskbar", "Uninstall"])
            keys.press("u")
        else:
            ui.key(desk.remove, "space")
        return setup_buttons(pkg, action)

    def state():
        return (tuple(catalog.applications()), desk.recent.copy(), app.channels(), desk.filter.get())

    def check_enter_guards(button):
        dialog = desk.dialog
        for key in ("Return", "KP_Enter"):
            for modifiers in (0x01, 0x04, 0x08, 0x40):  # Shift, Ctrl, Alt, Super
                keys.press(key, modifiers)
                assert desk.dialog == dialog and root.focus_get() == button
                assert root.grab_current() == dialog and not desk.busy.get()
            dialog.grab_release()
            keys.press(key)
            assert desk.dialog == dialog and not root.grab_current() and not desk.busy.get()
            dialog.grab_set()
        assert root.focus_get() == button and state() == before

    before = state()
    assert catalog.registered(pkg) != install and not desk.tasks
    if install:
        ui.choose(pkg.installer)
        assert desk.open_button.cget("text") == "Open"
        ui.key(desk.open_button, "Return")
        assert desk.dialog.title() == "Install " + pkg.name
        assert root.focus_get().cget("text") == "Cancel" and desk.open_button.instate(["disabled"])
        keys.press("Escape")
        assert not desk.dialog and not desk.busy.get() and state() == before
        assert not catalog.registered(pkg)
        print("PASS footer Open cancelled", pkg.name)
    cancel = prompt()
    keys.press("Tab", 1)
    assert root.focus_get() == cancel and root.grab_current() == desk.dialog
    check_enter_guards(cancel)
    dismiss, confirm = ("Return", "KP_Enter") if install else ("KP_Enter", "Return")
    keys.press(dismiss)
    assert not cancel.winfo_exists() and not desk.dialog and not root.grab_current()
    assert not desk.busy.get() and root.focus_get() == desk.items, root.focus_get()
    assert state() == before and catalog.registered(pkg) != install
    print("PASS setup Cancel, Tab, Shift+Tab, guarded", dismiss, "dismissed unchanged", action, pkg.name)

    if install:
        open_row(pkg)
        setup_buttons(pkg, action)
    else:
        prompt()
    assert root.focus_get() == desk.accept and state() == before
    check_enter_guards(desk.accept)
    if not install and pkg == ORBIT:
        print("PASS Start row requested Orbit removal consent")
    keys.press(confirm, 0x12)  # Caps Lock and Num Lock still permit an explicit choice.
    ui.wait(f"{action}ed {pkg.name}")
    assert catalog.registered(pkg) == install and not desk.dialog and not root.grab_current()
    assert desk.recent == before[1] and app.channels() == before[2] and not desk.tasks
    print("PASS setup fresh Cancel, Tab, guarded", confirm, "with locks completed", action, pkg.name)


def check_item_actions():
    ui.key(desk.files, "Return")
    assert not desk.pinned_button.winfo_viewable()
    keys.press("F10", 1)
    assert not desk.apps and not desk.dialog
    ui.key(desk.start, "Return")
    rows, before, history = desk.items, app.channels(), desk.recent.copy()
    ui.choose(desk.home_title)
    rows.focus_force()
    root.update()
    keys.press("F10", 1)
    assert not desk.dialog and desk.selected() == desk.home_title
    rows.event_generate("<ButtonRelease-3>", x=20, y=rows.winfo_height() - 6)
    root.update()
    assert not desk.dialog and desk.selected() == desk.home_title
    labels = ["Open", "Pin to Start", "Pin to taskbar", "Uninstall"]
    assert desk.pinned_button.instate(["disabled"])
    item_menu(SPROUT, labels, pointer=True)
    ui.choose(PEBBLE.name)
    keys.press("s")
    assert not desk.dialog and not desk.start_pins
    item_menu(SPROUT, labels, pointer=True)
    ui.choose(PEBBLE.name)
    keys.press("o")
    assert not desk.dialog and not desk.tasks and root.focus_get() == rows
    item_menu(PEBBLE, labels)
    catalog.set_pin(PEBBLE, True)
    keys.press("p")
    assert catalog.pinned(PEBBLE) and desk.pins[PEBBLE].winfo_viewable()
    assert desk.status.get() == "Check the app and pin in Start again."
    desk.toggle()
    root.update()
    assert not catalog.pinned(PEBBLE)
    print("PASS Start row guards for setup, Home, blank space, changed selection and pin")
    for pkg, peer in ((SPROUT, PEBBLE), (PEBBLE, SPROUT)):
        ui.choose(peer.name)
        item_menu(pkg, labels, pointer=True)
        keys.press("Escape")
        assert root.focus_get() == rows and not root.grab_current() and not desk.dialog
        assert not catalog.pinned(pkg)
        item_menu(pkg, labels)
        keys.press("p")
        assert catalog.pinned(pkg) and not catalog.pinned(peer) and desk.pins[pkg].winfo_viewable()
        item_menu(pkg, ["Open", "Pin to Start", "Unpin from taskbar", "Uninstall"])
        keys.press("s")
        assert catalog.pinned(pkg) and pkg.name in desk.start_pins
        item_menu(pkg, ["Open", "Unpin from Start", "Unpin from taskbar", "Uninstall"])
        keys.press("s")
        assert catalog.pinned(pkg) and pkg.name not in desk.start_pins
        item_menu(pkg, ["Open", "Pin to Start", "Unpin from taskbar", "Uninstall"])
        keys.press("p")
        assert not catalog.pinned(pkg) and not desk.pins[pkg].winfo_manager()
        item_menu(pkg, labels)
        keys.press("u")
        setup_buttons(pkg, "Uninstall")
        keys.press("Escape")
        assert not desk.dialog and not root.grab_current() and not desk.busy.get()
        assert catalog.registered(pkg) and catalog.registered(peer)
        assert app.channels() == before and not desk.tasks and desk.recent == history
        print("PASS Start row pointer, Escape, Pin, Unpin and cancelled Uninstall", pkg.name)
        item_menu(pkg, labels, pointer=True)
        m = desk.dialog
        m.event_generate("<ButtonRelease-1>", x=8, y=m.yposition(1) + 5)
        root.update()
        assert not catalog.pinned(pkg) and pkg.name in desk.start_pins
    assert desk.start_pins == [SPROUT.name, PEBBLE.name] and not desk.ready_names
    assert app.channels() == before and not desk.tasks and desk.recent == history
    print("PASS Start pins separate from taskbar, changed selection refused, Sprout Pebble")


def check_contrast():
    rows, field = desk.items, desk.search
    connect, get_image, pixel, destroy, close = pixel_tools()

    def color(widget, x, y):
        assert widget.winfo_viewable() and widget.winfo_depth() == 24
        assert 0 <= x < widget.winfo_width() and 0 <= y < widget.winfo_height()
        image = get_image(display, widget.winfo_id(), x, y, 1, 1, 0xffffff, 2)
        assert image
        try:
            return pixel(image, 0, 0)
        finally:
            destroy(image)

    def palette():
        _, y, _, height = rows.bbox(rows.curselection()[0])
        x = rows.winfo_width() - 20
        return (color(rows, x, rows.winfo_height() - 20), color(rows, x, y + height // 2),
                color(field, field.winfo_width() - 20, field.winfo_height() // 2) if desk.apps else None)

    def settings():
        return tuple(str(w.cget(k)) for w, options in (
            (rows.master, "background"), (desk.heading, "background foreground"), (field, "style"),
            (rows, "background foreground selectbackground selectforeground highlightcolor highlightbackground")
        ) for k in options.split())

    def state():
        return (root.focus_get(), desk.apps, desk.heading.cget("text"), desk.filter.get(),
                field.index("insert"), rows.get(0, "end"), rows.curselection(), rows.index("active"),
                rows.yview(), desk.choice, desk.status.get(), desk.open_button.cget("text"),
                tuple(catalog.applications()), desk.recent.copy(), desk.tasks.copy(), app.channels())

    def check_button(start, original, ordinary, preview):
        button = desk.contrast_button
        below = field if start else rows
        if start:
            keys.press("Down")
        assert root.focus_get() == rows
        keys.press("Tab", 1)
        assert root.focus_get() == button
        before = state()

        def check(active):
            visible(button)
            assert root.focus_get() == button and button.instate(["focus", "!disabled"])
            assert button.winfo_rootx() >= desk.heading.winfo_rootx() + desk.heading.winfo_width()
            assert button.winfo_rooty() + button.winfo_height() <= below.winfo_rooty()
            label = "Restore colors" if active else "High contrast"
            assert button.cget("text") == label + "   Ctrl+Alt+H"
            assert color(button, button.winfo_width() // 2, 0) == (0x00ffff if active else 0)
            assert state() == before and palette() == (preview if active else ordinary)
            assert (settings() == original) == (not active)

        button.grab_set()
        button.invoke()
        button.grab_release()
        check(False)
        desk.busy.set(True)
        try:
            button.invoke()
        finally:
            desk.busy.set(False)
        check(False)
        keys.press("Return", 0x04)
        check(False)
        for key, undo in (("Return", "Escape"), ("space", "KP_Enter")):
            keys.press(key)
            check(True)
            keys.press(undo)
            check(False)
        for active in (True, False):
            for event in ("Enter", "Motion", "ButtonPress-1"):
                button.event_generate(f"<{event}>", x=8, y=8)
            root.update()
            assert button.instate(["pressed"]) and palette() == (ordinary if active else preview)
            button.event_generate("<ButtonRelease-1>", x=8, y=8)
            button.event_generate("<Leave>", x=8, y=8)
            root.update()
            check(active)
        keys.press("Tab")
        assert root.focus_get() == rows and state()[1:] == before[1:]
        print("PASS contrast button", "Start" if start else "Setup files",
              "Tab, keyboard, pointer, focus 000000/00ffff")

    display = connect(b":77")
    assert display
    try:
        for start in (False, True):
            if start:
                ui.key(desk.start, "space")
                for char in "peb":
                    keys.press(char)
                keys.press("Left")
                assert field.index("insert") == 2 and desk.selected() == PEBBLE.name
            else:
                rows.focus_force()
                ui.choose(SPROUT.installer)
            target = field if start else rows
            assert desk.apps == start and root.focus_get() == target
            before, original, ordinary = state(), settings(), palette()
            assert ordinary == (0xffffff, 0x1267ad, 0xffffff if start else None), ordinary
            target.grab_set()
            keys.press("h", 0x0c)
            target.grab_release()
            assert settings() == original and state() == before
            keys.press("h", 0x4c)
            assert settings() == original and state() == before
            keys.press("h", 0x0c)
            assert state() == before and settings() != original
            preview = palette()
            assert preview == (0, 0xffff00, 0 if start else None), preview
            assert rows.winfo_rgb(rows.cget("foreground")) == (65535,) * 3
            assert rows.winfo_rgb(rows.cget("selectforeground")) == (0,) * 3
            assert rows.winfo_rgb(desk.heading.cget("foreground")) == (65535,) * 3
            if start:
                style = ttk.Style(root)
                assert style.lookup(field.cget("style"), "foreground", field.state()) == "#ffffff"
                keys.press("Escape")
            else:
                keys.press("h", 0x0c)
            assert not keys.errors and not desk.dialog and not root.grab_current()
            assert state() == before and settings() == original and palette() == ordinary
            print("PASS contrast", "Start filter Escape" if start else "Setup files toggle",
                  "ffffff/1267ad to 000000/ffff00 and back")
            check_button(start, original, ordinary, preview)
        keys.press("Escape")
        assert not desk.apps and root.focus_get() == rows
    finally:
        close(display)


def check_start_controls():
    from home import NAME

    assert not desk.recent_button.winfo_viewable()
    ui.key(desk.start, "space")
    assert desk.recent_button.winfo_viewable() and desk.recent_button.instate(["disabled"])
    desk.recent_button.invoke()
    assert not desk.dialog and not desk.ready_names
    rows = tuple(catalog.applications())
    assert NAME not in rows and desk.items.get(0, "end") == (*rows, NAME)
    ui.choose(SPROUT.name)
    assert desk.choice == SPROUT and desk.pin.winfo_viewable() and desk.remove.instate(["!disabled"])
    ui.choose(NAME)
    assert desk.open_button.instate(["!disabled"]) and desk.remove.instate(["disabled"])
    assert desk.choice is None and not desk.pin.winfo_manager()
    desk.toggle()
    desk.uninstall()
    assert not desk.dialog and not desk.tasks and not catalog.pinned(SPROUT)
    assert tuple(catalog.applications()) == rows
    keys.press("Escape")
    assert not desk.apps and NAME not in desk.items.get(0, "end")
    assert desk.files.cget("text") == "Setup files" and desk.heading.cget("text").startswith("Setup files")
    assert desk.home_button.cget("text") == NAME
    check_bar(tab=True)
    desk.view_button.invoke()
    assert not desk.dialog and not root.grab_current()
    check_cues([(desk.start, None), (desk.search_button, ("Tab",)),
                (desk.home_button, ("Tab",)), (desk.files, ("Tab",))])
    check_search_button(SPROUT, pointer=True)
    button, mark, hint = desk.home_button, desk.folder_mark, desk.icon_hint
    side = round(12 * desk.scale)
    assert root.tk.splitlist(button.cget("image")) == (str(mark),)
    assert mark.width() == mark.height() == side and mark.transparency_get(side - 1, 0)
    assert mark.get(0, 0) == (23, 50, 75) and mark.get(side // 2, side // 2) == (246, 196, 82)
    button.event_generate("<Enter>", x=6, y=6)
    root.update()
    visible(hint)
    assert hint.cget("text") == NAME + " (Win+E)" and desk.icon_target == button
    assert hint.winfo_rooty() + hint.winfo_height() < button.winfo_rooty()
    button.event_generate("<Leave>", x=6, y=6)
    root.update()
    assert not hint.winfo_ismapped()
    keys.press("t", 0x40)
    assert root.focus_get() == button and desk.icon_target == button
    visible(hint)
    assert hint.cget("text") == NAME + " (Win+E)"
    keys.press("Escape")
    assert root.focus_get() == button and not hint.winfo_ismapped()
    print("PASS Explorer folder hover, Win+T and Escape, icon and button px", side, button.winfo_width())
    print("PASS Start Explorer separate from Files and Sprout pin and removal")

    keys.press("Escape", 0x05)  # Ctrl+Shift+Escape is a different shortcut.
    assert not desk.apps and root.focus_get() == desk.home_button
    assert desk.status.get() == "Task Manager is unavailable in this session."
    keys.press("Escape", 0x04)
    assert desk.apps and root.focus_get() == desk.search
    keys.press("s")
    assert desk.filter.get() == "s" and desk.selected() == SPROUT.name
    keys.press("Escape", 0x04)
    assert root.focus_get() == desk.search and not desk.filter.get()
    ui.key(desk.files, "Return")
    assert not desk.apps and root.focus_get() == desk.items
    writes = []
    trace = desk.filter.trace_add("write", lambda *_: writes.append(desk.filter.get()))
    ui.key(desk.start, "Return")
    desk.filter.trace_remove("write", trace)
    assert writes == [""] and desk.apps and root.focus_get() == desk.search
    print("PASS Ctrl+Escape focus, first letter, modifier guard and Enter on both buttons")

    ui.choose(SPROUT.name)
    ui.key(desk.remove, "space")
    dialog = desk.dialog
    setup_buttons(SPROUT, "Uninstall")
    assert desk.contrast_button.instate(["disabled"])
    desk.contrast_button.invoke()
    assert not desk.contrast_restore
    keys.press("Escape", 0x04)
    assert desk.dialog is dialog and root.grab_current() == dialog and root.focus_get() == desk.accept
    assert desk.selected() == SPROUT.name and not desk.busy.get()
    keys.press("Escape")
    assert not desk.dialog and tuple(catalog.applications()) == rows
    print("PASS Ctrl+Escape preserved removal consent, Escape dismissed without removal")


def check_home(editor):
    from dispatch import HOME
    from home import HOME_PROVIDER, NAME

    explorer, other = "org.concordnt.Explorer.desktop", "other.desktop"
    defaults = HOME / "settings/mimeapps.list"
    entries = HOME / "data/applications"
    defaults.parent.mkdir(exist_ok=True)
    entries.mkdir(parents=True, exist_ok=True)
    files = (defaults, entries / explorer, entries / other)
    marker = HOME / "unexpected-handler"
    assert not any(path.exists() for path in (*files, marker))
    original = Path("/lab/apps/explorer", explorer).read_bytes()
    files[1].write_bytes(original)
    files[2].write_text("[Desktop Entry]\nType=Application\nName=Other\n"
                        f"Exec=/usr/bin/touch {marker}\nMimeType=inode/directory;\n")

    def select(name):
        defaults.write_text("[Default Applications]\ninode/directory=" + name + ";\n"
                            "[Added Associations]\ninode/directory=" + other + ";" + explorer + ";\n")

    calls = []
    observing = True

    def observe(event, args):
        if observing and event == "subprocess.Popen":
            calls.append(args[1])

    sys.addaudithook(observe)
    history = desk.recent.copy()
    channels = app.channels()
    select(other)
    original_selection = desk.filter.get(), desk.selected()
    editor.button.focus_force()  # Target the shell on the private display.
    root.update()
    keys.press("Escape", 0x04)
    assert root.focus_get() == desk.search and not desk.filter.get()
    keys.press("p")
    keys.press("b", 0x40)
    assert root.focus_get() == desk.clock.button
    keys.press("Escape")
    assert root.focus_get() == desk.search
    assert desk.filter.get() == "p" and desk.files.instate(["disabled"])
    # A synthetic key goes to the focus owner, even when generated on a
    # different widget. Target the disabled button, never the first result.
    ui.key(desk.files, "Return")
    assert desk.apps and desk.filter.get() == "p" and locked(PEBBLE)
    assert not calls and desk.tasks == {PEBBLE: editor} and app.channels() == channels
    panel = app.shortcut("r")
    keys.press("Escape", 0x04)
    desk.start.invoke()
    panel.value.set("pending")
    editor.button.event_generate("<ButtonRelease-3>", x=5, y=5)
    desk.start.event_generate("<ButtonRelease-3>", x=5, y=5)
    keys.press("x", 0x40)
    keys.press("d", 0x40)
    keys.press("m", 0x40)
    keys.press("M", 0x41)
    keys.press("b", 0x40)
    assert root.focus_get() == panel.entry and desk.status_origin is None
    keys.press("a", 0x40)
    assert desk.notices.button.instate(["disabled"])
    desk.notices.button.invoke()
    keys.press("d", 0x48)
    assert desk.clock.button.instate(["disabled"])
    desk.clock.button.invoke()
    assert desk.sound.instate(["disabled"])
    desk.sound.invoke()
    assert desk.more.instate(["disabled"])
    desk.more.invoke()
    keys.press("1", 0x40)
    keys.press("2", 0x40)
    assert desk.desktop_button.instate(["disabled"])
    desk.desktop_button.invoke()
    assert desk.view_button.instate(["disabled"])
    desk.view_button.invoke()
    assert desk.search_button.instate(["disabled"])
    desk.search_button.invoke()
    assert panel.value.get() == "pending", panel.value.get()
    keys.press("Tab", 0x40)
    keys.press("ISO_Left_Tab", 0x41)
    assert root.focus_get() == panel.entry and panel.value.get() == "pending"
    keys.press("Tab", 0x08)
    assert desk.dialog is panel.root and root.grab_current() == panel.run
    assert editor.phase == "shown" and not desk.desktop_hidden
    assert desk.dialog is panel.root and panel.run and root.grab_current() == panel.run
    assert desk.filter.get() == "p" and desk.home_button.instate(["disabled"])
    desk.home_button.invoke()
    desk.search.event_generate("<KeyPress>", keysym="e", state=0x40)
    root.update()
    assert not calls and not desk.busy.get() and root.focus_get() == panel.entry
    keys.press("Escape")
    assert not desk.dialog and root.focus_get() == desk.search
    keys.press("Down")
    assert root.focus_get() == desk.items
    keys.press("Escape")
    assert root.focus_get() == editor.button and (desk.filter.get(), desk.selected()) == original_selection
    assert desk.start_return is None and desk.files.instate(["disabled"])
    assert not calls and desk.recent == history and app.channels() == channels and locked(PEBBLE)
    print("PASS Escape from Start results after Run restores the editing task and query")
    keys.press("Escape", 0x04)
    assert root.focus_get() == desk.search

    def trigger(expected):
        before = [path.read_bytes() for path in files]
        desk.filter.set("pebble")
        desk.search.selection_range(1, 3)
        desk.search.icursor(3)
        count = len(calls)
        for _ in range(2):
            desk.search.event_generate("<KeyPress>", keysym="e", state=0x40)
            assert desk.busy.get()
        until(lambda: not desk.busy.get())
        assert desk.status.get() == expected, desk.status.get()
        assert calls[count:] == [[HOME_PROVIDER]] and not marker.exists()
        assert [path.read_bytes() for path in files] == before
        assert desk.tasks == {PEBBLE: editor} and editor.phase == "shown" and locked(PEBBLE)
        assert app.channels() == channels and desk.recent == history
        assert root.focus_get() == desk.search and desk.filter.get() == "pebble"
        assert [desk.search.index(i) for i in ("sel.first", "sel.last", "insert")] == [1, 3, 3]
        keys.press("x")
        assert desk.filter.get() == "pxble"
        print("PASS local Win+E", expected, "one call, selection and typing intact")

    trigger("Concord Explorer is not the selected folder handler.")
    select(explorer)
    files[1].write_bytes(original.replace(b"Exec=concord-explorer --desktop %u", b"Exec=/bin/false"))
    trigger("Cannot open Home. Check the Explorer installation.")
    files[1].write_bytes(original)
    trigger("Concord Explorer closed")
    print("PASS Home under Run refused, original Pebble task and lock retained")

    def request(panel, control, code):
        before = [path.read_bytes() for path in files]
        count = len(calls)
        assert root.focus_get() == control
        control.event_generate("<KeyPress-Return>")
        child = panel.child
        assert child and desk.recent == history
        # Completion owns the panel. Ignore another Open or an early close.
        panel.open_home("explorer")
        panel.close_run()
        panel.close()
        assert desk.dialog is panel.root and panel.child is child
        until(lambda: panel.child is None)
        assert child.returncode == code and calls[count:] == [[HOME_PROVIDER]]
        assert [path.read_bytes() for path in files] == before and not marker.exists()
        assert app.channels() == channels and desk.tasks == {PEBBLE: editor} and locked(PEBBLE)
        if code:
            modal = panel.modal
            assert modal and desk.recent == history
            keys.press("Escape", 0x04)
            assert panel.modal is modal and root.grab_current() == modal
            keys.press("Escape")
            assert not panel.modal and desk.dialog is panel.root

    select(other)
    panel = app.shortcut("s")
    panel.query.set("explor")
    root.update()
    keys.press("2", 0x40)
    assert panel.query.get() == "explor" and not desk.busy.get()
    assert panel.results.get(0, "end") == ("Concord Explorer",)
    visible(panel.home_button)
    ui.key(panel.search, "Down")
    request(panel, panel.results, 3)
    assert root.focus_get() == panel.search and panel.query.get() == "explor"
    select(explorer)
    keys.press("Down")
    request(panel, panel.results, 0)
    assert root.focus_get() == panel.results and desk.recent == history
    keys.press("Escape")
    assert not desk.dialog and root.focus_get() == desk.search
    print("PASS Home Search refusal, correction, return to result, no history")

    select(other)
    panel = app.shortcut("r")
    count = len(calls)
    panel.value.set("explorer /")
    ui.key(panel.entry, "Return")
    assert panel.modal and not panel.child and len(calls) == count
    keys.press("Escape")
    assert root.focus_get() == panel.entry and panel.value.get() == "explorer /"
    for key in ("End", "BackSpace", "BackSpace"):
        keys.press(key)
    assert panel.value.get() == "explorer"
    request(panel, panel.entry, 3)
    assert root.focus_get() == panel.entry and panel.value.get() == "explorer"
    select(explorer)
    request(panel, panel.entry, 0)
    assert not desk.dialog and root.focus_get() == desk.search
    assert desk.recent == ["explorer"] + history and desk.filter.get() == "pxble"
    panel = app.shortcut("r")
    assert panel.value.get() == "explorer"
    keys.press("Escape")
    assert not desk.dialog and not keys.errors
    print("PASS Home Run argument refused, keyboard correction, one success recalled")

    def open_entry(expected, *, pointer=False, taskbar=False):
        before = [path.read_bytes() for path in files]
        count = len(calls)
        query = desk.filter.get()
        opener = desk.home_button if taskbar else desk.items
        assert root.focus_get() == opener and desk.home_button.instate(["!disabled"])
        if pointer and taskbar:
            for event in ("Enter", "ButtonPress-1", "ButtonRelease-1", "Leave"):
                opener.event_generate("<" + event + ">", x=6, y=6)
        elif pointer:
            index = desk.items.get(0, "end").index(NAME)
            desk.items.see(index)
            root.update()
            x, y, _, height = desk.items.bbox(index)
            ui.stamp += 1000
            for _ in range(2):
                ui.stamp += 80
                for kind in ("Press", "Release"):
                    desk.items.event_generate("<Button" + kind + "-1>", x=x + 4, y=y + height // 2,
                                              time=ui.stamp, rootx=100, rooty=100)
        else:
            keys.press("Return")
        assert desk.busy.get() and desk.open_button.instate(["disabled"])
        assert desk.home_button.instate(["disabled"])
        assert desk.icon_target != desk.home_button
        desk.home_button.invoke()
        opener.event_generate("<KeyPress>", keysym="Escape", state=0x04)
        opener.event_generate("<KeyPress>", keysym="x", state=0x40)
        opener.event_generate("<KeyPress>", keysym="d", state=0x40)
        assert editor.phase == "shown" and not desk.desktop_hidden
        desk.start.event_generate("<ButtonRelease-3>", x=5, y=5)
        editor.button.event_generate("<ButtonRelease-3>", x=5, y=5)
        assert not desk.dialog and desk.busy.get() and desk.filter.get() == query
        assert desk.desktop_button.instate(["disabled"])
        desk.desktop_button.invoke()
        until(lambda: not desk.busy.get())
        assert desk.status.get() == expected, desk.status.get()
        assert calls[count:] == [[HOME_PROVIDER]] and not marker.exists()
        assert [path.read_bytes() for path in files] == before
        assert root.focus_get() == opener and desk.filter.get() == query
        assert desk.selected() == desk.items.get("active") == (PEBBLE.name if taskbar else NAME)
        assert desk.open_button.instate(["!disabled"]) and desk.remove.instate(["disabled"])
        assert not desk.dialog and desk.home_button.instate(["!disabled"])
        if taskbar:
            assert desk.choice == PEBBLE and desk.pin.instate(["disabled"])
        else:
            assert not desk.pin.winfo_manager() and desk.choice is None
        assert desk.tasks == {PEBBLE: editor} and editor.phase == "shown" and locked(PEBBLE)
        assert app.channels() == channels and desk.recent == ["explorer"] + history

    select(other)
    ui.key(desk.start, "space")
    desk.search.insert(0, "eXpLor")
    keys.press("Down")
    assert desk.items.get(0, "end") == (NAME,) and root.focus_get() == desk.items
    open_entry("Concord Explorer is not the selected folder handler.")
    select(explorer)
    open_entry("Concord Explorer closed")
    print("PASS Start Explorer filtered refusal and keyboard reopen on the same row")
    ui.key(desk.start, "space")
    keys.press("Down")
    assert desk.selected() != NAME and not desk.filter.get()
    open_entry("Concord Explorer closed", pointer=True)
    open_entry("Concord Explorer closed")
    print("PASS Start Explorer unfiltered double-click, keyboard reopen, task and history intact")

    desk.filter.set("peb")
    ui.key(desk.search, "Down")
    keys.press("t", 0x40)
    assert root.focus_get() == editor.button
    keys.press("Left")
    select(other)
    open_entry("Concord Explorer is not the selected folder handler.", taskbar=True)
    select(explorer)
    open_entry("Concord Explorer closed", taskbar=True, pointer=True)
    open_entry("Concord Explorer closed", taskbar=True)
    keys.press("Right")
    assert root.focus_get() == editor.button and desk.filter.get() == "peb"
    print("PASS taskbar Explorer refusal, click and Enter, return to Pebble with query intact")
    print("PASS Start shortcut guarded during Run, errors and Home, setup locked beside Pebble")

    def links(pointer=False):
        if pointer:
            for event in ("ButtonPress-3", "ButtonRelease-3"):
                desk.start.event_generate("<" + event + ">", x=5, y=5)
            root.update()
        else:
            keys.press("x", 0x40)
        menu = desk.dialog
        assert isinstance(menu, tk.Menu) and root.focus_get() == root.grab_current() == menu
        assert menu.grab_status() == "local" and menu.index("active") == 0 and menu.index("end") == 7
        labels = [menu.entrycget(i, "label") for i in range(8)]
        assert labels == [NAME, "Search", "Run…", "Device Manager (unavailable)",
                          "Network Connections (unavailable)", "Task Manager (unavailable)",
                          "Settings (unavailable)", "Desktop"]
        for i, letter in enumerate("ESRMWTND"):
            assert int(menu.entrycget(i, "underline")) == labels[i].upper().index(letter)
        assert 0 <= menu.winfo_rootx() == desk.start.winfo_rootx()
        assert menu.winfo_rootx() + menu.winfo_width() <= root.winfo_screenwidth()
        assert 0 <= menu.winfo_rooty() < menu.winfo_rooty() + menu.winfo_height() <= desk.start.winfo_rooty()
        return menu

    count = len(calls)
    menu = links()
    keys.press("Up")
    assert menu.index("active") == 7
    keys.press("Down")
    assert menu.index("active") == 0
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == editor.button
    menu = links(pointer=True)
    y = menu.yposition(1) + 5
    for event in ("Motion", "ButtonPress-1", "ButtonRelease-1"):
        menu.event_generate("<" + event + ">", x=10, y=y)
    root.update()
    assert not menu.winfo_exists() and desk.dialog is desk.panel.root
    assert root.grab_current() == desk.panel.root and root.focus_get() == desk.panel.search
    desk.panel.query.set("draft")
    keys.press("x", 0x40)
    assert desk.panel.query.get() == "draft" and root.grab_current() == desk.panel.root
    keys.press("Escape")
    assert not desk.dialog and root.focus_get() == editor.button
    menu = links()
    keys.press("Down")
    keys.press("Down")
    assert menu.index("active") == 2
    keys.press("Return")
    assert not menu.winfo_exists() and desk.dialog is desk.panel.root
    assert root.grab_current() == desk.panel.run and root.focus_get() == desk.panel.entry
    assert desk.panel.value.get() == "explorer" and len(calls) == count
    keys.press("Escape")
    assert not desk.dialog and root.focus_get() == editor.button
    print("PASS Win+X wraps and restores focus, Start right-click Search, keyboard Run, local grabs")

    menu = links()
    for letter, state in (("z", 0), ("e", 0x40), ("s", 0x04), ("r", 0x08), ("e", 0x01),
                          ("d", 0x40), ("t", 0x04)):
        keys.press(letter, state)
        assert desk.dialog is menu and root.grab_current() == root.focus_get() == menu
        assert menu.index("active") == 0 and len(calls) == count
    keys.press("s")
    assert not menu.winfo_exists() and root.focus_get() == desk.panel.search
    for letter in "ers":
        keys.press(letter)
    assert desk.panel.query.get() == "ers" and root.grab_current() == desk.panel.root
    keys.press("Escape")
    assert not desk.dialog and root.focus_get() == editor.button
    menu = links()
    keys.press("r")
    assert not menu.winfo_exists() and root.focus_get() == desk.panel.entry
    assert desk.panel.value.get() == "explorer" and root.grab_current() == desk.panel.run
    keys.press("Escape")
    assert not desk.dialog and root.focus_get() == editor.button and len(calls) == count
    print("PASS Win+X underlined keys, modified and unknown keys ignored, Search typing and Run recall")

    requests = editor.requests
    for key, title in (("m", "Device Manager"), ("w", "Network Connections"),
                       ("t", "Task Manager"), ("n", "Settings")):
        menu = links()
        keys.press(key)
        assert not menu.winfo_exists() and not desk.dialog and not root.grab_current()
        assert root.focus_get() == editor.button and desk.filter.get() == "peb"
        assert desk.status.get() == title + " is unavailable in this session."
        assert editor.requests == requests and editor.phase == "shown" and locked(PEBBLE)
        assert app.channels() == channels and desk.recent == ["explorer"] + history and len(calls) == count
    print("PASS Win+X M W T N unavailable, no requests, focus and editor intact")

    def explorer_link(handler, expected, key):
        select(handler)
        before = [path.read_bytes() for path in files]
        count = len(calls)
        menu = links()
        if key == "e":
            keys.press("Down")
            assert menu.index("active") == 1
        keys.press(key)
        assert not menu.winfo_exists() and not desk.dialog and not root.grab_current()
        until(lambda: not desk.busy.get())
        assert desk.status.get() == expected and calls[count:] == [[HOME_PROVIDER]]
        assert not marker.exists() and [path.read_bytes() for path in files] == before
        assert root.focus_get() == editor.button and desk.filter.get() == "peb"
        assert desk.tasks == {PEBBLE: editor} and editor.phase == "shown" and locked(PEBBLE)
        assert app.channels() == channels and desk.recent == ["explorer"] + history

    explorer_link(other, "Concord Explorer is not the selected folder handler.", "Return")
    explorer_link(explorer, "Concord Explorer closed", "Return")
    print("PASS Win+X Explorer refusal and success, one call each, Run and worker guards, editor intact")
    explorer_link(explorer, "Concord Explorer closed", "e")
    print("PASS Win+X E opens Explorer once with Search highlighted, same editor and history")
    for handler, expected in ((other, "Concord Explorer is not the selected folder handler."),
                              (explorer, "Concord Explorer closed")):
        select(handler)
        count = len(calls)
        requests = editor.requests
        for digit in "112":
            editor.button.event_generate("<KeyPress>", keysym=digit, state=0x40)
            assert desk.busy.get() and editor.requests == requests
            assert desk.view_button.instate(["disabled"])
            desk.view_button.invoke()
            assert desk.search_button.instate(["disabled"])
            desk.search_button.invoke()
            assert not desk.dialog
        until(lambda: not desk.busy.get())
        assert calls[count:] == [[HOME_PROVIDER]] and desk.status.get() == expected
        assert not marker.exists() and root.focus_get() == editor.button and locked(PEBBLE)
        assert desk.tasks == {PEBBLE: editor} and desk.filter.get() == "peb"
        assert app.channels() == channels and desk.recent == ["explorer"] + history
    observing = False
    print("PASS Win+1 Explorer refusal and success, busy and dialog guards, one call each")


def check_minimize(first, second, *, partial=False):
    a, b = desk.tasks[first], desk.tasks[second]
    channels, history, query = app.channels(), desk.recent.copy(), desk.filter.get()
    counts = a.requests, b.requests
    assert not desk.minimized and not desk.desktop_hidden
    assert b.phase == "shown" and a.phase == ("hidden" if partial else "shown")

    def press(key, state):
        desk.search.focus_force()
        root.update()
        desk.search.event_generate("<KeyPress>", keysym=key, state=state)

    press("M", 0x41)  # No group yet.
    press("m", 0x44)  # Ctrl+Win+M is a different command.
    assert counts == (a.requests, b.requests)
    press("m", 0x40)
    hidden = {b} if partial else {a, b}
    assert desk.minimized == hidden and all(t.phase == "hiding" for t in hidden)
    desk.search.event_generate("<KeyPress>", keysym="M", state=0x41)
    assert desk.minimized == hidden and all(t.phase == "hiding" for t in hidden)
    until(lambda: a.phase == b.phase == "hidden")
    press("m", 0x40)
    assert desk.minimized == hidden and not desk.desktop_hidden
    assert (a.requests, b.requests) == (counts[0] + int(not partial), counts[1] + 1)
    if not partial:
        # Manual restore removes a from undo. Win+D can hide it separately.
        a.button.invoke()
        until(lambda: a.phase == "shown")
        assert desk.minimized == {b}
        press("d", 0x40)
        until(lambda: a.phase == "hidden")
        assert desk.desktop_hidden == {a} and desk.minimized == {b}
    press("M", 0x41)
    until(lambda: b.phase == "shown")
    assert not desk.minimized and a.phase == "hidden"
    if not partial:
        press("d", 0x40)
        until(lambda: a.phase == "shown")
    assert not desk.desktop_hidden and desk.tasks == {first: a, second: b}
    assert (a.requests, b.requests) == (counts[0] + (0 if partial else 4), counts[1] + 2)
    assert not list(a.channel.iterdir()) and not list(b.channel.iterdir())
    assert locked(first) and locked(second) and app.channels() == channels
    assert desk.recent == history and desk.filter.get() == query
    print("PASS Win+M repeat and undo", first.name, second.name,
          "prior hide" if partial else "separate Win+D group")


def check_minimize_others(first, second):
    keep, peer = desk.tasks[first], desk.tasks[second]
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    counts = keep.requests, peer.requests
    assert keep.phase == peer.phase == "shown"
    assert not desk.desktop_hidden and not desk.minimized

    def press(state=0x40):
        keep.button.event_generate("<KeyPress>", keysym="Home", state=state)

    keep.button.focus_force()
    root.update()
    press(0x44)
    press(0x41)
    assert counts == (keep.requests, peer.requests)
    press()
    press()  # No second request while the first one is pending.
    assert keep.phase == "shown" and peer.phase == "hiding" and peer.hidden_for is keep
    until(lambda: peer.phase == "hidden")
    assert root.focus_get() == keep.button
    keys.press("r", 0x40)
    panel = desk.panel
    assert root.grab_current() == panel.run
    keys.press("Home", 0x40)
    assert peer.requests == counts[1] + 1 and peer.hidden_for is keep
    keys.press("Escape")
    assert root.focus_get() == keep.button

    # Show Desktop or Minimize All operates on the remaining window only.
    desktop = first is SPROUT
    group = desk.desktop_hidden if desktop else desk.minimized
    keys.press("d" if desktop else "m", 0x40)
    until(lambda: keep.phase == "hidden")
    assert group == {keep} and peer.hidden_for is keep
    desk.search.focus_force()
    root.update()
    keys.press("d" if desktop else "M", 0x40 if desktop else 0x41)
    until(lambda: keep.phase == "shown")
    assert not group and peer.phase == "hidden" and peer.hidden_for is keep
    keep.button.focus_force()
    root.update()
    press()
    press()
    assert peer.phase == "restoring" and peer.hidden_for is None
    until(lambda: peer.phase == "shown")
    assert root.focus_get() == keep.button and keep.phase == "shown"

    # Manual restore supersedes the shortcut. A later manual hide must survive it.
    press()
    until(lambda: peer.phase == "hidden")
    assert peer.hidden_for is keep
    peer.button.invoke()
    until(lambda: peer.phase == "shown")
    assert peer.hidden_for is None
    peer.button.invoke()
    until(lambda: peer.phase == "hidden")
    keep.button.focus_force()
    root.update()
    press()
    assert peer.phase == "hidden" and keep.phase == "shown"
    peer.button.invoke()
    until(lambda: peer.phase == "shown")
    assert (keep.requests, peer.requests) == (counts[0] + 2, counts[1] + 6)
    assert desk.tasks == {first: keep, second: peer} and locked(first) and locked(second)
    assert not desk.desktop_hidden and not desk.minimized
    assert not list(keep.channel.iterdir()) and not list(peer.channel.iterdir())
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    print("PASS Win+Home focus and undo, Run and manual hide preserved", first.name,
          second.name, "Win+D" if desktop else "Win+M")


def check_show_desktop(first, second, *, partial=False):
    a, b = desk.tasks[first], desk.tasks[second]
    channels, history, query = app.channels(), desk.recent.copy(), desk.filter.get()
    assert not desk.desktop_hidden and b.phase == "shown"
    assert a.phase == ("hidden" if partial else "shown")

    def toggle():
        # Target the shell on bare Xvfb even after a client took focus.
        desk.search.focus_force()
        root.update()
        desk.search.event_generate("<KeyPress>", keysym="d", state=0x40)

    toggle()
    hidden = {b} if partial else {a, b}
    assert desk.desktop_hidden == hidden and all(t.phase == "hiding" for t in hidden)
    assert desk.view_button.instate(["disabled"])
    desk.view_button.invoke()
    assert not desk.dialog
    assert desk.search_button.instate(["disabled"])
    desk.search_button.invoke()
    assert not desk.dialog
    # Repeat before Tk can observe the first acknowledgement.
    desk.search.event_generate("<KeyPress>", keysym="d", state=0x40)
    assert desk.desktop_hidden == hidden and all(t.phase == "hiding" for t in hidden)
    until(lambda: a.phase == b.phase == "hidden")

    assert desk.view_button.instate(["!disabled"])
    manual = first is SPROUT and not partial
    if manual:
        # An explicit restore and hide take this window out of the return set.
        a.button.invoke()
        until(lambda: a.phase == "shown")
        a.button.invoke()
        until(lambda: a.phase == "hidden")
        assert desk.desktop_hidden == {b}
    toggle()
    until(lambda: b.phase == "shown" and a.phase in ("shown", "hidden"))
    assert not desk.desktop_hidden and a.phase == ("hidden" if partial or manual else "shown")
    if manual:
        a.button.invoke()
        until(lambda: a.phase == "shown")
    assert desk.tasks == {first: a, second: b} and locked(first) and locked(second)
    assert not list(a.channel.iterdir()) and not list(b.channel.iterdir())
    assert app.channels() == channels and desk.recent == history and desk.filter.get() == query
    print("PASS Win+D", first.name, second.name, "preserved",
          "prior hide" if partial else "manual hide" if manual else "both windows")


def check_quick_desktop(first, second, *, partial):
    a, b = desk.tasks[first], desk.tasks[second]
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    counts = a.requests, b.requests
    assert not desk.desktop_hidden and not desk.minimized
    assert a.phase == ("hidden" if partial else "shown") and b.phase == "shown"
    # Use the menu on a different half of each hide/restore cycle.
    routes = ("keyboard", "Win+D") if partial else ("Win+D", "pointer")
    for hide, route in zip((True, False), routes):
        b.button.focus_force()
        root.update()
        if route == "keyboard":
            keys.press("x", 0x40)
            keys.press("d")
        elif route == "pointer":
            for event in ("ButtonPress-3", "ButtonRelease-3"):
                desk.start.event_generate("<" + event + ">", x=5, y=5)
            root.update()
            menu = desk.dialog
            last = menu.index("end")
            assert menu.entrycget(last, "label") == "Desktop"
            for event in ("Motion", "ButtonPress-1", "ButtonRelease-1"):
                menu.event_generate("<" + event + ">", x=10, y=menu.yposition(last) + 5)
            root.update()
        else:
            keys.press("d", 0x40)
        assert not desk.dialog and not root.grab_current()
        until(lambda: b.phase == ("hidden" if hide else "shown") and
              a.phase == ("hidden" if partial or hide else "shown"))
        expected = {b} if partial else {a, b}
        assert desk.desktop_hidden == (expected if hide else set()) and not desk.minimized
    assert (a.requests, b.requests) == (counts[0] + (0 if partial else 2), counts[1] + 2)
    assert desk.tasks == {first: a, second: b} and locked(first) and locked(second)
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    print("PASS Win+X Desktop", "D hides Sprout, Win+D keeps prior hide" if partial else
          "Win+D hides both, Start right-click restores both")


def check_edge(first, second):
    a, b = desk.tasks[first], desk.tasks[second]
    before = app.channels(), desk.recent.copy(), desk.filter.get()
    edge, hint = desk.desktop_button, desk.desktop_hint
    desk.search.focus_force()
    root.update()
    assert edge.instate(["!disabled"]) and not hint.winfo_viewable(), (
        edge.state(), desk.edge_hover, root.focus_get() == desk.search, hint.winfo_viewable())
    x, y = edge.winfo_width() - 2, edge.winfo_height() - 2
    edge.event_generate("<Enter>", x=x, y=y)
    root.update()
    visible(hint)
    assert hint.cget("text") == "Show desktop (Win+D)"
    assert hint.winfo_rooty() + hint.winfo_height() < edge.winfo_rooty()
    for event in ("ButtonPress-1", "ButtonRelease-1", "Leave"):
        edge.event_generate("<" + event + ">", x=x, y=y)
    assert edge.instate(["disabled"]) and desk.desktop_hidden == {a, b}
    until(lambda: a.phase == b.phase == "hidden")
    assert edge.instate(["!disabled"]) and edge.cget("text") == "Restore windows"
    if display_mode:
        visible(desk.clock.button)
    b.stop.focus_force()
    root.update()
    keys.press("Tab")
    if desk.more.winfo_viewable():
        assert root.focus_get() == desk.more
        keys.press("Tab")
    if desk.sound.winfo_viewable():
        assert root.focus_get() == desk.sound
        keys.press("Tab")
    if desk.clock.button.winfo_viewable():
        assert root.focus_get() == desk.clock.button
        keys.press("Tab")
    if desk.notices.button.winfo_viewable():
        assert root.focus_get() == desk.notices.button
        keys.press("Tab")
    assert root.focus_get() == edge
    visible(hint)
    assert hint.cget("text") == "Restore windows (Win+D)"
    keys.press("Escape")
    assert not hint.winfo_viewable() and root.focus_get() == edge
    assert desk.desktop_hidden == {a, b}
    keys.press("Return")
    until(lambda: a.phase == b.phase == "shown")
    assert not desk.desktop_hidden and edge.cget("text") == "Show desktop"
    assert locked(first) and locked(second) and desk.tasks == {first: a, second: b}
    assert (app.channels(), desk.recent, desk.filter.get()) == before
    print("PASS desktop edge click, Tab, Escape and Enter", first.name, second.name)
    b.stop.focus_force()
    root.update()
    keys.press("Tab")
    if desk.more.winfo_viewable():
        assert root.focus_get() == desk.more
        keys.press("Tab")
    if desk.sound.winfo_viewable():
        assert root.focus_get() == desk.sound
        keys.press("Tab")
    if desk.clock.button.winfo_viewable():
        assert root.focus_get() == desk.clock.button
        keys.press("Tab")
    assert root.focus_get() == desk.notices.button
    keys.press("Tab")
    assert root.focus_get() == edge and hint.winfo_viewable()
    keys.press("Escape", 0x04)
    assert root.focus_get() == desk.search and desk.apps and not desk.filter.get()
    assert not hint.winfo_viewable() and not desk.desktop_hidden
    assert desk.tasks == {first: a, second: b} and a.phase == b.phase == "shown"
    print("PASS Ctrl+Escape from desktop edge opens Start", first.name, second.name)


def task_mark(task, logical_width):
    button, mark = task.button, task.mark
    visible(mark)
    assert mark.winfo_width() == round(logical_width * desk.scale)
    assert mark.winfo_height() == round(2 * desk.scale)
    dx = 2 * (mark.winfo_rootx() - button.winfo_rootx()) + mark.winfo_width() - button.winfo_width()
    assert abs(dx) <= 1, dx
    assert mark.winfo_rooty() == button.winfo_rooty() + button.winfo_height() + 1
    assert mark.winfo_rooty() + mark.winfo_height() <= root.winfo_screenheight()


def task_hint(pkg, state):
    widget = desk.task_hint
    button = desk.tasks[pkg].button
    visible(widget)
    assert desk.hint_task is desk.tasks[pkg]
    assert widget.cget("text") == pkg.name + " · " + state, widget.cget("text")
    assert widget.winfo_rooty() + widget.winfo_height() < button.winfo_rooty()


def check_marks(first, second):
    a, b = desk.tasks[first], desk.tasks[second]
    counts = a.requests, b.requests
    assert desk.last_switch is None
    desk.search.focus_force()
    root.update()
    task_mark(a, 15)
    task_mark(b, 15)
    a.button.event_generate("<Enter>", x=6, y=6)
    root.update()
    task_hint(first, "Running")
    assert root.focus_get() == desk.search and not root.grab_current()
    a.button.event_generate("<Leave>", x=-1, y=-1)
    root.update()
    assert not desk.task_hint.winfo_ismapped()
    keys.press("t", 0x40)
    task_hint(first, "Running")
    keys.press("Right")
    task_hint(second, "Running")
    keys.press("Escape")
    assert not desk.task_hint.winfo_ismapped() and root.focus_get() == b.button
    assert (a.requests, b.requests) == counts and not desk.dialog and not root.grab_current()
    print("PASS running marks and hover, Win+T, Right and Escape", first.name, second.name)

    def close_hint():
        visible(desk.task_hint)
        assert desk.hint_task is b and desk.hint_anchor is b.stop
        assert desk.task_hint.cget("text") == b.stop.cget("text") == "Close " + second.name
        assert desk.task_hint.winfo_rooty() + desk.task_hint.winfo_height() < b.stop.winfo_rooty()

    assert b.stop.winfo_width() >= round(24 * desk.scale)
    assert str(desk.close_mark) in str(b.stop.cget("image"))
    assert desk.close_mark.get(1, 1) == desk.close_mark.get(1, desk.close_mark.height() - 2) == (23, 50, 75)
    assert desk.close_mark.transparency_get(1, desk.close_mark.height() // 2)
    b.stop.event_generate("<Enter>", x=6, y=6)
    root.update()
    close_hint()
    assert root.focus_get() == b.button
    b.stop.event_generate("<Leave>", x=-1, y=-1)
    root.update()
    assert not desk.task_hint.winfo_ismapped()
    keys.press("Tab")
    assert root.focus_get() == b.stop
    close_hint()
    keys.press("Escape")
    assert root.focus_get() == b.stop and not desk.task_hint.winfo_ismapped()
    assert (a.requests, b.requests) == counts and not desk.dialog and not root.grab_current()
    print("PASS Close hint, pointer, Tab and Escape", second.name, b.stop.winfo_width())


def running_menu(task, pointer=False):
    button = task.button
    button.focus_force()
    root.update()
    if pointer:
        for event in ("ButtonPress-3", "ButtonRelease-3"):
            button.event_generate("<" + event + ">", x=6, y=6)
        root.update()
    else:
        keys.press("F10", 1)
    menu = desk.dialog
    assert isinstance(menu, tk.Menu) and root.grab_current() == root.focus_get() == menu
    assert menu.grab_status() == "local" and menu.index("active") == 0
    assert desk.hint_task is None and not desk.task_hint.winfo_ismapped()
    expected = ["Hide window", "Switch to"] if task.phase == "shown" else ["Restore window"]
    assert [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)] == [*expected, "Close window"]
    assert 0 <= menu.winfo_rootx() <= root.winfo_screenwidth() - menu.winfo_width()
    assert 0 <= menu.winfo_rooty() <= button.winfo_rooty() - menu.winfo_height()
    return menu


def check_running_menu(first, second):
    task, peer = desk.tasks[first], desk.tasks[second]
    before = app.channels(), desk.recent.copy(), desk.filter.get()
    menu = running_menu(task)
    keys.press("Up")
    assert menu.index("active") == 2
    keys.press("Escape")
    assert root.focus_get() == task.button and not desk.dialog and not root.grab_current()
    assert not list(task.channel.iterdir()) and not list(peer.channel.iterdir())

    menu = running_menu(task, pointer=True)
    for event in ("Motion", "ButtonPress-1", "ButtonRelease-1"):
        menu.event_generate("<" + event + ">", x=10, y=menu.yposition(0) + 5)
    until(lambda: task.phase == "hidden")
    assert not menu.winfo_exists() and not root.grab_current() and peer.phase == "shown"
    count = task.requests
    desk.request(first, task, activate=True)
    assert task.phase == "hidden" and task.requests == count and not desk.busy.get()
    task.button.focus_force()
    root.update()
    keys.press("Left", 0x40)
    assert task.unsnapped is None and task.phase == "hidden" and task.requests == count
    task_mark(task, 7)
    task_mark(peer, 15)
    task.button.event_generate("<Enter>", x=6, y=6)
    root.update()
    task_hint(first, "Hidden")
    task.button.event_generate("<Leave>", x=-1, y=-1)
    menu = running_menu(task)
    keys.press("r")
    until(lambda: task.phase == "shown")
    assert not menu.winfo_exists() and not desk.dialog and peer.phase == "shown"

    # Simulate an independent visibility change during the local grab.
    menu = running_menu(task)
    desk.request(first, task)
    until(lambda: task.phase == "hidden")
    assert desk.dialog is menu and root.grab_current() == menu
    keys.press("c")
    assert not desk.dialog and not root.grab_current() and task.phase == "hidden"
    assert not list(task.channel.iterdir()) and not list(peer.channel.iterdir())
    running_menu(task)
    keys.press("Return")
    until(lambda: task.phase == "shown")
    assert desk.tasks == {first: task, second: peer} and peer.phase == "shown"
    assert locked(first) and locked(second) and not desk.desktop_hidden
    assert (app.channels(), desk.recent, desk.filter.get()) == before
    print("PASS task menu click, Shift+F10, Escape, Restore and stale Close refused", first.name, second.name)

    menu = running_menu(task)
    count = task.requests
    for phase in ("hidden", "shown"):
        desk.request(first, task)
        until(lambda: task.phase == phase)
        assert root.grab_current() == desk.dialog == menu
    menu.focus_force()  # The restored client can take focus on bare Xvfb.
    root.update()
    keys.press("c")
    assert not desk.dialog and not desk.posted_menu and not root.grab_current()
    assert task.phase == "shown" and task.requests == count + 2 and root.focus_get() == task.button
    assert not list(task.channel.iterdir()) and not list(peer.channel.iterdir())

    menu = running_menu(task)
    desk.request(first, task)
    until(lambda: task.phase == "hidden")
    keys.press("s")
    assert not desk.dialog and not desk.busy.get() and task.phase == "hidden"
    desk.request(first, task)
    until(lambda: task.phase == "shown")
    assert task.requests == count + 4
    print("PASS hidden and stale Switch to refused", first.name)

    # An unrelated hide must not invalidate the original menu.
    menu = running_menu(task)
    desk.request(second, peer)
    until(lambda: peer.phase == "hidden")
    assert root.grab_current() == desk.dialog == menu
    keys.press("h")
    until(lambda: task.phase == "hidden")
    assert task.requests == count + 5 and peer.phase == "hidden"
    assert not desk.posted_menu and not root.grab_current()
    for pkg, client in ((second, peer), (first, task)):
        desk.request(pkg, client)
        until(lambda: client.phase == "shown")
    assert desk.tasks == {first: task, second: peer} and locked(first) and locked(second)
    assert (app.channels(), desk.recent, desk.filter.get()) == before
    print("PASS menu refused Close after round trip, accepted Hide after peer change", first.name, second.name)


def switch_to(target, other):
    task, peer = desk.tasks[target], desk.tasks[other]
    before = app.channels(), desk.recent.copy(), desk.filter.get()
    counts = task.requests, peer.requests
    menu = running_menu(task)
    menu.event_generate("<KeyPress>", keysym="s")
    assert not desk.dialog and not root.grab_current() and desk.busy.get()
    assert task.phase == "activating" and task.button.instate(["disabled"])
    desk.request(other, peer, activate=True)
    desk.commands(True)
    assert not desk.dialog and peer.phase == "shown" and peer.requests == counts[1]
    until(lambda: not desk.busy.get())
    assert desk.status.get() == "Switched to " + target.name, (desk.status.get(), root.focus_get())
    assert root.focus_get() is None and task.phase == peer.phase == "shown"
    assert (task.requests, peer.requests) == (counts[0] + 1, counts[1])
    assert desk.tasks == {target: task, other: peer} and locked(target) and locked(other)
    assert not list(task.channel.iterdir()) and not list(peer.channel.iterdir())
    assert (app.channels(), desk.recent, desk.filter.get()) == before
    assert desk.last_switch is task
    task_mark(task, 24)
    task_mark(peer, 15)
    task.button.event_generate("<Enter>", x=6, y=6)
    root.update()
    task_hint(target, "Running\nLast switched to")
    assert root.focus_get() is None and not root.grab_current()
    task.button.event_generate("<Leave>", x=-1, y=-1)
    root.update()
    assert not desk.task_hint.winfo_ismapped()
    print("PASS last switch mark", target.name, "ordinary peer", other.name)
    print("PASS client focus", target.name, "beside", other.name, "shell released, one request")


def number_switch(pkg, digit, *, hidden=False):
    task = desk.tasks[pkg]
    tasks = desk.tasks.copy()
    before = app.channels(), desk.recent.copy(), desk.filter.get()
    counts = {t: t.requests for t in tasks.values()}
    desk.search.focus_force()
    root.update()
    if hidden:
        desk.request(pkg, task)
        desk.search.event_generate("<KeyPress>", keysym="3", state=0x40)
        assert task.phase == "hiding" and not desk.busy.get()
        until(lambda: task.phase == "hidden")
        counts[task] += 1
    # Missing slots, modified keys and a competing grab must do nothing.
    for key, state in (("0", 0x40), ("4", 0x40), (digit, 0x44), (digit, 0x48)):
        keys.press(key, state)
    desk.search.grab_set()
    try:
        keys.press(digit, 0x40)
    finally:
        desk.search.grab_release()
    assert counts == {t: t.requests for t in tasks.values()} and not desk.busy.get()
    desk.search.event_generate("<KeyPress>", keysym=digit, state=0x40)
    phase = "revealing" if hidden else "activating"
    assert desk.busy.get() and task.phase == phase, (task.phase, desk.status.get())
    desk.search.event_generate("<KeyPress>", keysym="Tab", state=0x08)
    assert not desk.dialog
    for key in ("1", "2", "3"):
        desk.search.event_generate("<KeyPress>", keysym=key, state=0x40)
    until(lambda: not desk.busy.get())
    assert desk.status.get() == "Switched to " + pkg.name, (desk.status.get(), root.focus_get())
    assert root.focus_get() is None and desk.tasks == tasks
    counts[task] += 2 if hidden else 1
    assert counts == {t: t.requests for t in tasks.values()}
    for app_pkg, client in tasks.items():
        assert client.phase == "shown" and locked(app_pkg) and not list(client.channel.iterdir())
    assert (app.channels(), desk.recent, desk.filter.get()) == before
    print("PASS Win+" + digit, pkg.name, phase, "with", len(tasks), "running")


def open_switcher(state, packages):
    desk.search.focus_force()
    root.update()
    keys.press("ISO_Left_Tab" if state & 1 else "Tab", state)
    panel = desk.dialog
    assert panel and root.grab_current() == panel == root.focus_get(), (panel, root.focus_get())
    assert panel.grab_status() == "local" and panel.sticky == bool(state & 4)
    assert [row[0] for row in panel.rows] == packages
    visible(panel)
    visible(panel.caption)
    for card, pkg in zip(panel.cards, packages):
        visible(card)
        task = desk.tasks[pkg]
        assert card.cget("text") == pkg.name + ("\nHidden" if task.phase == "hidden" else "\nOpen")
    assert abs(2 * panel.winfo_rootx() + panel.winfo_width() - root.winfo_screenwidth()) <= 1
    assert abs(2 * panel.winfo_rooty() + panel.winfo_height() - root.winfo_screenheight()) <= 1
    return panel


def alt_up(panel):
    panel.event_generate("<KeyRelease>", keysym="Alt_L", state=0x08)
    root.update()


def check_switcher(first, second):
    a, b = desk.tasks[first], desk.tasks[second]
    before = app.channels(), desk.recent.copy(), desk.filter.get()
    counts = a.requests, b.requests
    panel = open_switcher(0x08, [first, second])
    assert panel.index == 0 and panel.caption.cget("text").endswith(first.name)
    keys.press("Tab", 0x08)
    assert panel.index == 1 and str(panel.cards[1].cget("highlightbackground")) == "white"
    keys.press("ISO_Left_Tab", 0x09)
    assert panel.index == 0
    keys.press("Escape")
    assert not panel.winfo_exists() and not desk.dialog and not root.grab_current()
    assert root.focus_get() == desk.search and counts == (a.requests, b.requests)

    # Start in reverse. Releasing Alt alone must choose the second app.
    panel = open_switcher(0x09, [first, second])
    assert panel.index == 1
    alt_up(panel)
    until(lambda: not desk.busy.get())
    assert not panel.winfo_exists() and not root.grab_current()
    assert desk.status.get() == "Switched to " + second.name and root.focus_get() is None
    assert (a.requests, b.requests) == (counts[0], counts[1] + 1)

    desk.request(first, a)
    until(lambda: a.phase == "hidden")
    for task in (a, b):
        task.button.focus_force()
        root.update()
        keys.press("Escape", 0x08)
        assert root.focus_get() == task.button and not desk.dialog and not desk.busy.get()
        assert a.phase == "hidden" and b.phase == "shown"
        assert (a.requests, b.requests) == (counts[0] + 1, counts[1] + 1)
    panel = open_switcher(0x0c, [second, first])
    alt_up(panel)
    assert root.focus_get() == desk.dialog == panel and panel.index == 0
    keys.press("Left")
    assert panel.index == 1 and panel.caption.cget("text").endswith(first.name)
    keys.press("Return")
    until(lambda: not desk.busy.get())
    assert not desk.dialog and not root.grab_current() and not panel.winfo_exists()
    assert desk.status.get() == "Switched to " + first.name and root.focus_get() is None
    assert (a.requests, b.requests) == (counts[0] + 3, counts[1] + 1)
    assert desk.tasks == {first: a, second: b} and a.phase == b.phase == "shown"
    assert locked(first) and locked(second) and not list(a.channel.iterdir()) and not list(b.channel.iterdir())
    assert (app.channels(), desk.recent, desk.filter.get()) == before
    print("PASS Alt+Tab Escape, reverse release to", second.name, "sticky restore to", first.name)


def check_cycle(first, second):
    tasks = desk.tasks.copy()
    before = app.channels(), desk.recent.copy(), desk.filter.get()
    counts = {task: task.requests for task in tasks.values()}
    for source, target, state in ((first, second, 0x08), (second, first, 0x1a)):
        button = tasks[source].button
        button.focus_force()
        root.update()
        keys.press("Escape", 0x0c)  # Ctrl+Alt+Esc
        assert root.focus_get() == button and counts == {t: t.requests for t in tasks.values()}
        for _ in range(2):
            button.event_generate("<KeyPress>", keysym="Escape", state=state)
        assert not desk.dialog and not root.grab_current() and desk.busy.get()
        assert tasks[target].phase == "activating" and tasks[source].phase == "shown"
        until(lambda: not desk.busy.get())
        assert desk.status.get() == "Switched to " + target.name and root.focus_get() is None
        assert desk.switch_order == [(target, tasks[target]), (source, tasks[source])]
        counts[tasks[target]] += 1
        assert desk.tasks == tasks and counts == {t: t.requests for t in tasks.values()}
        for pkg, task in tasks.items():
            assert task.phase == "shown" and locked(pkg) and not list(task.channel.iterdir())
        assert (app.channels(), desk.recent, desk.filter.get()) == before
    print("PASS Alt+Esc direct switch and return", first.name, second.name)


def open_view(source, packages, *, reverse=False):
    source.focus_force()
    root.update()
    keys.press("ISO_Left_Tab" if reverse else "Tab", 0x41 if reverse else 0x40)
    panel = desk.dialog
    assert panel and panel.overview and panel.sticky and panel.title() == "Task View"
    assert root.grab_current() == root.focus_get() == panel and panel.grab_status() == "local"
    assert (panel.winfo_rootx(), panel.winfo_rooty(), panel.winfo_width(),
            panel.winfo_height()) == desk.work_area()
    assert [pkg for pkg, _, _ in panel.rows] == packages and len(panel.cards) == len(packages)
    for widget in (panel, panel.heading, panel.caption, panel.guide, *panel.cards):
        visible(widget)
    assert panel.heading.winfo_rooty() + panel.heading.winfo_height() <= panel.caption.winfo_rooty()
    left = 0
    for card, pkg in zip(panel.cards, packages):
        assert card.winfo_rootx() >= left
        left = card.winfo_rootx() + card.winfo_width()
        assert panel.caption.winfo_rooty() + panel.caption.winfo_height() <= card.winfo_rooty()
        assert card.winfo_rooty() + card.winfo_height() <= panel.guide.winfo_rooty()
        state = "Hidden" if desk.tasks[pkg].phase == "hidden" else "Open"
        assert card.cget("text") == pkg.name + "\n" + state
    return panel


def check_task_view(first, second):
    a, b = desk.tasks[first], desk.tasks[second]
    before = app.channels(), desk.recent.copy(), desk.filter.get()
    counts = a.requests, b.requests
    a.button.focus_force()
    root.update()
    keys.press("Tab", 0x44)
    assert not desk.dialog and root.focus_get() == a.button
    panel = open_view(a.button, [first, second], reverse=True)
    panel.event_generate("<KeyRelease>", keysym="Super_L", state=0x40)
    root.update()
    assert root.focus_get() == panel and panel.index == 1
    keys.press("Right")
    assert panel.index == 0 and panel.caption.cget("text").endswith(first.name)
    keys.press("ISO_Left_Tab", 1)
    assert panel.index == 1 and str(panel.cards[1].cget("highlightbackground")) == "white"
    keys.press("Return", 4)
    assert desk.dialog == panel
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == a.button
    open_view(desk.search, [first, second])
    keys.press("Tab", 0x40)
    assert not desk.dialog and root.focus_get() == desk.search and counts == (a.requests, b.requests)

    panel = open_view(desk.search, [first, second])
    assert panel.index == 0
    for event in ("Enter", "Motion", "ButtonPress-1", "ButtonRelease-1"):
        panel.cards[1].event_generate("<" + event + ">", x=10, y=10)
    until(lambda: not desk.busy.get())
    assert not desk.dialog and not root.grab_current() and root.focus_get() is None
    assert desk.status.get() == "Switched to " + second.name
    assert (a.requests, b.requests) == (counts[0], counts[1] + 1)

    # Hide the selected client independently after the overview was built.
    # The old card must not restore it, even after the hide completes.
    panel = open_view(b.button, [second, first])
    keys.press("Left")
    assert panel.index == 1
    desk.request(first, a)
    until(lambda: a.phase == "hidden")
    assert root.focus_get() == panel and panel.rows[1][2] == counts[0]
    keys.press("Return")
    assert not desk.dialog and root.focus_get() == b.button and not desk.busy.get()
    assert a.phase == "hidden" and (a.requests, b.requests) == (counts[0] + 1, counts[1] + 1)
    panel = open_view(b.button, [second, first])
    keys.press("Tab")
    assert panel.index == 1
    keys.press("Return")
    until(lambda: not desk.busy.get())
    assert not desk.dialog and not root.grab_current() and root.focus_get() is None
    assert desk.status.get() == "Switched to " + first.name
    assert (a.requests, b.requests) == (counts[0] + 3, counts[1] + 1)
    assert desk.tasks == {first: a, second: b} and a.phase == b.phase == "shown"
    assert locked(first) and locked(second) and not list(a.channel.iterdir()) and not list(b.channel.iterdir())
    assert (app.channels(), desk.recent, desk.filter.get()) == before
    print("PASS Task View Escape, pointer to", second.name, "stale refusal and keyboard restore to", first.name)


def check_search_button(pkg, *, pointer=False):
    button, hint = desk.search_button, desk.icon_hint
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    counts = {task: task.requests for task in desk.tasks.values()}
    assert button.cget("text") == "Search" and button.instate(["!disabled"])
    assert root.tk.splitlist(button.cget("image")) == (str(desk.search_mark),)
    assert desk.search_mark.width() == desk.search_mark.height() == round(12 * desk.scale)
    desk.start.focus_force()
    root.update()
    if pointer:
        for event in ("Enter", "Motion"):
            button.event_generate("<" + event + ">", x=8, y=8)
        root.update()
    else:
        keys.press("Tab")
        assert root.focus_get() == button
    visible(hint)
    assert hint.cget("text") == "Search (Win+S)" and desk.icon_target == button
    assert hint.winfo_rooty() + hint.winfo_height() < button.winfo_rooty()
    if pointer:
        for event in ("ButtonPress-1", "ButtonRelease-1", "Leave"):
            button.event_generate("<" + event + ">", x=8, y=8)
        root.update()
    else:
        keys.press("Escape")
        assert root.focus_get() == button and not hint.winfo_ismapped()
        keys.press("Return" if pkg == SPROUT else "space")
    panel = desk.panel
    assert desk.dialog == panel.root == root.grab_current() and panel.root.grab_status() == "local"
    assert not hint.winfo_ismapped() and button.instate(["disabled"])
    assert panel.previous in ((desk.start, button) if pointer else (button,))
    assert root.focus_get() == panel.search
    for char in pkg.name[:3].lower():
        keys.press(char)
    assert panel.results.get(0, "end") == (pkg.name,)
    keys.press("Down")
    keys.press("Return")
    assert root.grab_current() == panel.modal and root.focus_get() == panel.decline
    assert panel.label.get().splitlines()[1] == catalog.target(pkg).name
    button.invoke()
    assert root.grab_current() == panel.modal and desk.panel == panel
    keys.press("Escape")
    assert not panel.modal and root.focus_get() == panel.search
    assert panel.query.get() == pkg.name[:3].lower()
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == panel.previous
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    assert counts == {task: task.requests for task in desk.tasks.values()}
    print("PASS Search button", "pointer" if pointer else "keyboard", pkg.name,
          "cancel and return", len(counts), button.winfo_width())


def check_search_prefix():
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    panel = app.shortcut("s")

    def error(entry, field, expected):
        assert root.grab_current() == panel.modal and root.focus_get().cget("text") == "OK"
        assert panel.modal.title() == ("Run" if panel.run else "Search")
        keys.press("Return")
        assert not panel.modal and root.focus_get() == entry and field.get() == expected

    for text in ("", "e", "prou", "explor", '"Spr"', "Spr extra", "Spr"):
        panel.query.set(text)
        root.update()
        if text == "e":
            assert panel.results.size() > 1
        if text == "Spr":
            assert panel.results.get(0, "end") == (SPROUT.name,)
            panel.results.selection_clear(0, "end")
        if text == "explor":
            assert panel.results.get(0, "end") == ("Concord Explorer",)
        keys.press("Return")
        error(panel.search, panel.query, text)

    for change in ("cancel", "query", "row"):
        text = "sPr"
        panel.query.set(text)
        root.update()
        assert panel.results.curselection() == (0,) and root.focus_get() == panel.search
        keys.press("Return")
        assert panel.modal.title() == "Open program" and root.focus_get() == panel.decline
        assert panel.label.get().splitlines()[:2] == ["Open Sprout?", catalog.target(SPROUT).name]
        if change == "cancel":
            keys.press("Escape")
            assert root.focus_get() == panel.search and panel.query.get() == text
            continue
        if change == "query":
            text = "Peb"
            panel.query.set(text)
        else:
            panel.results.delete(0)
            panel.results.insert(0, PEBBLE.name)
            panel.results.selection_set(0)
        ui.key(panel.accept, "space")
        error(panel.search, panel.query, text)
    keys.press("Escape")
    panel = app.shortcut("r")
    text = "Spr"
    panel.value.set(text)
    keys.press("Return")
    error(panel.entry, panel.value, text)
    keys.press("Escape")
    assert not desk.dialog and not desk.tasks and not desk.pending and not root.grab_current()
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    print("PASS Search prefix cancel, changed text and row, ambiguous, substring, Home and Run refusals")


def check_local_folder():
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    for run in (False, True):
        panel = app.shortcut("r" if run else "s")
        field, value = (panel.entry, panel.value) if run else (panel.search, panel.query)
        for text in (r'%APPDATA%\Sprout.exe', r'%LOCALAPPDATA%\Pebble',
                     r'%LOCALAPPDATA%\sub\Sprout.exe', r'%LOCALAPPDATA%\Sprout Setup.exe',
                     SPROUT_ALIAS + " extra", '"' + SPROUT_ALIAS):
            value.set(text)
            keys.press("Return")
            assert panel.modal.title() == ("Run" if run else "Search")
            assert root.focus_get().cget("text") == "OK"
            keys.press("Escape")
            assert root.focus_get() == field and value.get() == text
        value.set(SPROUT_ALIAS)
        keys.press("Return")
        assert panel.modal.title() == "Open program" and root.focus_get() == panel.decline
        assert panel.label.get().splitlines()[:2] == ["Open Sprout?", "Sprout.exe"]
        value.set("Sprout.exe")
        panel.accept.invoke()
        root.update()
        assert panel.modal.title() == ("Run" if run else "Search")
        keys.press("Escape")
        assert root.focus_get() == field and value.get() == "Sprout.exe"
        keys.press("Escape")
        assert not desk.dialog and not desk.tasks and not desk.pending
        assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    print("PASS Local AppData exact alias, edited selection and six refusals in Search and Run")


def check_launch_consent():
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    for route in ("Run", "nested Run", "Search"):
        panel = app.shortcut("r" if route == "Run" else "s")
        if route != "Run":
            panel.query.set("Spr")
            root.update()
        if route == "nested Run":
            keys.press("r", 0x40)
        if panel.run:
            panel.value.set(" ")
            keys.press("KP_Enter")
            assert panel.ok.instate(["disabled"]) and not panel.modal
            panel.value.set(f'"{catalog.target(SPROUT).name}"')
        field = panel.entry if panel.run else panel.search
        parent = panel.run or panel.root
        for key in ("Return", "KP_Enter"):
            keys.press(key, 0x05)  # Ctrl+Shift is a separate chord.
            assert not panel.modal and root.focus_get() == field and root.grab_current() == parent
        parent.grab_release()
        keys.press("KP_Enter")
        assert not panel.modal and not root.grab_current()
        parent.grab_set()
        keys.press("KP_Enter", 0x12)  # Caps Lock and Num Lock
        assert panel.modal.title() == "Open program" and root.focus_get() == panel.decline
        assert panel.label.get().splitlines()[:2] == ["Open Sprout?", catalog.target(SPROUT).name]
        keys.press("Escape")
        assert root.focus_get() == field and root.grab_current() == parent
        assert not panel.modal and not desk.tasks and not desk.pending
        assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
        print("PASS keypad review, cancel and modified key refusal", route)
        keys.press("Return")
        modal = panel.modal
        assert modal.title() == "Open program" and root.focus_get() == panel.decline
        assert panel.label.get().splitlines()[:2] == ["Open Sprout?", catalog.target(SPROUT).name]

        # Supply an interrupted grab without closing the original window.
        # Even an explicit button invocation must leave the new grab alone.
        assert root.grab_current() == modal
        parent.grab_set()
        panel.accept.invoke()
        root.update()
        assert panel.modal is modal and root.grab_current() == parent and not desk.tasks
        modal.grab_set()
        if panel.run:
            # A replacement name and an equivalent spelling both need a new review.
            edited = PEBBLE.name if route == "Run" else SPROUT.name.upper()
            panel.value.set(edited)
            ui.key(panel.accept, "space")
            assert panel.modal.title() == "Run" and root.focus_get().cget("text") == "OK"
            assert root.grab_current() == panel.modal
            keys.press("Return")
            assert not panel.modal and root.focus_get() == panel.entry
            assert panel.value.get() == edited and root.grab_current() == panel.run
            keys.press("Return")
            pkg = PEBBLE if route == "Run" else SPROUT
            assert panel.label.get().splitlines()[:2] == [f"Open {pkg.name}?", catalog.target(pkg).name]
            assert panel.modal is not modal and root.focus_get() == panel.decline
        keys.press("Escape")
        keys.press("Escape")
        if route == "nested Run":
            assert root.focus_get() == panel.search and panel.query.get() == "Spr"
            keys.press("Escape")
        assert root.focus_get() == desk.search and not root.grab_current()
        assert not desk.dialog and not desk.tasks and not desk.pending and not desk.busy.get()
        assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
        print("PASS launch consent and keyboard return", route)


def check_unavailable(first):
    opener = desk.tasks[first].button
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    counts = {task: task.requests for task in desk.tasks.values()}
    tools = {"devmgmt.msc": "Device Manager", "ncpa.cpl": "Network Connections",
             "regedit": "Registry Editor", "control": "Control Panel", "taskmgr": "Task Manager",
             "ms-settings:": "Settings"}
    cases = [(text, title + " is unavailable in this session.") for alias, title in tools.items()
             for text in (alias, f'  "{title.swapcase()}" ')]
    cases += [(text, None) for text in ("Unknown Local Program", '"control', "regedit extra", "tasKmgr",
                                       "ms-settings:display")]

    status, = (w for w in root.winfo_children() if isinstance(w, tk.Label)
               and str(w.cget("textvariable")) == str(desk.status))

    def shortcuts(target):
        for key, state, title in (("i", 0x40, "Settings"), ("Escape", 0x05, "Task Manager"),
                                  ("i", 0x52, "Settings"), ("Escape", 0x17, "Task Manager")):
            keys.press(key, state)
            assert root.focus_get() == target and not root.grab_current() and not desk.dialog
            assert desk.status.get() == title + " is unavailable in this session."
            visible(status)
        for key, state in (("i", 0x41), ("Escape", 0x0D)):
            desk.status.set("Unchanged")
            keys.press(key, state)
            assert desk.status.get() == "Unchanged" and root.focus_get() == target

    opener.focus_force()
    root.update()
    shortcuts(opener)
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    keys.press("Escape", 0x04)
    assert root.focus_get() == desk.search
    desk.filter.set("Peb")
    root.update()
    selection = desk.selected()
    shortcuts(desk.search)
    assert desk.filter.get() == "Peb" and desk.selected() == selection
    for text, message in cases:
        desk.filter.set(text)
        root.update()
        assert not desk.items.size()
        for enter in ("Return", "KP_Enter"):
            keys.press(enter)
            assert desk.status.get() == (message or "Choose an installed app for this lab.")
            assert root.focus_get() == desk.search and desk.filter.get() == text
    keys.press("Escape")
    assert root.focus_get() == opener
    for key, title in (("s", "Search"), ("r", "Run")):
        keys.press(key, 0x40)
        panel = desk.panel
        field, entry = (panel.query, panel.search) if key == "s" else (panel.value, panel.entry)
        assert panel.previous == opener and root.focus_get() == entry
        field.set("draft")
        root.update()
        grab, previous = root.grab_current(), desk.status.get()
        for symbol, state in (("i", 0x40), ("Escape", 0x05)):
            keys.press(symbol, state)
            assert grab and root.grab_current() == grab and root.focus_get() == entry
            assert field.get() == "draft" and desk.status.get() == previous
        for text, message in cases:
            field.set(text)
            root.update()
            keys.press("Return")
            assert panel.modal.title() == title and root.grab_current() == panel.modal
            labels = [w for w in panel.modal.winfo_children() if isinstance(w, tk.Label)]
            assert len(labels) == 1
            assert labels[0].cget("text") == (message or "No installed match. Check the name or browse the list.")
            button = root.focus_get()
            assert button.master == panel.modal and button.cget("text") == "OK"
            visible(button)
            keys.press("Return")
            assert not panel.modal and root.focus_get() == entry and field.get() == text
        keys.press("Escape")
        assert not desk.dialog and not root.grab_current() and root.focus_get() == opener
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    assert counts == {task: task.requests for task in desk.tasks.values()}
    print("PASS Win+I Settings, Ctrl+Shift+Esc Task Manager, unavailable, focus and modal text intact")
    print("PASS Start Search Run unavailable tools, names and unknowns, focus and state", len(cases))


def check_run_edits(first):
    opener = desk.tasks[first].button
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    counts = {task: task.requests for task in desk.tasks.values()}
    opener.focus_force()
    root.update()
    keys.press("r", 0x40)
    panel = desk.panel
    field = panel.entry
    assert root.focus_get() == field and not field.tk.getboolean(field.cget("exportselection"))
    original = field.get()
    panel.value.set("Unknown Local Program")
    root.update()
    keys.press("a", 0x04)
    assert field.index("sel.first") == 0 and field.index("sel.last") == field.index("end")
    keys.press("p")
    assert field.get() == "p"
    keys.press("z", 0x04)
    assert field.get() == "Unknown Local Program" and field.index("insert") == field.index("end")
    keys.press("y", 0x16)
    assert field.get() == "p" and panel.ok.instate(["!disabled"])
    keys.press("e")
    keys.press("z", 0x05)
    assert field.get() == "pe"
    keys.press("z", 0x04)
    keys.press("i")
    keys.press("y", 0x04)
    assert field.get() == "pi"
    keys.press("a", 0x04)
    keys.press("BackSpace")
    assert not field.get() and panel.ok.instate(["disabled"])
    keys.press("z", 0x04)
    assert field.get() == "pi" and panel.ok.instate(["!disabled"])

    panel.value.set("x" * 513)
    root.update()
    keys.press("z", 0x04)
    assert field.get() == "x" * 513
    panel.value.set("")
    root.update()
    keys.press("z", 0x04)
    assert field.get() == ""
    for _ in range(34):
        keys.press("x")
    for _ in range(34):
        keys.press("z", 0x04)
    assert field.get() == "xx" and root.focus_get() == field
    # Close with a pending text change, before the idle snapshot can run.
    panel.value.set("unsubmitted")
    panel.close_run()
    root.update()
    assert not field.winfo_exists() and root.focus_get() == opener
    keys.press("r", 0x40)
    assert desk.panel.entry is not field
    for key in ("z", "y"):
        keys.press(key, 0x04)
        assert desk.panel.value.get() == original and root.focus_get() == desk.panel.entry
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == opener
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    assert counts == {task: task.requests for task in desk.tasks.values()}
    print("PASS Run select all, undo, redo, branch, 32 changes, long reset and clean reopen")


def check_run_browse(first, second):
    opener = desk.tasks[first].button
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    counts = {task: task.requests for task in desk.tasks.values()}
    opener.focus_force()
    root.update()
    keys.press("r", 0x40)
    panel = desk.panel
    assert panel.previous == opener and root.focus_get() == panel.entry
    missing = "Unknown Local Program"
    panel.value.set(missing)
    keys.press("Return")
    error = root.focus_get()
    assert root.grab_current() == panel.modal and panel.modal.title() == "Run"
    assert error.master == panel.modal and error.cget("text") == "OK"
    visible(error)
    keys.press("Return")
    assert not panel.modal and panel.value.get() == missing and root.focus_get() == panel.entry

    def browse():
        panel.entry.event_generate("<Alt-KeyPress-b>")
        root.update()
        assert panel.modal.title() == "Browse" and panel.modal.grab_status() == "local"
        assert root.focus_get() == panel.files and root.grab_current() == panel.modal
        visible(panel.files)
        assert set(panel.files.get(0, "end")) == {catalog.target(p).name for p in (first, second)}
        return panel.files

    old = browse()
    keys.press("Escape")
    assert panel.value.get() == missing and root.focus_get() == panel.pick
    assert root.grab_current() == panel.run and not old.winfo_exists()
    keys.press("space")
    rows = panel.files
    assert rows != old and root.focus_get() == rows
    panel.choose_file(old)
    rows.selection_clear(0, "end")
    keys.press("Return")
    assert root.grab_current() == panel.modal and panel.value.get() == missing

    def double_click(x, y):
        ui.stamp += 1000
        for _ in range(2):
            ui.stamp += 80
            for kind in ("Press", "Release"):
                if rows.winfo_exists():
                    rows.event_generate("<Button" + kind + "-1>", x=x, y=y, time=ui.stamp,
                                        rootx=rows.winfo_rootx() + x, rooty=rows.winfo_rooty() + y)
        root.update()

    x, y, width, height = rows.bbox(1)
    assert y + height < rows.winfo_height() - 4
    double_click(x + 2, rows.winfo_height() - 4)
    double_click(x + width + 4, y + height // 2)
    assert panel.value.get() == missing and root.focus_get() == rows and panel.modal
    index = rows.get(0, "end").index(catalog.target(first).name)
    x, y, width, height = rows.bbox(index)
    double_click(x + width // 2, y + height // 2)

    def check_choice(pkg):
        name = catalog.target(pkg).name
        assert not panel.modal and root.focus_get() == panel.entry and root.grab_current() == panel.run
        assert panel.value.get() == f'"{name}"' and panel.entry.selection_present()
        previous = missing if pkg == first else f'"{catalog.target(first).name}"'
        keys.press("z", 0x04)
        assert panel.value.get() == previous and root.focus_get() == panel.entry
        keys.press("y", 0x04)
        assert panel.value.get() == f'"{name}"' and root.focus_get() == panel.entry
        keys.press("Return")
        assert root.focus_get() == panel.decline and root.grab_current() == panel.modal
        panel.entry.event_generate("<Control-z>")
        root.update()
        assert panel.value.get() == f'"{name}"' and root.focus_get() == panel.decline
        assert panel.label.get().splitlines() == [f"Switch to {pkg.name}?", name]
        keys.press("Escape")
        assert root.focus_get() == panel.entry and panel.value.get() == f'"{name}"'

    check_choice(first)
    files = browse()
    if files.get(0) != catalog.target(second).name:
        keys.press("Down")
    keys.press("Return")
    check_choice(second)
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == opener
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    assert counts == {task: task.requests for task in desk.tasks.values()}
    print("PASS Run unknown name, Browse cancel, stale and blank refusal, pointer", first.name,
          "keyboard", second.name, "confirmation and return")


def check_view_return(first, second, a, b, counts, hint):
    from guest_focus import focused_note

    # Take the shell readings before querying the X server. Do not pump
    # events, request focus or give a late transition another chance.
    focus = root.focus_get()
    status = desk.status.get()
    switched = "Switched to " + first.name
    outcome = {switched: "switched", first.name + " did not report focus.": "inactive",
               "Focus stayed in the shell instead of " + first.name + ".": "retained",
               "Cannot send task request.": "unsent"}.get(status, "other")
    target, peer = a.requests - counts[0], b.requests - counts[1]
    snapshot = dict(dialog=bool(desk.dialog), grab=bool(root.grab_current()),
                    shell_focus=focus is not None, hint=bool(hint.winfo_ismapped()),
                    result=outcome, requests=(target, peer), phase=a.phase,
                    same_clients=desk.tasks.get(first) is a and desk.tasks.get(second) is b)
    if first is PEBBLE:
        snapshot["editor_focus"] = bool(focused_note(root))
    assert not snapshot["dialog"], snapshot
    assert not snapshot["grab"], snapshot
    assert not snapshot["shell_focus"], snapshot
    assert not snapshot["hint"], snapshot
    assert status == switched, snapshot
    assert (target, peer) == (1, 0), snapshot
    assert snapshot["same_clients"] and a.phase == "shown", snapshot
    if first is PEBBLE:
        assert snapshot["editor_focus"], snapshot
    print("PASS Task View return", first.name, "shown, requests 1/0, shell released",
          "with editor focus" if first is PEBBLE else "without target probe")


def check_view_button(first, second):
    a, b = desk.tasks[first], desk.tasks[second]
    button, hint = desk.view_button, desk.icon_hint
    counts = a.requests, b.requests
    before = app.channels(), desk.recent.copy(), desk.filter.get()
    assert button.cget("text") == "Task View" and button.instate(["!disabled"])
    assert root.tk.splitlist(button.cget("image")) == (str(desk.view_mark),)
    assert desk.view_mark.width() == desk.view_mark.height() == round(12 * desk.scale)
    desk.start.focus_force()
    root.update()
    for event in ("Enter", "Motion"):
        button.event_generate("<" + event + ">", x=8, y=8)
    root.update()
    visible(hint)
    assert hint.cget("text") == "Task View (Win+Tab)"
    assert hint.winfo_rooty() + hint.winfo_height() < button.winfo_rooty()
    for event in ("ButtonPress-1", "ButtonRelease-1", "Leave"):
        button.event_generate("<" + event + ">", x=8, y=8)
    root.update()
    panel = desk.dialog
    assert panel and panel.overview and root.focus_get() == root.grab_current() == panel
    assert not hint.winfo_ismapped() and button.instate(["disabled"])
    assert [pkg for pkg, _, _ in panel.rows] == [first, second]
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and counts == (a.requests, b.requests)

    desk.start.focus_force()
    root.update()
    keys.press("Tab")
    assert root.focus_get() == desk.search_button and desk.icon_target == desk.search_button
    keys.press("Tab")
    assert root.focus_get() == button and desk.icon_target == button
    visible(hint)
    assert hint.cget("text") == "Task View (Win+Tab)"
    keys.press("Escape")
    assert not hint.winfo_ismapped() and root.focus_get() == button
    keys.press("Return")
    assert desk.dialog.overview and root.grab_current() == desk.dialog
    keys.press("Escape")
    assert root.focus_get() == button and not desk.dialog
    keys.press("space")
    assert desk.dialog.overview and desk.dialog.index == 0
    keys.press("Return")
    until(lambda: not desk.busy.get())
    check_view_return(first, second, a, b, counts, hint)
    assert (app.channels(), desk.recent, desk.filter.get()) == before
    print("PASS Task View button hover, click, Escape, Tab, Enter and Space", first.name, button.winfo_width())


def window_menu(task, *labels):
    task.button.focus_force()
    root.update()
    if "Maximize" in labels:
        from guest_focus import geometry

        pkg = next(p for p, t in desk.tasks.items() if t is task)
        x, y, w, h = geometry(root, pkg)[1]
        if (x >= 0 and y >= 0 and x + w <= root.winfo_screenwidth() and
                y + h <= desk.bar.master.winfo_rooty()):
            i = labels.index("Minimize")
            labels = (*labels[:i], "Move", "Size", *labels[i:])
    keys.press("space", 0x08)
    menu = desk.dialog
    assert isinstance(menu, tk.Menu) and menu == root.grab_current() == root.focus_get()
    assert menu.grab_status() == "local" and menu.index("active") == 0
    entries = range(menu.index("end") + 1)
    names = tuple(menu.entrycget(i, "label") for i in entries)
    assert names == labels, names
    assert all(names[i][int(menu.entrycget(i, "underline"))].upper() ==
               {"Restore": "R", "Move": "M", "Size": "S", "Minimize": "N",
                "Maximize": "X", "Close": "C"}[names[i]]
               for i in entries)
    assert 0 <= menu.winfo_rootx() <= root.winfo_screenwidth() - menu.winfo_width()
    assert 0 <= menu.winfo_rooty() <= task.button.winfo_rooty() - menu.winfo_height()
    return menu


def check_window_menu(first, second):
    a, b = desk.tasks[first], desk.tasks[second]
    before = a.requests, b.requests, app.channels(), desk.recent.copy(), desk.filter.get()
    normal = ("Minimize", "Maximize", "Close")
    window_menu(a, *normal)
    keys.press("Up")
    assert desk.dialog.entrycget("active", "label") == "Close"
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == a.button
    assert (a.requests, b.requests) == before[:2]

    window_menu(a, *normal)
    keys.press("n")
    assert not desk.dialog and a.requests == before[0] + 1, (a.phase, root.focus_get())
    until(lambda: a.phase == "hidden")
    window_menu(a, "Restore", "Close")
    keys.press("r")
    assert a.requests == before[0] + 2
    until(lambda: a.phase == "shown")

    # Same task and phase after a round trip. Its old Close must still fail.
    menu = window_menu(a, *normal)
    for phase in ("hidden", "shown"):
        desk.request(first, a)
        until(lambda: a.phase == phase)
    menu.focus_force()
    root.update()
    keys.press("c")
    assert not desk.dialog and not root.grab_current() and a.phase == b.phase == "shown"
    assert (a.requests, b.requests) == (before[0] + 4, before[1])
    assert desk.tasks == {first: a, second: b} and locked(first) and locked(second)
    assert (app.channels(), desk.recent, desk.filter.get()) == before[2:]
    assert not list(a.channel.iterdir()) and not list(b.channel.iterdir())
    print("PASS Alt+Space Escape, Minimize, Restore and stale Close refusal", first.name, second.name)


def check_snap(first, second):
    from guest_focus import geometry, place

    a, b = desk.tasks[first], desk.tasks[second]
    a.button.focus_force()
    root.update()
    before = app.channels(), desk.recent.copy(), desk.filter.get(), a.requests, b.requests
    original = {pkg: geometry(root, pkg) for pkg in (first, second)}
    assert all(original.values()), [pkg.name for pkg, value in original.items() if not value]
    width = root.winfo_screenwidth()
    height = desk.bar.master.winfo_rooty()
    assert 0 < height < root.winfo_screenheight()
    left = (0, 0, width // 2, height)
    right = (width // 2, 0, width - width // 2, height)
    assert not place(root, first, original[second][0], left)
    assert geometry(root, first) == original[first]
    expected = original.copy()

    def move(pkg, key, rect, *, menu=False):
        task = desk.tasks[pkg]
        task.button.focus_force()
        root.update()
        if menu:
            links = ["Restore"] if task.unsnapped else []
            links.append("Minimize")
            if expected[pkg][1] != (0, 0, width, height):
                links.append("Maximize")
            window_menu(task, *links, "Close")
            keys.press("x" if key == "Up" else "r")
            assert not desk.dialog and not root.grab_current()
        else:
            keys.press(key, 0x40)
        # Wine can claim focus asynchronously after the checked raise.
        # Return to the same button for the next shell-owned inspection.
        assert root.focus_get() in (None, task.button), (desk.status.get(), root.focus_get())
        if root.focus_get() is None:
            print("Client focus after placement", pkg.name, key)
            task.button.focus_force()
            root.update()
        assert root.focus_get() == task.button
        expected[pkg] = original[pkg][0], rect
        assert task.unsnapped == (None if key == "Down" else original[pkg]), desk.status.get()
        for name, state in expected.items():
            observed = geometry(root, name)
            assert observed == state, (name.name, key, desk.status.get(),
                                       observed and observed[1], state[1])
        assert locked(first) and locked(second)
        assert (app.channels(), desk.recent, desk.filter.get(), a.requests, b.requests) == before

    move(first, "Right", right)
    move(first, "Left", left)
    move(second, "Right", right)
    # Recheck after client timers have had an opportunity to process ConfigureNotify.
    def settled():
        elapsed = []
        root.after(200, lambda: elapsed.append(True))
        until(lambda: elapsed)
        if root.focus_get() is None:
            a.button.focus_force()
            root.update()
        for pkg, target in expected.items():
            current = geometry(root, pkg)
            assert current == target, (pkg.name, current and current[1], target[1])

    settled()
    move(second, "Down", original[second][1])
    move(first, "Down", original[first][1])
    settled()
    assert not list(a.channel.iterdir()) and not list(b.channel.iterdir())
    print("PASS snap", first.name, second.name, width, height, "both restored, peer and locks intact")
    full = (0, 0, width, height)
    move(first, "Left", left)

    def preview(mode):
        window_menu(a, "Restore", "Minimize", "Maximize", "Close")
        keys.press(mode[0].lower())
        panel = desk.dialog
        assert panel and panel.mode == mode and panel.rect == expected[first][1]
        assert panel.task is a and panel == root.focus_get() == root.grab_current()
        assert panel.grab_status() == "local" and panel.winfo_rooty() + panel.winfo_height() <= height
        for widget in (panel, panel.view, panel.reading):
            visible(widget)
        return panel

    def click(button):
        visible(button)
        x, y = button.winfo_width() // 2, button.winfo_height() // 2
        for event in ("Enter", "Motion", "ButtonPress-1", "ButtonRelease-1"):
            button.event_generate("<" + event + ">", x=x, y=y,
                                  rootx=button.winfo_rootx() + x, rooty=button.winfo_rooty() + y)
            if event == "ButtonPress-1":
                assert button.instate(["pressed"]), (button.state(), root.grab_current())
        root.update()
        assert not button.winfo_exists(), (button.state(), root.focus_get(), root.grab_current())

    def apply_rect(panel, target, *, pointer=False):
        assert panel.rect == target, (panel.rect, target)
        x, y, w, h = target
        assert panel.view.coords(panel.box) == [n * panel.ratio for n in (x, y, x + w, y + h)]
        if pointer:
            click(panel.apply)
        else:
            keys.press("Return")
        assert not panel.winfo_exists() and not desk.dialog and not root.grab_current()
        expected[first] = original[first][0], target
        settled()
        assert a.unsnapped == original[first] and locked(first) and locked(second)
        assert (app.channels(), desk.recent, desk.filter.get(), a.requests, b.requests) == before

    panel = preview("Move")
    keys.press("Left")
    keys.press("Down")
    assert panel.rect == left
    keys.press("Right")
    assert panel.rect != left
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == a.button
    settled()

    # The shell observes another placement between acceptance and the
    # deferred callback. The preview must leave that later position intact.
    panel = preview("Move")
    keys.press("Right")
    changed = []
    root.after_idle(lambda: changed.append(place(root, first, original[first][0], right)))
    keys.press("Return")
    assert not desk.dialog and not root.grab_current() and changed == [True], changed
    expected[first] = original[first][0], right
    settled()
    move(first, "Left", left)

    panel = preview("Move")
    keys.press("Right")
    keys.press("Right", 4)
    apply_rect(panel, (9, 0, width // 2, height))
    panel = preview("Size")
    keys.press("Right", 4)
    keys.press("Left")
    keys.press("Up")
    keys.press("Down")
    keys.press("Down", 4)
    apply_rect(panel, (9, 9, width // 2 - 7, height - 9))
    print("PASS Move and Size", first.name, "Escape, stale geometry, step 8 and 1, peer intact")

    def drag(panel, item, dx, dy):
        view = panel.view
        x0, y0, x1, y1 = view.coords(item)
        x, y = round((x0 + x1) / 2), round((y0 + y1) / 2)
        view.event_generate("<Motion>", x=x, y=y)
        view.event_generate("<ButtonPress-1>", x=x, y=y)
        view.event_generate("<Motion>", x=x + 900, y=y + 900, state=0x100)
        view.event_generate("<Motion>", x=x + dx, y=y + dy, state=0x100)
        result = panel.rect
        view.event_generate("<ButtonRelease-1>", x=x + dx, y=y + dy)
        root.update()
        assert panel.drag is None and panel == desk.dialog == root.grab_current()
        assert panel.rect == result and desk.tasks[first] is a
        return result

    panel = preview("Size")
    assert len(panel.handles) == 8
    assert drag(panel, panel.box, 12, 12) == expected[first][1]
    assert drag(panel, panel.handles[1, 1], -900, -900) == (9, 9, 200, 120)
    click(panel.cancel)
    assert not desk.dialog and not root.grab_current()
    settled()

    panel = preview("Move")
    assert drag(panel, panel.box, -900, -900) == (0, 0, width // 2 - 7, height - 9)
    dx = round(8 / panel.ratio)
    target = (dx, 0, width // 2 - 7, height - 9)
    assert drag(panel, panel.box, 8, 0) == target
    apply_rect(panel, target, pointer=True)

    panel = preview("Size")
    x, y, w, h = target
    delta = round(16 / panel.ratio)
    assert drag(panel, panel.handles[1, 0], -16, -16) == (x, y, w - delta, h)
    target = (x + delta, delta, w - 2 * delta, h - delta)
    assert drag(panel, panel.handles[-1, -1], 16, 16) == target
    apply_rect(panel, target, pointer=True)
    print("PASS preview drag", first.name, "Move, edge, corner, Cancel, Apply, peer intact")
    move(first, "Up", full, menu=True)
    settled()
    move(first, "Down", original[first][1], menu=True)
    move(second, "Up", full)
    settled()
    move(second, "Down", original[second][1], menu=True)
    settled()
    print("PASS Alt+Space Maximize from snap and Win+Up", first.name, second.name,
          width, height, "original bounds restored")

    # The first Down restores the placement. Only a fresh keyboard command
    # may minimize a normal window, never a late menu Restore.
    move(first, "Up", full)
    move(first, "Down", original[first][1])
    settled()
    desk.position(first, a, "Down")
    keys.press("Down", 0x44)
    keys.press("Down", 0x41)
    assert (app.channels(), desk.recent, desk.filter.get(), a.requests, b.requests) == before
    assert root.focus_get() == a.button and not desk.minimized and not desk.desktop_hidden
    for _ in range(2):
        a.button.event_generate("<KeyPress>", keysym="Down", state=0x40)
    assert a.phase == "hiding" and a.requests == before[3] + 1
    until(lambda: a.phase == "hidden")
    assert root.focus_get() == a.button and a.unsnapped is None
    keys.press("Down", 0x40)
    keys.press("M", 0x41)
    assert a.phase == "hidden" and a.requests == before[3] + 1
    assert not desk.minimized and not desk.desktop_hidden and a.hidden_for is None
    assert b.phase == "shown" and geometry(root, second) == original[second]
    assert root.focus_get() == a.button
    keys.press("space")
    until(lambda: a.phase == "shown")
    assert desk.tasks == {first: a, second: b} and locked(first) and locked(second)
    assert (a.requests, b.requests) == (before[3] + 2, before[4])
    assert not list(a.channel.iterdir()) and not list(b.channel.iterdir())
    assert (app.channels(), desk.recent, desk.filter.get()) == before[:3]
    print("PASS Win+Down restored then minimized", first.name, "repeat and group undo ignored")


def check_more(*, pointer):
    def click(widget):
        visible(widget)
        # The flyout also checks screen coordinates for outside presses.
        x, y = widget.winfo_width() // 2, widget.winfo_height() // 2
        for event in ("Enter", "Motion", "ButtonPress-1", "ButtonRelease-1"):
            widget.event_generate("<" + event + ">", x=x, y=y,
                                  rootx=widget.winfo_rootx() + x, rooty=widget.winfo_rooty() + y)
            if event == "ButtonPress-1":
                assert widget.instate(["pressed"]), (widget, root.grab_current())
        root.update()

    assert root.focus_get() == desk.more
    visible(desk.icon_hint)
    assert desk.icon_hint.cget("text") == "More icons (Win+B, Left twice)"
    if pointer:
        click(desk.more)
    else:
        keys.press("Return")
    panel = desk.dialog
    assert not desk.icon_hint.winfo_viewable() and panel.grab_status() == "local"
    assert root.focus_get() == panel.choices[0] and panel.heading.cget("text") == "Status (simulated)"
    for widget in (panel, panel.heading, *panel.choices, panel.close):
        visible(widget)
    assert len(panel.choices) == 3
    for button, name, state, action in zip(panel.choices,
            ("Network", "Power", "Removable devices"),
            ("Offline", "Plugged in", "No drives attached"), ("Connect", "Power Mode", "Eject")):
        assert button.cget("text") == name
        if pointer:
            click(button)
        else:
            assert root.focus_get() == button
            keys.press("Return")
        assert root.focus_get() == panel.back and not panel.menu.winfo_ismapped(), (
            name, root.focus_get(), panel.menu.winfo_ismapped(), root.grab_current())
        assert panel.heading.cget("text") == name + " (simulated)"
        value, reason = panel.summary.cget("text").split("\n")
        assert value == state and "preview" in reason
        for widget in (panel, panel.heading, panel.summary, panel.action, panel.back, panel.close):
            visible(widget)
        assert panel.winfo_rooty() + panel.winfo_height() <= desk.bar.master.winfo_rooty()
        assert panel.action.cget("text") == action and panel.action.instate(["disabled"])
        assert not panel.action.cget("command")
        panel.action.invoke()
        assert desk.dialog == panel and root.grab_current() == panel
        if pointer:
            click(panel.back)
        else:
            keys.press("Tab")
            assert root.focus_get() == panel.close
            keys.press("Tab", 1)
            assert root.focus_get() == panel.back
            keys.press("Escape")
        assert root.focus_get() == button and not panel.page.winfo_ismapped()
        if not pointer:
            keys.press("Tab")
    if pointer:
        click(panel.close)
    else:
        assert root.focus_get() == panel.close
        keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == desk.more
    print("PASS More icons", "pointer" if pointer else "keyboard",
          "Network, Power, Removable devices, actions unavailable, focus returned")


def check_status_keys(first, second):
    clock, notice = desk.clock.button, desk.notices.button
    speaker = desk.sound
    opener = desk.tasks[first].button
    before = app.channels(), desk.filter.get(), desk.recent.copy(), desk.notices.messages.copy()
    counts = {task: task.requests for task in desk.tasks.values()}
    opener.focus_force()
    root.update()
    keys.press("b", 0x44)
    assert root.focus_get() == opener and not desk.status_origin
    if display_mode:
        # Keep the keyboard route free of synthetic pointer crossings.
        # A generated Leave can affect later hover events during flyout grabs.
        check_cues([(clock, ("b", 0x40)), (speaker, ("Left",)), (desk.more, ("Left",)), (notice, ("Left",)),
                    (desk.desktop_button, ("Tab",))], status=True)
        assert root.focus_get() == opener and desk.status_origin is None
        assert not desk.edge_hover and not desk.desktop_hint.winfo_viewable()
    keys.press("b", 0x40)
    assert root.focus_get() == clock and desk.status_origin == opener
    keys.press("Left", 0x04)
    assert root.focus_get() == clock
    keys.press("Left")
    if speaker.winfo_viewable():
        assert root.focus_get() == speaker and desk.icon_hint.winfo_viewable()
        assert desk.icon_hint.cget("text") == "Sound (Win+B, Left)"
        visible(desk.icon_hint)
        keys.press("Return")
        panel = desk.dialog
        preview = panel.sound
        assert root.focus_get() == preview.level and root.grab_current() == panel
        assert not desk.icon_hint.winfo_viewable() and not hasattr(panel, "history")
        for widget in (panel, preview.title, preview.outputs, preview.level, preview.mute, panel.close):
            visible(widget)
        assert panel.winfo_rooty() + panel.winfo_height() <= desk.bar.master.winfo_rooty()
        original = desk.notices.output
        keys.press("Tab", 1)
        assert root.focus_get() == preview.outputs
        for index in (1 - original, original):
            keys.press("Down" if index else "Up")
            assert desk.notices.output == index and preview.outputs.curselection() == (index,)
            assert preview.level.get() == desk.notices.levels[index].get()
            check_volume_label(preview, desk.notices.muted[index].get())
        for widget in (preview.level, preview.mute, panel.close):
            keys.press("Tab")
            assert root.focus_get() == widget
        keys.press("Return")
        assert not desk.dialog and root.focus_get() == speaker and not root.grab_current()
        keys.press("Left")
    if desk.more.winfo_viewable():
        check_more(pointer=first == PEBBLE)
        keys.press("Left")
    assert root.focus_get() == notice
    keys.press("Return")
    assert desk.dialog and root.focus_get() == desk.dialog.quiet
    keys.press("Escape")
    assert root.focus_get() == notice and not desk.dialog
    keys.press("Right")
    if desk.more.winfo_viewable():
        assert root.focus_get() == desk.more
        keys.press("Right")
    if speaker.winfo_viewable():
        assert root.focus_get() == speaker
        keys.press("Right")
    assert root.focus_get() == clock
    keys.press("Return")
    assert desk.dialog and root.focus_get() == desk.dialog.active
    keys.press("Escape")
    assert root.focus_get() == clock and not desk.dialog
    keys.press("Right")
    assert root.focus_get() == notice
    keys.press("b", 0x40)
    assert root.focus_get() == clock
    keys.press("Escape")
    assert root.focus_get() == opener and desk.status_origin is None

    clock.state(["disabled"])
    keys.press("b", 0x40)
    if desk.more.winfo_viewable():
        keys.press("Right")
        assert root.focus_get() == desk.more
    if speaker.winfo_viewable():
        keys.press("Right")
        assert root.focus_get() == speaker
    keys.press("Right")
    assert root.focus_get() == notice
    clock.state(["!disabled"])
    keys.press("Tab")
    assert root.focus_get() == desk.desktop_button and desk.status_origin is None
    assert counts == {task: task.requests for task in desk.tasks.values()}
    assert before == (app.channels(), desk.filter.get(), desk.recent, desk.notices.messages)
    print("PASS Win+B arrows, Sound, notifications, calendar, Escape and Tab" if speaker.winfo_viewable()
          else "PASS Win+B arrows, both panels, Escape and Tab", first.name, second.name)


def check_calendar(first, *, pointer):
    from datetime import date

    before = app.channels(), desk.filter.get(), desk.recent.copy(), desk.notices.messages.copy()
    counts = {task: task.requests for task in desk.tasks.values()}
    clock = desk.clock.button
    opener = clock if pointer else desk.tasks[first].button
    opener.focus_force()
    root.update()
    if pointer:
        visible(clock)
        for event in ("ButtonPress-1", "ButtonRelease-1"):
            clock.event_generate("<" + event + ">", x=8, y=8)
        root.update()
    else:
        if display_mode:
            visible(clock)
        if display_mode and first == SPROUT:
            # Constrain the gap even though the normal two-app bar now fits.
            keys.press("b", 0x40)
            assert root.focus_get() == clock
            keys.press("Left")
            assert root.focus_get() == desk.sound
            keys.press("Left")
            assert root.focus_get() == desk.more
            left = desk.sound.winfo_x() - desk.bar.winfo_x() - desk.bar.winfo_width()
            desk.desktop_button.place_configure(x=2 - left)
            root.update()
            assert not desk.more.winfo_viewable() and root.focus_get() == clock
            visible(desk.sound)
            desk.more.invoke()
            assert not desk.dialog
            keys.press("Left")
            assert root.focus_get() == desk.sound
            keys.press("Left")
            assert root.focus_get() == desk.notices.button
            keys.press("Right")
            assert root.focus_get() == desk.sound
            desk.desktop_button.place_configure(x=0)
            root.update()
            visible(desk.more)
            print("PASS More icons crowded, Clock and Sound retained, hidden button skipped")
            room = clock.winfo_x() - desk.bar.winfo_x() - desk.bar.winfo_width()
            desk.desktop_button.place_configure(x=1 - room)
            root.update()
            assert not desk.sound.winfo_viewable() and root.focus_get() == clock
            assert not desk.icon_hint.winfo_viewable() and desk.notices.button.winfo_viewable()
            desk.sound.invoke()
            assert not desk.dialog
            keys.press("a", 0x40)
            assert root.focus_get() == desk.dialog.quiet
            keys.press("Escape")
            assert root.focus_get() == clock
            desk.desktop_button.place_configure(x=0)
            root.update()
            visible(desk.sound)
            print("PASS Sound crowded, focus to Clock, Win+A fallback and restored icon")
            gap = desk.notices.button.winfo_x() - desk.bar.winfo_x() - desk.bar.winfo_width()
            desk.desktop_button.place_configure(x=1 - gap)
            root.update()
            assert not clock.winfo_viewable() and desk.notices.button.winfo_viewable()
            assert root.focus_get() == desk.notices.button
            keys.press("Escape")
            assert root.focus_get() == opener
            keys.press("b", 0x40)
            keys.press("Left")
            assert root.focus_get() == desk.notices.button
            keys.press("Escape")
            assert root.focus_get() == opener
            print("PASS Win+B skips hidden clock")
        keys.press("d", 0x48)
        if display_mode and first == SPROUT:
            assert desk.dialog and not clock.winfo_viewable()
            desk.desktop_button.place_configure(x=0)
            root.update()
            visible(clock)
            print("PASS calendar shortcut with one pixel before Notifications")
    panel = desk.dialog
    assert root.grab_current() == panel and panel.grab_status() == "local"
    assert panel.selected == date.today() and root.focus_get() == panel.active
    for widget in (panel, panel.close, panel.time, panel.date_label, panel.back, panel.today,
                   panel.next, *panel.days):
        visible(widget)
    assert panel.winfo_rooty() + panel.winfo_height() <= desk.bar.master.winfo_rooty()
    assert panel.time.cget("text").startswith(clock.cget("text").splitlines()[0])
    if pointer:
        # Move only the panel selection. The guest clock stays untouched.
        panel.select(date(2024, 1, 31))
        root.update()
        keys.press("Next")
        assert panel.selected == date(2024, 2, 29)
        assert panel.active is panel.days[31] and root.focus_get() == panel.active
        assert sum(day is not None for day in panel.dates) == 29
        assert panel.days[32].cget("state") == "disabled"
        # Classic Tk buttons track the pointer entering before release.
        for event in ("Enter", "Motion", "ButtonPress-1", "ButtonRelease-1", "Leave"):
            panel.days[3].event_generate("<" + event + ">", x=6, y=6)
        root.update()
        assert panel.selected == date(2024, 2, 1)
        keys.press("Prior")
        keys.press("Left")
        assert panel.selected == date(2023, 12, 31)
        keys.press("Down")
        assert panel.selected == date(2024, 1, 7)
        keys.press("Up")
        keys.press("Right")
        assert panel.selected == date(2024, 1, 1)
        panel.select(date(2023, 1, 31))
        panel.next.invoke()
        assert panel.selected == date(2023, 2, 28)
        panel.back.invoke()
        assert panel.selected == date(2023, 1, 28)
        root.update()
        keys.press("Home")
        assert panel.selected == date.today() and root.focus_get() == panel.active
        keys.press("Escape")
    else:
        keys.press("Tab")
        assert root.focus_get() == panel.close
        keys.press("Tab", 1)
        assert root.focus_get() == panel.active
        keys.press("d", 0x48)
    assert not desk.dialog and not root.grab_current() and root.focus_get() == opener
    assert counts == {task: task.requests for task in desk.tasks.values()}
    assert before == (app.channels(), desk.filter.get(), desk.recent, desk.notices.messages)
    print("PASS calendar", first.name, "pointer and dates" if pointer else "shortcut and focus")


def check_volume_label(sound, muted):
    level = sound.level
    label = "Volume (muted)" if muted else "Volume"
    assert level.cget("label") == label and sound.mute.instate(["selected" if muted else "!selected"])
    visible(level)
    width = int(root.tk.call("font", "measure", level["font"], label))
    assert width + 2 * level.winfo_pixels(level["highlightthickness"]) < level.winfo_width()


def check_sound_pointer(opener):
    speaker = desk.sound
    visible(speaker)
    speaker.focus_force()
    root.update()
    for event in ("ButtonPress-1", "ButtonRelease-1"):
        speaker.event_generate("<" + event + ">", x=8, y=8)
    root.update()
    panel = desk.dialog
    assert panel.title() == "Sound" and root.grab_current() == panel
    preview = panel.sound
    assert root.focus_get() == preview.level and preview.outputs.curselection() == (1,)
    assert preview.level.get() == 55
    check_volume_label(preview, True)
    mark = speaker.mark
    # Center of the cross is transparent between the two unmuted waves.
    center = ((11 * mark.width() + 13) // 14, (mark.height() + 1) // 2)
    assert not mark.transparency_get(*center)
    keys.press("Left")
    keys.press("Tab")
    keys.press("space")
    check_volume_label(preview, False)
    assert preview.level.get() == 54
    assert mark.transparency_get(*center)
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == speaker

    opener.focus_force()
    root.update()
    keys.press("a", 0x40)
    panel = desk.dialog
    preview = panel.sound
    assert preview.outputs.curselection() == (1,) and preview.level.get() == 54
    check_volume_label(preview, False)
    for widget in (panel.dismiss, panel.clear, preview.outputs, preview.level):
        keys.press("Tab")
        assert root.focus_get() == widget
    keys.press("Right")
    keys.press("Tab")
    keys.press("space")
    assert preview.level.get() == 55
    check_volume_label(preview, True)
    assert not mark.transparency_get(*center)
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == opener
    print("PASS Sound pointer, Headphones muted 55 to 54, Win+A restored mute at 55")


def check_sound(editor, peer):
    notices = desk.notices
    opener = editor.button
    before = (app.channels(), desk.recent.copy(), desk.filter.get(), notices.messages.copy(),
              editor.requests, peer.requests)
    assert notices.quiet.get() and len(notices.messages) == 2
    opener.focus_force()
    root.update()
    keys.press("a", 0x40)
    panel = desk.dialog
    sound = panel.sound
    for widget in (panel, sound, sound.title, sound.outputs, sound.level, sound.mute, panel.close):
        visible(widget)
    assert panel.winfo_rooty() + panel.winfo_height() <= desk.bar.master.winfo_rooty()
    assert root.focus_get() == panel.quiet and root.grab_current() == panel
    for widget in (panel.dismiss, panel.clear, sound.outputs):
        keys.press("Tab")
        assert root.focus_get() == widget
    assert sound.outputs.get(0, "end") == ("Speakers", "Headphones")
    assert sound.outputs.curselection() == (0,) and sound.level.get() == 54
    check_volume_label(sound, False)
    keys.press("Down")
    assert sound.outputs.curselection() == (1,) and notices.output == 1
    keys.press("Tab")
    assert root.focus_get() == sound.level
    keys.press("Right")
    assert sound.level.get() == 55 and [v.get() for v in notices.levels] == [54, 55]
    keys.press("Tab")
    assert root.focus_get() == sound.mute and sound.mute.instate(["!selected"])
    keys.press("space")
    assert sound.mute.instate(["selected"]) and sound.level.get() == 55
    assert [v.get() for v in notices.muted] == [False, True]
    check_volume_label(sound, True)
    keys.press("Tab", 1)
    assert root.focus_get() == sound.level
    keys.press("Tab", 1)
    assert root.focus_get() == sound.outputs
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == opener
    print("PASS simulated sound, keyboard Headphones 55 and Escape to Pebble")

    keys.press("a", 0x40)
    panel = desk.dialog
    sound = panel.sound
    rows = sound.outputs
    assert rows.curselection() == (1,) and sound.level.get() == 55
    check_volume_label(sound, True)
    for widget in (panel.dismiss, panel.clear, rows, sound.level):
        keys.press("Tab")
        assert root.focus_get() == widget
    keys.press("Right")
    assert sound.level.get() == 56
    check_volume_label(sound, True)
    keys.press("Tab")
    assert root.focus_get() == sound.mute
    keys.press("Return")
    check_volume_label(sound, False)
    assert sound.level.get() == 56 and notices.muted[1].get() is False
    keys.press("Tab", 1)
    assert root.focus_get() == sound.level
    keys.press("Left")
    assert sound.level.get() == 55
    keys.press("Tab")
    keys.press("space")
    check_volume_label(sound, True)
    assert [v.get() for v in notices.levels] == [54, 55]
    print("PASS volume label, reopened muted at 55, adjusted muted to 56, Enter unmuted at 56")
    for index, expected in ((0, 54), (1, 55)):
        _, y, _, height = rows.bbox(index)
        for event in ("ButtonPress-1", "ButtonRelease-1"):
            rows.event_generate("<" + event + ">", x=10, y=y + height // 2)
        root.update()
        assert rows.curselection() == (index,) and notices.output == index
        assert sound.level.get() == expected
        check_volume_label(sound, index == 1)
        if index == 0:
            keys.press("Tab")
            assert root.focus_get() == sound.level
            for key, value in (("Home", 0), ("Left", 0), ("End", 100), ("Right", 100)):
                keys.press(key)
                assert sound.level.get() == value
                check_volume_label(sound, False)
            for muted in (True, False):
                for event in ("ButtonPress-1", "ButtonRelease-1"):
                    sound.mute.event_generate("<" + event + ">", x=8, y=8)
                root.update()
                assert [v.get() for v in notices.muted] == [muted, True]
                check_volume_label(sound, muted)
                assert sound.level.get() == 100
    assert [v.get() for v in notices.levels] == [100, 55]
    print("PASS volume label, Speakers clear at zero, pointer toggled at 100, Headphones muted")
    print("PASS output mute, Space kept Headphones 55 muted, pointer restored Speakers 100")
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == opener
    if desk.sound.winfo_viewable():
        check_sound_pointer(opener)
    assert notices.quiet.get() and not notices.banner.winfo_ismapped()
    assert desk.tasks == {PEBBLE: editor, SPROUT: peer} and locked(PEBBLE) and locked(SPROUT)
    assert (app.channels(), desk.recent, desk.filter.get(), notices.messages,
            editor.requests, peer.requests) == before
    print("PASS simulated sound, pointer Speakers 0 to 100, Headphones 55, both tasks intact")


def check_banner(shell):
    banner, contrast = shell.notices.banner, shell.contrast_button
    visible(banner)
    visible(contrast)
    for neighbor in (shell.heading, shell.pinned_button, shell.recent_button):
        if neighbor.winfo_viewable():
            assert neighbor.winfo_rootx() + neighbor.winfo_width() + 4 <= banner.winfo_rootx()
    assert banner.winfo_rootx() + banner.winfo_width() + 4 <= contrast.winfo_rootx()
    assert contrast.winfo_rooty() <= banner.winfo_rooty()
    assert banner.winfo_rooty() + banner.winfo_height() <= contrast.winfo_rooty() + contrast.winfo_height()


def check_notices(first, second=None):
    notices = desk.notices
    task = desk.tasks[first]
    before = app.channels(), desk.recent.copy(), desk.filter.get(), task.requests
    expected = [first.name + " is ready."]
    if second:
        expected.insert(0, second.name + " is ready.")
        assert notices.quiet.get() and not notices.banner.winfo_ismapped()
        assert notices.timeout is None
        button = notices.button
        visible(button)
        button.focus_force()
        root.update()
        for event in ("ButtonPress-1", "ButtonRelease-1"):
            button.event_generate("<" + event + ">", x=8, y=8)
        root.update()
    else:
        check_banner(desk)
        assert notices.banner.cget("text") == expected[0] and notices.timeout is not None
        assert desk.heading.winfo_rootx() + desk.heading.winfo_width() <= notices.banner.winfo_rootx()
        button = task.button
        button.focus_force()
        root.update()
        if first == SPROUT:
            until(lambda: notices.timeout is None)
            assert not notices.banner.winfo_ismapped() and root.focus_get() == button
            # Leave just one pixel between the center group and desktop edge.
            gap = desk.desktop_button.winfo_x() - desk.bar.winfo_x() - desk.bar.winfo_width()
            desk.desktop_button.place_configure(x=1 - gap)
            root.update()
            assert not notices.button.winfo_ismapped()
            keys.press("b", 0x40)
            assert root.focus_get() == button and desk.status_origin is None
            print("PASS Win+B stays put without visible controls")
        keys.press("a", 0x40)
        if first == SPROUT:
            assert desk.dialog and not notices.button.winfo_ismapped()
            desk.desktop_button.place_configure(x=0)
            root.update()
            visible(notices.button)
            print("PASS banner timeout retained history and crowded bar kept Win+A")
    panel = desk.dialog
    assert root.grab_current() == panel and panel.grab_status() == "local"
    assert root.focus_get() == panel.quiet
    assert not notices.banner.winfo_ismapped() and notices.timeout is None
    assert notices.messages == expected and panel.history.get(0, "end") == tuple(expected)
    assert panel.winfo_rooty() + panel.winfo_height() <= desk.bar.master.winfo_rooty()
    for widget in (panel, panel.history, panel.quiet, panel.dismiss, panel.clear, panel.close):
        visible(widget)
    keys.press("space")
    assert notices.quiet.get() == (second is None)
    if second:
        keys.press("Tab")
        assert root.focus_get() == panel.dismiss
        keys.press("Tab")
        assert root.focus_get() == panel.clear
        keys.press("Return")
        assert not notices.messages and panel.clear.instate(["disabled"])
        assert panel.history.get(0, "end") == ("No new notifications",)
        assert panel.dismiss.instate(["disabled"]) and root.focus_get() == panel.quiet
        keys.press("a", 0x40)
    else:
        keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == button
    assert before == (app.channels(), desk.recent, desk.filter.get(), task.requests)
    print("PASS notifications", first.name, "quiet and clear" if second else "banner and Win+A return")


def check_dismissal():
    notices = desk.notices
    before = app.channels(), desk.recent.copy(), desk.filter.get()
    expected = notices.messages.copy()
    assert expected[0] == expected[3] and expected[2] == expected[4]
    desk.search.focus_force()
    root.update()
    keys.press("a", 0x40)
    panel = desk.dialog
    rows = panel.history
    visible(rows)
    # Remove the second Sprout with the pointer, keeping the newest one.
    _, y, _, height = rows.bbox(3)
    for event in ("ButtonPress-1", "ButtonRelease-1"):
        rows.event_generate("<" + event + ">", x=10, y=y + height // 2)
    root.update()
    assert rows.curselection() == (3,)
    for event in ("ButtonPress-1", "ButtonRelease-1"):
        panel.dismiss.event_generate("<" + event + ">", x=8, y=8)
    root.update()
    del expected[3]
    assert root.focus_get() == rows and rows.curselection() == (3,)
    assert notices.messages == expected and rows.get(0, "end") == tuple(expected)
    keys.press("Escape")
    assert not desk.dialog and root.focus_get() == desk.search
    keys.press("a", 0x40)
    panel = desk.dialog
    rows = panel.history
    assert rows.get(0, "end") == tuple(expected)
    keys.press("Tab", 1)
    assert root.focus_get() == rows
    keys.press("Down")
    assert rows.curselection() == (1,)
    for index in (1, 1, 1, 0):
        assert rows.curselection() == (index,) and root.focus_get() == rows
        keys.press("Delete")
        del expected[index]
        assert notices.messages == expected
        if expected:
            assert rows.get(0, "end") == tuple(expected)
    assert root.focus_get() == panel.quiet and rows.get(0, "end") == ("No new notifications",)
    assert panel.clear.instate(["disabled"]) and panel.dismiss.instate(["disabled"])
    keys.press("Escape")
    assert root.focus_get() == desk.search and not desk.dialog and not root.grab_current()
    assert before == (app.channels(), desk.recent, desk.filter.get())
    print("PASS pointer dismissed second Sprout, reopen and four Delete keys, empty focus")


def check_command_switch(first, second, *, run):
    from copy import copy

    source = "Run" if run else "Search"
    a, b = desk.tasks[first], desk.tasks[second]
    before = app.channels(), desk.recent.copy(), desk.notices.messages.copy(), desk.filter.get()
    counts = a.requests, b.requests

    def review(pkg, action="Switch", *, nested=False):
        panel = app.shortcut("r" if run and not nested else "s")
        if run:
            if nested:
                keys.press("r", 0x40)
            assert root.focus_get() == panel.entry and root.grab_current() == panel.run
            panel.value.set(SPROUT_ALIAS if nested and pkg == SPROUT else f'"{catalog.target(pkg).name}"')
        else:
            panel.query.set(pkg.name[:3])
            root.update()
            assert panel.results.get(0, "end") == (pkg.name,)
            if action == "Switch":
                keys.press("Down")
            else:
                assert root.focus_get() == panel.search
        keys.press("Return")
        assert panel.modal.title() == "Switch to a running app"
        assert root.grab_current() == panel.modal and root.focus_get() == panel.decline
        assert panel.label.get().splitlines() == [f"{action} to {pkg.name}?", catalog.target(pkg).name]
        assert panel.accept.cget("text") == action
        visible(panel.accept)
        visible(panel.decline)
        return panel

    class Withdrawn:
        def registered(self, pkg):
            assert pkg == second
            return False

    for change in ("input", "registration", "identity", "visibility"):
        panel = review(second)
        if change == "input":
            (panel.value if run else panel.query).set(first.name)
        elif change == "visibility":
            for phase in ("hidden", "shown"):
                desk.request(second, b)
                until(lambda: b.phase == phase)
            # Restoring the client can take focus on bare Xvfb. Return to
            # the same pending confirmation before exercising its button.
            panel.decline.focus_force()
            root.update()
        assert root.focus_get() == panel.decline and root.grab_current() == panel.modal
        if change == "identity":
            desk.tasks[second] = copy(b)
        elif change == "registration":
            desk.catalog = Withdrawn()
        try:
            panel.accept.invoke()
        finally:
            desk.tasks[second] = b
            desk.catalog = catalog
        root.update()
        assert not desk.busy.get() and panel.modal.title() == source
        assert root.grab_current() == panel.modal and root.focus_get().cget("text") == "OK"
        keys.press("Return")
        assert not panel.modal and root.focus_get() == (panel.entry if run else panel.search)
        if run:
            assert root.grab_current() == panel.run
            if change == "input":
                assert panel.value.get() == first.name
        keys.press("Escape")
        assert not desk.dialog and root.focus_get() == desk.search
        assert (a.requests, b.requests) == (counts[0], counts[1] + (2 if change == "visibility" else 0))
    print("PASS", source, "refused changed input, registration, task and repeated visibility", second.name)

    for pkg, task, peer in ((second, b, a), (first, a, b)):
        restoring = task is a
        if restoring:
            desk.request(pkg, task)
            until(lambda: task.phase == "hidden")
        count, other = task.requests, peer.requests
        label = "Restore and switch" if restoring else "Switch"
        panel = review(pkg, label, nested=run and restoring)
        ui.key(panel.accept, "space")
        assert not desk.dialog and not root.grab_current()
        until(lambda: not desk.busy.get())
        assert root.focus_get() is None and desk.status.get() == "Switched to " + pkg.name
        assert desk.last_switch is task and desk.pending is None
        assert task.requests == count + (2 if restoring else 1) and peer.requests == other
        assert desk.tasks == {first: a, second: b} and a.phase == b.phase == "shown"
        assert not list(a.channel.iterdir()) and not list(b.channel.iterdir())
        assert locked(first) and locked(second)
        assert (app.channels(), desk.recent, desk.notices.messages, desk.filter.get()) == before
        print("PASS", source, label, pkg.name, "same window, locks and history")
        if run and restoring and pkg == SPROUT:
            assert panel.value.get() == SPROUT_ALIAS
            print("PASS nested Run Local AppData restored existing Sprout")
        if not run and restoring:
            print("PASS Search prefix Enter restored", pkg.name)


def double_click_row(y):
    ui.stamp += 1000
    for _ in range(2):
        ui.stamp += 80
        for kind in ("Press", "Release"):
            desk.items.event_generate("<Button" + kind + "-1>", x=6, y=y, time=ui.stamp,
                                      rootx=100, rooty=100)
    root.update()


def check_recent(first, second, *, pinned=False):
    ui.search(second)
    button = desk.pinned_button if pinned else desk.recent_button
    visible(button)
    assert desk.heading.winfo_rootx() + desk.heading.winfo_width() <= button.winfo_rootx()
    neighbor = desk.recent_button if pinned else desk.contrast_button
    assert button.winfo_rootx() + button.winfo_width() <= neighbor.winfo_rootx()
    assert button.winfo_rooty() + button.winfo_height() <= desk.search.winfo_rooty()
    expected = [SPROUT.name, PEBBLE.name] if pinned else [second.name, first.name]
    kind = "Pinned" if pinned else "Recent"

    def custody():
        return (app.channels(), desk.recent.copy(), desk.notices.messages.copy(),
                [(p, t, t.phase, t.requests) for p, t in desk.tasks.items()])

    def menu():
        m = desk.dialog
        assert isinstance(m, tk.Menu) and m == root.focus_get() == root.grab_current()
        assert m.grab_status() == "local" and m.index("active") == 0
        assert [m.entrycget(i, "label") for i in range(m.index("end") + 1)] == expected
        assert button.winfo_rooty() + button.winfo_height() <= m.winfo_rooty()
        assert m.winfo_rootx() + m.winfo_width() <= root.winfo_screenwidth()
        assert m.winfo_rooty() + m.winfo_height() <= root.winfo_screenheight()
        return m

    before, query = custody(), desk.filter.get()
    keys.press("Down")
    stops = [desk.contrast_button, desk.recent_button]
    if pinned:
        stops.append(button)
    for target in stops:
        keys.press("Tab", 1)
        assert root.focus_get() == target
    desk.busy.set(True)
    try:
        button.invoke()
        assert not desk.dialog
    finally:
        desk.busy.set(False)
    keys.press("Return", 0x04)
    assert not desk.dialog
    keys.press("Return")
    menu()
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == button
    assert (desk.filter.get(), desk.selected()) == (query, second.name)

    class Withdrawn:
        def __getattr__(self, name):
            return getattr(catalog, name)

        def registered(self, pkg):
            return pkg != first and catalog.registered(pkg)

    keys.press("space")
    menu()
    desk.catalog = Withdrawn()
    try:
        keys.press("Down")
        keys.press("Return")
    finally:
        desk.catalog = catalog
    assert desk.status.get() == f"{kind} apps changed. Check the installation in Start."
    assert (desk.filter.get(), desk.selected()) == (query, second.name) and custody() == before
    keys.press("KP_Enter")
    menu()
    keys.press("Down")
    keys.press("Return")
    assert root.focus_get() == desk.items and desk.filter.get() == desk.selected() == expected[1]
    assert desk.open_button.cget("text") == "Switch to" and custody() == before
    for event in ("Enter", "Motion", "ButtonPress-1", "ButtonRelease-1"):
        button.event_generate(f"<{event}>", x=8, y=8)
    root.update()
    m = menu()
    m.event_generate("<ButtonRelease-1>", x=8, y=m.yposition(0) + 5)
    root.update()
    button.event_generate("<Leave>", x=-1, y=-1)
    assert not desk.dialog and not root.grab_current() and root.focus_get() == desk.items
    assert desk.filter.get() == desk.selected() == expected[0] and custody() == before
    assert desk.ready_names == [second.name, first.name] and all(locked(p) for p in (first, second))
    assert desk.start_pins == [SPROUT.name, PEBBLE.name]
    print("PASS pinned apps" if pinned else "PASS recent apps", *expected,
          "Escape, registration change, keyboard and pointer, no requests")


def check_running_pins(target, label):
    from copy import copy

    def state():
        return (desk.filter.get(), desk.selected(), desk.ready_names.copy(), desk.last_switch,
                [(pkg, task, task.phase, task.requests, catalog.pinned(pkg), locked(pkg))
                 for pkg, task in desk.tasks.items()])

    class Withdrawn:
        def __getattr__(self, name):
            return getattr(catalog, name)

        def registered(self, pkg):
            return pkg != PEBBLE and catalog.registered(pkg)

    before = state()
    pins = [SPROUT.name, PEBBLE.name]
    labels = [label, "Unpin from Start"]
    assert desk.start_pins == pins and all(locked(pkg) for pkg in desk.tasks)
    item_menu(PEBBLE, labels)
    keys.press("t", 0x04)
    assert desk.dialog and desk.start_pins == pins
    keys.press("Escape")
    assert not desk.dialog and desk.start_pins == pins and root.focus_get() == desk.items
    # Capture the stale identity synchronously. The live client's watcher
    # must see its original task on every trip through the event loop.
    desk.tasks[PEBBLE] = copy(target)
    try:
        desk.items.event_generate("<KeyPress-F10>", state=1, when="now")
        assert desk.dialog
    finally:
        desk.tasks[PEBBLE] = target
    root.update()
    assert root.focus_get() == root.grab_current() == desk.dialog
    keys.press("t")
    assert not desk.dialog and desk.start_pins == pins and state() == before
    for change in ("registration", "order"):
        item_menu(PEBBLE, labels)
        if change == "registration":
            desk.catalog = Withdrawn()
        else:
            desk.start_pins.reverse()
        try:
            keys.press("t")
            assert not desk.dialog and desk.start_pins == (pins[::-1] if change == "order" else pins)
            if change == "registration":
                assert desk.status.get() == "Check the app in Start again."
        finally:
            desk.catalog = catalog
            desk.start_pins[:] = pins
    assert state() == before
    item_menu(PEBBLE, labels)
    keys.press("t")
    assert desk.start_pins == [SPROUT.name] and desk.status.get() == "Unpinned from Start · Pebble"
    assert root.focus_get() == desk.items and not root.grab_current() and state() == before
    item_menu(PEBBLE, [label, "Pin to Start"], pointer=True)
    menu = desk.dialog
    menu.event_generate("<ButtonRelease-1>", x=8, y=menu.yposition(1) + 5)
    root.update()
    assert desk.start_pins == pins and desk.status.get() == "Pinned to Start · Pebble"
    assert root.focus_get() == desk.items and not root.grab_current() and state() == before
    print("PASS running Start pin Pebble", target.phase, "keyboard and pointer, stale refused, no requests")


def check_start_switch(first, second):
    a, b = desk.tasks[first], desk.tasks[second]
    before = app.channels(), desk.recent.copy(), desk.notices.messages.copy()
    counts = a.requests, b.requests
    ui.key(desk.start, "Return")
    ui.choose(first.name)
    links = ["Switch to", "Unpin from Start"]
    for key in ("s", "t"):
        item_menu(second, links, pointer=True)
        ui.choose(first.name)
        keys.press(key)
        assert not desk.dialog and not desk.busy.get() and counts == (a.requests, b.requests)
        assert desk.start_pins == [SPROUT.name, PEBBLE.name]

    # Returning to the same visibility does not revive the old choice.
    item_menu(second, links, pointer=True)
    menu = desk.dialog
    for phase in ("hidden", "shown"):
        desk.request(second, b)
        until(lambda: b.phase == phase)
    menu.focus_force()
    root.update()
    keys.press("s")
    assert not desk.dialog and not desk.busy.get()
    assert (a.requests, b.requests) == (counts[0], counts[1] + 2)
    print("PASS Start switch refused changed row and repeated visibility", second.name)

    button = desk.open_button

    def press():
        for event in ("Enter", "Motion", "ButtonPress-1"):
            button.event_generate(f"<{event}>", x=5, y=5)
        assert button.instate(["pressed"])

    def release():
        button.event_generate("<ButtonRelease-1>", x=5, y=5)
        button.event_generate("<Leave>", x=-1, y=-1)
        root.update()
        assert button.instate(["!pressed"])

    ui.choose(second.name)
    count = b.requests
    press()
    ui.choose(first.name)
    ui.choose(second.name)
    release()
    assert not desk.busy.get() and (a.requests, b.requests) == (counts[0], count)
    press()
    for phase in ("hidden", "shown"):
        desk.request(second, b)
        assert button.instate(["disabled"])
        until(lambda: b.phase == phase)
    release()
    assert not desk.busy.get() and (a.requests, b.requests) == (counts[0], count + 2)
    print("PASS footer refused selection and visibility round trips", second.name)

    def switch(pkg, target, peer, route):
        restoring = target is a
        if restoring:
            desk.request(pkg, target)
            until(lambda: target.phase == "hidden")
        if route == "pointer":
            ui.key(desk.start, "space")
        else:
            ui.search(pkg)
        query = desk.filter.get()
        count, untouched = target.requests, peer.requests
        label = "Restore and switch" if restoring else "Switch to"
        if route == "menu":
            if pkg == PEBBLE:
                check_running_pins(target, label)
            item_menu(pkg, [label, "Unpin from Start"], pointer=not restoring)
            for key in ("p", "u", "o"):
                keys.press(key)
                assert desk.dialog and target.requests == count
            keys.press("s" if restoring else "Return")
        elif route == "footer":
            visible(button)
            assert button.cget("text") == label and button.instate(["!disabled"])
            assert button.winfo_width() >= button.winfo_reqwidth()
            if pkg == PEBBLE:
                press()
                release()
            else:
                button.focus_force()
                root.update()
                key = "KP_Enter" if restoring else "Return"
                keys.press(key, 0x04)
                assert not desk.busy.get() and (target.requests, peer.requests) == (count, untouched)
                keys.press(key)
        elif route == "pointer":
            rows = desk.items
            double_click_row(rows.winfo_height() - 5)
            assert not desk.busy.get() and (target.requests, peer.requests) == (count, untouched)
            ui.choose(second.name if restoring else first.name)
            index = rows.get(0, "end").index(pkg.name)
            rows.see(index)
            root.update()
            _, y, _, height = rows.bbox(index)
            double_click_row(y + height // 2)
        else:
            keys.press("Down")
            assert root.focus_get() == desk.items and desk.selected() == pkg.name
            key = "KP_Enter" if restoring else "Return"
            keys.press(key, 0x04)
            desk.items.grab_set()
            keys.press(key)
            desk.items.grab_release()
            assert not desk.busy.get() and (target.requests, peer.requests) == (count, untouched)
            keys.press(key)
        assert not desk.dialog and not root.grab_current()
        until(lambda: not desk.busy.get())
        assert desk.status.get() == "Switched to " + pkg.name and root.focus_get() is None
        assert desk.last_switch is target and desk.filter.get() == query
        # A hidden client acknowledges restoration before the activation request.
        assert target.requests == count + (2 if restoring else 1) and peer.requests == untouched
        assert desk.tasks == {first: a, second: b} and a.phase == b.phase == "shown"
        assert not list(a.channel.iterdir()) and not list(b.channel.iterdir())
        assert locked(first) and locked(second)
        assert (app.channels(), desk.recent, desk.notices.messages) == before
        source = "row" if route == "menu" else "direct " + route
        print("PASS Start", source, label, pkg.name, "beside", first.name if target is b else second.name)

    for route in ("menu", "keyboard", "pointer", "footer"):
        switch(second, b, a, route)
        switch(first, a, b, route)
    check_recent(first, second)
    check_recent(first, second, pinned=True)
    ui.search(second)


def play_garden(editor, player, target=None):
    """Play one half of a fixed route in the same installed Sprout."""
    from guest_focus import garden_key, geometry, handoff

    before = app.channels(), desk.recent.copy(), editor.requests, player.requests
    assert desk.tasks == {PEBBLE: editor, SPROUT: player}
    assert locked(PEBBLE) and locked(SPROUT) and player.phase == "shown"
    first = target is None
    if first:
        # Supply initial X focus on this bare display. The return later
        # goes through the desktop's ordinary Switch to command.
        player.button.focus_force()
        root.update()
        target, _ = geometry(root, SPROUT)
        if not handoff(root, SPROUT):
            raise AssertionError("Could not focus Sprout")
        until(lambda: root.focus_get() is None)
    assert root.focus_get() is None and not desk.dialog and not root.grab_current()

    def step(key, tile, water, moves, won=0):
        assert not list(player.channel.iterdir())
        (player.channel / "garden-step").touch(exist_ok=False)
        garden_key(target, key)
        deadline = time.monotonic() + 15
        until(lambda: any(player.channel.glob("garden-[0-9]*")) or
              desk.tasks.get(SPROUT) is not player or time.monotonic() >= deadline)
        receipt, = player.channel.iterdir()
        assert receipt.name == f"garden-{tile}-{water}-{moves}-{won}", (key, receipt.name)
        receipt.unlink()

    if first:
        step("left", 0, 0, 0)      # edge
        step("right", 0, 0, 0)     # stone
        step("down", 5, 0, 1)
        step("right", 6, 1, 2)
        print("PASS Rain Garden edge and stone blocked, first drop at move 2")
    else:
        assert desk.last_switch is player
        step("down", 6, 1, 2)     # same board and blocked stone after return
        step("right", 7, 1, 3)
        step("down", 12, 1, 4)
        step("down", 17, 1, 5)
        step("right", 18, 3, 6)
        step("right", 19, 3, 7)
        step("up", 14, 3, 8)
        step("up", 9, 3, 9)
        step("up", 4, 3, 10, 1)
        step("down", 4, 3, 10, 1)
        step("restart", 0, 0, 0)
        print("PASS Rain Garden resumed at move 2, second drop at 6, bloom at 10, restart")
    assert root.focus_get() is None and locked(PEBBLE) and locked(SPROUT)
    assert desk.tasks == {PEBBLE: editor, SPROUT: player} and not list(editor.channel.iterdir())
    assert (app.channels(), desk.recent, editor.requests, player.requests) == before
    return target


def overlap(first, second, retired=None):
    a = start(first, from_list=bool(desk.home_button))
    editing = first is PEBBLE and "concordnt.note=1" in Path("/proc/cmdline").read_text().split()
    if editing:
        edit(a, "edit", "edited")
    if desk.home_button:
        check_notices(first)
        check_calendar(first, pointer=True)
    if editing:
        if "concordnt.paired-home=1" in args:
            check_home(a)
        toggle_note(a, "hidden")
        blocked_launch(a)
    b = start(second, context=bool(desk.home_button))
    garden = None
    if desk.home_button:
        if editing:
            if "concordnt.garden=1" in args:
                garden = play_garden(a, b)
            check_sound(a, b)
        check_notices(first, second)
        check_calendar(first, pointer=False)
        if desk.clock.button.winfo_viewable():
            check_status_keys(first, second)
    if editing:
        assert a.phase == "hidden" and locked(first) and locked(second)
        if desk.home_button:
            check_show_desktop(first, second, partial=True)
            check_quick_desktop(first, second, partial=True)
            check_minimize(first, second, partial=True)
        toggle_note(a, "shown")
    if desk.home_button:
        check_show_desktop(first, second)
        if editing:
            check_quick_desktop(first, second, partial=False)
        check_minimize(first, second)
        check_minimize_others(first, second)
        check_edge(first, second)
        check_marks(first, second)
        check_running_menu(first, second)
        switch_to(second, first)
        if garden is not None:
            play_garden(a, b, garden)
        switch_to(first, second)
        if editing:
            assert desk.notices.output == 1
            assert [v.get() for v in desk.notices.muted] == [False, True]
            assert [v.get() for v in desk.notices.levels] == [100, 55]
            print("PASS output mute, returned to Pebble with Speakers 100 and Headphones 55 muted")
        number_switch(second, "3")
        number_switch(first, "2", hidden=True)
        check_switcher(first, second)
        check_cycle(first, second)
        check_task_view(first, second)
        check_search_button(first)
        if editing:
            check_run_edits(first)
        check_run_browse(first, second)
        check_view_button(first, second)
        if editing:
            check_unavailable(first)
        check_snap(first, second)
        check_window_menu(first, second)
        check_command_switch(first, second, run=False)
        check_command_switch(first, second, run=True)
        check_start_switch(first, second)
    if editing:
        original = decide_close(a, b, 1, "dismiss")
        kept = decide_close(a, b, 2, "keep")
        if desk.home_button:
            assert original == kept
            type_in_note(a, b, kept)
        else:
            edit(a, "continue", "continued")
        assert desk.tasks[SPROUT] is b and b.phase == "shown"
        print("PASS unsaved note, same buffer, line 2 offset 10 to 11")
    if retired:
        desk.request(second, retired, close=True)
        assert not list(retired.channel.iterdir()) and not list(b.channel.iterdir())
        assert b.phase == "shown" and desk.tasks[second] is b
    assert a.channel != b.channel and len(desk.tasks) == 2
    assert locked(first) and locked(second)
    assert desk.remove.instate(["disabled"]) and desk.files.instate(["disabled"])
    desk.uninstall()
    desk.close()
    assert not desk.dialog and len(desk.tasks) == 2
    before = app.channels()
    ui.key(desk.search, "Return")
    assert desk.tasks[second] is b and app.channels() == before
    if desk.home_button and first is SPROUT:
        # End synthetic hover before comparing idle and focused pixels.
        for control in (desk.view_button, a.button, b.button, b.stop):
            if control.instate(["active"]):
                print("Pointer leaving before focus check", control.cget("text"))
            control.event_generate("<Leave>", x=-1, y=-1)
        root.update()
        check_cues([(desk.view_button, None), (a.button, ("t", 0x40)),
                    (b.button, ("Right",)), (b.stop, ("Tab",))])
    keys.press("t", 0x40)
    check_bar(a, b, tab=True)
    assert root.focus_get() == a.button
    if desk.home_button and display_mode:
        check_long_hints()
    ring = [a.button, b.button]
    if desk.home_button:
        ring.append(desk.home_button)
    for key, order in (("Right", ring[1:]), ("Left", ring[:0:-1])):
        for target in [*order, a.button]:
            keys.press(key)
            assert root.focus_get() == target
    # Compare the style's pixel request directly. A cloned font can report points.
    face = ttk.Style(root).lookup("TButton", "font")
    assert tuple(map(str, root.tk.splitlist(face))) == ("DejaVu Sans", str(-round(13 * desk.scale))), face
    measured = root.tk.call("font", "measure", face, "Sprout")
    print("PASS paired layout", size, desk.scale, first.name, second.name,
          "text and bar px", measured, desk.bar.winfo_width(), "both directions")
    cycle(a)
    assert b.phase == "shown" and not list(b.channel.iterdir())
    keys.press("Right")
    cycle(b)
    assert a.phase == "shown" and not list(a.channel.iterdir())
    if desk.home_button:
        history = desk.recent.copy()
        desk.filter.set("")
        ui.choose(second.name)
        assert root.focus_get() == b.button and desk.items.curselection()[0] > 0
        keys.press("Escape", 0x04)
        keys.press("z")
        assert root.focus_get() == desk.search and not desk.selected()
        keys.press("Escape")
        assert root.focus_get() == b.button and desk.start_return is None
        assert not desk.filter.get() and desk.selected() == desk.items.get("active") == second.name
        assert locked(first) and locked(second) and desk.files.instate(["disabled"])
        keys.press("Left")
        assert root.focus_get() == a.button
        keys.press("Escape", 0x04)
        keys.press("p")
        assert root.focus_get() == desk.search and desk.filter.get() == "p"
    if desk.home_button and first is SPROUT:
        count = a.requests, b.requests
        window_menu(a, "Minimize", "Maximize", "Close")
        keys.press("c")
        assert (a.requests, b.requests) == (count[0] + 1, count[1])
        print("PASS Alt+Space Close sent to Sprout alone")
    elif editing:
        decide_close(a, b, 3, "discard")
    else:
        ui.key(a.stop, "space")
    until(lambda: first not in desk.tasks)
    assert not locked(first) and locked(second) and root.focus_get() == desk.search
    if desk.home_button:
        assert not a.button.winfo_exists() and not a.mark.winfo_exists()
        assert desk.hint_task is not a and desk.last_switch is None
        task_mark(b, 15)
        keys.press("Escape")
        assert root.focus_get() == desk.start and desk.selected() == second.name
        assert desk.start_return is None and desk.files.instate(["disabled"])
        keys.press("Return")
        assert root.focus_get() == desk.search and desk.tasks == {second: b}
        assert b.phase == "shown" and not list(b.channel.iterdir())
        assert desk.recent == history and app.channels() == before and not locked(first)
        ui.choose(second.name)
        print("PASS Escape back to", second.name, "then Start after", first.name, "retired")
        number_switch(second, "2")  # Survivor moved left after its peer closed.
        desk.search.focus_force()
        root.update()
    keys.press("t", 0x40)
    cycle(b)
    count = b.requests
    if desk.home_button and first is SPROUT:
        b.stop.event_generate("<Enter>", x=6, y=6)
        root.update()
        assert desk.hint_anchor is b.stop
        for event in ("ButtonPress-1", "ButtonRelease-1"):
            b.stop.event_generate("<" + event + ">", x=6, y=6)
    else:
        ui.key(b.stop, "space")
    until(lambda: not desk.tasks)
    if desk.home_button:
        assert b.requests == count + 1 and not b.stop.winfo_exists()
        assert not desk.task_hint.winfo_ismapped() and desk.hint_anchor is None
        print("PASS Close retired one task and hint", second.name, "pointer" if first is SPROUT else "space")
    assert not locked(second) and root.focus_get() == desk.search
    assert desk.remove.instate(["!disabled"]) and desk.files.instate(["!disabled"])
    assert app.channels() == before
    print("PASS pair", first.name, "then", second.name, "both locked, survivor responsive")
    return a


def check_orbit_history(*, removed):
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    assert catalog.registered(ORBIT) == (not removed)
    panel = app.shortcut("r")
    assert root.focus_get() == panel.entry and panel.value.get() == ORBIT_ALIAS
    keys.press("Return")
    if removed:
        assert panel.modal.title() == "Run" and root.focus_get().cget("text") == "OK"
        assert any(isinstance(w, tk.Label) and w.cget("text").startswith("No installed match.")
                   for w in panel.modal.winfo_children())
    else:
        assert panel.modal.title() == "Open program" and root.focus_get() == panel.decline
        assert panel.label.get().splitlines()[:2] == ["Open Orbit?", "Orbit.exe"]
    keys.press("Escape")
    assert root.focus_get() == panel.entry and panel.value.get() == ORBIT_ALIAS
    keys.press("Escape")
    assert not desk.dialog and not desk.tasks and not desk.pending and not root.grab_current()
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    print("PASS Orbit Local AppData history", "removed" if removed else "installed")


def check_run_history(*, removed):
    before = app.channels(), desk.recent.copy(), desk.filter.get(), desk.selected()
    panel = app.shortcut("r")
    entry = panel.entry
    names = tuple(desk.recent)
    pebble = f'"{catalog.target(PEBBLE).name}"'
    assert names[:2] == (ORBIT_ALIAS if desk.home_button else '"Orbit.exe"', pebble)
    assert panel.value.get() == names[0] and root.focus_get() == entry
    assert catalog.registered(PEBBLE) == (not removed)

    def choose(key, finish):
        keys.press(key)
        # Tk creates the combobox list in Tcl, outside tkinter's widget map.
        call = root.tk.call
        box = str(call("focus"))
        assert box.startswith(str(entry) + ".") and call("winfo", "class", box) == "Listbox"
        assert tuple(call(box, "get", 0, "end")) == names
        for symbol in ("Down", finish):
            call("event", "generate", box, "<KeyPress>", "-keysym", symbol)
            root.update()
        assert not panel.modal and root.focus_get() == entry and root.grab_current() == panel.run

    choose("F4", "Escape")
    assert panel.value.get() == names[0]
    choose("Down", "Return")
    assert panel.value.get() == pebble
    keys.press("Return")
    assert root.grab_current() == panel.modal
    if removed:
        assert panel.modal.title() == "Run" and root.focus_get().cget("text") == "OK"
        assert any(isinstance(w, tk.Label) and w.cget("text").startswith("No installed match.")
                   for w in panel.modal.winfo_children())
    else:
        assert panel.modal.title() == "Open program" and root.focus_get() == panel.decline
        assert panel.label.get().splitlines()[1] == catalog.target(PEBBLE).name
    keys.press("Escape")
    assert root.focus_get() == entry and panel.value.get() == pebble
    keys.press("Escape")
    assert not desk.dialog and not root.grab_current() and root.focus_get() == desk.search
    assert (app.channels(), desk.recent, desk.filter.get(), desk.selected()) == before
    assert not desk.tasks and not desk.pending
    print("PASS Run history F4 Escape, Down Enter, quoted Pebble", "removed" if removed else "installed")


def confirm(pkg, route, value):
    panel = app.shortcut("r" if route == "Run" else "s")
    if route == "Run":
        panel.value.set(value)
        ui.key(panel.entry, "Return")
    else:
        panel.query.set(pkg.name[:3])
        root.update()
        assert panel.results.get(0, "end") == (pkg.name,)
        if desk.home_button:
            assert root.focus_get() == panel.search
        else:
            ui.key(panel.search, "Down")
        keys.press("Return")
    assert panel.modal and root.focus_get() == panel.decline
    assert panel.label.get().splitlines()[1] == catalog.target(pkg).name
    ui.key(panel.accept, "space")
    assert not desk.dialog


def pin_menu(pin, *, pointer=False, running=False):
    pin.focus_force()
    root.update()
    if pointer:
        for event in ("ButtonPress-3", "ButtonRelease-3"):
            pin.event_generate("<" + event + ">", x=6, y=6)
        root.update()
    else:
        keys.press("F10", 1)
    menu = desk.dialog
    assert isinstance(menu, tk.Menu) and root.grab_current() == root.focus_get() == menu
    assert menu.grab_status() == "local" and menu.index("active") == 0
    labels = ["Open"] if running else ["Open", "Unpin from taskbar"]
    assert [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)] == labels
    assert 0 <= menu.winfo_rootx() <= root.winfo_screenwidth() - menu.winfo_width()
    assert 0 <= menu.winfo_rooty() <= pin.winfo_rooty() - menu.winfo_height()
    return menu


def routes(first, second, route):
    history = desk.recent.copy()
    before = app.channels()
    # Only the first app is pinned. Win+T must find it again after resync.
    ui.search(first)
    ui.key(desk.pin, "space")
    desk.sync()
    root.update()
    assert catalog.pinned(first) and not catalog.pinned(second)
    pin = desk.pins[first]
    if desk.home_button and first is SPROUT:
        check_cues([(pin, ("t", 0x40)), (desk.home_button, ("Left",))])
    keys.press("t", 0x40)
    assert root.focus_get() == pin
    if desk.home_button:
        pin_menu(pin)
        keys.press("Down")
        keys.press("Escape")
        assert root.focus_get() == pin and not desk.dialog and not root.grab_current()
        assert catalog.pinned(first) and not desk.tasks and app.channels() == before
        # Remove the guest pin behind the open menu. Neither choice should
        # re-create it or start an application from the now stale shortcut.
        pin_menu(pin, pointer=True)
        catalog.set_pin(first, False)
        keys.press("o" if first is SPROUT else "u")
        assert not catalog.pinned(first) and not pin.winfo_manager()
        assert root.focus_get() == desk.start and not desk.tasks and app.channels() == before
        assert desk.recent == history and not desk.dialog and not root.grab_current()
        print("PASS pin menu Escape and stale", "Open" if first is SPROUT else "Unpin", first.name)
        ui.search(first)
        ui.key(desk.pin, "space")
        assert catalog.pinned(first)
        keys.press("t", 0x40)
        assert root.focus_get() == pin
    if desk.home_button and first is PEBBLE:
        keys.press("2", 0x40)
        assert desk.tasks[first].from_pin
        print("PASS Win+2 opened pinned Pebble")
    elif desk.home_button:
        menu = pin_menu(pin, pointer=True)
        for event in ("Motion", "ButtonPress-1", "ButtonRelease-1"):
            menu.event_generate("<" + event + ">", x=10, y=menu.yposition(0) + 5)
        root.update()
        assert desk.tasks[first].from_pin and not desk.dialog and not root.grab_current()
        print("PASS pin menu pointer opened Sprout")
    else:
        keys.press("Return")
    a = desk.tasks[first]
    assert not pin.winfo_manager() and desk.recent == history
    until(lambda: a.phase == "shown")
    assert desk.recent == history and locked(first)

    # Submitting another spelling of the already-running app must not
    # reserve a new channel or leave pending history for the next app.
    count = a.requests
    confirm(first, "Run", first.name.upper())
    if desk.home_button:
        until(lambda: not desk.busy.get())
        assert desk.status.get() == "Switched to " + first.name
        assert desk.last_switch is a and a.requests == count + 1
    else:
        assert "already" in desk.status.get()
    assert desk.tasks[first] is a
    assert desk.pending is None and desk.recent == history
    assert app.channels() - before == {a.channel}
    value = f'"{catalog.target(second).name}"' if route == "Run" else None
    confirm(second, route, value)
    b = desk.tasks[second]
    assert opening[b] == history and b.history == value
    until(lambda: b.phase == "shown")
    if desk.home_button and route == "Search":
        print("PASS Search prefix Enter opened", second.name)
    expected = [value] + history if value else history
    assert desk.recent == expected and locked(first) and locked(second)
    assert app.channels() - before == {a.channel, b.channel}
    assert not pin.winfo_manager() and a.button.winfo_viewable() and b.button.winfo_viewable()
    if route == "Run":
        if desk.home_button:
            panel = open_switcher(0x0c, [second, first])
            keys.press("Right")
            assert panel.index == 1
            counts = a.requests, b.requests
            (a.channel / "close").touch(exist_ok=False)
        else:
            ui.key(a.stop, "space")
        until(lambda: first not in desk.tasks)
        if desk.home_button:
            assert not panel.winfo_exists() and not desk.dialog and not root.grab_current()
            assert counts == (a.requests, b.requests) and desk.switch_order == [(second, b)]
            assert not list(b.channel.iterdir()) and not desk.busy.get()
            print("PASS selected Sprout exit dismissed switcher and retained Pebble")
    else:
        # Simulate the first peer exiting while the command panel still
        # remembers its button. No input is redirected through the grab.
        if desk.home_button:
            a.button.focus_force()
            root.update()
            keys.press("m", 0x40)
            until(lambda: a.phase == b.phase == "hidden")
            assert desk.minimized == {a, b}
        a.button.focus_force()
        root.update()
        keys.press("r", 0x40)
        panel = desk.panel
        assert panel.previous == a.button and root.focus_get() == panel.entry
        print("Run also retained the opening button", panel.origin == a.button)
        (a.channel / "close").touch(exist_ok=False)
        until(lambda: first not in desk.tasks)
        assert desk.dialog == panel.root and root.focus_get() == panel.entry
        assert not a.button.winfo_exists() and panel.previous == pin
        if desk.home_button:
            keys.press("M", 0x41)
            assert desk.minimized == {b} and b.phase == "hidden"
        assert panel.origin.winfo_exists()
        keys.press("Escape")
        assert not desk.dialog and not keys.errors, (desk.dialog, keys.errors)
    assert root.focus_get() == pin and pin.winfo_viewable(), (root.focus_get(), pin)
    if desk.home_button and route == "Search":
        keys.press("M", 0x41)
        until(lambda: b.phase == "shown")
        assert not desk.minimized and not list(b.channel.iterdir())
        pin.focus_force()
        root.update()
        print("PASS Win+M exit, Run blocks undo, only Sprout restored")
    check_bar(b, pin=pin, tab=True)
    assert not locked(first) and locked(second)
    if desk.home_button:
        pin_menu(pin, running=True)
        keys.press("u")
        assert desk.dialog and catalog.pinned(first)
        keys.press("Escape")
        assert root.focus_get() == pin and desk.tasks == {second: b} and locked(second)
        print("PASS pin menu Open only while running", second.name)
        number_switch(second, "3")  # Returned pin occupies slot two.
        pin.focus_force()
        root.update()
    keys.press("Right")
    cycle(b)
    if desk.home_button and route == "Search":
        panel = open_view(b.button, [second])
        count = b.requests
        (b.channel / "close").touch(exist_ok=False)
    else:
        ui.key(b.stop, "space")
    until(lambda: not desk.tasks)
    if desk.home_button and route == "Search":
        assert not panel.winfo_exists() and not desk.dialog and not root.grab_current()
        assert not b.button.winfo_exists() and b.requests == count and not desk.switch_order
        assert desk.view_button.instate(["disabled"]) and not desk.icon_hint.winfo_ismapped()
        keys.press("Tab", 0x40)
        assert not desk.dialog and not desk.busy.get()
        print("PASS Task View retired the last window and ignored empty entry", second.name)
    assert root.focus_get() == desk.search and not locked(second)
    assert desk.recent == expected and desk.pending is None and not keys.errors
    if desk.home_button:
        ui.search(second)
        assert desk.choice == second
        pin_menu(pin)
        keys.press("u")
        assert not pin.winfo_manager() and root.focus_get() == desk.start
        assert not catalog.pinned(first) and not catalog.pinned(second)
        assert desk.choice == second and desk.recent == expected and not desk.tasks
        assert app.channels() - before == {a.channel, b.channel}
        print("PASS pin menu unpinned", first.name, "while selected", second.name)
        ui.search(first)
        ui.key(desk.pin, "space")
        assert catalog.pinned(first)
    ui.search(first)
    ui.key(desk.pin, "space")
    assert not catalog.pinned(first)
    print("PASS pin", first.name, "and", route, second.name, "history, return and survivor")


def msi_pair():
    ui.key(desk.files, "space")
    setup_change(ORBIT, install=True)
    assert catalog.registered(ORBIT)
    before = app.channels()
    history = desk.recent.copy()
    editor = start(PEBBLE)
    value = ORBIT_ALIAS if desk.home_button else '"Orbit.exe"'
    confirm(ORBIT, "Run", value)
    orbit = desk.tasks[ORBIT]
    assert opening[orbit] == history and orbit.history == value
    until(lambda: orbit.phase == "shown")
    expected = [value] + history
    assert desk.recent == expected and locked(PEBBLE) and locked(ORBIT)
    check_bar(editor, orbit)
    if desk.home_button:
        switch_to(ORBIT, PEBBLE)
    pair = before | {editor.channel, orbit.channel}
    attempts = set(opening)
    confirm(SPROUT, "Run", "Sprout.exe")
    assert desk.status.get() == "Close one of the two open apps first."
    assert desk.tasks == {PEBBLE: editor, ORBIT: orbit}
    assert app.channels() == pair and set(opening) == attempts and not locked(SPROUT)
    assert desk.pending is None and desk.origin is None and desk.recent == expected
    if desk.home_button:
        menu = running_menu(editor)
        keys.press("Up")
        assert menu.index("active") == 2
        (editor.channel / "close").touch(exist_ok=False)
    else:
        ui.key(editor.stop, "space")
    until(lambda: PEBBLE not in desk.tasks)
    assert root.focus_get() == desk.search and not locked(PEBBLE)
    if desk.home_button:
        assert not menu.winfo_exists() and not desk.posted_menu and not desk.dialog and not root.grab_current()
        assert editor.requests == 0 and not list(editor.channel.iterdir())
        assert desk.tasks == {ORBIT: orbit} and orbit.phase == "shown" and locked(ORBIT)
        assert not list(orbit.channel.iterdir()) and desk.recent == expected
        print("PASS exiting Pebble retired its menu and grab, Orbit untouched")
    keys.press("t", 0x40)
    cycle(orbit)
    assert desk.tasks == {ORBIT: orbit} and locked(ORBIT) and not locked(SPROUT)
    assert app.channels() == pair and set(opening) == attempts and desk.recent == expected
    print("PASS Orbit and Pebble, third Run refused, Win+T returns to Orbit alone")

    sprout = start(SPROUT)
    assert desk.tasks == {ORBIT: orbit, SPROUT: sprout}
    assert app.channels() == pair | {sprout.channel} and set(opening) == attempts | {sprout}
    assert sprout.history is None and desk.recent == expected
    assert locked(ORBIT) and locked(SPROUT)
    check_bar(orbit, sprout)
    if desk.home_button:
        assert desk.switch_order[0][1] is sprout and desk.last_switch is orbit
        task_mark(orbit, 24)
        task_mark(sprout, 15)
        print("PASS ready Sprout did not replace the last switch to Orbit")
        running_menu(orbit)
        keys.press("c")
        assert not desk.dialog and not root.grab_current()
    else:
        ui.key(orbit.stop, "space")
    until(lambda: ORBIT not in desk.tasks)
    if desk.home_button:
        assert desk.tasks == {SPROUT: sprout} and sprout.phase == "shown"
        assert not orbit.mark.winfo_exists() and desk.last_switch is None
        task_mark(sprout, 15)
        assert not list(sprout.channel.iterdir()) and desk.recent == expected
        print("PASS task menu closes Orbit alone beside Sprout")
    assert root.focus_get() == desk.search and not locked(ORBIT) and locked(SPROUT)
    keys.press("t", 0x40)
    cycle(sprout)
    if desk.home_button:
        menu = window_menu(sprout, "Minimize", "Maximize", "Close")
        count = sprout.requests
        (sprout.channel / "close").touch(exist_ok=False)
    else:
        ui.key(sprout.stop, "space")
    until(lambda: not desk.tasks)
    if desk.home_button:
        assert not menu.winfo_exists() and not desk.posted_menu and not root.grab_current()
        assert not desk.dialog and sprout.requests == count and not list(sprout.channel.iterdir())
        print("PASS Alt+Space menu retired on client exit")
    assert not locked(SPROUT) and desk.recent == expected and root.focus_get() == desk.search
    print("PASS explicit Sprout Start beside Orbit, locks released, Run history unchanged")


def desktop_mode(options, args):
    if not options:
        return None
    required = ("d04", "taskbar", "pins", "native", "commands", "pair", "note",
                "start-emblem", "paired-home", "garden")
    if (options not in (["--desktop"], ["--check-desktop"], ["--check-client"], ["--check-pointer"]) or
            any("concordnt." + name + "=1" not in args for name in required) or
            os.getenv("D04_NATIVE") != "isolated" or os.getenv("D03_GUEST") != "isolated" or
            Path.cwd() != Path.home() / "d03"):
        raise SystemExit("Expected the paired desktop in the private guest")
    return options[0]


def focused(widget):
    # Mapping and X focus events can span multiple turns. Do not send
    # another key or redirect focus while the server delivers them.
    for _ in range(100):
        if widget.winfo_viewable() and widget.focus_get() == widget:
            return
        yield None, 0
    raise AssertionError(("focus", widget, widget.winfo_viewable(), widget.focus_get()))


def desktop_keys(shell):
    """Yield one input per turn. Let Tk dispatch it before checking the result."""
    rows = shell.items
    yield from focused(rows)
    assert not shell.apps
    files = rows.get(0, "end")
    assert PEBBLE.installer in files
    yield "Escape", 0x04
    assert shell.apps, "Start did not open"
    yield from focused(shell.search)
    yield "c", 0
    assert shell.filter.get() == "c" and shell.selected() == shell.home_title
    yield "Down", 0
    yield from focused(rows)
    assert shell.selected() == shell.home_title
    yield "Escape", 0
    yield from focused(rows)
    assert not shell.apps and rows.get(0, "end") == files
    print("PASS desktop loop Setup files, Start filter, selected Explorer, Escape to files")
    yield "x", 0x40
    menu = shell.dialog
    assert isinstance(menu, tk.Menu) and shell.root.grab_current() == menu
    yield from focused(menu)
    yield "F4", 0x08
    assert shell.dialog == menu and shell.root.grab_current() == menu
    yield "Escape", 0
    yield from focused(rows)
    assert not shell.dialog and not shell.root.grab_current()
    yield "F4", 0x0c
    assert shell.switch_ready() and not shell.tasks and not shell.recent
    assert not any(shell.catalog.registered(pkg) for pkg in shell.packages)
    assert shell.root.focus_get() == rows
    print("PASS desktop loop Quick Links dismissed, modified close refused, idle")


def setup_step(shell, original, files, position):
    """Enter opens the question. Its answer always takes a separate step."""
    from guest_focus import focused_shell, setup_key

    rows = shell.items
    key = "Escape" if position is None else (
        "Return" if position == files.index(PEBBLE.installer) else "Down")
    sequence = f"<KeyRelease-{key}>"
    released = []
    token = rows.bind(sequence, released.append, add="+")
    try:
        setup_key(shell, original, files, position)
        for _ in range(100):
            yield None, 0
            if released:
                break
        event, = released
        assert event.widget == rows and event.keycode > 0 and not event.send_event
        if key == "Return":
            assert shell.dialog and shell.root.grab_current() == shell.dialog
            assert not shell.catalog.registered(PEBBLE) and not shell.busy.get()
        else:
            assert focused_shell(shell.root) == original and not shell.root.grab_current()
    finally:
        rows.unbind(sequence, token)


def start_step(shell, original, key, *, result=False):
    """Wait for the guest to release the last key before checking the new state."""
    from guest_focus import focused_shell, start_key

    opening = key == "Escape"
    sequence = "<KeyRelease-Control_L>" if opening else f"<KeyRelease-{key}>"
    released = []
    token = shell.root.bind(sequence, released.append, add="+")
    try:
        start_key(shell, original, key, result=result)
        for _ in range(100):
            yield None, 0
            if released:
                break
        event, = released
        assert event.keycode > 0 and not event.send_event
        assert event.widget == shell.search or (
            (opening or key == "Down") and event.widget == shell.items)
        if result and key == "Return":
            # The editor may already have taken focus by the next timer turn.
            assert set(shell.tasks) == {PEBBLE} and shell.tasks[PEBBLE].requests == 0
        else:
            assert focused_shell(shell.root) == original
    finally:
        shell.root.unbind(sequence, token)


def taskbar_step(shell, task, original, *, close):
    """Observe the key on the two controls without synthesizing a Tk binding."""
    from guest_focus import taskbar_key

    key = "space" if close else "Tab"
    source = task.stop if close else task.button
    pressed, released = [], []
    bindings = []
    try:
        for widget in (task.button, task.stop):
            for kind, events in (("KeyPress", pressed), ("KeyRelease", released)):
                sequence = f"<{kind}-{key}>"
                token = widget.bind(sequence, events.append, add="+")
                bindings.append((widget, sequence, token))
        taskbar_key(shell, task, original, close=close)
        for _ in range(100):
            yield None, 0
            if released:
                break
        assert len(pressed) == len(released) == 1, (key, len(pressed), len(released))
        down, up = pressed[0], released[0]
        assert down.widget == source and up.widget in (source, task.stop)
        assert down.keycode == up.keycode and down.keycode > 0
        assert not down.send_event and not up.send_event
    finally:
        for widget, sequence, token in bindings:
            if widget.winfo_exists():
                widget.unbind(sequence, token)


def draft_keys(shell, previous, original):
    """Reopen from the same filter and answer only an already focused question."""
    from guest_focus import answer_focused_note, desktop_focus, focused_note, note_key, note_taskbar

    root = shell.root
    assert root.focus_get() == shell.search and shell.filter.get() == "peb"
    yield from start_step(shell, original, "Return", result=True)
    task = shell.tasks[PEBBLE]
    assert task is not previous and task.channel != previous.channel
    while task.phase == "ready":
        assert shell.tasks.get(PEBBLE) is task
        yield None, 0
    # GTK can take focus before Tk has mapped the new taskbar controls.
    # A shortcut sent before its destination is visible is intentionally refused.
    while not task.button.winfo_viewable() or not task.stop.winfo_viewable():
        assert shell.tasks.get(PEBBLE) is task and task.phase == "shown"
        yield None, 0
    editor = focused_note(root)
    assert editor and task.editor_window == editor and root.focus_get() is None
    assert task.phase == "shown" and locked(PEBBLE) and not task.requests
    assert not answer_focused_note(root, editor, discard=False)
    note_key(editor, 1)
    for count, discard in enumerate((False, True), 1):
        note_taskbar(root, editor)
        yield from focused(task.button)
        yield from taskbar_step(shell, task, original, close=False)
        yield from focused(task.stop)
        yield from taskbar_step(shell, task, original, close=True)
        for _ in range(100):
            assert shell.tasks.get(PEBBLE) is task and task.phase == "closing"
            assert task.requests == count and locked(PEBBLE)
            if root.focus_get() in (None, task.stop):
                assert not answer_focused_note(root, editor + 1, discard=False)
                if answer_focused_note(root, editor, discard=discard):
                    break
            yield None, 0
        else:
            raise AssertionError("Expected the focused Pebble question")
        if not discard:
            while task.phase == "closing":
                assert shell.tasks.get(PEBBLE) is task
                yield None, 0
            assert task.phase == "shown" and task.requests == 1 and locked(PEBBLE)
            assert root.focus_get() in (None, task.stop) and focused_note(root) == editor
            assert not list(task.channel.iterdir())
            print("PASS client loop Escape returned the unsaved note to the same focused editor")
    while shell.tasks:
        yield None, 0
    assert task.requests == 2 and not list(task.channel.iterdir()) and not locked(PEBBLE)
    assert shell.status.get() == "Closed Pebble"
    yield from focused(shell.search)
    assert shell.selected() == PEBBLE.name and desktop_focus(root) == "shell"
    print("PASS client loop second focused question, Tab and Space discarded, filter focused")


def removal_steps(shell, original):
    """Wait for the menu and its replacement question without changing focus."""
    from guest_focus import removal_key

    removal_key(shell, original)
    for _ in range(100):
        yield None, 0
        if shell.dialog:
            break
    menu = shell.dialog
    assert isinstance(menu, tk.Menu)
    yield from focused(menu)
    removal_key(shell, original, menu=menu)
    for _ in range(100):
        yield None, 0
        if shell.dialog and shell.dialog is not menu:
            break
    assert not menu.winfo_exists() and isinstance(shell.dialog, tk.Toplevel)
    assert shell.catalog.registered(PEBBLE) and not shell.busy.get()
    assert shell.dialog.title() == "Uninstall Pebble" and shell.root.grab_current() is shell.dialog
    print("PASS client loop guest Shift+F10, U requested removal without changing registration")


def prompt_steps(shell, original, action):
    """Wait for Tab to finish in the same question before sending Enter."""
    from guest_focus import focused_shell, prompt_key

    dialog, accept = shell.dialog, shell.accept
    cancel, = (w for w in accept.master.winfo_children() if w.cget("text") == "Cancel")
    yield from focused(cancel)
    window = focused_shell(dialog)
    assert window and window != original
    released = []
    token = dialog.bind("<KeyRelease-Tab>", released.append, add="+")
    try:
        prompt_key(shell, dialog, window, action, cancel, accept, confirm=False)
        for _ in range(100):
            yield None, 0
            if released:
                break
        event, = released
        assert event.widget in (cancel, accept) and event.keycode > 0 and not event.send_event
    finally:
        if dialog.winfo_exists():
            dialog.unbind("<KeyRelease-Tab>", token)
    yield from focused(accept)
    prompt_key(shell, dialog, window, action, cancel, accept, confirm=True)
    print("PASS client loop Cancel first, guest Tab released, Return sent for", action)
    for _ in range(100):
        yield None, 0
        if not dialog.winfo_exists():
            break
    assert not dialog.winfo_exists() and not shell.dialog and not shell.root.grab_current()


def client_keys(shell):
    """Return a previously removed guest fixture to its removed state."""
    from guest_focus import focused_note, focused_shell, geometry, note_taskbar, place, shell_exit_key

    root, rows, catalog = shell.root, shell.items, shell.catalog
    removed = catalog.profile(PEBBLE, "removed")

    def consent(action):
        yield from prompt_steps(shell, original, action)
        while shell.busy.get():
            yield None, 0
        assert not shell.dialog and not root.grab_current()
        assert shell.status.get() == action + "ed Pebble", shell.status.get()

    yield from focused(rows)
    original = focused_shell(root)
    assert original
    assert removed.is_dir() and not catalog.registered(PEBBLE) and not locked(PEBBLE)
    files = rows.get(0, "end")
    index = files.index(PEBBLE.installer)
    assert not shell.apps and rows.curselection() == (0,) and index > 0
    for target in range(1, index + 1):
        yield from setup_step(shell, original, files, target - 1)
        assert rows.curselection() == (target,) and rows.index("active") == target
        assert root.focus_get() == rows and not shell.dialog and not shell.busy.get()
    assert shell.selected() == PEBBLE.installer
    print("PASS client loop Down selected Pebble installer in Setup files")
    yield from setup_step(shell, original, files, index)
    print("PASS client loop guest Enter released, Install question still pending")
    yield from consent("Install")
    assert not removed.exists() and catalog.registered(PEBBLE)
    yield from focused(rows)
    assert not shell.apps and rows.get(0, "end") == files
    yield from start_step(shell, original, "Escape")
    yield from focused(shell.search)
    assert shell.apps and not shell.filter.get()
    print("PASS client loop Install returned to list, Ctrl+Escape opened Start")
    for key in "pebx":
        yield from start_step(shell, original, key)
    assert not rows.size() and shell.open_button.instate(["disabled"])
    yield from start_step(shell, original, "Return")
    assert shell.status.get() == "Choose an installed app for this lab."
    assert not shell.tasks and not shell.recent and shell.switch_ready() and not locked(PEBBLE)
    yield from start_step(shell, original, "BackSpace")
    assert shell.status.get() == "Search installed apps." and root.focus_get() == shell.search
    assert shell.filter.get() == "peb" and shell.search.index("insert") == 3
    assert rows.get(0, "end") == (PEBBLE.name,) and shell.selected() == PEBBLE.name
    assert shell.open_button.instate(["!disabled"]) and not shell.tasks
    print("PASS client loop guest Enter on pebx refused, Backspace restored selection and focus")
    print("PASS client loop Start selected Pebble")
    yield from start_step(shell, original, "Return", result=True)
    task = shell.tasks[PEBBLE]
    while task.phase == "ready":
        assert shell.tasks.get(PEBBLE) is task, shell.status.get()
        yield None, 0
    assert task.phase == "shown" and shell.tasks == {PEBBLE: task}
    assert shell.ready_names == [PEBBLE.name] and not shell.recent
    assert shell.filter.get() == "peb", shell.filter.get()
    assert rows.get(0, "end") == (PEBBLE.name,) and shell.selected() == PEBBLE.name
    note = focused_note(root)
    assert note and root.focus_get() is None, (note, root.focus_get(), shell.status.get())
    assert not geometry(root, PEBBLE) and not geometry(root, SPROUT, opening=True)
    window, bounds = geometry(root, PEBBLE, opening=True)
    x, y, width, height = bounds
    assert window == note and (width, height) == (320, 160) and task.unsnapped is None
    assert task.requests == 0 and locked(PEBBLE)
    _, row_y, _, row_height = rows.bbox(0)
    left, top = rows.winfo_rootx(), rows.winfo_rooty() + row_y + row_height
    right, bottom = left + rows.winfo_width(), rows.winfo_rooty() + rows.winfo_height()
    assert (x - left, y - top) == (16, 16)
    assert right - x - width >= 16 and bottom - y - height >= 16
    # Check the rejected second move on a separate trip around the loop.
    # No focus request, retry or key during the interval.
    yield None, 0
    assert not place(root, PEBBLE, window, (x + 1, y, width, height), opening=True)
    observed = focused_note(root)
    assert observed == note and root.focus_get() is None, (note, observed, root.focus_get())
    assert shell.tasks.get(PEBBLE) is task and shell.status.get() == "Pebble is shown."
    print("PASS client loop editor below sole Start result, original size, focused editor")
    assert task.editor_window == note and not list(task.channel.iterdir())
    note_taskbar(root, note)
    yield from focused(task.button)
    assert shell.tasks.get(PEBBLE) is task and task.phase == "shown" and task.requests == 0
    assert geometry(root, PEBBLE) == (window, bounds) and not list(task.channel.iterdir())
    yield from taskbar_step(shell, task, original, close=False)
    yield from focused(task.stop)
    marker = task.channel / "taskbar"
    marker.touch(exist_ok=False)
    for _ in range(100):
        if not marker.exists():
            break
        yield None, 0
    yield None, 0
    assert not marker.exists() and root.focus_get() == task.stop and not task.requests
    print("PASS client loop focused Pebble Win+T, Tab to Close, late request refused")
    assert geometry(root, PEBBLE) == (window, bounds) and locked(PEBBLE)
    assert not geometry(root, PEBBLE, opening=True)
    released = []
    sequence = "<KeyRelease-Alt_L>"
    token = root.bind(sequence, released.append, add="+")
    try:
        shell_exit_key(shell, original, task=task)
        for _ in range(100):
            yield None, 0
            if released:
                break
        event, = released
        assert event.widget is task.stop and event.keycode > 0 and not event.send_event
        assert focused_shell(root) == original and not root.grab_current()
    finally:
        root.unbind(sequence, token)
    assert shell.status.get() == "Close the running apps first."
    assert shell.tasks.get(PEBBLE) is task and task.requests == 0 and locked(PEBBLE)
    assert geometry(root, PEBBLE) == (window, bounds) and root.focus_get() == task.stop
    print("PASS client loop guest Alt+F4 refused, Alt released, mapped Pebble and lock retained")
    check_banner(shell)
    notices, recent, contrast = shell.notices, shell.recent_button, shell.contrast_button
    visible(recent)
    timer = notices.timeout
    assert timer is not None and notices.banner.cget("text") == "Pebble is ready."
    # Leave only 12 pixels between the two controls, then restore the gap.
    contrast.place_configure(x=recent.winfo_x() + recent.winfo_width() + 12 - contrast.winfo_x())
    yield None, 0
    assert contrast.winfo_x() - recent.winfo_x() - recent.winfo_width() == 12
    assert not notices.banner.winfo_ismapped() and notices.timeout == timer
    assert notices.messages == ["Pebble is ready."] and root.focus_get() == task.stop
    contrast.place_configure(x=0)
    yield None, 0
    check_banner(shell)
    assert notices.timeout == timer and notices.messages == ["Pebble is ready."]
    assert root.focus_get() == task.stop and task.requests == 0 and locked(PEBBLE)
    print("PASS client loop banner clear of controls, crowded fallback, original timer")
    yield from taskbar_step(shell, task, original, close=True)
    while shell.tasks:
        yield None, 0
    assert task.requests == 1 and not list(task.channel.iterdir()) and not locked(PEBBLE)
    assert not task.stop.winfo_exists() and shell.status.get() == "Closed Pebble"
    yield from focused(shell.search)
    assert not geometry(root, PEBBLE) and shell.selected() == PEBBLE.name
    print("PASS client loop taskbar close once, editor gone, lock released")
    yield from draft_keys(shell, task, original)
    print("PASS client loop guest taskbar Tab and Space pressed and released on all three returns")
    yield from start_step(shell, original, "Down", result=True)
    yield from focused(rows)
    assert shell.choice == PEBBLE and shell.selected() == PEBBLE.name and not shell.tasks
    assert focused_shell(root) == original and not root.grab_current()
    print("PASS client loop guest Enter launched Pebble twice, Down returned to the only result")
    yield from removal_steps(shell, original)
    yield from consent("Uninstall")
    assert removed.is_dir() and not catalog.registered(PEBBLE) and not locked(PEBBLE)
    assert not shell.tasks and not shell.ready_names and not shell.recent and shell.switch_ready()
    yield from focused(rows)
    assert shell.apps and not rows.size()
    yield from setup_step(shell, original, files, None)
    yield from focused(rows)
    assert not shell.apps and rows.get(0, "end") == files
    print("PASS client loop Uninstall returned to empty filter results, guest Escape to files")
    print("PASS client loop Pebble removed, idle")
    shell_exit_key(shell, original)


def pointer_client(shell):
    """Exercise one removed profile at a time, leaving all three removed."""
    from guest_focus import focused_shell, shell_exit_key

    yield from focused(shell.items)
    original = focused_shell(shell.root)
    assert original
    fixtures = (PEBBLE, SPROUT, ORBIT)
    for pkg in fixtures:
        yield from pointer_trip(shell, original, pkg)
        for peer in fixtures:
            assert shell.catalog.profile(peer, "removed").is_dir()
            assert not shell.catalog.registered(peer) and not locked(peer)
    shell_exit_key(shell, original)


def pointer_trip(shell, original, pkg):
    from guest_focus import _click_guest, focused_note, focused_shell, focused_windows_fixture, geometry

    assert pkg is PEBBLE or pkg is SPROUT or pkg is ORBIT
    prefix = "PASS pointer loop" if pkg is PEBBLE else "PASS pointer loop " + pkg.name
    root, rows, catalog = shell.root, shell.items, shell.catalog
    removed = catalog.profile(pkg, "removed")
    yield from focused(rows)
    assert focused_shell(root) == original
    files = rows.get(0, "end")
    assert original and not shell.apps and files.count(pkg.installer) == 1
    assert removed.is_dir() and not catalog.registered(pkg) and not locked(pkg)

    def wait_for(test, *, worker=False):
        for _ in range(3000 if worker and pkg is not PEBBLE else 250):
            yield None, 0
            if test():
                return
        raise AssertionError(("pointer transition", shell.status.get()))

    def click(control, *, row=None):
        assert not shell.tasks and shell.switch_ready() and not root.grab_current()
        assert focused_shell(root) == original and control.winfo_toplevel() is root
        _click_guest(control, original, row=row)

    def question(action, *, cancel=False):
        yield from wait_for(lambda: shell.dialog)
        dialog, accept = shell.dialog, shell.accept
        back, = (w for w in accept.master.winfo_children() if w.cget("text") == "Cancel")
        yield from focused(back)
        window = focused_shell(dialog)
        removing = action == "Uninstall"
        assert window and window != original and dialog.master is root
        assert shell.dialog is root.grab_current() is dialog and dialog.grab_status() == "local"
        assert dialog.title() == action + " " + pkg.name and shell.accept is accept
        assert accept.winfo_toplevel() is dialog and accept.cget("text") == action
        assert shell.apps == removing and not shell.tasks and not shell.busy.get()
        assert shell.selected() == (pkg.name if removing else pkg.installer)
        assert catalog.registered(pkg) is removing and not locked(pkg)
        _click_guest(back if cancel else accept, window)
        yield from wait_for(lambda: not dialog.winfo_exists() and not shell.busy.get(), worker=True)
        assert not shell.dialog and not root.grab_current()
        yield from wait_for(lambda: root.focus_get() is rows and focused_shell(root) == original)
        if cancel:
            assert catalog.registered(pkg) is removing
        else:
            assert shell.status.get() == action + "ed " + pkg.name and catalog.registered(pkg) is not removing

    for cancel in (True, False):
        assert not shell.apps and rows.get(0, "end") == files and removed.is_dir()
        click(rows, row=pkg.installer)
        yield from question("Install", cancel=cancel)
        if cancel:
            print(prefix, "double-click installer, Cancel kept removed profile")
    assert not removed.exists()
    click(shell.start)
    yield from wait_for(lambda: shell.apps and rows.winfo_viewable() and root.focus_get() is shell.search)
    assert not shell.filter.get() and catalog.registered(pkg)
    assert rows.get(0, "end").count(pkg.name) == 1
    print(prefix, "confirmed Install, Start shows", pkg.name)
    click(rows, row=pkg.name)
    yield from wait_for(lambda: pkg in shell.tasks and shell.tasks[pkg].phase == "shown", worker=True)
    task = shell.tasks[pkg]
    assert shell.tasks == {pkg: task} and shell.switch_ready()
    assert shell.selected() == pkg.name and not task.requests and locked(pkg)
    assert task.stop.cget("text") == "Close " + pkg.name
    if pkg is PEBBLE:
        yield from wait_for(lambda: task.stop.winfo_viewable() and focused_note(root) == task.editor_window)
        assert task.editor_window and root.focus_get() is None
        window = task.editor_window
        print("PASS pointer loop double-click Pebble, editor focused and locked")
    else:
        yield from wait_for(lambda: task.stop.winfo_viewable() and (
            focused_windows_fixture(root, pkg) or geometry(root, pkg)))
        window = focused_windows_fixture(root, pkg)
        if not window:
            assert geometry(root, pkg) and focused_shell(root) == original
            window = original
        print(f"PASS pointer loop double-click {pkg.name}, mapped window and lock")
    _click_guest(task.stop, window)
    yield from wait_for(lambda: not shell.tasks, worker=True)
    assert (pkg is not PEBBLE or task.editor_close) and task.requests == 1 and not list(task.channel.iterdir())
    assert not locked(pkg) and not task.stop.winfo_exists() and shell.status.get() == "Closed " + pkg.name
    yield from focused(shell.search)
    assert shell.selected() == pkg.name and focused_shell(root) == original
    if pkg is not PEBBLE:
        assert not geometry(root, pkg)
    print(prefix, "taskbar Close once, lock released, Search focused")
    assert shell.remove.cget("text") == "Uninstall"
    click(shell.remove)
    yield from question("Uninstall")
    assert removed.is_dir() and not locked(pkg) and pkg.name not in rows.get(0, "end")
    click(shell.files)
    yield from wait_for(lambda: not shell.apps and root.focus_get() is rows)
    assert rows.get(0, "end") == files and not shell.ready_names
    print(prefix, "confirmed Uninstall, returned to Setup files")


def run_desktop(root, catalog, scale, *, driver=None):
    """Run the ordinary desktop loop on the private guest display."""
    shell = PairDesktop(root, catalog, scale=scale)
    shell.enable_home()
    failed = []
    destroyed = exiting = False
    client_exits = []
    guest_input = driver in (client_keys, pointer_client)

    def fail(kind, value, tb):
        failed.append(value)
        root.quit()

    def closed(event):
        nonlocal destroyed
        if event.widget == root:
            destroyed = True

    def close_key(event):
        if (not event.state & ~(0x02 | 0x08 | 0x10) and root.focus_get() == event.widget
                and shell.switch_ready()):
            if guest_input:
                assert event.keycode > 0 and not event.send_event and event.state & 0x08
                assert event.widget is (shell.items if exiting else shell.tasks[PEBBLE].stop)
                client_exits.append(exiting)
            shell.close()
        return "break"

    def exercise():
        nonlocal exiting
        step = next(inputs, None)
        if step is None:
            exiting = True
            if guest_input:
                # The guest Alt+F4 is already queued. Never supply a fallback.
                return
            step = "F4", 0x08
        key, mask = step
        if key is None:
            root.after(20, exercise)
            return
        if guest_input:
            raise RuntimeError("Unexpected direct key in the guest client journey")
        root.focus_get().event_generate("<KeyPress>", keysym=key, state=mask)
        if not exiting:
            # A timer may run ahead of an unmapped Entry's layout and focus.
            # Queue the next turn only after the binding has run and Tk is idle.
            root.after_idle(root.after, 1, exercise)

    def ready():
        if not shell.items.winfo_viewable():
            root.after(20, ready)
            return
        shell.items.focus_force()
        if driver:
            root.after_idle(root.after, 1, exercise)

    root.report_callback_exception = fail
    root.bind("<Destroy>", closed, add="+")
    root.bind("<Mod1-F4>", close_key)
    if driver:
        inputs = driver(shell)
        timeout = 240000 if driver is pointer_client else 60000 if guest_input else 15000
        root.after(timeout, root.quit)
    root.after_idle(ready)
    root.mainloop()
    if failed:
        raise failed[0]
    if not destroyed or (driver and not exiting):
        raise RuntimeError("Desktop did not close normally")
    if driver is desktop_keys:
        print("PASS desktop loop Alt+F4 destroyed the idle shell")
    elif driver is client_keys:
        assert client_exits == [False, True]
        print("PASS client loop guest Alt+F4 destroyed the idle shell")
    elif driver is pointer_client:
        assert client_exits == [True]
        print("PASS pointer loop guest Alt+F4 destroyed the idle shell")


if __name__ == "__main__":
    app.guest()
    args = Path("/proc/cmdline").read_text().split()
    if not __debug__ or "concordnt.pair=1" not in args:
        raise SystemExit(2)
    mode = desktop_mode(sys.argv[1:], args)
    enlarged = "concordnt.pair-scale=1" in args
    compact = "concordnt.pair-compact=1" in args
    wide = "concordnt.pair-wide=1" in args
    if compact and wide:
        raise SystemExit("Choose one paired display size")
    display_mode = "compact" if compact else "wide" if wide else None
    size = "1920x1080" if wide or enlarged else "1280x800"
    if compact:
        size = "1280x720"
    catalog = app.catalog = app.NativeCatalog("/lab/d03/app-state")
    if mode:
        root = tk.Tk()
        if size != f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}":
            raise SystemExit("Unexpected paired display size")
        drivers = {"--desktop": None, "--check-desktop": desktop_keys,
                   "--check-client": client_keys, "--check-pointer": pointer_client}
        run_desktop(root, catalog, 1.5 if enlarged else 1, driver=drivers[mode])
        raise SystemExit(0)
    root = app.root = keys.root = ui.root = tk.Tk()
    keys.errors = []
    root.report_callback_exception = lambda kind, value, tb: keys.errors.append(value)
    ui.stamp = 1000
    opening = {}
    assert size == f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}"
    desk = ui.desk = keys.desk = app.desk = ObservedPair(root, catalog, scale=1.5 if enlarged else 1)
    try:
        root.update()
        if "concordnt.start-emblem=1" in args:
            check_start()
        if "concordnt.paired-home=1" in args:
            desk.enable_home()
        for pkg in (SPROUT, PEBBLE):
            setup_change(pkg, install=True)
        if "concordnt.paired-home=1" in args:
            check_contrast()
            check_start_controls()
            check_item_actions()
            check_search_prefix()
            check_local_folder()
            check_launch_consent()
            assert not desk.ready_names
        old_sprout = overlap(SPROUT, PEBBLE)
        overlap(PEBBLE, SPROUT, old_sprout)
        assert len(app.channels()) == 4 and not keys.errors
        routes(SPROUT, PEBBLE, "Run")
        routes(PEBBLE, SPROUT, "Search")
        assert len(app.channels()) == 8 and not keys.errors
        msi_pair()
        if desk.home_button:
            assert desk.notices.messages == [p.name + " is ready." for p in
                                             (SPROUT, ORBIT, PEBBLE, SPROUT, PEBBLE)]
            print("PASS five latest app notices retained")
            check_dismissal()
        assert len(app.channels()) == 11 and not keys.errors
        check_run_history(removed=False)
        # msi_pair starts Pebble, then Orbit via Run, then Sprout.
        remaining = [SPROUT.name, ORBIT.name, PEBBLE.name]
        for pkg in (SPROUT, PEBBLE, ORBIT):
            ui.search(pkg)
            if desk.home_button:
                assert desk.ready_names == remaining, desk.ready_names
            setup_change(pkg, install=False)
            assert not catalog.registered(pkg)
            if desk.home_button:
                remaining.remove(pkg.name)
                assert desk.ready_names == remaining, desk.ready_names
                assert desk.recent_button.instate(["!disabled" if remaining else "disabled"])
                pins = [PEBBLE.name] if pkg == SPROUT else []
                assert desk.start_pins == pins and desk.pinned_button.instate(["!disabled" if pins else "disabled"])
                print("PASS recent apps removed", pkg.name, "remaining", len(remaining))
                print("PASS Start pins after removal", pkg.name, len(pins))
            if pkg == PEBBLE:
                check_run_history(removed=True)
                if desk.home_button:
                    check_orbit_history(removed=False)
            if pkg == ORBIT and desk.home_button:
                check_orbit_history(removed=True)
        assert not keys.errors
        print("PASS eleven launches, all three removals")
    finally:
        # A failed assertion must not leave the peers waiting for their timers.
        for task in desk.tasks.values():
            (task.channel / "close").touch()
        desk.close()
    assert not keys.errors, keys.errors

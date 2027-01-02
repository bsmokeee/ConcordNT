# SPDX-License-Identifier: MIT
"""Focus and window placement for trusted fixtures on bare private Xvfb."""
from ctypes import (CDLL, POINTER, Structure, byref, c_char_p, c_int, c_uint, c_ulong, c_uint8,
                    c_int16, c_uint16, c_uint32, c_void_p, string_at)
from pathlib import Path

from catalog import ORBIT, SPROUT
from dispatch import guest


class Cookie(Structure):
    _fields_ = [("sequence", c_uint32)]


# Common X11 reply header followed by the fields used below.
class Header(Structure):
    _fields_ = [("type", c_uint8), ("detail", c_uint8), ("sequence", c_uint16),
                ("length", c_uint32)]


class Tree(Header):
    _fields_ = [("root", c_uint32), ("parent", c_uint32)]


class Focus(Header):
    _fields_ = [("window", c_uint32)]


class Geometry(Header):
    _fields_ = [("root", c_uint32), ("x", c_int16), ("y", c_int16),
                ("width", c_uint16), ("height", c_uint16), ("border", c_uint16)]


class Attributes(Header):
    _fields_ = [("visual", c_uint32), ("window_class", c_uint16),
                ("bit_gravity", c_uint8), ("win_gravity", c_uint8),
                ("planes", c_uint32), ("pixel", c_uint32), ("save_under", c_uint8),
                ("installed", c_uint8), ("map_state", c_uint8), ("override", c_uint8)]


def handoff(root, pkg):
    return _window(root, pkg, transfer=True)


def geometry(root, pkg, *, opening=False):
    return _window(root, pkg, transfer=False, opening=opening)


def place(root, pkg, window, rect, *, opening=False):
    return _window(root, pkg, transfer=False, change=(window, rect), opening=opening)


def answer_note(root, number):
    """Exercise three fixed decisions on the guest's mapped Pebble dialog."""
    from native import PEBBLE

    # Tab then Escape from Discard, Enter on Keep editing, Tab then Space.
    keys = {1: (0xff09, 0xff1b), 2: (0xff0d,), 3: (0xff09, 0x20)}[number]
    target = _window(root, PEBBLE, transfer=True, question=True)
    if not target:
        raise RuntimeError("Could not focus the Pebble question")
    _send_keys(target, keys)


def garden_key(target, move):
    """Send one game control only to the already focused guest window."""
    if "concordnt.garden=1" not in Path("/proc/cmdline").read_text().split():
        raise RuntimeError("Missing game fixture")
    code = {"left": 0xff51, "up": 0xff52, "right": 0xff53, "down": 0xff54, "restart": 0x72}
    _send_keys(target, (code[move],))


def focused_note(root):
    """Read the focused editor on the guest display without moving focus."""
    from native import PEBBLE

    return _window(root, PEBBLE, transfer=False, editor=True)


def focused_windows_fixture(root, pkg):
    """Read only the requested mapped Windows fixture on the private display."""
    if pkg is not SPROUT and pkg is not ORBIT:
        return False
    return _window(root, pkg, transfer=False, editor=True)


def note_key(target, step):
    """One fixed ASCII edit, Backspace and the same edit again."""
    _send_keys(target, ({1: 0x73, 2: 0xff08, 3: 0x73}[step],))


def note_taskbar(root, target):
    """Exercise just Super+T in the already focused guest editor."""
    if not target or focused_note(root) != target:
        raise RuntimeError("Expected the focused Pebble editor")
    _send_keys(target, (0x74,), super_t=True)


def answer_focused_note(root, editor, *, discard):
    """Wait for the guest editor's own question without redirecting focus."""
    from native import PEBBLE

    if type(discard) is not bool or type(editor) is not int or editor <= 1:
        raise ValueError("Expected a guest editor and an explicit choice")
    target = _window(root, PEBBLE, transfer=False, question=True, owner=editor)
    if not target:
        return False
    _send_keys(target, (0xff09, 0x20) if discard else (0xff1b,))
    return True


def _send_keys(target, keys, *, super_t=False, start=False, context=False, exit_key=False):
    guest()
    if exit_key and (super_t or start or context or keys != (0xffc1,)):
        raise ValueError("Expected only Alt+F4")
    if context and (super_t or start or keys != (0xffc7,)):
        raise ValueError("Expected only Shift+F10")
    if start and (super_t or keys != (0xff1b,)):
        raise ValueError("Expected only Ctrl+Escape")
    if "concordnt.paired-home=1" not in Path("/proc/cmdline").read_text().split() or target <= 1:
        raise RuntimeError("Missing paired guest or target")
    x, test = CDLL("libX11.so.6"), CDLL("libXtst.so.6")
    x.XOpenDisplay.argtypes, x.XOpenDisplay.restype = [c_char_p], c_void_p
    x.XCloseDisplay.argtypes = [c_void_p]
    x.XGetInputFocus.argtypes = [c_void_p, POINTER(c_ulong), POINTER(c_int)]
    x.XKeysymToKeycode.argtypes, x.XKeysymToKeycode.restype = [c_void_p, c_ulong], c_uint8
    test.XTestFakeKeyEvent.argtypes = [c_void_p, c_uint, c_int, c_ulong]
    x.XSync.argtypes = [c_void_p, c_int]
    display = x.XOpenDisplay(b":77")
    if not display:
        raise RuntimeError("Private display unavailable")
    try:
        current, revert = c_ulong(), c_int()
        def checked_code(key):
            code = x.XKeysymToKeycode(display, key)
            if not code or not x.XGetInputFocus(display, byref(current), byref(revert)) or current.value != target:
                raise RuntimeError("Missing key or changed guest focus")
            return code

        def send(code, pressed):
            if not test.XTestFakeKeyEvent(display, code, pressed, 0):
                raise RuntimeError("Guest keyboard event failed")

        modifier = checked_code(0xffeb) if super_t else None  # Super_L
        if start:
            modifier = checked_code(0xffe3)  # Control_L
        if context:
            modifier = checked_code(0xffe1)  # Shift_L
        if exit_key:
            modifier = checked_code(0xffe9)  # Alt_L
        if modifier:
            send(modifier, 1)
            x.XSync(display, 0)
        try:
            for key in keys:
                code = checked_code(key)
                send(code, 1)
                send(code, 0)
                x.XSync(display, 0)
        finally:
            if modifier:
                send(modifier, 0)
                x.XSync(display, 0)
    finally:
        x.XCloseDisplay(display)


_DESKTOP = object()


def desktop_focus(root):
    """Distinguish the shell from the bare X screen, without moving focus."""
    current = _window(root, _DESKTOP, transfer=False)
    return "shell" if type(current) is int else current


def focused_shell(root):
    """Return the exact focused Tk window or frame ID for the supplied toplevel."""
    current = _window(root, _DESKTOP, transfer=False)
    return current if type(current) is int and current > 1 else None


def removal_key(shell, original, *, menu=None):
    """Open the selected result menu or request its separate Uninstall question."""
    from native import PEBBLE

    root, rows = shell.root, shell.items
    if (type(original) is not int or original <= 1 or not shell.home_button or
            not shell.apps or shell.tasks or shell.busy.get() or
            not rows.winfo_viewable() or str(rows.cget("state")) != "normal" or
            shell.filter.get() != "peb" or rows.get(0, "end") != (PEBBLE.name,) or
            rows.curselection() != (0,) or shell.choice != PEBBLE or
            not shell.catalog.registered(PEBBLE)):
        raise RuntimeError("Expected the single registered Pebble result")
    if menu is None:
        if (not shell.switch_ready() or root.grab_current() or root.focus_get() is not rows or
                focused_shell(root) != original):
            raise RuntimeError("Expected the original guest list focus")
        _send_keys(original, (0xffc7,), context=True)
        return
    if (shell.dialog is not menu or menu.master is not root or not shell.posted_menu or
            shell.posted_menu[0] is not rows or not menu.winfo_viewable() or
            root.grab_current() is not menu or menu.grab_status() != "local" or
            root.focus_get() is not menu or menu.index("active") != 0 or
            menu.index("end") != 3 or menu.entrycget(3, "label") != "Uninstall" or
            str(menu.entrycget(3, "state")) != "normal"):
        raise RuntimeError("Expected the focused local Pebble menu")
    # Tk routes the key to the posted menu within the original X focus.
    if focused_shell(root) != original:
        raise RuntimeError("Expected the original guest window while the menu is posted")
    _send_keys(original, (0x75,))


def prompt_key(shell, dialog, window, action, cancel, accept, *, confirm):
    """Exercise only the two existing guest Pebble questions, one key per call."""
    from native import PEBBLE

    root = shell.root
    if (action not in ("Install", "Uninstall") or type(confirm) is not bool or
            type(window) is not int or window <= 1 or not shell.home_button or
            shell.tasks or shell.busy.get() or not dialog or shell.dialog is not dialog or
            dialog.master is not root or not dialog.winfo_viewable() or
            dialog.title() != action + " Pebble" or root.grab_current() is not dialog or
            dialog.grab_status() != "local" or shell.accept is not accept):
        raise RuntimeError("Expected the original local Pebble question")
    removing = action == "Uninstall"
    expected = PEBBLE.name if removing else PEBBLE.installer
    if (shell.apps != removing or shell.selected() != expected or
            shell.catalog.registered(PEBBLE) is not removing):
        raise RuntimeError("Unexpected guest selection or registration")
    for button, label in ((cancel, "Cancel"), (accept, action)):
        if (button.winfo_toplevel() is not dialog or not button.winfo_viewable() or
                not button.instate(["!disabled"]) or button.cget("text") != label):
            raise RuntimeError("Expected the two enabled prompt choices")
    if (cancel.master is not accept.master or
            root.focus_get() is not (accept if confirm else cancel) or
            focused_shell(dialog) != window):
        raise RuntimeError("Expected the focused prompt choice")
    _send_keys(window, (0xff0d if confirm else 0xff09,))


def setup_key(shell, original, files, position):
    """Walk to the one Pebble installer, or leave its empty result after removal."""
    from native import PEBBLE

    root, rows = shell.root, shell.items
    if (type(original) is not int or original <= 1 or not shell.home_button or
            shell.tasks or not shell.switch_ready() or root.grab_current() or
            root.focus_get() != rows or not rows.winfo_viewable() or
            str(rows.cget("state")) != "normal" or type(files) is not tuple or
            files.count(PEBBLE.installer) != 1 or shell.catalog.registered(PEBBLE) or
            focused_shell(root) != original):
        raise RuntimeError("Expected the focused guest list with Pebble removed")
    if position is None:
        if not shell.apps or shell.filter.get() != "peb" or rows.size() or rows.curselection():
            raise RuntimeError("Expected empty results after removal")
        _send_keys(original, (0xff1b,))
        return
    last = files.index(PEBBLE.installer)
    if (shell.apps or type(position) is not int or not 0 <= position <= last or
            rows.get(0, "end") != files or rows.curselection() != (position,) or
            rows.index("active") != position or not shell.open_button.instate(["!disabled"])):
        raise RuntimeError("Expected the original setup list and selection")
    _send_keys(original, (0xff0d if position == last else 0xff54,))


def start_key(shell, original, key, *, result=False):
    """Exercise one fixed guest search, keeping the miss separate from activation."""
    from native import PEBBLE

    root = shell.root
    opening = key == "Escape"
    target = shell.items if opening else shell.search
    if (type(result) is not bool or type(original) is not int or original <= 1 or
            not shell.home_button or
            shell.tasks or not shell.switch_ready() or root.grab_current() or
            root.focus_get() != target or not target.winfo_viewable() or
            shell.apps == opening or focused_shell(root) != original):
        raise RuntimeError("Expected the focused guest Start route")
    if result:
        rows = shell.items
        if (key not in ("Return", "Down") or not shell.apps or
                not target.instate(["!disabled", "!readonly"]) or target.get() != "peb" or
                not rows.winfo_viewable() or str(rows.cget("state")) != "normal" or
                rows.get(0, "end") != (PEBBLE.name,) or rows.curselection() != (0,) or
                shell.choice != PEBBLE or not shell.open_button.instate(["!disabled"]) or
                not shell.catalog.registered(PEBBLE)):
            raise RuntimeError("Expected only the installed Pebble result")
        _send_keys(original, (0xff0d if key == "Return" else 0xff54,))
        return
    if opening:
        if (PEBBLE.installer not in target.get(0, "end") or str(target.cget("state")) != "normal" or
                not shell.start.instate(["!disabled"])):
            raise RuntimeError("Expected the setup list and Start button")
        _send_keys(original, (0xff1b,), start=True)
        return
    prefix, code = {"p": ("", 0x70), "e": ("p", 0x65), "b": ("pe", 0x62),
                    "x": ("peb", 0x78), "Return": ("pebx", 0xff0d),
                    "BackSpace": ("pebx", 0xff08)}[key]
    if (not target.instate(["!disabled", "!readonly"]) or target.get() != prefix or
            target.index("insert") != len(prefix) or target.selection_present() or
            (prefix == "pebx" and (shell.items.size() or shell.selected() is not None))):
        raise RuntimeError("Expected the fixed Start query")
    _send_keys(original, (code,))


def taskbar_key(shell, task, original, *, close):
    """Send a fixed key to the original guest shell only on its expected button."""
    from native import PEBBLE

    root = shell.root
    if (type(close) is not bool or type(original) is not int or original <= 1 or
            shell.tasks.get(PEBBLE) is not task or task.phase != "shown" or
            not shell.home_button or not shell.switch_ready() or root.grab_current()):
        raise RuntimeError("Expected the available Pebble taskbar")
    button = task.stop if close else task.button
    if (not button or root.focus_get() != button or not button.winfo_viewable() or
            not button.instate(["!disabled"]) or focused_shell(root) != original):
        raise RuntimeError("Expected the focused taskbar control")
    _send_keys(original, (0x20 if close else 0xff09,))


def shell_exit_key(shell, original, *, task=None):
    """Ask the private guest shell to exit on Close or the restored Setup list."""
    from native import PEBBLE

    root = shell.root
    if (type(original) is not int or original <= 1 or not shell.home_button or
            not shell.switch_ready() or root.grab_current() or focused_shell(root) != original):
        raise RuntimeError("Expected the original guest shell")
    if task is None:
        rows = shell.items
        if (shell.tasks or shell.apps or shell.catalog.registered(PEBBLE) or
                root.focus_get() is not rows or not rows.winfo_viewable() or
                str(rows.cget("state")) != "normal" or PEBBLE.installer not in rows.get(0, "end")):
            raise RuntimeError("Expected the idle guest Setup list")
    elif (len(shell.tasks) != 1 or shell.tasks.get(PEBBLE) is not task or
          task.phase != "shown" or task.requests or not shell.catalog.registered(PEBBLE) or
          not task.stop or root.focus_get() is not task.stop or not task.stop.winfo_viewable() or
          not task.stop.instate(["!disabled"])):
        raise RuntimeError("Expected the focused Pebble Close button")
    _send_keys(original, (0xffc1,), exit_key=True)


def _click_guest(widget, window, *, row=None):
    """Left click the checked control, or double click one named visible row."""
    guest()
    args = Path("/proc/cmdline").read_text().split()
    if ("concordnt.paired-home=1" not in args or "concordnt.garden=1" not in args or
            type(window) is not int or window <= 1):
        raise RuntimeError("Expected the private guest and its focused window")

    def point():
        if not widget.winfo_viewable():
            raise RuntimeError("Unmapped guest control")
        if row is None:
            if not widget.instate(["!disabled", "!pressed"]):
                raise RuntimeError("Unavailable guest button")
            x, y = widget.winfo_width() // 2, widget.winfo_height() // 2
        else:
            from native import PEBBLE

            names = widget.get(0, "end")
            if (row not in (PEBBLE.installer, PEBBLE.name, SPROUT.installer, SPROUT.name,
                            ORBIT.installer, ORBIT.name) or
                    names.count(row) != 1 or
                    str(widget.cget("state")) != "normal"):
                raise RuntimeError("Expected one supported guest row")
            index = names.index(row)
            left, top, width, height = widget.bbox(index)
            x, y = left + width // 2, top + height // 2
            if widget.nearest(y) != index:
                raise RuntimeError("Guest row moved")
        x, y = widget.winfo_rootx() + x, widget.winfo_rooty() + y
        if (not 0 <= x < widget.winfo_screenwidth() or not 0 <= y < widget.winfo_screenheight() or
                widget.winfo_containing(x, y) is not widget):
            raise RuntimeError("Guest pointer target is covered or off screen")
        return x, y

    target = point()
    x, test = CDLL("libX11.so.6"), CDLL("libXtst.so.6")
    x.XOpenDisplay.argtypes, x.XOpenDisplay.restype = [c_char_p], c_void_p
    x.XCloseDisplay.argtypes = [c_void_p]
    x.XGetInputFocus.argtypes = [c_void_p, POINTER(c_ulong), POINTER(c_int)]
    x.XSync.argtypes = [c_void_p, c_int]
    test.XTestFakeMotionEvent.argtypes = [c_void_p, c_int, c_int, c_int, c_ulong]
    test.XTestFakeButtonEvent.argtypes = [c_void_p, c_uint, c_int, c_ulong]
    display = x.XOpenDisplay(b":77")
    if not display:
        raise RuntimeError("Private display unavailable")
    try:
        current, revert = c_ulong(), c_int()

        def check():
            if (not x.XGetInputFocus(display, byref(current), byref(revert)) or
                    current.value != window or point() != target):
                raise RuntimeError("Guest pointer target changed")

        check()
        if not test.XTestFakeMotionEvent(display, 0, *target, 0):
            raise RuntimeError("Guest pointer motion failed")
        x.XSync(display, 0)
        for _ in range(2 if row is not None else 1):
            check()
            if widget.winfo_pointerxy() != target:
                raise RuntimeError("Guest pointer moved")
            for pressed in (1, 0):
                if not test.XTestFakeButtonEvent(display, 1, pressed, 0):
                    raise RuntimeError("Guest pointer event failed")
        x.XSync(display, 0)
    finally:
        x.XCloseDisplay(display)


def _window(root, pkg, *, transfer, change=None, question=False, editor=False, opening=False,
            owner=None):
    from native import PEBBLE

    guest()
    if opening and (pkg is not PEBBLE or transfer or question or editor):
        return False
    if editor and ((pkg is not PEBBLE and pkg is not SPROUT and pkg is not ORBIT) or
                   transfer or change is not None):
        return False
    if owner is not None and (not question or transfer or type(owner) is not int or owner <= 1):
        return False
    if question and (pkg is not PEBBLE or (not transfer and owner is None) or change is not None):
        return False
    if "concordnt.paired-home=1" not in Path("/proc/cmdline").read_text().split():
        return False
    if pkg is _DESKTOP:
        if transfer or change is not None:
            return False
    elif ((pkg is not SPROUT and pkg is not ORBIT and (pkg is not PEBBLE or (transfer and not question))) or
          (not editor and not question and not opening and root.focus_get() is None)):
        return False

    # Separate checked XCB requests keep a vanished window from turning
    # into a fatal asynchronous X error in Tk's display connection.
    x = CDLL("libxcb.so.1")
    free = CDLL(None).free
    free.restype, free.argtypes = None, [c_void_p]

    def call(name, result, *args):
        fn = getattr(x, "xcb_" + name)
        fn.restype, fn.argtypes = result, args
        return fn

    ptr, word = c_void_p, c_uint32
    connect = call("connect", ptr, c_char_p, POINTER(c_int))
    disconnect = call("disconnect", None, ptr)
    tree = call("query_tree", Cookie, ptr, word)
    children = call("query_tree_children", POINTER(word), ptr)
    size = call("query_tree_children_length", c_int, ptr)
    prop = call("get_property", Cookie, ptr, c_uint8, word, word, word, word, word)
    value = call("get_property_value", ptr, ptr)
    length = call("get_property_value_length", c_int, ptr)
    focus = call("get_input_focus", Cookie, ptr)
    send = call("set_input_focus_checked", Cookie, ptr, c_uint8, word, word)
    stack = call("configure_window_checked", Cookie, ptr, word, c_uint16, ptr)
    check = call("request_check", ptr, ptr, Cookie)

    def reply(name, cookie):
        return call(name + "_reply", ptr, ptr, Cookie, ptr)(display, cookie, None)

    def focused():
        buf = reply("get_input_focus", focus(display))
        try:
            return Focus.from_address(buf).window if buf else None
        finally:
            free(buf)

    def bounds(window):
        attrs = call("get_window_attributes", Cookie, ptr, word)
        buf = reply("get_window_attributes", attrs(display, window))
        try:
            if not buf:
                return None
            a = Attributes.from_address(buf)
            if a.map_state != 2 or a.override:
                return None
        finally:
            free(buf)
        read = call("get_geometry", Cookie, ptr, word)
        buf = reply("get_geometry", read(display, window))
        try:
            if not buf:
                return None
            g = Geometry.from_address(buf)
            if g.root == screen and g.border == 0:
                return g.x, g.y, g.width, g.height
        finally:
            free(buf)

    def accepted(cookie):
        error = check(display, cookie)
        free(error)
        return not error

    display = connect(b":77", None)
    if not display:
        return False
    try:
        shell = root.winfo_id()
        buf = reply("query_tree", tree(display, shell))
        if not buf:
            return False
        screen, frame = Tree.from_address(buf).root, Tree.from_address(buf).parent
        free(buf)
        if pkg is _DESKTOP:
            current = focused()
            if current == screen:
                return "screen"
            return current if current in (shell, frame) else False
        buf = reply("query_tree", tree(display, screen))
        if not buf:
            return False
        windows = children(buf)[:size(buf)]
        free(buf)
        # The known titles are unique in this isolated guest. A title
        # is not authentication on a general desktop.
        matches, dialogs = [], []
        name = root.winfo_atom("WM_NAME")
        for window in windows:
            buf = reply("get_property", prop(display, 0, window, name, 0, 0, 16))
            if buf:
                title = string_at(value(buf), length(buf)) if length(buf) else b""
                if title == pkg.name.encode():
                    matches.append(window)
                elif (question or editor or opening) and title == b"Pebble - Unsaved note":
                    dialogs.append(window)
                free(buf)
        if len(matches) != 1:
            return False
        target, above = matches[0], word(0)
        if editor:
            return target if not dialogs and bounds(target) and focused() == target else False
        if question:
            if owner is not None and owner != target:
                return False
            if len(dialogs) != 1 or not bounds(target) or not bounds(dialogs[0]):
                return False
            # Require WM_TRANSIENT_FOR to identify the same mapped editor.
            parent = root.winfo_atom("WM_TRANSIENT_FOR")
            buf = reply("get_property", prop(display, 0, dialogs[0], parent, 33, 0, 1))
            try:
                if not buf or length(buf) != 4 or word.from_address(value(buf)).value != target:
                    return False
            finally:
                free(buf)
            target = dialogs[0]
            # Leave a focused modal alone. Only supply a transfer from
            # the shell when the private display still needs one.
            if focused() == target:
                return target
            if not transfer:
                return False
        if opening:
            # GTK can own focus before the shell sees the ready signal.
            # Only the newly focused, unaccompanied editor may move here.
            if dialogs or focused() != target:
                return False
        elif root.focus_get() is None or focused() not in (shell, frame):
            return False
        if not transfer:
            current = bounds(target)
            if not current:
                return False
            if change is None:
                return target, current
            expected, rect = change
            if target != expected or len(rect) != 4 or any(type(n) is not int for n in rect):
                return False
            left, top, width, height = rect
            if not (-32768 <= left <= 32767 and -32768 <= top <= 32767 and
                    0 < width <= 65535 and 0 < height <= 65535):
                return False
            if opening:
                if (current != (0, 0, width, height) or left < 0 or top < 0 or
                        left + width > root.winfo_screenwidth() or top + height > root.winfo_screenheight()):
                    return False
                # Change only X and Y. Keep the original size, stacking and focus.
                xy = (word * 2)(left, top)
                return (accepted(stack(display, target, 3, xy)) and
                        bounds(target) == rect and focused() == target)
            # X, Y, Width, Height, StackMode=Above. Do not set focus.
            # A client may itself take focus in response to the raise.
            values = (word * 5)(*rect, 0)
            return accepted(stack(display, target, 0x4f, values)) and bounds(target) == rect
        # RevertToParent, CurrentTime, then StackMode=Above.
        if not (accepted(send(display, 2, target, 0)) and
                accepted(stack(display, target, 1 << 6, byref(above))) and focused() == target):
            return False
        return target if question else True
    finally:
        disconnect(display)

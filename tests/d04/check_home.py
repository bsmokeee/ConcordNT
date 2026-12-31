# SPDX-License-Identifier: MIT
"""Exercise Home only, with private directory choices and the actual GTK child."""
from pathlib import Path
import sys
import time
import tkinter as tk

from home import HomeShell, HOME_PROVIDER
from dispatch import HOME, guest

EXPLORER = "org.concordnt.Explorer.desktop"
ALTERNATE = "other.desktop"


def run():
    guest()
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    defaults = HOME / "settings/mimeapps.list"
    defaults.parent.mkdir()
    apps = HOME / "data/applications"
    apps.mkdir(parents=True)
    entry = Path("/lab/apps/explorer", EXPLORER).read_bytes()
    (apps / EXPLORER).write_bytes(entry)
    (apps / ALTERNATE).write_text(
        "[Desktop Entry]\nType=Application\nName=Other\nExec=/bin/false\nMimeType=inode/directory;\n")
    choices = (defaults, apps / EXPLORER, apps / ALTERNATE)

    def select(handler):
        defaults.write_text("[Default Applications]\ninode/directory=" + handler + ";\n"
                            "[Added Associations]\ninode/directory=" + ALTERNATE + ";" + EXPLORER + ";\n")

    def snapshot():
        return [f.read_bytes() for f in choices]

    calls, errors = [], []

    def observe(event, args):
        if event == "subprocess.Popen":
            calls.append(args[1])

    sys.addaudithook(observe)
    root = tk.Tk()
    root.report_callback_exception = lambda kind, exc, tb: errors.append((kind, exc))

    def update():
        root.update()
        assert not errors, errors

    def key(symbol, state=0):
        root.focus_get().event_generate("<KeyPress>", keysym=symbol, state=state)
        update()

    def trigger(action, expected=0):
        before = snapshot()
        n = len(calls)
        action()
        update()
        child = ui.child
        assert child and ui.home_button.instate(["disabled"])
        ui.open_home()
        ui.close()
        deadline = time.monotonic() + 50
        while ui.child:
            assert time.monotonic() < deadline
            root.tk.dooneevent(0)
            assert not errors, errors
        update()
        assert child.returncode == expected, child.returncode
        assert calls[n:] == [[HOME_PROVIDER]]
        assert snapshot() == before and ui.home_button.instate(["!disabled"])
        if expected:
            assert ui.modal
            key("Escape")
        else:
            assert not ui.modal and ui.status.get() == "Concord Explorer closed."

    for scale in (1, 1.5):
        ui = HomeShell(root, scale)
        update()
        ui.search.focus_force()
        ui.query.set("draft text")
        update()
        button = ui.home_button
        assert button.winfo_viewable() and button.winfo_width() >= button.winfo_reqwidth()
        assert root.winfo_rootx() + root.winfo_width() <= 1280
        assert root.winfo_rooty() + root.winfo_height() <= 800

        select(ALTERNATE)
        trigger(lambda: key("e", 0x40), 3)
        assert root.focus_get() == ui.search and ui.query.get() == "draft text"

        select(EXPLORER)
        trigger(lambda: key("e", 0x40))
        assert ui.query.get() == "draft text", ui.query.get()
        assert root.focus_get() == ui.search, root.focus_get()
        button.focus_set()
        update()
        trigger(lambda: key("space"))
        assert root.focus_get() == button, root.focus_get()
        print("PASS Win+E, alternate preference, visible button and return focus", scale)
        if scale == 1:
            for widget in root.winfo_children():
                widget.destroy()

    ui.search.focus_set()
    ui.query.set("explor")
    update()
    key("Down")
    assert root.focus_get() == ui.results
    trigger(lambda: key("Return"))
    assert root.focus_get() == ui.results and not ui.history

    key("r", 0x40)
    ui.value.set("explorer --extra")
    update()
    n = len(calls)
    key("Return")
    assert ui.modal and len(calls) == n
    key("Escape")
    ui.value.set("explorer")
    update()
    (apps / EXPLORER).write_bytes(entry.replace(b"Exec=concord-explorer --desktop %u", b"Exec=/bin/false"))
    trigger(lambda: key("Return"), 4)
    assert root.focus_get() == ui.entry and not ui.history and ui.value.get() == "explorer"
    (apps / EXPLORER).write_bytes(entry)
    trigger(lambda: key("Return"))
    assert not ui.run and ui.history == ["explorer"]
    assert root.focus_get() == ui.results, root.focus_get()
    assert len(calls) == 9
    ui.close()
    print("PASS search result, refused arguments, changed handler, Run and history")
    print("D04 Home checks passed")


if __name__ == "__main__":
    run()

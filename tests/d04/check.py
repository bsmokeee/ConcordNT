# SPDX-License-Identifier: MIT
"""Drive the actual Tk widgets and observe the original D13 provider in Xvfb."""
import json
from pathlib import Path
import sys
import tkinter as tk

from shell import Shell, command, resolve
from dispatch import FILES, HOME, digest, guest


def run():
    guest()
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    errors, starts = [], []

    def observe(event, args):
        if event == "subprocess.Popen":
            starts.append(args[1])

    sys.addaudithook(observe)
    paths = {"Linux console": FILES / "Console with spaces.elf",
             "Windows console": FILES / "Console with spaces.exe"}
    registrations = json.loads((HOME / "choices.json").read_text())

    def intact():
        for path, pin in registrations.items():
            assert digest(Path(path)) == pin
        for path in paths.values():
            assert digest(path) == digest(HOME / "Trusted" / path.name)

    intact()
    accepted = 0
    for title, path in paths.items():
        for value in (title.upper(), path.name, f'"{path}"',
                      f'"Z:{str(path).replace("/", chr(92))}"',
                      f'"%USERPROFILE%\\Files\\{path.name}"'):
            assert resolve(value) == title
            accepted += 1
    refused = ("", " ", '"', '""', "Linux", "control", "taskmgr", "explorer",
               "Orbit Setup.msi", "Sprout Setup.exe", "Windows console --extra",
               '"Linux console', '""Windows console""', "Linux console\n",
               "%HOME%/Files/Console with spaces.exe", "Files/Console with spaces.exe",
               str(FILES / ".." / "Files" / "Console with spaces.elf"))
    for bad in refused:
        try:
            resolve(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    assert (len(paths), accepted, len(refused)) == (2, 10, 17)
    print(f"PASS {len(paths)} targets, {accepted} accepted forms and {len(refused)} refusals")

    root = tk.Tk()
    root.report_callback_exception = lambda kind, exc, tb: errors.append((kind, exc))

    def update():
        root.update()
        assert not errors, errors

    def key(symbol, state=0):
        w = root.focus_get()
        assert w, (symbol, "no focus")
        if w in (ui.results, ui.search):
            assert not ui.modal and not ui.run
        w.event_generate("<KeyPress>", keysym=symbol, state=state)
        update()

    def correct(widget, text):
        widget.delete(0, "end")
        widget.insert(0, text)
        update()

    def focus(widget):
        assert root.focus_get() == widget, (root.focus_get(), widget)

    def fit(window, widgets, scale):
        assert 0 <= window.winfo_rootx() <= 1280 - window.winfo_width()
        assert 0 <= window.winfo_rooty() <= 720 - window.winfo_height()
        for w in widgets:
            assert w.winfo_viewable()
            assert w.winfo_width() >= w.winfo_reqwidth(), str(w)
            assert w.winfo_height() >= w.winfo_reqheight(), str(w)
            assert w.winfo_rootx() >= window.winfo_rootx()
            assert w.winfo_rootx()+w.winfo_width() <= window.winfo_rootx()+window.winfo_width()
            assert w.winfo_rooty()+w.winfo_height() <= window.winfo_rooty()+window.winfo_height()
        print(window.title(), scale, window.winfo_geometry())

    def submit(title, success=True):
        focus(ui.decline)
        prior = len(starts)
        ui.accept.invoke()
        assert ui.child and ui.accept.instate(["disabled"])
        ui.accept.invoke()
        ui.close()
        ui.close_run()
        while ui.child:
            root.tk.dooneevent(0)
            assert not errors, errors
        update()
        assert starts[prior:] == [command(title)], starts[prior:]
        if success:
            assert not ui.modal and not ui.run and ui.status.get() == title + " finished."
            focus(ui.search)
        else:
            assert ui.modal and ui.modal.title() == "Run"
            key("Escape")
            focus(ui.entry)

    for scale in (1, 1.5):
        ui = Shell(root, scale)
        update()
        ui.search.focus_force()
        update()
        fit(root, (ui.search, ui.results, ui.run_button), scale)
        key("Down")
        focus(ui.results)
        key("s", 0x40)
        focus(ui.search)
        correct(ui.search, "draft")
        key("r", 0x40)  # Mod4
        focus(ui.entry)
        assert ui.ok.instate(["disabled"])
        fit(ui.run, (ui.entry, ui.ok, ui.cancel, ui.pick), scale)
        correct(ui.entry, "missing")
        for widget in (ui.ok, ui.cancel, ui.pick):
            key("Tab")
            focus(widget)
        key("space")
        focus(ui.files)
        key("Escape")
        focus(ui.pick)
        assert ui.value.get() == "missing"
        key("Tab", 1)
        focus(ui.cancel)
        key("Escape")
        focus(ui.search)
        assert ui.query.get() == "draft"
        for bad in ("devmgmt.msc", "ncpa.cpl", "regedit", "unknown program"):
            correct(ui.search, bad)
            key("Return")
            search_error = ui.modal.winfo_children()[0].cget("text")
            key("Escape")
            focus(ui.search)
            assert ui.query.get() == bad
            key("r", 0x40)
            correct(ui.entry, bad)
            key("Return")
            assert ui.modal.winfo_children()[0].cget("text") == search_error
            key("Escape")
            focus(ui.entry)
            assert ui.value.get() == bad
            key("Escape")
        assert not ui.history and not starts
        print("PASS search focus, tab, reverse tab, Browse cancel, error parity and return focus", scale)
        if scale == 1:
            for child in root.winfo_children():
                child.destroy()

    key("r", 0x40)
    ui.pick.invoke()
    update()
    key("Down")
    key("Return")
    focus(ui.entry)
    assert ui.value.get() == f'"{paths["Windows console"]}"'
    key("Return")
    focus(ui.decline)
    fit(ui.modal, (ui.decline, ui.accept), 1.5)
    key("Escape")
    focus(ui.entry)
    assert not ui.history and not starts
    key("Return")
    submit("Windows console")
    key("r", 0x40)
    assert ui.entry.selection_present() and ui.value.get() == ui.history[0]
    alias = r'"%USERPROFILE%\Files\Console with spaces.elf"'
    correct(ui.entry, alias)
    key("Return")
    target = paths["Linux console"]
    original = target.read_bytes()
    try:
        target.write_bytes(b"changed")
        submit("Linux console", False)
        assert ui.value.get() == alias and len(ui.history) == 1
    finally:
        target.write_bytes(original)
    key("Return")
    submit("Linux console")
    key("r", 0x40)
    assert tuple(root.tk.splitlist(ui.entry.cget("values"))) == (
        alias, f'"{paths["Windows console"]}"')
    key("Escape")
    print("PASS Run, changed-file refusal, correction and recent choices")

    for title in paths:
        correct(ui.search, title[:3])
        assert ui.results.get(0, "end") == (title,)
        key("Down")
        focus(ui.results)
        key("Return")
        submit(title)
    assert starts == [command(t) for t in ("Windows console", "Linux console",
                                          "Linux console", "Linux console", "Windows console")]
    assert len(ui.history) == 2
    intact()
    ui.close()
    print("PASS both providers via search, five requests, original inputs and registrations")
    print("D04 checks passed")


if __name__ == "__main__":
    run()

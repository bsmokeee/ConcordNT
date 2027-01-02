# SPDX-License-Identifier: MIT
"""Check a paired-desktop trace or list the checkout inputs for fresh guests."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


COMMANDS = Path(__file__).resolve().parents[1]
ROOT = COMMANDS.parents[2]

# Guest names come from the staging recipe, never from the supplied trace.
STAGED = {
    "tests/d04/commands": (
        "calendar_panel.py check_commands.py check_pair.py check_scale.py commands.py "
        "guest_focus.py notices.py placement.py run.sh switcher.py tasks.py"
    ),
    "tests/d04": "shell.py home.sh home.c home.py drive.h",
    "tests/d13": "dispatch.py",
    "d03": "app-state catalog.py check.py desktop.py fixture.c orbit.wxs run.sh",
    "tests/d04/taskbar": "desktop_bar.py run.sh sample.c workflow.py",
    "tests/d04/pins": "check_pins.py pins.py run.sh",
    "tests/d04/native": "check_native.py native.py pebble.c run.sh",
    "prototypes/desktop": "start.png",
    "apps/explorer": (
        "actions.c build.sh desktop.c explorer.css main.c media.c open.c "
        "org.concordnt.Explorer.desktop pane.c scan.c scan.h ui.h window.c"
    ),
}


def digest(name):
    path = ROOT / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected a regular checkout file at {name}")
    return sha256(path.read_bytes()).hexdigest()


def staged_paths():
    for directory, names in STAGED.items():
        for name in names.split():
            guest = f"{directory}/{name}"
            source = guest
            if directory == "d03":
                source = "tools/app-state" if name == "app-state" else f"tests/{guest}"
            yield guest, source


def staged_hashes():
    for guest, source in staged_paths():
        yield guest, digest(source)


def plan():
    """Describe the current checkout. Do not read logs or stage any files."""
    def entry(source, guest, mode="0644"):
        return dict(source=source, destination=guest, mode=mode, sha256=digest(source))

    traced = [entry(source, "/lab/" + guest, "0755" if guest == "d03/app-state" else "0644")
              for guest, source in staged_paths()]
    # These copies are present in the lab image but have no separate
    # /lab/ hash line in the installed desktop trace.
    support = [
        entry("tools/launch-a05", "/lab/launch-a05", "0755"),
        entry("tests/d13/dispatch.py", "/usr/libexec/concordnt/explorer-dispatch", "0755"),
    ]
    for name in ("document.c", "drive.h", "prepare.py", "run.sh"):
        support.append(entry("tests/d13/" + name, "/lab/tests/d13/" + name))

    common = "d13 d04 taskbar pins native commands pair note start-emblem paired-home garden".split()
    cases = {}
    for size, geometry in (("compact", "1280x720"), ("wide", "1920x1080")):
        for scale in (100, 150):
            flags = common + ["pair-" + size]
            if scale == 150:
                flags.append("pair-scale")
            cases[f"{size}{scale}"] = dict(geometry=geometry, scale_percent=scale,
                                           flags=[f"concordnt.{flag}=1" for flag in flags])
    return dict(traced=traced, support=support, cases=cases,
                input_lists={p: digest(p) for p in ("tests/d09/inputs.tsv", "tests/d13/inputs.tsv")})


RUNNING_PIN = "PASS running Start pin Pebble {} keyboard and pointer, stale refused, no requests"


def start_switches(first, second):
    for route in ("row", "direct keyboard", "direct pointer", "direct footer"):
        if route == "row" and second == "Pebble":
            yield RUNNING_PIN.format("shown")
        yield f"PASS Start {route} Switch to {second} beside {first}"
        if route == "row" and first == "Pebble":
            yield RUNNING_PIN.format("hidden")
        yield f"PASS Start {route} Restore and switch {first} beside {second}"


EDITOR_RETURN = "PASS Task View return Pebble shown, requests 1/0, shell released with editor focus"


def check_return(lines, refused):
    # The first pair also switches between these apps, before the edit.
    # Only the second pair can show a return to the unsaved note.
    start = lines.index("Pebble GTK edited") + 1
    stop = lines.index("Pebble GTK question 1, Keep editing focused")
    draft = lines[start:stop]
    during_edit = ("PASS output mute", "PASS volume label", "PASS Win+X ")
    if any(s.startswith(during_edit) for s in lines[:start] + lines[stop:]):
        raise ValueError("Unexpected sound or quick links record outside the unsaved note")
    banner = "PASS notifications Pebble banner and Win+A return"
    returned = "PASS blocked Sprout, no task or history, keyboard return to Pebble"
    events = ("PASS notifications ", "PASS blocked ", "PASS Start row ", "PASS Start direct ", "PASS Win+B ",
              "PASS running Start pin ", "PASS simulated sound", *during_edit, "PASS Win+D ", "PASS Sound pointer",
              "PASS More icons pointer", "PASS Rain Garden",
              "PASS client focus ", "PASS Alt+Tab ", "PASS Alt+Esc ", "PASS Task View Escape", "PASS Task View return ",
              "PASS Search Restore ", "PASS Run Restore ")
    observed = [s for s in draft if s.startswith(events) or "--taskbar" in s]
    if observed != [
        banner,
        "PASS Win+X wraps and restores focus, Start right-click Search, keyboard Run, local grabs",
        "PASS Win+X underlined keys, modified and unknown keys ignored, Search typing and Run recall",
        "PASS Win+X M W T N unavailable, no requests, focus and editor intact",
        "PASS Win+X Explorer refusal and success, one call each, Run and worker guards, editor intact",
        "PASS Win+X E opens Explorer once with Search highlighted, same editor and history",
        refused, returned,
        "PASS Start row Open only beside a running client Sprout",
        "PASS Rain Garden edge and stone blocked, first drop at move 2",
        "PASS simulated sound, keyboard Headphones 55 and Escape to Pebble",
        "PASS volume label, reopened muted at 55, adjusted muted to 56, Enter unmuted at 56",
        "PASS volume label, Speakers clear at zero, pointer toggled at 100, Headphones muted",
        "PASS output mute, Space kept Headphones 55 muted, pointer restored Speakers 100",
        "PASS Sound pointer, Headphones muted 55 to 54, Win+A restored mute at 55",
        "PASS simulated sound, pointer Speakers 0 to 100, Headphones 55, both tasks intact",
        "PASS notifications Pebble quiet and clear",
        "PASS More icons pointer Network, Power, Removable devices, actions unavailable, focus returned",
        "PASS Win+B arrows, Sound, notifications, calendar, Escape and Tab Pebble Sprout",
        "PASS Win+D Pebble Sprout preserved prior hide",
        "PASS Win+X Desktop D hides Sprout, Win+D keeps prior hide",
        "PASS Win+D Pebble Sprout preserved both windows",
        "PASS Win+X Desktop Win+D hides both, Start right-click restores both",
        "PASS client focus Sprout beside Pebble shell released, one request",
        "PASS Rain Garden resumed at move 2, second drop at 6, bloom at 10, restart",
        "PASS client focus Pebble beside Sprout shell released, one request",
        "PASS output mute, returned to Pebble with Speakers 100 and Headphones 55 muted",
        "PASS Alt+Tab Escape, reverse release to Sprout sticky restore to Pebble",
        "PASS Alt+Esc direct switch and return Pebble Sprout",
        "PASS Task View Escape, pointer to Sprout stale refusal and keyboard restore to Pebble",
        EDITOR_RETURN,
        "PASS Search Restore and switch Pebble same window, locks and history",
        "PASS Run Restore and switch Pebble same window, locks and history",
        *start_switches("Pebble", "Sprout"),
    ]:
        raise ValueError("Unexpected interruption or task switch during the unsaved note")
    # Check the editor's own visibility reports around the shell's pin action.
    start = draft.index("PASS Start row Switch to Sprout beside Pebble") + 1
    stop = draft.index("PASS Start row Restore and switch Pebble beside Sprout")
    if [s for s in draft[start:stop] if s.startswith(("Pebble GTK ", "PASS running Start pin "))] != [
        "Pebble GTK hidden", RUNNING_PIN.format("hidden"), "Pebble GTK visible",
    ]:
        raise ValueError("Expected Pebble to stay hidden while editing the Start pin")
    # Win+T restores the hidden editor after the failed launch. The
    # fixture hides it again before starting the successful second app.
    recovery = draft[:draft.index(returned)]
    if [s for s in recovery if s.startswith("Pebble GTK ") or s in (banner, refused)] != [
        banner, "Pebble GTK hidden", refused, "Pebble GTK visible", "Pebble GTK hidden",
    ]:
        raise ValueError("Expected the hidden editor to return after the failed launch")


def check_status_panels(lines, scale):
    actions = ("PASS Sound crowded", "PASS Sound pointer", "PASS Win+B arrows",
               "PASS More icons crowded", "PASS More icons keyboard", "PASS More icons pointer",
               "PASS Win+B skips hidden clock", "PASS notifications Sprout quiet", "Pebble GTK edited")
    if [s for s in lines if s.startswith(actions)] != [
        "PASS notifications Sprout quiet and clear",
        "PASS More icons crowded, Clock and Sound retained, hidden button skipped",
        "PASS Sound crowded, focus to Clock, Win+A fallback and restored icon",
        "PASS Win+B skips hidden clock",
        "PASS More icons keyboard Network, Power, Removable devices, actions unavailable, focus returned",
        "PASS Win+B arrows, Sound, notifications, calendar, Escape and Tab Sprout Pebble",
        "Pebble GTK edited",
        "PASS Sound pointer, Headphones muted 55 to 54, Win+A restored mute at 55",
        "PASS More icons pointer Network, Power, Removable devices, actions unavailable, focus returned",
        "PASS Win+B arrows, Sound, notifications, calendar, Escape and Tab Pebble Sprout",
    ]:
        raise ValueError("Unexpected notification area walkthrough")

    width = 24 if scale == "1" else 36
    prefixes = ("PASS clock layout", "PASS Sound width", "PASS More icons width")
    rows = [s for s in lines if s.startswith(prefixes)]
    if len(rows) != 24:
        raise ValueError("Expected eight clock, Sound and More icons placements")
    for clock, sound, more in zip(rows[::3], rows[1::3], rows[2::3]):
        match = re.fullmatch(r"PASS clock layout 1 (\d+) (\d+) [01]", clock)
        if not match:
            raise ValueError("Missing clock beside Sound")
        room = int(match[2]) - int(match[1]) - 2
        if room < width + 4 or sound != f"PASS Sound width and room {width} {room}":
            raise ValueError("Unexpected Sound width or room")
        room -= width + 2
        if room < width + 4 or more != f"PASS More icons width and room {width} {room}":
            raise ValueError("Unexpected More icons width or room")


def check_neighbors(lines, scale):
    # The two-line black ring has twice as many samples as the adjacent
    # one-line inset. Keep each measurement with its own control and run.
    start, icon, label, clock, notice, edge = (
        (120, 80, 242, 172, 104, 110) if scale == "1" else (184, 124, 386, 262, 154, 158))
    icon_button = 112 if scale == "1" else 166
    status = {"Clock": clock, "Sound": icon_button, "More icons": icon_button,
              "Notifications": notice, "Show desktop": edge}
    order = [
        ("Start", start), ("Search", icon), ("Concord Explorer", icon), ("Setup files", label),
        *status.items(), ("Task View", icon), ("Hide Sprout", label), ("Hide Pebble", label),
        ("Close Pebble", icon), *status.items(), ("Sprout", label), ("Concord Explorer", icon),
    ]
    expected = []
    for name, count in order:
        prefix = "status " if name in status else ""
        expected.append(f"PASS {prefix}focus border {name} {2 * count} pixels, minimum 7.48")
        expected.append(f"PASS adjacent focus {name} {count} inside 356e96 3.82 bar edf2f8 18.66")
    prefixes = ("PASS focus border", "PASS status focus", "PASS adjacent focus")
    if [s for s in lines if s.startswith(prefixes)] != expected:
        raise ValueError("Unexpected focus border or adjacent contrast evidence")


def task_exit(name, code=0):
    command = f"{name} with"
    if name != "Pebble":
        command += (f" /home/a04/winelab/.concordnt-apps/{name.lower()}/active/prefix"
                    f"/drive_c/users/a04/AppData/Local/{name}.exe")
    return f"{command} --taskbar <launch-id> exit {code}"


def guest_header(lines):
    """Check the recorded recipe. No file named in the trace is opened."""
    if len(lines) < 12 or not re.fullmatch(
            r"D04 Installed [^/]+ / Ubuntu Base 26\.04\.1 amd64 / offline TCG / Xvfb / synthetic inputs",
            lines[0]) or not lines[1].startswith("Geometry and scale "):
        raise ValueError("Expected the installed offline guest heading")
    labels = ("evidence archive", "qemu", "root", "kernel", "D09 inputs", "D13 inputs")
    for line, label in zip(lines[2:8], labels):
        if not re.fullmatch(r"SHA-256 of " + label + r" [a-f0-9]{64}", line):
            raise ValueError(f"Expected one SHA-256 record for {label} in guest header order")
    if lines[8:12] != [
        "122 base packages, 233 supplemental hashes, 343 installed records matched",
        "Both dpkg audits empty. WineHQ signature and archive checked by guest setup.",
        "uid=1208(a04) gid=1208(a04) groups=1208(a04)",
        "Staged files, fixture build and test trace",
    ]:
        raise ValueError("Unexpected package, audit or account record")
    prefixes = ("D04 Installed ", "SHA-256 of ", "Both dpkg audits ", "uid=", "Staged files,")
    if any(line.startswith(prefixes) or re.match(r"\d+ base packages,", line) for line in lines[12:]):
        raise ValueError("Repeated guest header record")
    return lines[0], lines[2]


def fixture_build(lines, staged):
    # run.sh records the shell inputs, prints Wine's version, then calls
    # home.sh to record the Home and Explorer inputs before building.
    early, home = [], []
    for name, value in staged.items():
        later = (name.startswith("apps/explorer/") or
                 name in ("tests/d04/home.sh", "tests/d04/home.c", "tests/d04/home.py", "tests/d04/drive.h"))
        (home if later else early).append(f"{value}  /lab/{name}")
    version = 12 + len(early)
    start = version + 1 + len(home)
    for expected, actual in ((early, lines[12:version]), (home, lines[version + 1:start])):
        missing = Counter(expected) - Counter(actual)
        if missing:
            name = next(iter(missing)).split("  /lab/")[1]
            raise ValueError(f"Missing, misplaced or changed staged input {name}")
    if lines[version:version + 1] != ["wine-11.0"]:
        raise ValueError("Expected staged inputs on either side of the Wine 11.0 record")

    outputs = ("open-home", "concord-explorer", "Pebble.elf", None,
               "Orbit.exe", "Sprout Setup.exe", "Orbit Setup.msi")
    records = lines[start:start + len(outputs)]
    if len(records) != len(outputs):
        raise ValueError("Incomplete fixture build records")
    for label, record in zip(outputs, records):
        if label is None:
            if not re.fullmatch(r"OrbitFile\tOrbitProgram\tOrbit\.exe\t[1-9][0-9]*\t\t\t512\t1", record):
                raise ValueError("Unexpected Orbit MSI file table row")
        elif not re.fullmatch(r"[0-9a-f]{64}  " + re.escape(label), record):
            raise ValueError(f"Expected fixture build digest for {label}")
    suffixes = tuple("  " + name for name in outputs if name)
    for line in lines[start + len(outputs):]:
        if (line.startswith(("wine-", "OrbitFile")) or "  /lab/" in line or
                line.endswith(suffixes)):
            raise ValueError("Repeated fixture build or staged input record")
    # The first shell must close and release :77 before the installed journey.
    loop = [
        "PASS desktop loop Setup files, Start filter, selected Explorer, Escape to files",
        "PASS desktop loop Quick Links dismissed, modified close refused, idle",
        "PASS desktop loop Alt+F4 destroyed the idle shell",
        "PASS desktop loop private display retired",
    ]
    offset = start + len(outputs)
    if (lines[offset:offset + len(loop)] != loop or
            [s for s in lines if s.startswith("PASS desktop loop")] != loop):
        raise ValueError("Incomplete or misplaced private desktop session")
    # The MSI package itself can differ across builds of the same payload.
    return tuple(records[:-1])


def check_record(text):
    lines = text.splitlines()
    heading, archive = guest_header(lines)
    staged = dict(staged_hashes())
    build = fixture_build(lines, staged)
    for label in ("D09", "D13"):
        prefix = f"SHA-256 of {label} inputs "
        expected = digest(f"tests/{label.lower()}/inputs.tsv")
        if [s for s in lines if s.startswith(prefix)] != [prefix + expected]:
            raise ValueError(f"Missing or changed {label} input list")

    geometry = [s for s in lines if s.startswith("Geometry and scale ")]
    if len(geometry) != 1 or not re.fullmatch(
            r"Geometry and scale (1280x720|1920x1080) (1|1\.5)", geometry[0]):
        raise ValueError("Expected one supported geometry at 100% or 150%")
    size, scale = geometry[0].split()[-2:]
    check_status_panels(lines, scale)
    check_neighbors(lines, scale)
    layouts = [s for s in lines if s.startswith("PASS paired layout ")]
    if len(layouts) != 2:
        raise ValueError("Expected two paired layout records")
    for pair, line in zip(("Sprout Pebble", "Pebble Sprout"), layouts):
        pattern = (rf"PASS paired layout {size} {re.escape(scale)} {pair} "
                   r"text and bar px \d+ \d+ both directions")
        if not re.fullmatch(pattern, line):
            raise ValueError(f"Unexpected layout for {pair}")
    # Each normalized taskbar line is a process exit, including the expected
    # locked Sprout refusal. Keep it between the matching setup and removal.
    ready = ("Pebble fresh blank buffer", "Pebble GTK frame mapped, Pebble title and note focus",
             "Pebble GTK ready")
    closed = task_exit("Pebble")
    sprout = ("Sprout window visible", task_exit("Sprout"))
    refused = task_exit("Sprout", 1)
    setup = "Sprout with /home/a04/winelab/d03/Sprout Setup.exe"
    msi = r"Z:\home\a04\winelab\d03\Orbit Setup.msi /qn /norestart exit 0"
    probe = "Orbit with /home/a04/winelab/d03/Orbit.exe"
    cancel = "PASS setup Cancel, Tab, Shift+Tab, guarded"
    completed = "PASS setup fresh Cancel, Tab, guarded"
    skip_install = f"{cancel} Return dismissed unchanged Install"
    skip_removal = f"{cancel} KP_Enter dismissed unchanged Uninstall"
    installed = f"{completed} KP_Enter with locks completed Install"
    removed = f"{completed} Return with locks completed Uninstall"
    recall = "PASS Run history F4 Escape, Down Enter, quoted Pebble"
    browse = "PASS Run unknown name, Browse cancel, stale and blank refusal, pointer"
    client = [
        "PASS eleven launches, all three removals",
        "PASS client loop Down selected Pebble installer in Setup files",
        "PASS client loop guest Enter released, Install question still pending",
        "PASS client loop Cancel first, guest Tab released, Return sent for Install",
        "Pebble restore exit 0",
        "PASS client loop Install returned to list, Ctrl+Escape opened Start",
        "PASS client loop guest Enter on pebx refused, Backspace restored selection and focus",
        "PASS client loop Start selected Pebble",
        *ready,
        "PASS client loop editor below sole Start result, original size, focused editor",
        "PASS client loop focused Pebble Win+T, Tab to Close, late request refused",
        "PASS client loop guest Alt+F4 refused, Alt released, mapped Pebble and lock retained",
        "PASS client loop banner clear of controls, crowded fallback, original timer",
        closed,
        "PASS client loop taskbar close once, editor gone, lock released",
        *ready,
        "Pebble GTK kept",
        "PASS client loop Escape returned the unsaved note to the same focused editor",
        closed,
        "PASS client loop second focused question, Tab and Space discarded, filter focused",
        "PASS client loop guest taskbar Tab and Space pressed and released on all three returns",
        "PASS client loop guest Enter launched Pebble twice, Down returned to the only result",
        "PASS client loop guest Shift+F10, U requested removal without changing registration",
        "PASS client loop Cancel first, guest Tab released, Return sent for Uninstall",
        "Pebble uninstall exit 0",
        "PASS client loop Uninstall returned to empty filter results, guest Escape to files",
        "PASS client loop Pebble removed, idle",
        "PASS client loop guest Alt+F4 destroyed the idle shell",
        "PASS client loop private display retired",
        "PASS pointer loop double-click installer, Cancel kept removed profile",
        "Pebble restore exit 0",
        "PASS pointer loop confirmed Install, Start shows Pebble",
        *ready,
        "PASS pointer loop double-click Pebble, editor focused and locked",
        closed,
        "PASS pointer loop taskbar Close once, lock released, Search focused",
        "Pebble uninstall exit 0",
        "PASS pointer loop confirmed Uninstall, returned to Setup files",
        "PASS pointer loop Sprout double-click installer, Cancel kept removed profile",
        "Sprout restore exit 0",
        "Sprout copied",
        f"{setup} --install exit 0",
        "PASS pointer loop Sprout confirmed Install, Start shows Sprout",
        "PASS pointer loop double-click Sprout, mapped window and lock",
        # The Windows fixture's stdout can remain buffered until exit.
        *sprout,
        "PASS pointer loop Sprout taskbar Close once, lock released, Search focused",
        "Sprout removed",
        f"{setup} --uninstall exit 0",
        "Sprout uninstall exit 0",
        "PASS pointer loop Sprout confirmed Uninstall, returned to Setup files",
        "PASS pointer loop Orbit double-click installer, Cancel kept removed profile",
        "Orbit restore exit 0",
        f"Orbit with msiexec /i {msi}",
        "Orbit product state 5",
        f"{probe} --installed exit 0",
        "PASS pointer loop Orbit confirmed Install, Start shows Orbit",
        "PASS pointer loop double-click Orbit, mapped window and lock",
        "Orbit window visible",
        task_exit("Orbit"),
        "PASS pointer loop Orbit taskbar Close once, lock released, Search focused",
        f"Orbit with msiexec /x {msi}",
        "Orbit product state -1",
        f"{probe} --removed exit 0",
        "Orbit uninstall exit 0",
        "PASS pointer loop Orbit confirmed Uninstall, returned to Setup files",
        "PASS pointer loop guest Alt+F4 destroyed the idle shell",
        "PASS pointer loop private display retired",
        "D04 installed pair passed",
        "B01_EXIT=0",
    ]
    # Software-only Xvfb can emit this pair during GTK startup.
    warnings = [
        "MESA-EGL: warning: DRI3 error: Could not get DRI3 device",
        "MESA-EGL: warning: Ensure your X server supports DRI3 to get accelerated rendering",
    ]
    # Each GTK process can emit its own pair, immediately before its blank buffer.
    end = len(lines)
    for record in reversed(client):
        if end <= 0 or lines[end - 1] != record:
            raise ValueError("Expected the keyboard and pointer sessions after the paired journey")
        end -= 1
        if record == ready[0] and lines[end - len(warnings):end] == warnings:
            end -= len(warnings)
    milestones = [
        geometry[0],
        f"PASS transparent Start {33 if scale == '1.5' else 22} px, text fallback and keyboard return",
        "PASS footer Open cancelled Sprout",
        f"{skip_install} Sprout",
        "PASS list guarded Setup KP_Enter Sprout",
        "Sprout create exit 0", "Sprout copied", f"{setup} --install exit 0",
        f"{installed} Sprout",
        "PASS footer Open cancelled Pebble",
        f"{skip_install} Pebble",
        "PASS list guarded Setup Return Pebble",
        "Pebble create exit 0",
        f"{installed} Pebble",
        "PASS contrast Setup files toggle ffffff/1267ad to 000000/ffff00 and back",
        "PASS contrast button Setup files Tab, keyboard, pointer, focus 000000/00ffff",
        "PASS contrast Start filter Escape ffffff/1267ad to 000000/ffff00 and back",
        "PASS contrast button Start Tab, keyboard, pointer, focus 000000/00ffff",
        "PASS Ctrl+Escape preserved removal consent, Escape dismissed without removal",
        "PASS Start row pointer, Escape, Pin, Unpin and cancelled Uninstall Sprout",
        "PASS Start row pointer, Escape, Pin, Unpin and cancelled Uninstall Pebble",
        "PASS Start pins separate from taskbar, changed selection refused, Sprout Pebble",
        "PASS list guarded Start KP_Enter Sprout",
        *ready, f"{browse} Sprout keyboard Pebble confirmation and return",
        "PASS Task View return Sprout shown, requests 1/0, shell released without target probe",
        "PASS footer refused selection and visibility round trips Pebble",
        *start_switches("Sprout", "Pebble"),
        "PASS recent apps Pebble Sprout Escape, registration change, keyboard and pointer, no requests",
        "PASS pinned apps Sprout Pebble Escape, registration change, keyboard and pointer, no requests",
        *sprout, closed,
        "PASS pair Sprout then Pebble both locked, survivor responsive",
        "PASS list guarded Start Return Pebble",
        *ready, "Pebble GTK edited", refused,
        "PASS Run select all, undo, redo, branch, 32 changes, long reset and clean reopen",
        f"{browse} Pebble keyboard Sprout confirmation and return",
        EDITOR_RETURN,
        "PASS Win+I Settings, Ctrl+Shift+Esc Task Manager, unavailable, focus and modal text intact",
        "PASS Start Search Run unavailable tools, names and unknowns, focus and state 17",
        "PASS footer refused selection and visibility round trips Sprout",
        *start_switches("Pebble", "Sprout"),
        "PASS recent apps Sprout Pebble Escape, registration change, keyboard and pointer, no requests",
        "PASS pinned apps Sprout Pebble Escape, registration change, keyboard and pointer, no requests",
        "PASS Pebble keyboard refused without question",
        "Pebble GTK question 1, Keep editing focused",
        "Pebble GTK Escape on Discard",
        "Pebble GTK returned to line 2 offset 10",
        "Pebble GTK kept",
        "PASS editor regained focus after dismiss",
        "PASS Pebble close decision 1 dismiss one request, Sprout untouched",
        "Pebble GTK question 2, Keep editing focused",
        "Pebble GTK Enter on Keep editing",
        "Pebble GTK chose Keep editing",
        "Pebble GTK returned to line 2 offset 10",
        "Pebble GTK kept",
        "PASS editor regained focus after keep",
        "PASS Pebble close decision 2 keep one request, Sprout untouched",
        "Pebble GTK typing",
        "Pebble GTK typed",
        "Pebble GTK erased",
        "Pebble GTK continued",
        "PASS focused editor typed, Backspace, retyped, offsets 10 11 10 11, Sprout untouched",
        "PASS unsaved note, same buffer, line 2 offset 10 to 11",
        "Pebble GTK question 3, Keep editing focused",
        "Pebble GTK Space on Discard",
        "Pebble GTK chose Discard",
        closed,
        "PASS Pebble close decision 3 discard one request, Sprout untouched",
        *sprout,
        "PASS pair Pebble then Sprout both locked, survivor responsive",
        *ready, *sprout, closed,
        "PASS pin Sprout and Run Pebble history, return and survivor",
        *ready, closed, *sprout,
        "PASS pin Pebble and Search Sprout history, return and survivor",
        "PASS footer Open cancelled Orbit",
        f"{skip_install} Orbit",
        "PASS list guarded Setup KP_Enter Orbit",
        "Orbit create exit 0", f"Orbit with msiexec /i {msi}",
        "Orbit product state 5", f"{probe} --installed exit 0",
        f"{installed} Orbit",
        "PASS Start filter corrected, modifiers and grab refused KP_Enter Pebble",
        *ready, closed,
        "PASS exiting Pebble retired its menu and grab, Orbit untouched",
        "PASS Orbit and Pebble, third Run refused, Win+T returns to Orbit alone",
        "PASS Start filter corrected, modifiers and grab refused Return Sprout",
        "Orbit window visible", task_exit("Orbit"),
        "PASS task menu closes Orbit alone beside Sprout",
        *sprout,
        "PASS explicit Sprout Start beside Orbit, locks released, Run history unchanged",
        f"{recall} installed",
        f"{skip_removal} Sprout",
        "Sprout removed", f"{setup} --uninstall exit 0", "Sprout uninstall exit 0",
        f"{removed} Sprout",
        "PASS recent apps removed Sprout remaining 2",
        "PASS Start pins after removal Sprout 1",
        f"{skip_removal} Pebble",
        "Pebble uninstall exit 0",
        f"{removed} Pebble",
        "PASS recent apps removed Pebble remaining 1",
        "PASS Start pins after removal Pebble 0", f"{recall} removed",
        "PASS Orbit Local AppData history installed",
        f"{skip_removal} Orbit",
        "PASS Start row requested Orbit removal consent",
        f"Orbit with msiexec /x {msi}", "Orbit product state -1", f"{probe} --removed exit 0",
        "Orbit uninstall exit 0",
        f"{removed} Orbit",
        "PASS recent apps removed Orbit remaining 0",
        "PASS Start pins after removal Orbit 0",
        "PASS Orbit Local AppData history removed",
        *client,
    ]
    decisions = ("Sprout ", "Orbit ", "Pebble create ", "Pebble with ", "PASS Orbit ", "PASS setup ",
                 "PASS client loop", "PASS pointer loop", "Pebble restore ", "Pebble GTK frame", "Pebble GTK ready",
                 "PASS footer ", "PASS list ", "PASS Start filter ", "PASS Start direct ", "PASS Start row Switch ",
                 "PASS Start row Restore ", "PASS Start row requested", "PASS Start row pointer",
                 "PASS Run history ", "PASS contrast ", "PASS recent apps ", "PASS Start pins ", "PASS pinned apps ",
                 "PASS Task View return ", "PASS running Start pin ", "PASS transparent Start ",
                 "PASS exiting Pebble", "PASS task menu closes Orbit", "PASS explicit Sprout Start",
                 "PASS pin Sprout and Run", "PASS pin Pebble and Search",
                 "PASS Ctrl+Escape preserved removal", "PASS Run select all", "PASS Run unknown name",
                 "PASS Win+I", "PASS Start Search Run unavailable",
                 "Pebble GTK question", "Pebble GTK kept", "PASS Pebble close decision",
                 "PASS Pebble keyboard", "Pebble GTK Escape", "Pebble GTK Enter",
                 "Pebble GTK Space", "Pebble GTK chose", "Pebble GTK typ",
                 "Pebble GTK eras", "Pebble GTK continued", "PASS focused editor",
                 "Pebble GTK returned", "PASS editor regained focus")
    process = ("--taskbar", "<launch-id>", " create exit ", " uninstall exit ", " with msiexec ",
               " product state ", " --install", " --removed", " --uninstall")
    expected = set(milestones)
    observed = [s for s in lines if s in expected or s.startswith(decisions)
                or any(key in s for key in process)]
    if observed != milestones:
        raise ValueError("Missing, duplicated or out-of-order lifecycle evidence")
    check_return(lines, refused)
    if (not text.endswith("B01_EXIT=0\n") or text.count("B01_EXIT=") != 1 or
            "Traceback (most recent call last)" in text):
        raise ValueError("Incomplete or conflicting guest result")
    return len(staged), heading, archive, build


def check(text):
    return check_record(text)[0]


def main():
    if sys.argv[1:] == ["--plan"]:
        try:
            print(json.dumps(plan(), indent=2))
        except (OSError, ValueError):
            sys.exit("Cannot build the plan from regular checkout files")
        return
    if len(sys.argv) != 2 or not re.fullmatch(r"[a-z0-9-]+\.txt", sys.argv[1]):
        sys.exit("Supply --plan or one trace name such as editortaskbar-compact100.txt")
    path = COMMANDS / sys.argv[1]
    try:
        if path.resolve(strict=True) != path or not path.is_file():
            sys.exit("Expected a regular trace file")
        checked = check(path.read_text(encoding="utf-8"))
    except OSError:
        sys.exit("Could not read the trace or a checkout input")
    except ValueError as exc:
        sys.exit(str(exc))
    print(f"PASS {checked} staged hashes, two input lists and paired desktop lifecycle records")


if __name__ == "__main__":
    main()

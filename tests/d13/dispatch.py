#!/usr/bin/python3 -I
# SPDX-License-Identifier: MIT
"""One fixed desktop provider for the private D13 guest. No general executable route."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, "/lab/d03")
from catalog import Catalog, Package, Refused, digest

HOME = Path("/home/a04/winelab")
WORK = HOME / "Trusted"
FILES = HOME / "Files"
STATE = "/lab/d03/app-state"
DOCUMENT = "Lab $ Ω.TXT"
CONSOLE = "Console with spaces.exe"
NATIVE = "Console with spaces.elf"
READER = Package("Reader", "", "Reader.exe")
A05 = Package("Console", "", CONSOLE)
HANDLERS = {
    "Native": "Native Notes", "Reader": "Windows Notes",
    "Linux": "Linux console", "Console": "Windows console",
    "Orbit": "Orbit", "Sprout": "Sprout",
}
ROUTES = {
    DOCUMENT: ("Open", "text/plain", ("Native", "Reader")),
    "Denied Ω.TXT": ("Open", "text/plain", ("Native", "Reader")),
    NATIVE: ("Run", "application/x-executable", ("Linux",)),
    CONSOLE: ("Run", "application/x-concordnt-pe", ("Console",)),
    "Orbit Setup.msi": ("Install", "application/x-concordnt-msi", ("Orbit",)),
    "Sprout Setup.exe": ("Install", "application/x-concordnt-setup", ("Sprout",)),
}


def desktop(key):
    return f"org.concordnt.{key}.desktop"


def require(value, reason):
    if not value:
        raise Refused(reason)


def guest():
    require(os.geteuid() == 1208 and Path.home() == HOME and
            os.getenv("D13_GUEST") == "isolated" and os.getenv("DISPLAY") == ":77" and
            "concordnt.d13=1" in Path("/proc/cmdline").read_text().split() and
            [p.name for p in Path("/sys/class/net").iterdir()] == ["lo"], "Wrong guest")


def dispatch(verb, handler, path):
    guest()
    target = Path(path)
    name = target.name
    require(name in ROUTES and path == str(FILES / name), "Unsupported location")
    action, _, choices = ROUTES[name]
    require(verb == action and handler in [desktop(k) for k in choices], "Wrong operation")
    # The lab build sealed these pins outside Files before Explorer started.
    pins = json.loads((HOME / "pins.json").read_text())
    require(not FILES.is_symlink() and digest(target) == pins[name], "File changed")
    os.chdir(WORK)
    for part, expected in pins.items():
        require(digest(WORK / part) == expected, "Build inputs changed")
    # Preserve the desktop environment. Only the child and its profiles use this locale.
    os.environ["LC_ALL"] = "C.UTF-8"
    app = Catalog(STATE, automatic=True)
    print("DISPATCH", verb, handler, name, flush=True)
    if verb == "Install":
        pkg = app.supported(name)
        app.change(pkg, True)
        require(app.registered(pkg), "Installation did not register")
        return

    if handler == desktop("Linux"):
        require(os.access(target, os.X_OK), "Not executable")
        result = subprocess.check_output([WORK / name], timeout=15)
        require(result == b"ConcordNT A05 console\n", "ELF console output")
        print("ELF console matched")
        return

    if handler == desktop("Native"):
        subprocess.run([WORK / "Writer", target], timeout=15, check=True)
        return

    app.runtime()
    for key in ("WAYLAND_DISPLAY", "GDK_BACKEND", "SWAYSOCK"):
        os.environ.pop(key, None)
    if handler == desktop("Console"):
        if not app.profile(A05).exists():
            app.command("create", A05)
            app.wine(A05, "wineboot", "-i")
        # The original B01 launcher accepts only its pinned A05 console.
        # Hold the B03 lock through the matching server's exit.
        script = r'''
set -eu
rc=0
timeout -k 5 90 /lab/launch-a05 "$1" </dev/null || rc=$?
timeout -k 5 45 "$CONCORDNT_WINE_BIN/wineserver" -w || exit 70
exit "$rc"
'''
        output = subprocess.check_output([STATE, "with", A05.key, "/bin/bash", "-c",
                                          script, "_", WORK / name])
        require(output == b"ConcordNT A05 console\r\n", "PE console output")
        print("B01 console matched")
        return

    require(handler == desktop("Reader") and name == DOCUMENT, "Unknown document")
    cold = not app.profile(READER).exists()
    if cold:
        app.command("create", READER)
    app.wine(READER, WORK / READER.payload, "Z:" + path.replace("/", "\\"))
    require((HOME / "Saved/Windows Ω.TXT").read_bytes() == target.read_bytes(), "Saved content")
    print("Windows document", "cold" if cold else "existing", flush=True)


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 4, "Expected three arguments")
        dispatch(*sys.argv[1:])
    except PermissionError:
        sys.exit(13)
    except (OSError, Refused, KeyError, ValueError, subprocess.SubprocessError) as error:
        print("Dispatch refused:", error, file=sys.stderr)
        sys.exit(1)

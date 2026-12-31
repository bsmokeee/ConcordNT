# SPDX-License-Identifier: MIT
"""Build isolated registrations before exposing Files and check the resulting choices."""
import os
import json
import shutil
import sys

from dispatch import (HOME, WORK, FILES, STATE, HANDLERS, ROUTES, Catalog,
                      digest, desktop, guest, require, DOCUMENT, NATIVE, CONSOLE)

guest()
config = HOME / "settings"
apps = HOME / "data/applications"
policy = config / "concordnt/explorer.ini"
defaults = config / "mimeapps.list"
outputs = HOME / "Saved"
trusted = HOME / "pins.json"
control = HOME / "choices.json"


def choices():
    return {str(path): digest(path) for path in [policy, defaults, trusted, *apps.iterdir()]}


def prepare():
    for path in (FILES, outputs, HOME / "Denied", apps, policy.parent):
        path.mkdir(mode=0o700, parents=True)
    (HOME / "Denied").chmod(0o500)
    for part in (DOCUMENT, "Denied Ω.TXT"):
        (WORK / part).write_bytes(b"D13 note 72bd\n")
    pins = {part.name: digest(part) for part in WORK.iterdir()}
    trusted.write_text(json.dumps(pins))
    for name in ROUTES:
        shutil.copy(WORK / name, FILES / name)
    (FILES / "Denied Ω.TXT").chmod(0)
    (FILES / "Unknown.xyz").write_bytes(b"unregistered")
    (FILES / "Link").symlink_to(DOCUMENT)
    lines = ["[Session]", f"Root={FILES}", "", "[Names]"]
    lines += [f"{desktop(k)}={title}" for k, title in HANDLERS.items()]
    types = {}
    for name, (verb, mime, keys) in ROUTES.items():
        lines += ["", f"[{name}]", f"Type={mime}", f"Verb={verb}",
                  "Handlers=" + "".join(desktop(k) + ";" for k in keys)]
        types[mime] = keys
    policy.write_text("\n".join(lines) + "\n")
    first = ["[Default Applications]"]
    also = ["[Added Associations]"]
    for mime, keys in types.items():
        first.append(mime + "=" + desktop(keys[0]) + ";")
        also.append(mime + "=" + "".join(desktop(k) + ";" for k in keys))
        for k in keys:
            # Merely invoking a registration must never approve an installation.
            command = f"/home/a04/build/explorer --applications {FILES}"
            entry = ["[Desktop Entry]", "Type=Application", "Name=" + HANDLERS[k],
                     "Exec=" + command, "Terminal=false", "MimeType=" + mime + ";"]
            (apps / desktop(k)).write_text("\n".join(entry) + "\n")
    defaults.write_text("\n".join(first + also) + "\n")
    control.write_text(json.dumps(choices()))


def check():
    require(choices() == json.loads(control.read_text()), "Choice or policy changed")
    for name in (NATIVE, CONSOLE, DOCUMENT, "Orbit Setup.msi", "Sprout Setup.exe"):
        require(digest(FILES / name) == digest(WORK / name), "Changed input")
    for name in ("Native Ω.TXT", "Windows Ω.TXT", "First Ω.TXT"):
        require((outputs / name).read_bytes() == b"D13 note 72bd\n", "Wrong save")
    require(not list((HOME / "Denied").iterdir()), "Denied save")
    os.chdir(WORK)
    catalog = Catalog(STATE)
    require(catalog.applications() == ["Lab information", "Orbit", "Sprout"], "Registration")
    print("PASS both installed targets and records, three saved files, defaults and original bytes")


if sys.argv[1:] == ["prepare"]:
    prepare()
elif sys.argv[1:] == ["check"]:
    check()
else:
    raise SystemExit(2)

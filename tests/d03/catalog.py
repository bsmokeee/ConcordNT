# SPDX-License-Identifier: MIT
"""Guest-only installer for two original fixtures. Never a generic PE runner."""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import subprocess


@dataclass(frozen=True)
class Package:
    name: str
    installer: str
    payload: str

    @property
    def key(self):
        return self.name.lower()


ORBIT = Package("Orbit", "Orbit Setup.msi", "Orbit.exe")
SPROUT = Package("Sprout", "Sprout Setup.exe", "Sprout Setup.exe")
PACKAGES = (ORBIT, SPROUT)
NATIVE = "Lab information"


class Refused(Exception):
    pass


def digest(path):
    if path.is_symlink() or not path.is_file():
        raise Refused("Required file missing or indirect. Check the lab setup.")
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Keep the profile lock until all Wine processes exit, even on client failure.
# Only positional parameters follow this literal script.
RUN = """
set -eu
export WINESERVER="$1/wineserver" WINEDEBUG=-all WINEDLLOVERRIDES=mscoree,mshtml=
export CONCORDNT_D03=offline
rc=0
timeout -k 5 180 "$1/wine" "${@:2}" </dev/null || rc=$?
timeout -k 5 45 "$WINESERVER" -w || exit 70
exit "$rc"
"""


class Catalog:
    def __init__(self, tool, automatic=False):
        if os.geteuid() == 0 or os.getenv("D03_GUEST") != "isolated":
            raise Refused("Use an unprivileged disposable guest.")
        self.root = Path.home() / ".concordnt-apps"
        self.work = Path.cwd()
        self.tool = Path(tool)
        self.bin = Path(os.environ["CONCORDNT_WINE_BIN"])
        self.automatic = automatic
        # Measured immediately after the trusted build, before exposing the folder.
        names = {part for p in PACKAGES for part in (p.installer, p.payload)}
        self.inputs = {name: digest(self.work / name) for name in names}
        self.expected = {p: {
            "name": p.name, "launch": p.name + ".exe", "runtime": "Wine 11.0 x64",
            "uninstall": p.installer, "image": self.inputs[p.payload],
            "source": self.inputs[p.installer],
        } for p in PACKAGES}

    def supported(self, name):
        pkg = next((p for p in PACKAGES if p.installer == name), None)
        if not pkg:
            raise Refused("Unsupported installer. Choose a reviewed sample.")
        for filename in (pkg.installer, pkg.payload):
            if digest(self.work / filename) != self.inputs[filename]:
                raise Refused("The installation files changed. Nothing was run.")
        self.runtime()
        return pkg

    def runtime(self):
        for name, pin in (
            ("wine", "0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b"),
            ("wineserver", "5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673"),
        ):
            if digest(self.bin / name) != pin or not os.access(self.bin / name, os.X_OK):
                raise Refused("The selected runtime is unavailable.")

    def profile(self, pkg, name="active"):
        return self.root / pkg.key / name

    def record(self, pkg):
        return self.profile(pkg) / "config" / "application.json"

    def target(self, pkg):
        user = self.profile(pkg) / "prefix/drive_c/users/a04/AppData/Local"
        return user / (pkg.name + ".exe")

    def registered(self, pkg):
        record = self.record(pkg)
        if record.is_symlink():
            raise Refused("Indirect registration.")
        if not record.exists():
            return False
        if (json.loads(record.read_text()) != self.expected[pkg] or
                digest(self.target(pkg)) != self.inputs[pkg.payload]):
            raise Refused("The installation changed. Check the profile.")
        return True

    def applications(self):
        return [NATIVE] + [p.name for p in PACKAGES if self.registered(p)]

    def command(self, action, pkg, *args):
        result = subprocess.run([self.tool, action, pkg.key, *args], stdin=subprocess.DEVNULL)
        print(pkg.name, action, *args[5:], "exit", result.returncode, flush=True)
        if result.returncode:
            raise Refused("Operation failed. Check the profile before trying again.")

    def wine(self, pkg, *args):
        self.command("with", pkg, "/bin/bash", "-c", RUN, "_", self.bin, *args)

    def change(self, pkg, install):
        # UI only offers exact objects. Recheck the inputs after consent.
        self.supported(pkg.installer)
        if self.registered(pkg) == install:
            raise Refused("This action is no longer available.")
        target = self.target(pkg)
        if install:
            mode = "restore" if self.profile(pkg, "removed").exists() else "create"
            self.command(mode, pkg)
            if os.path.lexists(target):
                raise Refused("The destination is already occupied.")
        installer = self.work / pkg.installer
        if pkg == ORBIT:
            path = "Z:" + str(installer).replace("/", "\\")
            self.wine(pkg, "msiexec", "/i" if install else "/x", path, "/qn", "/norestart")
            self.wine(pkg, self.work / pkg.payload, "--installed" if install else "--removed")
        else:
            self.wine(pkg, installer, "--install" if install else "--uninstall")
        if install:
            if digest(target) != self.inputs[pkg.payload]:
                raise Refused("The installed program differs from the sample.")
            with self.record(pkg).open("x") as f:
                json.dump(self.expected[pkg], f)
        else:
            if os.path.lexists(target):
                raise Refused("The uninstaller left the program in place.")
            self.record(pkg).unlink()
            self.command("uninstall", pkg)

    def launch(self, pkg):
        self.runtime()
        if not self.registered(pkg):
            raise Refused("The application is unavailable.")
        self.wine(pkg, self.target(pkg), *(["--check-window"] if self.automatic else []))

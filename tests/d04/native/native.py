# SPDX-License-Identifier: MIT
"""One fixed Linux application alongside the existing private D04 samples."""
import fcntl
import json
import os
import shutil

from catalog import Package, PACKAGES, Refused, digest
from pins import PinnedCatalog, PinnedDesktop

PEBBLE = Package("Pebble", "Pebble.elf", "Pebble.elf")


class NativeDesktop(PinnedDesktop):
    packages = PACKAGES + (PEBBLE,)
    setup_suffixes = PinnedDesktop.setup_suffixes + (".elf",)

    def ask(self, pkg, install):
        if pkg != PEBBLE or not install:
            return super().ask(pkg, install)
        self.popup("Install Pebble", "Copy Pebble.elf to this account's apps? "
                   "When opened it runs with your access to guest files.",
                   "Install", lambda: self.begin("Install in progress", "Installed Pebble",
                                                 self.catalog.change, pkg, True))


class NativeCatalog(PinnedCatalog):
    def __init__(self, tool):
        super().__init__(tool)
        image = digest(self.work / PEBBLE.payload)
        self.inputs[PEBBLE.payload] = image
        self.expected[PEBBLE] = dict(name=PEBBLE.name, image=image, runtime="Linux x86-64")

    def target(self, pkg):
        if pkg == PEBBLE:
            return self.profile(pkg) / "state/Pebble"
        return super().target(pkg)

    def applications(self):
        return super().applications() + ([PEBBLE.name] if self.registered(PEBBLE) else [])

    def supported(self, name):
        if name != PEBBLE.installer:
            return super().supported(name)
        if digest(self.work / name) != self.expected[PEBBLE]["image"]:
            raise Refused("The installation files changed. Nothing was run.")
        return PEBBLE

    def change_package(self, pkg, install):
        if pkg != PEBBLE:
            return super().change_package(pkg, install)
        if install:
            self.supported(pkg.installer)
            mode = "restore" if self.profile(pkg, "removed").exists() else "create"
            self.command(mode, pkg)
        # Match B03's exclusive lock on the app directory during file changes.
        # The helper acquires its own lock for profile moves and execution.
        fd = os.open(self.profile(pkg).parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if self.registered(pkg) == install:
                raise Refused("This action is no longer available.")
            target = self.target(pkg)
            if install:
                with (self.work / pkg.payload).open("rb") as source, target.open("xb") as out:
                    shutil.copyfileobj(source, out)
                if digest(target) != self.expected[pkg]["image"]:
                    raise Refused("The installed copy changed. Check the profile.")
                target.chmod(0o700)
                with self.record(pkg).open("x") as record:
                    json.dump(self.expected[pkg], record)
            else:
                target.unlink()
                self.record(pkg).unlink()
        finally:
            os.close(fd)
        if not install:
            self.command("uninstall", pkg)

    def launch(self, pkg):
        if pkg != PEBBLE:
            return super().launch(pkg)
        if not self.registered(pkg):
            raise Refused("The application is unavailable.")
        self.command("with", pkg, "/usr/bin/timeout", "-k", "5", "180",
                     self.target(pkg), "--taskbar", self.ticket)

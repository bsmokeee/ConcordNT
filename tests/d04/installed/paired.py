# SPDX-License-Identifier: MIT
"""Use both installed GTK Explorer results on one private two-task desktop."""
from pathlib import Path
import sys

import handoff as lab
sys.path.insert(0, "/lab/tests/d04/commands")
import check_pair as pair
from catalog import ORBIT, PACKAGES, SPROUT
from pins import PinnedCatalog
from tasks import PairDesktop


class InstalledPair(lab.Installed, PairDesktop):
    # The Explorer fixture installs exactly these two Windows samples.
    packages = PACKAGES

    def show_files(self):
        if not self.tasks:
            super().show_files()


def simultaneous(installed):
    # Share the live desktop with the existing Run, lock and keyboard checks.
    desk = pair.desk = pair.app.desk = pair.keys.desk = lab.desk
    root = pair.root = pair.app.root = pair.keys.root = lab.root
    pair.catalog = pair.app.catalog = lab.catalog
    pair.keys.errors = lab.errors

    def check_copies():
        assert not any(path.exists() for path in paths)
        assert {p: lab.identity(p) for p in PACKAGES} == installed

    assert not desk.tasks and not pair.app.channels() and not desk.recent
    with lab.without_setup(PACKAGES) as paths:
        check_copies()
        # Use the same filtered Start result that was empty before Files.
        assert desk.selected() == "Orbit"
        lab.ui.key(desk.search, "Return")
        orbit = desk.tasks[ORBIT]
        pair.until(lambda: orbit.phase == "shown")
        assert pair.locked(ORBIT) and not pair.locked(SPROUT)
        assert not desk.recent
        check_copies()
        value = '"Sprout.exe"'
        pair.confirm(SPROUT, "Run", value)
        sprout = desk.tasks[SPROUT]
        pair.until(lambda: sprout.phase == "shown")
        assert orbit.phase == "shown" and pair.locked(ORBIT) and pair.locked(SPROUT)
        assert pair.app.channels() == {orbit.channel, sprout.channel}
        assert desk.recent == [value] and desk.files.instate(["disabled"])
        pair.check_bar(orbit, sprout)
        check_copies()
        print("PASS filtered Start Orbit and confirmed Run Sprout, both installed copies locked")

        lab.ui.key(orbit.stop, "space")
        pair.until(lambda: ORBIT not in desk.tasks)
        assert root.focus_get() == desk.search and not pair.locked(ORBIT)
        pair.keys.press("t", 0x40)
        pair.cycle(sprout)
        assert pair.locked(SPROUT) and desk.tasks == {SPROUT: sprout}
        check_copies()
        lab.ui.key(sprout.stop, "space")
        pair.until(lambda: not desk.tasks)
        assert root.focus_get() == desk.search and not pair.locked(SPROUT)
        assert desk.recent == [value] and desk.files.instate(["!disabled"])
        check_copies()
        print("PASS Win+T survivor, both locks released, installed identities intact without setup")


if __name__ == "__main__":
    if "concordnt.explorer-pair=1" not in Path("/proc/cmdline").read_text().split():
        raise SystemExit(2)
    try:
        lab.main(InstalledPair, PinnedCatalog, simultaneous)
    finally:
        # On failed checks, ask any remaining clients to leave the test display.
        for task in getattr(getattr(lab, "desk", None), "tasks", {}).values():
            (task.channel / "close").touch()

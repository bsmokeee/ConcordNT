# SPDX-License-Identifier: MIT
"""Fixed, in-memory AC plan and battery transition. No system interfaces."""

from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Policy:
    mode: str
    owner: str
    revision: int


@dataclass(frozen=True)
class Status:
    requested: str
    source: str
    observed: str | None
    conflict: bool
    next_step: str


class PowerSource:
    """One authorized AC selection. No selection mechanism after retirement."""

    def __init__(self):
        self.ac = Policy("Balanced", "prior", 8)
        self.battery = Policy("Custom", "battery owner", 3)
        self.source = "AC"
        self.epoch = 0
        self.requested = "Power"
        self.prior = self.ac
        self.ac = Policy(self.requested, "plan", 9)
        self.receipt = (self.epoch, self.ac)
        self.conflict = False
        self.latest = None
        self.events = ["apply Power on AC"]

    def competing_edit(self):
        self.ac = Policy("Efficiency", "other", self.ac.revision + 1)
        self.events.append("other selects Efficiency")
        self.conflict = True
        self.latest = None

    def switch(self, source):
        if source not in ("AC", "Battery") or source == self.source:
            raise ValueError("Expected a source transition")
        self.epoch += 1
        self.source = source
        self.receipt = None
        self.latest = None
        self.events.append("retire")

    def restore(self, receipt):
        if (self.conflict or self.source != "AC" or self.receipt is None or
                receipt != self.receipt or receipt != (self.epoch, self.ac)):
            return False
        self.ac = replace(self.prior, revision=self.ac.revision + 1)
        self.receipt = None
        self.latest = None
        self.events.append("restore AC")
        return True

    def read(self):
        self.events.append("read " + self.source)
        self.latest = self.epoch, self.battery if self.source == "Battery" else self.ac
        return self.latest

    def report(self, reading):
        current = None
        if reading is self.latest and reading is not None:
            epoch, policy = reading
            if epoch == self.epoch and policy is not None:
                current = policy.mode
        step = "Read current policy" if current is None else "Make a fresh selection"
        return Status(self.requested, self.source, current, self.conflict, step)


class SourceTests(unittest.TestCase):
    def test_preserve_competing_edit_and_read_battery(self):
        group = PowerSource()
        receipt = group.receipt
        group.competing_edit()
        self.assertFalse(group.restore(receipt))
        group.switch("Battery")
        self.assertIsNone(group.receipt)
        self.assertFalse(group.restore(receipt))
        self.assertEqual(group.report(group.read()),
                         Status("Power", "Battery", "Custom", True, "Make a fresh selection"))
        group.switch("AC")
        self.assertFalse(group.restore(receipt))
        self.assertEqual(group.report(group.read()),
                         Status("Power", "AC", "Efficiency", True, "Make a fresh selection"))
        self.assertEqual(group.ac, Policy("Efficiency", "other", 10))
        self.assertEqual(group.battery, Policy("Custom", "battery owner", 3))
        self.assertEqual(group.events, ["apply Power on AC", "other selects Efficiency",
                                        "retire", "read Battery", "retire", "read AC"])

    def test_missing_and_delayed_readings_stay_unknown(self):
        group = PowerSource()
        old_ac = group.read()
        group.switch("Battery")
        old_battery = group.read()
        group.battery = None
        for evidence in (group.read(), old_ac, old_battery, None):
            self.assertEqual(group.report(evidence),
                             Status("Power", "Battery", None, False, "Read current policy"))
        group.switch("AC")
        self.assertIsNone(group.report(old_battery).observed)
        self.assertIsNone(group.report(old_ac).observed)
        reconnected = group.read()
        self.assertEqual(group.report(reconnected).observed, "Power")
        self.assertIsNone(group.report(old_ac).observed)
        group.competing_edit()
        self.assertIsNone(group.report(reconnected).observed)
        self.assertTrue(group.report(group.read()).conflict)

    def test_reconnect_alone_retires_a_matching_receipt(self):
        group = PowerSource()
        receipt = group.receipt
        group.switch("Battery")
        group.switch("AC")
        self.assertEqual(group.ac, receipt[1])
        self.assertFalse(group.restore(receipt))
        self.assertIsNone(group.receipt)
        self.assertEqual(group.events, ["apply Power on AC", "retire", "retire"])

    def test_uninterrupted_owner_can_restore_once(self):
        group = PowerSource()
        receipt = group.receipt
        self.assertTrue(group.restore(receipt))
        self.assertFalse(group.restore(receipt))
        self.assertEqual(group.read()[1], Policy("Balanced", "prior", 10))
        self.assertEqual(group.events, ["apply Power on AC", "restore AC", "read AC"])


if __name__ == "__main__":
    unittest.main()

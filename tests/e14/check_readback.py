# SPDX-License-Identifier: MIT
"""Synthetic Power Mode group. No operating system or hardware interfaces."""

from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Provider:
    readable: bool
    supported: bool
    limits_verified: bool
    can_change: bool
    policy: str | None


@dataclass(frozen=True)
class Reading:
    control: str
    observed: str | None
    blockers: tuple[str, ...]


def inspect(control, provider):
    if provider is None:
        return Reading(control, None, ("missing control",))
    if provider.readable is not True:
        return Reading(control, None, ("read access unavailable",))
    blockers = []
    if provider.supported is not True:
        blockers.append("unsupported driver")
    if provider.limits_verified is not True:
        blockers.append("unverified limits")
    if provider.can_change is not True:
        blockers.append("change not authorized")
    observed = provider.policy
    if observed == "Custom":
        blockers.append("preserve custom profile")
    elif observed not in ("Balanced", "Efficiency", "Power"):
        observed = None
        blockers.append("unknown policy")
    return Reading(control, observed, tuple(blockers))


@dataclass(frozen=True)
class Report:
    requested: str
    readings: tuple[Reading, ...]

    @property
    def status(self):
        if any(row.blockers for row in self.readings):
            return "Group blocked"
        return "Ready for planning only"


def inspect_power_group(providers):
    """Inspect both required controls even if the first one blocks the group."""
    return Report("Power", tuple(inspect(key, providers.get(key)) for key in ("CPU", "NIC")))


class ReadbackTests(unittest.TestCase):
    def setUp(self):
        self.cpu = Provider(readable=True, supported=True, limits_verified=True,
                            can_change=True, policy="Balanced")
        self.nic = replace(self.cpu, policy="Efficiency")
        self.providers = {"CPU": self.cpu, "NIC": self.nic, "Storage": self.cpu}

    def observe(self):
        previous = self.providers.copy()
        report = inspect_power_group(self.providers)
        self.assertEqual(self.providers, previous)
        self.assertEqual(report.requested, "Power")
        self.assertEqual([r.control for r in report.readings], ["CPU", "NIC"])
        return report

    def test_request_and_current_policies_are_distinct(self):
        report = self.observe()
        self.assertEqual(report.status, "Ready for planning only")
        self.assertEqual(report.readings, (Reading("CPU", "Balanced", ()),
                                           Reading("NIC", "Efficiency", ())))
        self.providers["CPU"] = replace(self.cpu, policy="Power")
        self.assertEqual(report.readings[0].observed, "Balanced")
        self.assertEqual(self.observe().readings[0].observed, "Power")

    def test_each_member_can_block_the_whole_group(self):
        for device in ("CPU", "NIC"):
            original = self.providers[device]
            for field, value, expected, reason in (
                    ("readable", False, None, "read access unavailable"),
                    ("supported", False, original.policy, "unsupported driver"),
                    ("limits_verified", False, original.policy, "unverified limits"),
                    ("limits_verified", "yes", original.policy, "unverified limits"),
                    ("can_change", False, original.policy, "change not authorized"),
                    ("policy", "Custom", "Custom", "preserve custom profile"),
                    ("policy", None, None, "unknown policy"),
                    ("policy", "Other", None, "unknown policy")):
                with self.subTest(device=device, field=field, value=value):
                    self.providers[device] = replace(original, **{field: value})
                    report = self.observe()
                    self.assertEqual(report.status, "Group blocked")
                    self.assertIn(Reading(device, expected, (reason,)), report.readings)
            del self.providers[device]
            report = self.observe()
            self.assertEqual(report.status, "Group blocked")
            self.assertIn(Reading(device, None, ("missing control",)), report.readings)
            self.providers[device] = original

    def test_failures_on_both_members_are_visible(self):
        self.providers["CPU"] = replace(self.cpu, policy="Custom", can_change=False)
        self.providers["NIC"] = replace(self.nic, policy=None)
        report = self.observe()
        self.assertEqual(report.status, "Group blocked")
        self.assertEqual(report.readings, (
            Reading("CPU", "Custom", ("change not authorized", "preserve custom profile")),
            Reading("NIC", None, ("unknown policy",)),
        ))


if __name__ == "__main__":
    unittest.main()

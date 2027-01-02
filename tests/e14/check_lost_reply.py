# SPDX-License-Identifier: MIT
"""Synthetic Power Mode interruption and reconciliation. No system interfaces."""

from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class State:
    policy: str
    owner: str
    revision: int
    device: str = "cpu-1"
    service: str = "provider-1"
    attachment: str = "connection-1"


@dataclass(frozen=True)
class Unconfirmed:
    prior: State
    requested: str = "Power"
    operation: str = "plan-7"


class Provider:
    """One fixed attempt. A completed operation can be queried independently."""

    def __init__(self):
        self.current = State("Efficiency", "prior", 8)
        self.neighbor = State("Custom", "other", 4, device="disk-1")
        self.history = {}
        self.reply_delivered = False
        self.allowed = True
        self.safe = True
        self.events = []

    def interrupt(self, cut):
        if self.events:
            raise ValueError("Do not resubmit")
        pending = Unconfirmed(self.current)
        self.events.append("request Power")
        if cut == "before application":
            self.history[pending.operation] = ("declined", pending.prior, None)
        elif cut in ("after application", "before recording receipt"):
            self.current = replace(self.current, policy=pending.requested,
                                   owner=pending.operation, revision=self.current.revision + 1)
            self.history[pending.operation] = ("applied", pending.prior, self.current)
            self.reply_delivered = cut == "before recording receipt"
        elif cut != "still pending":
            raise ValueError("Unknown cut")
        # Neither a lost reply nor a crash leaves a recorded client receipt.
        return pending

    def read(self, operation):
        self.events.append("read")
        return self.current, self.history.get(operation)

    def restore(self, pending, expected):
        # One conditional provider step, including a fresh ownership check.
        if (not self.allowed or not self.safe or self.current != expected or
                self.history.get(pending.operation) != ("applied", pending.prior, expected)):
            return False
        self.events.append("restore")
        self.current = replace(pending.prior, revision=expected.revision + 1)
        self.history[pending.operation] = ("restored", pending.prior, self.current)
        return True


def reconcile(provider, pending):
    """The prepared record alone cannot establish the outcome."""
    observed, result = provider.read(pending.operation)
    if result == ("declined", pending.prior, None) and observed == pending.prior:
        return "Prior setting unchanged"
    expected = replace(pending.prior, policy=pending.requested, owner=pending.operation,
                       revision=pending.prior.revision + 1)
    prior = replace(pending.prior, revision=expected.revision + 1)
    if result == ("applied", pending.prior, expected) and observed == expected:
        if provider.restore(pending, expected):
            observed, result = provider.read(pending.operation)
    if result == ("restored", pending.prior, prior) and observed == prior:
        return "Prior setting restored"
    return "Unresolved"


class InterruptionTests(unittest.TestCase):
    def interrupt(self, cut):
        provider = Provider()
        neighbor = provider.neighbor
        pending = provider.interrupt(cut)
        self.assertEqual(pending, Unconfirmed(State("Efficiency", "prior", 8)))
        self.assertEqual(provider.events, ["request Power"])
        with self.assertRaises(ValueError):
            provider.interrupt(cut)
        self.assertEqual(provider.reply_delivered, cut == "before recording receipt")
        self.addCleanup(lambda: self.assertEqual(provider.neighbor, neighbor))
        return provider, pending

    def test_same_unconfirmed_request_different_outcomes(self):
        for cut, message, restored in (
                ("before application", "Prior setting unchanged", False),
                ("after application", "Prior setting restored", True),
                ("before recording receipt", "Prior setting restored", True),
                ("still pending", "Unresolved", False)):
            with self.subTest(cut=cut):
                provider, pending = self.interrupt(cut)
                self.assertEqual(reconcile(provider, pending), message)
                self.assertEqual(provider.current, replace(pending.prior, revision=10 if restored else 8))
                tail = ["restore", "read"] if restored else []
                self.assertEqual(provider.events, ["request Power", "read"] + tail)
                self.assertEqual(reconcile(provider, pending), message)
                self.assertEqual(provider.events, ["request Power", "read"] + tail + ["read"])

    def test_restore_needs_the_matching_prior_record(self):
        provider, pending = self.interrupt("after application")
        changed = replace(pending, prior=replace(pending.prior, policy="Balanced"))
        self.assertEqual(reconcile(provider, changed), "Unresolved")
        self.assertEqual(provider.current.policy, "Power")
        self.assertEqual(provider.events, ["request Power", "read"])

    def test_preserve_newer_settings_and_unknown_ownership(self):
        for change in (dict(owner="other", revision=10), dict(revision=11),
                       dict(device="cpu-2"), dict(service="provider-2"),
                       dict(policy="Balanced"), dict(owner="other"), {}):
            with self.subTest(change=change):
                provider, pending = self.interrupt("after application")
                if not change:
                    provider.history.clear()
                current = provider.current = replace(provider.current, **change)
                self.assertEqual(reconcile(provider, pending), "Unresolved")
                self.assertEqual(provider.current, current)
                self.assertEqual(provider.events, ["request Power", "read"])

    def test_same_name_after_reattachment(self):
        provider, pending = self.interrupt("after application")
        applied = provider.current
        provider.current = None
        self.assertEqual(reconcile(provider, pending), "Unresolved")
        self.assertIsNone(provider.current)
        # Even a replacement reporting the old revision must not inherit the plan.
        replacement = replace(applied, attachment="connection-2")
        provider.current = replacement
        self.assertEqual(reconcile(provider, pending), "Unresolved")
        self.assertEqual(provider.current, replacement)
        self.assertEqual(provider.events, ["request Power", "read", "read"])

    def test_another_writer_changes_back_before_reconciliation(self):
        provider, pending = self.interrupt("before recording receipt")
        applied = provider.current
        provider.current = replace(applied, policy="Efficiency", owner="other", revision=10)
        provider.current = replace(provider.current, policy="Power", revision=11)
        self.assertEqual(provider.current.policy, applied.policy)
        self.assertEqual(reconcile(provider, pending), "Unresolved")
        self.assertEqual(provider.current, State("Power", "other", 11))
        self.assertEqual(provider.events, ["request Power", "read"])

    def test_changed_conditions_at_the_restore_step(self):
        for condition in ("authorized", "safe", "revision"):
            with self.subTest(condition=condition):
                provider, pending = self.interrupt("before recording receipt")
                read = provider.read

                def interrupted_read(operation):
                    result = read(operation)
                    if condition == "revision":
                        provider.current = replace(provider.current, revision=11)
                    elif condition == "authorized":
                        provider.allowed = False
                    else:
                        provider.safe = False
                    return result

                provider.read = interrupted_read
                self.assertEqual(reconcile(provider, pending), "Unresolved")
                self.assertEqual(provider.current.policy, "Power")
                self.assertEqual(provider.events, ["request Power", "read"])


if __name__ == "__main__":
    unittest.main()

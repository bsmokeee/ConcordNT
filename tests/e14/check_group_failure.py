# SPDX-License-Identifier: MIT
"""One synthetic Power Mode group fails at B. No system interfaces."""

from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Control:
    policy: str
    device: str
    owner: str = "prior"
    revision: int = 1
    service: str = "service-1"
    authorized: bool = True
    safe: bool = True


class Group:
    """Fixed eligible inputs. Each conditional operation is one model step."""

    def __init__(self):
        self.controls = {
            "A": Control("Efficiency", "cpu-1"),
            "B": Control("Balanced", "adapter-1"),
            "C": Control("Efficiency", "queue-1"),
            "neighbor": Control("Custom", "disk-1"),
        }
        self.attempts = []

    def read(self):
        return self.controls.copy()

    def change(self, key, expected, policy, owner):
        current = self.controls[key]
        if current != expected or not current.authorized or not current.safe:
            return None
        self.attempts.append((key, policy))
        if key == "B":
            return None  # Explicit refusal with no change
        receipt = replace(current, policy=policy, owner=owner, revision=current.revision + 1)
        self.controls[key] = receipt
        return receipt


@dataclass(frozen=True)
class Failure:
    requested: str
    before: dict
    applied: Control
    restored: Control | None
    observed: dict

    @property
    def message(self):
        prior = self.before["A"]
        expected = dict(self.before, A=replace(prior, revision=self.applied.revision + 1))
        if self.restored == expected["A"] and self.observed == expected:
            return "B refused Power. C skipped. Prior settings verified."
        return "B refused Power. C skipped. Group unresolved. Reconciliation required."


def exercise(group, after_refusal):
    before = group.read()
    target = "Power"
    applied = group.change("A", before["A"], target, "plan")
    if applied is None or group.read()["A"] != applied:
        raise ValueError("Fixture requires verified application at A")
    if group.change("B", before["B"], target, "plan") is not None:
        raise ValueError("Fixture requires explicit refusal at B")
    # C depends on B. Only A has a receipt to reconcile.
    after_refusal(group)
    prior = before["A"]
    restored = group.change("A", applied, prior.policy, prior.owner)
    return Failure(target, before, applied, restored, group.read())


class GroupFailureTests(unittest.TestCase):
    def setUp(self):
        self.group = Group()
        self.original = self.group.read()

    def run_failure(self, after_refusal=lambda group: None):
        result = exercise(self.group, after_refusal)
        self.assertEqual(result.requested, "Power")
        self.assertEqual(result.before, self.original)
        self.assertEqual(result.applied, Control("Power", "cpu-1", "plan", 2))
        self.assertEqual(result.observed, self.group.controls)
        for key in ("B", "C", "neighbor"):
            self.assertEqual(result.observed[key], self.original[key])
        return result

    def test_one_revert_to_the_prior_policy(self):
        result = self.run_failure()
        self.assertEqual(self.group.attempts, [("A", "Power"), ("B", "Power"),
                                               ("A", "Efficiency")])
        self.assertEqual(result.restored, replace(self.original["A"], revision=3))
        self.assertEqual(result.observed["A"], result.restored)
        self.assertIn("Prior settings verified", result.message)

    def test_intervening_change_prevents_restore(self):
        for change in (dict(owner="other", revision=3), dict(owner="other"),
                       dict(revision=4), dict(policy="Balanced"), dict(device="cpu-2"),
                       dict(service="service-2"), dict(authorized=False), dict(safe=False)):
            with self.subTest(change=change):
                self.group = Group()

                def intervene(group):
                    group.controls["A"] = replace(group.controls["A"], **change)

                result = self.run_failure(intervene)
                self.assertEqual(self.group.attempts, [("A", "Power"), ("B", "Power")])
                self.assertIsNone(result.restored)
                self.assertEqual(result.observed["A"], replace(result.applied, **change))
                self.assertIn("Reconciliation required", result.message)

    def test_receipt_alone_cannot_verify_group(self):
        result = self.run_failure()
        for key in self.original:
            with self.subTest(key=key):
                readings = result.observed.copy()
                readings.pop(key)
                self.assertIn("unresolved", replace(result, observed=readings).message)
                readings[key] = replace(result.observed[key], policy="Power")
                self.assertIn("unresolved", replace(result, observed=readings).message)


if __name__ == "__main__":
    unittest.main()

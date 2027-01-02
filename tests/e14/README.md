# E14 · Check Power Mode requests and group failures

## Run all simulated checks

From a trusted checkout with Python 3.10 or later, run

```sh
python3 -I -B -m unittest discover -s tests/e14 -p "check_*.py" -v
```

Expect 16 tests. The [Power Mode plan](../../docs/POWER-MODE.md#failure-checks-before-hardware-work) lists the intended outcomes. The fixtures below supply their own device records and transitions. No real settings change.

## Inspect the group before planning

This [first failure check](../../docs/POWER-MODE.md#failure-checks-before-hardware-work) pairs a synthetic CPU with a network adapter. The request is **Power**. The CPU reports **Balanced** and the adapter reports **Efficiency**. Both readings survive the request. A group ready for planning still has no authorization to apply a change and no measured speed gain.

To run just the first scenario, use

```sh
python3 -I -B tests/e14/check_readback.py -v
```

Expect three passing tests. In the [fixture](check_readback.py) each device can block the whole group. A missing device or denied read leaves its policy unknown. A readable control still shows its policy when the driver is unsupported, limits are unverified, changes are denied or a custom setting needs protection. Multiple reasons can appear together.

The model takes fixed, immutable provider records. It checks the supplied inventory including an unrelated storage entry after every request. It has no write operation, privilege check, real provider discovery or recovery journal. The failure cases exercise decisions on simulated inputs. They do not qualify a device or a policy.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/91#issuecomment-8308715260), Google Antigravity suggested the CPU and network group check and missing or custom member cases. I used Codex for implementation and verification. Original MIT test code. No upstream code imported.

## Stop when the second control refuses

The [second scenario](../../docs/POWER-MODE.md#failure-checks-before-hardware-work) starts with a separate, eligible simulated group. A CPU policy moves from Efficiency to Power. The adapter explicitly rejects Power without changing its policy. Its dependent queue never starts. The [fixture](check_group_failure.py) keeps the request, prior settings, CPU receipt, restoration result and final readings separate.

```sh
python3 -I -B tests/e14/check_group_failure.py -v
```

Expect three passing tests. The attempt log ends with one return to Efficiency only if the CPU still matches the receipt and the change remains allowed and safe. Even a writer that leaves the same Power value can invalidate ownership. An unresolved result preserves the observed setting and calls for reconciliation. A successful return also requires complete readings of the CPU, adapter, queue and neighboring storage control.

This model treats each conditional change as indivisible. It assumes an explicit refusal at the adapter. Lost replies, persistent recovery, hardware atomicity and performance need separate evidence. Nothing touches a live device.

For [the failure assignment](https://github.com/bsmokeee/ConcordNT/issues/91#issuecomment-8309463471), Google Antigravity proposed the in-memory group, attempt log and same-value competing writer. I used Codex to integrate and verify the checks. Original MIT test code. No upstream code imported.

## Reconcile a missing reply

In the [third scenario](../../docs/POWER-MODE.md#failure-checks-before-hardware-work), the client keeps the same unconfirmed Power request in four situations. The provider declined it before application, applied it but lost the reply, delivered a reply that the client failed to record, or still has no final answer. Dependent work stays stopped.

```sh
python3 -I -B tests/e14/check_lost_reply.py -v
```

Expect six passing tests, including the [two identity cases](#check-what-changed-behind-the-same-value). The [fixture](check_lost_reply.py) reads both a simulated provider record and the current setting. Even the original Efficiency value cannot establish a refusal while the operation is pending. A matching Power value alone cannot establish ownership either.

Only verified ownership and matching prior and current records allow a conditional return. The provider rechecks authority, safety and identity in the same modeled step. A separate reading must confirm restoration. With unchanged evidence, a second reconciliation only reads. A competing edit, a replaced device or service, missing history or a changed prior policy leaves the outcome unresolved.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/91#issuecomment-8310331487), Google Antigravity proposed the interruption cases and same-value control. I used Codex to integrate and check the model. Original MIT test code. No upstream code imported. The interruption is simulated in memory. The model assumes a trusted provider and independent operation history. Real crash persistence, fallback and device behavior remain open.

## Keep another edit when AC disconnects

The [fourth scenario](../../docs/POWER-MODE.md#failure-checks-before-hardware-work) starts on AC in Balanced. An authorized plan selects Power. A second authorized writer selects Efficiency. Unplugging retires the AC plan before the first battery reading.

```sh
python3 -I -B tests/e14/check_power_source.py -v
```

Expect four passing tests. The [fixture](check_power_source.py) keeps Power visible as the request. It reports the battery's own Custom policy, then the other writer's Efficiency setting on reconnect. The conflict remains visible and a new selection is required. Neither restoring Balanced nor applying Power again is automatic.

An absent or superseded reading leaves the current value unknown. Even with no competing writer and identical AC settings, a round trip to battery retires the old receipt. The uninterrupted control can return to Balanced once.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/91#issuecomment-8310988961), Google Antigravity proposed the source transition and stale-receipt checks. I used Codex for integration and verification. Original MIT test code. No upstream code imported. This is a serialized model with supplied transitions and authorized edits. It assumes a single provider and tests no real battery, source detection, power management service or device.

## Check what changed behind the same value

The fifth scenario uses the [interruption fixture](check_lost_reply.py). In both cases the last visible policy is Power.

- The device disappears and returns under the same name. Only its connection identifier changes. The stored receipt cannot authorize a return on the replacement.
- Another writer selects Efficiency and changes it back to Power before the next read. The provider still has the earlier receipt. The current owner and revision differ.

Both cases stay unresolved. The operation log records the original request and subsequent reads only. Any new change needs a fresh selection. These tests supply attachment and revision evidence directly. They cannot establish that a device exposes trustworthy identifiers or detects every edit.

For [the identity assignment](https://github.com/bsmokeee/ConcordNT/issues/91#issuecomment-8311680388), Google Antigravity proposed the attachment field and intermediate states. I used Codex to separate and check the two cases. Original MIT test code. No upstream code imported.

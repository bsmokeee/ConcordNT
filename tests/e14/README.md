# E14 · Check Power Mode requests and group failures

## Inspect the group before planning

This [first failure check](../../docs/POWER-MODE.md#failure-checks-before-hardware-work) pairs a synthetic CPU with a network adapter. The request is **Power**. The CPU reports **Balanced** and the adapter reports **Efficiency**. Both readings survive the request. A group ready for planning still has no authorization to apply a change and no measured speed gain.

From a trusted checkout with Python 3.10 or later, run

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

Expect four passing tests. The [fixture](check_lost_reply.py) reads both a simulated provider record and the current setting. Even the original Efficiency value cannot establish a refusal while the operation is pending. A matching Power value alone cannot establish ownership either.

Only verified ownership and matching prior and current records allow a conditional return. The provider rechecks authority, safety and identity in the same modeled step. A separate reading must confirm restoration. With unchanged evidence, a second reconciliation only reads. A competing edit, a replaced device or service, missing history or a changed prior policy leaves the outcome unresolved.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/91#issuecomment-8310331487), Google Antigravity proposed the interruption cases and same-value control. I used Codex to integrate and check the model. Original MIT test code. No upstream code imported. The interruption is simulated in memory. The model assumes a trusted provider and independent operation history. Real crash persistence, fallback and device behavior remain open.

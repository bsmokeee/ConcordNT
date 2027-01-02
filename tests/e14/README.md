# E14 · Check a Power Mode request before planning

This [first failure check](../../docs/POWER-MODE.md#failure-checks-before-hardware-work) pairs a synthetic CPU with a network adapter. The request is **Power**. The CPU reports **Balanced** and the adapter reports **Efficiency**. Both readings survive the request. A group ready for planning still has no authorization to apply a change and no measured speed gain.

From a trusted checkout with Python 3.10 or later, run

```sh
python3 -I -B tests/e14/check_readback.py -v
```

Expect three passing tests. In the [fixture](check_readback.py) each device can block the whole group. A missing device or denied read leaves its policy unknown. A readable control still shows its policy when the driver is unsupported, limits are unverified, changes are denied or a custom setting needs protection. Multiple reasons can appear together.

The model takes fixed, immutable provider records. It checks the supplied inventory including an unrelated storage entry after every request. It has no write operation, privilege check, real provider discovery or recovery journal. The failure cases exercise decisions on simulated inputs. They do not qualify a device or a policy.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/91#issuecomment-8308715260), Google Antigravity suggested the CPU and network group check and missing or custom member cases. I used Codex for implementation and verification. Original MIT test code. No upstream code imported.

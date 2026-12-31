# D04 · From Concord Explorer to a running task

[D04 assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8247334013) · [Shell #27](https://github.com/bsmokeee/ConcordNT/issues/27) · [Explorer handlers](../../d13/README.md) · [Taskbar](../taskbar/README.md)

## Question

At [688036d](https://github.com/bsmokeee/ConcordNT/tree/688036d8f4aef15bc5306b012b721a5d9f197961/tests/d04), GTK Explorer can install both reviewed samples. The Start and taskbar trial uses a separate installation from the Tk file list. Can a Start window that is already open discover the Explorer installations, launch the same installed copies and remove them without losing data?

I chose a direct test of the existing per-user catalog. A new copy of the application list could get out of sync. The [handoff](handoff.py) uses one D04 window and worker for the whole workflow. **Files** opens the existing D13 GTK test build at a fixed guest location. The shell hides while that build owns the test display. Returning to Start refreshes the same filtered list. The successful path needs no typed commands or manual profile selection.

## Checks and limits

| Step | Required evidence | Limits |
| --- | --- | --- |
| Start before installation | The native app is the sole entry. Searching for `orb` yields no selection or running task. | Synthetic home only |
| Files and Explorer | The unchanged [D13 driver](../../d13/drive.h) declines each installation, refuses a changed selection and checks that no profile exists at that point. It then tests the document and program routes, double-clicks the MSI and uses Open on the EXE. Both require an explicit choice with Cancel initially focused. | Only the MSI positive uses a double-click here. The [separate Tk check](../taskbar/workflow.py) double-clicks both. |
| Back in Start | The same `orb` query now finds Orbit. Both registrations match. Neither installation creates a running task. | The shell refreshes after Explorer exits. No background file monitoring or live refresh while Explorer is open. |
| Launch and close | Each installer is temporarily absent from Files, the provider build folder and the launcher build folder. Orbit's loose executable is also absent. Search must launch the installed copy. Require the cooperating window's visible task and normal close. Compare installed path, inode, SHA-256 and registration bytes before, during and after launch. Restore the original filenames before uninstall. | Trusted guest paths only. These comparisons cannot rule out concurrent replacement. Window state is sampled, with the [same limitations](../taskbar/README.md#how-the-button-gets-its-state) as the taskbar lab. |
| Uninstall | Each entry disappears. Confirm that the program and registration are gone from the archive, the stored note survives and the native entry remains. Compare Explorer policy, handlers, defaults and build pins to their original hashes. | Fixed benign MSI and EXE only. No other file associations or native package changes. |

## Reproduce in a disposable guest

1. Follow [D13 preparation](../../d13/README.md#reproduction) and [taskbar staging](../taskbar/README.md#reproduce) with the same pinned inputs. Use Ubuntu Base 26.04.1 amd64, Wine 11.0, one TCG CPU, 12 GiB RAM and an 8 GiB temporary home. No network device, host shares or hardware passthrough. Keep the provider, input files and registries private to this test. Add `concordnt.installed=1` to the D13, D04 and taskbar guest flags.
2. Stage LF copies of [run.sh](run.sh) and [handoff.py](handoff.py) under `/lab/tests/d04/installed/` read-only to the guest user. Run `timeout -k 10 860 /bin/bash /lab/tests/d04/installed/run.sh` as UID/GID 1208 with no supplementary groups or new privileges in the fresh lab. The runner builds the existing GTK test target, console and document fixtures, and both [instrumented samples](../taskbar/sample.c). The launcher and provider use distinct, byte-matched build inputs and the same account and profile store. No launcher code constructs a replacement registration.
3. Require all 15 D13 cases, exactly two install dispatches, both installed window checks, retained notes and choices, `D04 installed handoff passed` and guest exit zero. Check the source hashes, package records, signature and archive digest. The [trace](observed.txt) normalizes line endings and replaces the per-launch suffixes with `<launch-id>`. Discard the guest. Never run the automatic GTK driver against a personal session.

## Outcome and remaining work

All 15 Explorer cases passed. Exactly two installation requests reached the provider. The original Start window found both samples. Both opened and closed from the installed path with their setup files parked. Both notes and all recorded choices survived removal. I matched 32 staged source hashes and verified the guest inventories, signature and evidence archive.

Mesa reported missing DRI3 with Cairo rendering. The B01 console step reported an invalid or unset XDG_RUNTIME_DIR, also seen in the [console lab](../observed.txt). The [console launcher](../../../tools/launch-a05) starts with a minimal environment. The expected output still matched. This does not qualify graphics acceleration or the runtime directory of a desktop session.

I checked the [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88) workflow boundaries. W05.06 uses the native Explorer and Windows 10 interaction target. W03.02 and W03.03 use the Windows 11 Start and centered taskbar targets. The test uses English labels, default widget sizes, synthetic pointer input and keyboard events on a private 1280×800 Xvfb display. It does not establish cross-window focus under a real compositor, screen reader behavior, reference visual fidelity, global shortcuts or multi-user isolation. The taskbar's separate size checks cover only its own buttons. #27 remains open.

Original MIT work using existing repository fixtures, including the [D13 build instructions](../../d13/run.sh). No upstream code, proprietary UI or external assets imported. I used Codex, Google Antigravity for the before-and-after search check and GitHub Copilot for the installed-path check with setup absent.

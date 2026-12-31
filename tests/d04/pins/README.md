# D04 · Keep installed apps on the taskbar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8247598833) · [Shell #27](https://github.com/bsmokeee/ConcordNT/issues/27) · [Window and installer baseline](../taskbar/README.md)

At [db38b8e](https://github.com/bsmokeee/ConcordNT/tree/db38b8ebad96fd8fb5b896202bdb8a7440f33e68/tests/d04/taskbar) each sample's task disappeared on exit. I want a person to keep an installed app on the centered taskbar, reopen it after a shell restart, and remove the shortcut without uninstalling the app. The test must also refuse stale choices without changing another pin or the user's notes.

## Keyboard path

1. In the private installer lab, install Orbit and Sprout through the existing consent dialogs. In Start, search for an installed app. Choose **Pin to taskbar** and press Enter. The same button becomes **Unpin from taskbar**. The built-in Lab information entry has no installer record and gets no pin control.
2. Restart the shell in the same home. With the shell focused, use [Win+T](https://support.microsoft.com/en-us/windows/keyboard-shortcuts-in-windows-dcc61a57-8ff0-cffe-9796-cb9706c75eec) to reach the first task. Left and Right cycle the visible enabled tasks in display order. Enter on a pin selects that app through Start and opens it.
3. The selected shortcut leaves the bar during launch. Only the original [sample window acknowledgment](../taskbar/sample.c) makes the running task appear. Other installed shortcuts stay visible but disabled while the single worker is occupied. Use **Close** on the taskbar to return to the launching pin.
4. Unpin from Start to keep the installation. If you remove an app instead, Escape at confirmation keeps the shortcut. Confirmed removal drops the valid pin and retains the data through [B03](../../b03/README.md).

## Storage and checks

The [extension](pins.py) keeps a separate private preference for each of the two fixture identities, in catalog order. The fixed file names under the test home come from the reviewed package table. Each file contains exactly its ASCII identity. A central list would require rewriting the other app's choice on every edit. A stored path or command would also create a second source of launch instructions.

The shell checks the marker type, ownership, link count, length and content, and checks the installation again at activation. Missing records hide the shortcut. A malformed preference stays untouched. The original [catalog](../../d03/catalog.py) still validates runtime and installed bytes and uses the profile lock. A successful install also removes any valid orphaned pin. A preference cleanup failure after a successful application change is reported separately in the status text.

This assumes one cooperative shell, a private home and stable files between checks. Another process under the same UID can change a preference. The checks do not protect against concurrent replacement, and preference changes and package changes are separate operations. There is no transactional crash recovery, user-controlled ordering, external shortcut parser or general command handler.

## Reproduce

Use the [offline taskbar guest](../taskbar/README.md#reproduce) with the same Wine 11.0 and original sample sources, staged taskbar and D03 files, B03 helper and guest flags. Add `concordnt.pins=1` and stage this directory's LF Python and shell sources under `/lab/tests/d04/pins/` read-only to the guest user. No personal desktop, user files, network device, host shares or passthrough.

In a new Ubuntu Base 26.04.1 amd64 guest with the existing package, signature and isolation checks, run `timeout -k 10 860 /bin/bash /lab/tests/d04/pins/run.sh` as UID/GID 1208 without additional groups or privileges. The [runner](run.sh) invokes [the checks](check_pins.py) in two separate Python processes on the same private 1280×800 Xvfb display. Require the save and restore results, both real sample closes, refusal controls, uninstall results, final `D04 pin checks passed` and guest exit zero. Discard the guest. The [sanitized trace](observed.txt) replaces random launch IDs and normalizes line endings.

## Observations and limits

Both pins persisted into the second shell. A path-like value, a different package name, a symlink and a missing registration all stopped before Orbit's launch directory was created. Sprout stayed pinned. After restoring the fixtures, both keyboard launches produced one running task each and returned focus to the installed shortcut on close. Unpinning Sprout kept its registration and note. Declined removals kept the pins. Confirmed removals cleared them and retained both notes.

I verified 14 staged source hashes, both package inventories and audits, the Wine signature and the archive digest. The guest progress logger encountered two vanished process entries under `/proc` during sampling. The workflow and archive completed successfully. Process sampling supplies none of the taskbar assertions.

The comparison with [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88) covers Windows 11 Start and centered taskbar behavior in W03.02 and W03.03. The sample windows and management dialogs retain the Windows 10 target. This trial uses a direct Start action, English text labels and local synthetic keys. It checks focus, requested widths and centering at the default guest size. It does not establish reference visual parity, a global shortcut, context menus, other scales, assistive technology support, real compositor focus or usability. The [Explorer integration](../installed/README.md) is a separate trial. #27 stays open.

Original MIT work based on the existing taskbar fixture. I used Codex, Google Antigravity for keyboard traversal and focus, and GitHub Copilot for checking stale choices and peer retention. No third-party source or assets imported.

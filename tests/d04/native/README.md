# D04 · One application list for Linux and Windows samples

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8247806564) · [Shell #27](https://github.com/bsmokeee/ConcordNT/issues/27) · [Pinning baseline](../pins/README.md)

At [a4efd28](https://github.com/bsmokeee/ConcordNT/tree/a4efd28fc6b9e9fe3544485b071fbd214b1770f2/tests/d04/pins), the native Lab information window belongs to the shell. It has no installation, program entry on disk or reversible removal. I want to see a separately built Linux program and the two Windows samples share a searchable list, keyboard path, running tasks and uninstall controls.

## User path and boundaries

1. Open **Files** and double-click **Pebble.elf**. The dialog explains that installation copies a program into this account. Cancel has initial focus. Escape leaves the account unchanged. Only Install allows the copy. This is a single reviewed lab artifact. No generic ELF installer, system package changes or administrator access.
2. Search for **Pebble** in Start. The list also includes Orbit and Sprout. Choose **Pin to taskbar**, then use Win+T, Left and Enter to open Pebble from the last pin. The running button waits for a mapped window. Use the same button to hide and show the task. Close returns focus to the pin. The existing single worker serializes program launches.
3. In Start choose **Uninstall**. Confirm removal. The active program, registration and shortcut should go away. Reinstall from Files to recover the note, without automatically pinning the program. Check the two Windows registrations, executable hashes, notes and pins before and after the native workflow.

## Implementation

- I reused the [D03 desktop](../../d03/desktop.py), [D04 running tasks](../taskbar/desktop_bar.py) and [pin controls](../pins/pins.py). The default list still contains the two Windows packages. The [native extension](native.py) adds one fixed package and setup suffix in its own subclass. The package list supplies all program identities. A suffix only places a file in the review list.
- The installer measures a trusted private build and checks the selected bytes again after consent. It creates the copy exclusively, compares its digest, sets owner-only execute permission and writes a registration. The original catalog rechecks the record and payload. A separate native package manager would duplicate the launcher state. A general installer needs additional policy and recovery work.
- [B03](../../../tools/app-state) creates, restores and archives the private profile and holds its lock for execution. The native installer also takes the same nonblocking directory lock for changes to the executable and registration. Profile moves take their own locks. The Linux program runs directly from the user profile with a fixed argument list. It does not use Wine. The common directory structure includes an unused prefix.
- [Pebble](pebble.c) is an original GTK 4 application. It acknowledges the existing private task requests in its main loop. Readiness and restore require a mapped window with positive geometry. Hide requires an unmapped window. Closing asks GTK to close the window. The [channel limits](../taskbar/README.md#how-the-button-gets-its-state) still apply.

The guest, trusted build directory and one cooperative account are prerequisites. The workflow lacks isolation for untrusted programs and transactional crash recovery. A failed copy, record write or profile move can leave partial state. Separate lock acquisitions do not prevent other writers between phases. The check does not qualify concurrent input replacement, arbitrary desktop installation, or multi-user access.

## Reproduce

1. Start a fresh [D04 pinning lab](../pins/README.md#reproduce) with the same verified A04, B01, D09 and D13 inputs, all prior lab flags and `concordnt.native=1`. Use Ubuntu Base 26.04.1 amd64, Wine 11.0, one TCG CPU, 12 GiB of RAM, an 8 GiB temporary home, only loopback and no host display, input, shares or hardware passthrough. Stage the current D03, taskbar and pins sources together. Add this directory's LF C, Python and shell sources under `/lab/tests/d04/native/` read-only to the test user.
2. As UID/GID 1208 without supplementary groups or new privileges, run `timeout -k 10 860 /bin/bash /lab/tests/d04/native/run.sh`. The [runner](run.sh) uses the existing [GTK build inputs](../../../apps/explorer/build.sh) and original instrumented D03 fixtures. The first pinning process installs and pins Orbit and Sprout. [The mixed catalog process](check_native.py) runs next. The final process repeats the default pin restore, invalid input, launch and removal checks.
3. Require all three processes to pass, both package audits, signature, digest and staged source checks, final `D04 native checks passed` and guest exit zero. The [trace](observed.txt) normalizes line endings and replaces each random launch ID with `<launch-id>`. Discard the guest.

## Reference comparison and evidence

The three processes completed successfully. Declining and substituting the selected source each stopped before the native profile existed. With the loose ELF parked, the installed GTK program acknowledged a mapped window, hide and restore. A second B03 request refused the occupied profile and succeeded after close. The same shell opened and closed Sprout. Removing, restoring and removing Pebble again preserved its note and both Windows samples' notes, registrations, program digests and pins.

I matched 18 staged source hashes, both package inventories, the two empty audits, the Wine signature and the evidence archive digest. Mesa reported unavailable DRI3. The GTK test uses Cairo rendering. Hardware acceleration remains untested.

The [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88) targets use Windows 11 behavior for W03.02 Start and W03.03 taskbar. W05.06 setup and launched windows follow Windows 10. This uses the synthetic Files view and local keys on a private 1280×800 Xvfb display. The separate [Explorer integration](../installed/README.md) covers the Windows installers. The lab checks centering, requested widths and focus with English labels. It leaves native Explorer installation, Alt+Tab, concurrent programs, actual compositor behavior, scaling, assistive technology, visual fidelity and usability open under #27.

Original MIT work based on repository fixtures. I used Codex, Google Antigravity for checking visible keyboard focus across app types, and GitHub Copilot for checking retained data and peer state. No upstream source or third-party assets imported.

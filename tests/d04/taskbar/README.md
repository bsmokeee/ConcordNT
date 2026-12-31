# D04 · Installed apps on the taskbar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8246813568) · [Shell #27](https://github.com/bsmokeee/ConcordNT/issues/27) · [D03 installers](../../d03/README.md)

## From setup to removal

At [143d62f](https://github.com/bsmokeee/ConcordNT/tree/143d62f9335e2ac3d04c1413d6add00d2ac715bf/tests/d03), the installer lab already opens two real sample windows. Its automated check closes each immediately. Neither window has a running task button. I want to switch between a native window and an installed Windows sample, see which window is hidden, and get back to the same search result after closing it. A successful install or launch must never create a running button on its own.

1. In the guest's **Files** list, double-click **Orbit Setup.msi** or **Sprout Setup.exe**. Review the per-user scope. **Cancel** has focus first. Escape declines. Confirm to install.
2. Open **Start** and choose **Lab information**. This opens a Linux Tk window. In Start, type the first three letters of an installed app and press Enter. Look for **Opening**, then a running task. Installation, launch and removal share the original single worker. While it owns the operation the shell disables the launcher and management controls. The native task stays available.
3. With focus in the shell, use [Win+T](https://support.microsoft.com/en-us/windows/keyboard-shortcuts-in-windows-dcc61a57-8ff0-cffe-9796-cb9706c75eec) to reach the running tasks. Left and Right wrap between them. Enter hides or shows the chosen window. The visible buttons offer the same actions. Use **Close Orbit** or **Close Sprout** to request a normal window close. When the worker returns, check the search focus and selection. Close the native task to return to Start.
4. Choose **Uninstall** in the app list and inspect the data retention prompt. Escape must leave the app available. Confirmation must remove the program and registration, retaining the app note, the unrelated home file and the native entry.

## How the button gets its state

[Taskbar](desktop_bar.py) extends the existing [desktop](../../d03/desktop.py) and [catalog](../../d03/catalog.py). The original registration, payload, runtime, consent and [profile lock](../../b03/README.md) checks remain in the path. I chose cooperative window observations over system-wide window discovery or matching titles. The [instrumented build](sample.c) includes the original [D03 source](../../d03/fixture.c). It uses the original setup and product checks and a new argument only for launching the installed copy. These binaries differ from D03's.

- Each launch gets a new private directory under the disposable user's runtime directory. The sample accepts only a 16-digit lowercase hex suffix there. A [timer callback](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-settimer) runs through the window message loop. It checks only [that thread's windows](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-enumthreadwindows) and the sample class. Readiness requires the [visible style](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-iswindowvisible), a non-minimized window, positive client area and intersection with the guest screen. This cannot prove that pixels are unobscured.
- Empty files carry fixed requests and acknowledgments. The app acknowledges hide and restore after checking window state. A close request posts WM_CLOSE. The shell drops the button on worker completion. These are last observations from trusted cooperating fixtures. A stalled or independently changed window can make them stale. Fresh directory names separate launches but cannot authenticate another process under the same UID. No marker authorizes installation or arbitrary commands.
- The guest is the isolation boundary. There is no user file picker, host shortcut hook, screen capture, cross-user control or persistent desktop registration. Keep the inputs, paths and guest account private and stable. Do not run this channel on a personal desktop.

## Reproduce

1. Prepare the [D04 offline lab](../README.md#reproduce-inside-an-empty-lab) with matching A04, B01, D09 and D13 inputs. Use Ubuntu Base 26.04.1 amd64, one TCG CPU, 12 GiB of RAM, 8 GiB of temporary home storage, loopback only, no host share or device passthrough. Add `concordnt.taskbar=1` alongside both D04 and D13 kernel flags.
2. Stage LF copies of `catalog.py`, `desktop.py`, `check.py`, `fixture.c`, `orbit.wxs` and `run.sh` from D03 plus executable [app-state](../../../tools/app-state) under `/lab/d03/`. Stage this directory's Python, C and shell sources under `/lab/tests/d04/taskbar/`. Keep the staged inputs read-only to the test user.
3. Instead of the console trial, run `timeout -k 10 860 /bin/bash /lab/tests/d04/taskbar/run.sh` with UID/GID 1208, no supplementary groups, no new privileges and a fresh home. The [runner](run.sh) uses the verified Wine 11.0 archive, MinGW-w64, wixl and a private 1280×800 Xvfb display. The [workflow](workflow.py) reuses D03's synthetic Tk input helpers. Keep assertions enabled. Require the final `D04 taskbar checks passed`, successful guest exit, both package audits and source hash matches. The trace replaces each random suffix with `<launch-id>` and normalizes line endings. Discard the guest. Fresh suffixes and installer builds can vary.

## Reference check

I compared the [recorded observations](observed.txt) with [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88). The [reference targets](../../../prototypes/desktop/README.md#reference-sheet) are Windows 11 for Start and the centered taskbar, Windows 10 for everything opened from them. This is a behavior check. No reference machine, theme matching or pixel comparison was used.

| Surface | Guest observation | Still missing |
| --- | --- | --- |
| W05.06 setup and removal | Both installer declines left profiles absent. Confirmed installs produced registered copies. Confirmed removal kept both notes and the unrelated file. | Real Explorer activation, generic installers and native package management |
| W03.02 Start | Both searches opened installed copies. A missing installed file produced an error without a running task. | Pinned items, recents, independent Start while a Windows app is open |
| W03.03 taskbar | Both pairs fit and stayed centered. At 14 px and 21 px taskbar text, Orbit’s group measured 574 and 793 px, Sprout’s 591 and 824 px. Shell widths were 680 and 1020 px respectively. | Pinning, grouping, previews, badges, full DPI changes and long translations |
| W03.06 window switching | Both message loops acknowledged hide and restore. Each close returned to the matching result. | Global keys, concurrent Windows tasks, minimize semantics, native compositor focus, screen readers, contrast and user testing |

Tk focus and widget bounds here cannot establish physical keyboard behavior or visual parity. This is a separate fixture from [Run and search](../README.md) and [Explorer Home](../HOME.md). #27 remains open. All new sources are original MIT work. I used Codex, Google Antigravity for the taskbar key path and GitHub Copilot for checking real window readiness. No upstream code or third-party assets were imported.

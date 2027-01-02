# D04 · Installed desktop, Run and search

## Review the installed desktop

From a trusted checkout, run this one offline check with Python 3 from the repository root.

```sh
python3 -I -B tests/d04/commands/evidence/compare_bars.py --installed
```

Expect a single `PASS installed desktop` line and four rows. The [checker](commands/evidence/compare_bars.py) reads each current trace once. It uses the [checkout verifier](commands/evidence/verify_pair.py) for 49 staged files, two input lists, launch and removal records, game progress, simulated sound choices, unsaved note decisions, return to the focused editor, keyboard edits and guest exit. Then it compares 1280 × 720 with 1920 × 1080 at 100% and 150%, including the [long labels](commands/README.md#keep-long-taskbar-hints-on-screen) and [focus measurements](commands/README.md#keyboard-focus-at-the-clock-and-desktop-edge) from #204 and #205. The earlier label runs serve as comparison data. Only the four current traces must match the checkout.

The check reads recorded guest results without starting a desktop, installing packages or opening a network connection. A checkout mismatch can mean that a staged file changed. Check the named input against the revision that recorded the [current traces](commands/README.md#verify-orbit-msi-installation-and-removal) before relying on those results. Changed inputs need new guest evidence. For fresh runs use the [installed guest plan](#plan-fresh-installed-desktop-runs).

| What I want to review | Where to start |
| --- | --- |
| Following the keyboard path from Setup files through Pebble and back to an idle desktop | [Four guest sessions and the keys in order](commands/README.md#follow-the-private-keyboard-journey) |
| Trying a Windows-compatible setup and game in the same desktop | [Sprout Setup.exe to Start, Close and removal](commands/README.md#install-and-remove-sprout-with-the-same-pointer) |
| Reviewing Windows Installer registration and removal | [Orbit Setup.msi](commands/README.md#verify-orbit-msi-installation-and-removal) |
| Trying the installer, editor and removal with a pointer | [Double-click, cancel, confirm and close](commands/README.md#use-the-pointer-from-setup-through-removal) |
| Checking when the shell can exit | [Alt+F4 with and without a running app](commands/README.md#check-altf4-with-the-editor-running-and-after-removal) |
| Requesting removal while Pebble stays installed | [Shift+F10 and U](commands/README.md#request-removal-through-the-guest-menu) |
| Checking Cancel and the separate confirmations | [Install and Uninstall](commands/README.md#check-both-confirmation-prompts) |
| Moving from Setup files to the Install question and back after removal | [Check list navigation](commands/README.md#walk-the-setup-list-with-guest-keys) |
| Launching twice from the same filter | [Open and reopen Pebble](commands/README.md#open-and-reopen-the-selected-result) |
| Correcting a search without leaving Start | [Recover a missing result](commands/README.md#correct-a-missing-start-result) |
| Checking Tab and Space on each return to the taskbar | [Follow both keys](commands/README.md#follow-taskbar-keys-through-the-guest-display) |
| Returning to the editor after Escape and to the filter after Discard | [Keep or discard a typed note](commands/README.md#keep-or-discard-a-typed-note) |
| Installation from Explorer, consent, closing and removal | [Explorer and installed tasks](installed/README.md) and [setup and removal records](commands/README.md#check-setup-and-removal-in-order) |
| Opening an installed app from Start, Run or desktop search | [Three routes](commands/README.md#three-routes) |
| Choosing a recent app or changing contrast in Start | [Recent apps](commands/README.md#choose-a-recent-app-in-start) and [contrast button](commands/README.md#find-the-contrast-button-from-either-list) |
| Checking what stays visible when the editor opens | [Start, the editor and the ready notification](commands/README.md#what-the-editor-covers-in-start) |
| Switching between a Windows app and a native editor without losing edits | [Unsaved note](commands/README.md#return-to-an-unsaved-note) and [keyboard switcher](commands/README.md#keyboard-window-switcher) |
| Recovering from a failed launch while editing, then switching between apps | [Return to the draft](commands/README.md#review-the-interrupted-edit) |
| Switching from an unsaved note into a Win32 puzzle and back | [Rain Garden walkthrough](commands/README.md#play-rain-garden-and-return-to-the-draft) |
| Typing and deleting a character after keeping an unsaved note | [Return to keyboard editing](commands/README.md#type-after-returning-to-the-note) |
| Resuming input immediately after Escape or Keep editing | [Return to the same editor](commands/README.md#keep-editing-without-a-second-switch) |
| Choosing a simulated sound output while a note is open | [Output and volume](commands/README.md#change-a-simulated-output-while-editing), [mute for each output](commands/README.md#mute-one-output-and-keep-its-volume) and [volume while muted](commands/README.md#check-mute-at-the-volume-slider) |
| Cancelling Close on an unsaved note and returning to the editor | [Keep editing and Discard](commands/README.md#keep-editing-after-a-taskbar-close) and [keyboard choices](commands/README.md#keyboard-choices-for-an-unsaved-note) |
| Pinning, taskbar shortcuts and returning to the right window | [Pins](commands/README.md#returning-to-the-right-pin) and [numbered shortcuts](commands/README.md#numbered-taskbar-shortcuts) |
| Keyboard access to Sound, the clock, Notifications and Show desktop | [Sound flyout](commands/README.md#open-sound-from-the-taskbar) and [focus walkthrough](commands/README.md#keyboard-focus-at-the-clock-and-desktop-edge) |
| Inspecting simulated status without changing devices | [Network, power and removable devices](commands/README.md#inspect-network-power-and-removable-devices) |
| Seeing keyboard focus against the button and taskbar | [Focus ring measurements](commands/README.md#focus-contrast-inside-and-outside-the-ring) |

These studies use original MIT fixtures. The command checks consistency of the recorded paired workflow. It cannot authenticate the original recordings, reproduce every linked study or establish Windows parity, hardware behavior, accessibility for real users or production readiness. [#27 remains open](https://github.com/bsmokeee/ConcordNT/issues/27).

## Compare the installed fixture builds

The [installed check](#review-the-installed-desktop) follows the [guest script](commands/run.sh). It checks the shell input hashes, the `wine-11.0` version line and then the Home and Explorer inputs. Before the desktop checks begin, the guest records six build outputs and an Orbit file table row.

| Recorded output | What the four displays must agree on |
| --- | --- |
| `open-home`, `concord-explorer`, `Pebble.elf`, `Orbit.exe` and `Sprout Setup.exe` | Each output must have the same recorded SHA-256 across runs. |
| Orbit file table | The row identifies `Orbit.exe` and the same positive payload size in each run. |
| `Orbit Setup.msi` | Each run needs a digest in the right position. The package digests differed across all four #234 runs even though the recorded payload digests matched. |

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8291611757) I used Codex and the four unchanged [Recent apps recordings](commands/README.md#choose-a-recent-app-in-start). The earlier checker accepted 160 altered sets in memory, including omitted version lines, duplicated file table rows and a changed payload reference on one display. The revised checker refused all 160 and accepted a different well-formed MSI digest on each display. Matching references cannot authenticate the archives or establish reproducible builds.

## Check the four guest records

The installed check expects the same study title and offline Ubuntu Base 26.04.1 amd64 guest recipe at both resolutions and both scales. The QEMU, root image, kernel and two input list digests must match across runs. Each display must have a **distinct evidence archive digest**. One repeated digest means the records cannot show four separate captures.

The [individual check](commands/evidence/verify_pair.py) also checks the header order, package counts, audit statement and unprivileged guest account. If it fails, compare the recording with the original run. Keep private archives out of the repository. Changing a label to make a check pass would lose the record of the mismatch.

For [this review](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8289367609) I matched the four [Start action](commands/README.md#use-the-action-button-in-start) archive references against the local archives. I used Codex to check 130 altered sets in memory, including a duplicate digest for each of the six possible display pairs. The earlier checker accepted all 130. The revised checker refused all 130. The public check reads only the recorded references. It cannot authenticate a recording, confirm its private archive contents or repeat the package audits.

## Where the installed workflow still stops

[Desktop task #27](https://github.com/bsmokeee/ConcordNT/issues/27) · [Design brief #83](https://github.com/bsmokeee/ConcordNT/issues/83) · [Coverage #88](https://github.com/bsmokeee/ConcordNT/issues/88) · [Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8287293049)

I reviewed the [four installed runs](commands/README.md#open-setup-files-and-start-results-with-the-keyboard) with Codex. They use a private Linux guest, synthetic input and original MIT samples. The drivers supply the initial edit, application events and focus transfers. Sound outputs and notifications are simulated.

| Try this | What I observed or corrected | Still missing |
| --- | --- | --- |
| Double-click an installer, cancel, then reopen it by keyboard | Cancelling Pebble once left no focus. The shell now [returns to the list](commands/README.md#keyboard-choices-in-setup-and-removal) if focus is still missing and the shell is free. Sprout, Pebble and Orbit each require a new choice on reopening. | The setup list contains guest samples. Test the same path from the native file manager with physical input. |
| Keep an unsaved note open and launch Sprout | With the app profile locked, [Run explains the failure](commands/README.md#review-the-interrupted-edit). Win+T leads back to the note. The failed launch leaves no new task or history entry. | Other installer and runtime failures need their own recovery checks. |
| Play Rain Garden, change sound and silence notifications | The [game resumes at move 2](commands/README.md#play-rain-garden-and-return-to-the-draft) after the interruption. The two output settings survive the switch back to Pebble. | Test actual audio routing and notification delivery. The guest measures no gaming performance. |
| Return to the note, cancel Close and keep typing | Both Escape and Keep editing [return to line 2, character offset 10](commands/README.md#keep-editing-without-a-second-switch). Typing, Backspace and retyping move the caret to 11, 10 and 11. | Verify focus under a compositor with a physical keyboard and a screen reader. |
| Open another app while Orbit and Pebble are running | The [third request is refused](commands/README.md#installed-msi-in-the-two-task-desktop). Win+T can return to Orbit once Pebble exits. | This fixture exercises at most two simultaneous tasks. |
| Use Win+I or Ctrl+Shift+Esc | Both [report an unavailable tool](commands/README.md#settings-and-task-manager-shortcuts) and preserve the current input. | Win+I needs the classic [Control Panel #41](https://github.com/bsmokeee/ConcordNT/issues/41). Task Manager also needs a working destination. |
| Remove each app | A cancelled removal leaves registration intact. A fresh choice completes the [three removals in order](commands/README.md#check-setup-and-removal-in-order). | Coverage is limited to the supplied EXE, native and MSI fixtures. |

The tightest layout was **1280 × 720 at 150%**. The installed check reported 2 px spare. With wrapping disabled the German Search hint started 189 px off the left edge. [Wrapping](commands/README.md#keep-long-taskbar-hints-on-screen) moved it to 129 px inside the screen. These measurements cover shell scaling. High contrast, reduced motion and child app scaling still need separate checks.

For visual acceptance, compare the same steps at matching resolution, scale, theme, language and input mode. Record the reference build and edition. Use Windows 11 for Start and the taskbar, Windows 10 for the rest of the shell, including flyouts. The guest runs alone cannot establish a visual match.

## Plan fresh installed desktop runs

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8278976299) · [Runner](commands/run.sh) · [Walkthrough](commands/README.md#keep-editing-without-a-second-switch)

From the repository root, print the current file mapping and all four sets of guest options.

```sh
python3 -I -B tests/d04/commands/evidence/verify_pair.py --plan
```

The JSON describes this checkout. The command only reads files. Use the [installed desktop check](#review-the-installed-desktop) above to compare recorded evidence.

1. Prepare the [disposable native lab](native/README.md#reproduce) with verified Ubuntu Base 26.04.1 amd64, Wine 11.0 and the pinned [D09](../d09/inputs.tsv) and [D13](../d13/inputs.tsv) dependencies, including libXtst. Compare the two `input_lists` hashes. Use one TCG CPU, 12 GiB of RAM, an 8 GiB temporary home, only loopback and no host display, input, shares or device passthrough.
2. Stage the checkout files at the listed guest destinations as root, with the indicated modes. Preserve LF and the PNG bytes. The `traced` entries are the 49 files hashed by the guest. The six `support` entries include the executable dispatcher copy, launcher and four additional D13 files. Check those bytes separately when assembling the image. The plan omits the base system, package archives, boot harness and tools supplied by the lab.
3. Use a fresh boot of the same image for each `cases` entry. Append only that entry’s `flags` to the lab’s base kernel command line, replacing any earlier `concordnt.*` options. Each case includes Rain Garden, paired Home, the Start emblem and the note. Compact selects 1280 × 720 and wide selects 1920 × 1080. Only the two 150% cases include `concordnt.pair-scale=1`.
4. Inside each guest run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` once as UID and GID 1208 without supplementary groups or new privileges. Use the runner’s private Xvfb sessions. Require the geometry and scale for that case, all 49 trace hashes, both package audits, Wine signature and archive checks, the idle keyboard exercise, the original eleven successful launches, one expected launch refusal and three removals. Then require a [separate Pebble restore, launch, close and removal](commands/README.md#close-the-editor-before-exiting-the-desktop) in the same guest. Require a second restore, launch and removal in the [pointer session](commands/README.md#use-the-pointer-from-setup-through-removal) after the keyboard session retires. Then require the [Sprout setup and window checks](commands/README.md#install-and-remove-sprout-with-the-same-pointer) in that same pointer session. Finish with [Orbit MSI registration and removal](commands/README.md#verify-orbit-msi-installation-and-removal). Normalize all 17 taskbar launch identifiers to `<launch-id>` for the public record. Require `D04 installed pair passed` and guest exit zero. Retain the evidence and discard the guest.

I used Codex and existing MIT fixtures. I compared the plan with the archived [#213](https://github.com/bsmokeee/ConcordNT/pull/213) image and four boot records. The plan cannot authenticate a lab or prove that a new run passed.

## Earlier console study

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8245834847) · [Shell scope](https://github.com/bsmokeee/ConcordNT/issues/27) · [Reference study](../../prototypes/desktop/README.md)

## Before the run

I checked #21, #23 and the [Explorer launch contract](../d13/README.md). The study’s utility names start simulated dialogs. The existing [D13 provider](../d13/dispatch.py) can actually run both original console programs. I chose that provider for the first shell handoff. The shell should never evaluate a typed command or filename as code. Keep [Win+E](../d12/README.md#contracts-with-the-shell-and-application-launcher), normal desktop registration and the applets separate. This experiment chooses no production toolkit.

- In a disposable offline guest, use Windows 10-style Run and desktop search to reach both the original A05 ELF and Windows PE. Check the actual provider, arguments, child results and restored focus.
- Check Browse, quoted paths with spaces, a limited profile alias, recent choices, cancellation, errors without losing the input, edited files, overlapping actions and unavailable destinations. Require zero dispatch on a cancelled prompt. Preserve registration and settings.
- Check keyboard traversal and geometry at 100% and 150%. Compare against #83 and #88 W03.04–05. Keep limitations and untested accessibility explicit. Nothing on the host desktop, no external files or connections.

## Handoff

- **Run.** In the active desktop-search window use the Run button or the local Win+R binding. Type a display name, basename or exact file path into **Open**. The editable [combo box](https://docs.python.org/3.14/library/tkinter.ttk.html#combobox) holds up to eight distinct successful Run entries for this window only. Browse lists just the two registered files. Open returns a quoted absolute path for editing. Cancelling Browse keeps the text. Escape returns to the invoking control.
- **Search.** Type part of a name, press Down, then Enter on the selected result. An exact entry in the search field also works. Selecting a program in either surface displays its identity and filename with Cancel focused. Only Open in that prompt can request a launch. A failure preserves the text for correction.
- **Resolution.** [One catalog](shell.py) selects the two single-handler console routes from D13. For example, `Linux console` and `"%USERPROFILE%\Files\Console with spaces.elf"` resolve to the same identity. The synthetic profile spelling and the corresponding Z-drive spelling are fixed aliases. There is no environment lookup. POSIX paths are exact. The two titles, basenames and Windows spellings accept ASCII case changes. Only a single balanced outer quote pair is recognized. Arguments and arbitrary programs have no route.
- **Dispatch.** The shell derives a fixed provider path, verb, desktop ID and canonical source path from that identity. It passes a [sequence of arguments](https://docs.python.org/3.14/library/subprocess.html#popen-constructor) without shell expansion. It holds the dialog until the child exits. D13 verifies the selected file and the trusted build inputs. It runs the matching trusted copy, checks native stdout or uses the existing [PE launcher](../../tools/launch-a05) with [profile locking](../b03/README.md), and checks PE stdout. Refusal adds no history. This is a cooperative single-user lab with stable parents and trusted provisioning. A changed source check does not prove secure concurrent access or isolation.

## Reproduce inside an empty lab

1. Follow [D13 preparation steps 1–3](../d13/README.md#reproduction) with the same pinned A04, B01, D09 and D13 inputs, including the executable guest-only provider. Use a new private Ubuntu Base 26.04.1 amd64 guest, one TCG CPU, 12 GiB RAM, an 8 GiB temporary home and no network device, host shares, hardware, audio, input or display passthrough. Append both `concordnt.d13=1` and `concordnt.d04=1` to the guest command line. The guest is verification infrastructure only.
2. Add the LF [runner](run.sh), [window](shell.py) and [checks](check.py) under `/lab/tests/d04/` read-only to the test user. With D13's fresh environment, no supplementary groups, no new privileges, UID and GID 1208 and home `/home/a04`, run `timeout -k 10 860 /bin/bash /lab/tests/d04/run.sh`. Keep assertions enabled. The D03 catalog requires both setup fixtures. They are built without installing either app. Only the two console routes are offered.
3. Require `D04 checks passed`, exit zero, matching fixture hashes and the expected provider records. Check the guest package audit and Wine signature as in D13. Use only synthetic inputs. Discard the guest including its private profile after each run.

## Reference and scope

[Windows keyboard conventions](https://support.microsoft.com/en-us/windows/keyboard-shortcuts-in-windows-dcc61a57-8ff0-cffe-9796-cb9706c75eec) and the [D18 targets](../../prototypes/desktop/README.md) inform the Windows 10 Run and standalone search controls. Start and the centered taskbar are separate Windows 11 surfaces. No host shortcuts, global shell, file picker service or installed desktop session. The private Xvfb display has no physical keyboard or window manager.

The shell uses original MIT source and existing Tk widgets with the guest's DejaVu Sans request. No proprietary artwork, fonts, branding files or re-created logo. The [approved branding handoff](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8236087940) remains separate. I used Codex for implementation, Google Antigravity for a keyboard walkthrough and GitHub Copilot for the shared-catalog check.

## Observations

The [guest record](observed.txt) covers a single offline display at 1280×720. These are synthetic keyboard and control events on real widgets. The scale factors apply to the lab's fonts and layout. They do not change the display server's DPI.

| Route | Observed | Remaining gap |
| --- | --- | --- |
| Win+R and Browse | Run measured 394×158 at 100% and 601×223 at 150%. Tab moved from Open through OK, Cancel and Browse. Reverse Tab from Browse returned to Cancel. The selected controls fit. Escape in Browse returned to Browse and Escape in Run restored search and its draft | The first attempt lost focus on Browse dismissal. I added explicit focus return within the private display and reran the check. The window manager, native picker, icon, pointer travel and full reference measurements remain open |
| Run and desktop search | Both routes ran both programs at 150%. The two native results and two PE results matched the expected stdout. Local Win+S returned focus from the result list to the search field at both scales. Search measured 382×224 and 613×313. Each successful run restored search focus. Search left the two recent Run choices intact | Local shortcuts only. No claim for global Win+S, Start, the taskbar or full Windows path and environment semantics |
| Failure handling | Ten target spellings resolved and seventeen other inputs refused. The same unavailable utility errors preserved typed text and correction focus on both surfaces. Cancel dispatched nothing. Substituting the selected ELF after the prompt triggered the provider's file-change refusal. Restoring the bytes and confirming again succeeded. Five requests total, four successful. Registration pins and both originals matched at exit | The same-file checks require trusted input provisioning. Direct applet and file manager launch, hostile concurrent changes, shared-session privacy and hard service timeouts remain open |

Both PE requests printed an `XDG_RUNTIME_DIR` diagnostic. The existing B01 launcher starts with a restricted environment that omits that variable. Both console runs exited successfully. I retained the diagnostic and made no change to launcher policy. The console evidence cannot qualify a graphical runtime session.

This earlier console study did not cover installation, switching between running applications or removal. The [installed desktop review](#review-the-installed-desktop) links the later guest results and their limits.

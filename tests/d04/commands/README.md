# D04 · Run and search for installed apps

Start with the [private keyboard journey](#follow-the-private-keyboard-journey) for setup through exit, [keeping the unsaved note](#keep-editing-after-a-taskbar-close) for edits, [taskbar focus](#keyboard-focus-at-the-clock-and-desktop-edge) for contrast and [long hints](#keep-long-taskbar-hints-on-screen) for layout.

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8248012661) · [Shell #27](https://github.com/bsmokeee/ConcordNT/issues/27) · [Mixed catalog](../native/README.md)

At [344713f](https://github.com/bsmokeee/ConcordNT/tree/344713f5c46fa336b2ea0aefa15f113368f2ef6c/tests/d04) the Run dialog resolves two console programs. The installed apps live in a separate Start list. I want the same installed copy of a Linux and a Windows sample to open from each of Start, desktop search and Run. A closed app should return to its Start result. A removed app should stay unavailable through history.

## Three routes

| From the private shell | Keyboard path | What to check |
| --- | --- | --- |
| Start | Open Start, type the first three letters and press Enter | One matching installed task |
| Desktop search | Win+S, type the first three letters, Down, Enter | The review dialog must name the chosen app and focus Cancel. Accept to use the same installed copy. |
| Run | Win+R, type `sPrOuT.ExE` or choose Pebble in Browse, Enter | Case-insensitive ASCII alias or quoted Browse selection, same review and launch, then one history item after readiness |

**Search apps** and **Run** also have visible buttons. Escape returns from the review to the command for correction and from direct Run to the previous control. The shortcuts operate inside this lab window. They do not register global key bindings.

## Handoff

I reused the [existing dialogs](../shell.py) through their program list and resolver. Their defaults still describe the [console lab](../README.md). The [installed extension](commands.py) supplies a list of registered identities at panel opening. The base installed panel accepts exact ASCII app names and installed basenames, ignoring case and allowing a single pair of surrounding quotes. The paired Home panel also accepts [two fixed Local AppData aliases](#local-appdata-in-run-and-search). Browse returns a quoted basename. The panel keeps the internal installation path out of the command field and confirmation. A command line, installer, unmatched quote or arbitrary path has no route. Neither the text box nor the history supplies process arguments.

Review and acceptance both recheck the catalog. Approval selects one matching Start row and uses its existing launcher, profile lock and cooperative readiness check. The search and Run buttons disable while the single worker is occupied. Successful Run values stay in memory for up to eight distinct choices, most recent first. A stale value can remain in the list after uninstall. It must pass the current resolver before it can run.

This assumes a stable, trusted guest directory and serialized use by one account. A sampled identity cannot establish continuity against concurrent replacement. The panel and ready signals belong to the private fixtures. A stored shortcut, command or reply grants no system privilege.

## Reproduce

1. Prepare the [native lab](../native/README.md#reproduce) with the current D03, D04 taskbar, pin and native sources, D13 dispatcher, verified Ubuntu Base 26.04.1 amd64, D09 headers and Wine 11.0. Add `concordnt.commands=1` to the other lab flags. Stage the LF shell at `/lab/tests/d04/shell.py` and this directory's Python and shell sources under `/lab/tests/d04/commands/` read-only to the test user. No host shares, hardware passthrough, network device or personal desktop.
2. As UID and GID 1208 with no supplementary groups or new privileges run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` in the new guest. The [runner](run.sh) uses one private Xvfb display and [synthetic widget input](check_commands.py). Require six successful launches with distinct task directories, both uninstalls, both history refusals, `D04 commands checks passed` and exit zero. Check the package audits, source hashes, signature and archive digest. Discard the guest.
3. The [original trace](observed.txt) at [#140](https://github.com/bsmokeee/ConcordNT/pull/140) normalizes line endings and replaces each random directory suffix with `<launch-id>`. The new comparison below uses the same conventions.

## Original findings at #140

The initial guest run reached all three Sprout windows and the first Pebble window. The task count assertion then failed. It counted all hyphenated entries under the shared runtime directory, so unrelated entries could affect the result. The exact extra entries were not logged. The child timed out after the assertion. I limited this check to task directories under each package's prefix and changed the installed Browse display to use the program basename.

The fresh run opened and closed Sprout and Pebble once through each route. Each produced one new task directory and the same installed inode and digest for that route. Both search and Run initially focused Cancel. An extra argument, a declined prompt and a changed Pebble target at confirmation produced no launch. History stayed empty through those checks. After uninstall, selecting either history entry refused before a new task was created. The console resolver still accepted its native alias.

I matched 23 staged source hashes and verified the package inventories, audits, Wine signature and guest evidence digest. Mesa reported missing DRI3 during GTK startup. The guest used Cairo. No hardware acceleration result follows.

I compared the interactions to [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88). Start and the centered taskbar follow the Windows 11 targets. Run, review and standalone search follow Windows 10 W03.04–05. This is an opt-in installed-app catalog. The console and Explorer Home trials remain separate. The test uses English text and default sizing at 1280×800. It does not establish integration with a real compositor, physical keyboard behavior, global shortcuts, visual fidelity, full Run parsing, screen reader support or scaling. #27 remains open.

Original MIT work with existing repository fixtures. I used Codex, Google Antigravity for checking the three keyboard paths and GitHub Copilot for checking retired history entries. No external source or assets imported.

## Installed desktop at two text sizes

[Follow-up assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8248613277) · [Layout and keyboard checks](check_scale.py)

The [original installed panels](https://github.com/bsmokeee/ConcordNT/blob/cc3ccb9c0ab4f59f3dca9e0b3b6426d9dc5e8d1d/tests/d04/commands/commands.py) always passed scale 1 to Search and Run. The [standalone console check](../check.py) exercised two scales without any installed taskbar pins. In this opt-in mode the installed desktop fills the private display and shares the selected scale with its command panels. Text uses 13 or 20 pixels for the normal face, rounded from a 13-pixel base. Heading, button padding and command-panel measurements scale with it. The applications, X server DPI and some inherited margins remain unchanged.

Repeat the guest recipe above with `concordnt.command-scale=1` added to the command line. Use the same runner. Start with a fresh home. It installs Sprout and Pebble once using the same consent flow, pins them and starts a new shell for each combination. The two Xvfb displays run in sequence on the same private display number. The final 1280×800 session uses those installations for the six launches, refusal cases and removals.

- Check each listed row and the selected action buttons against the display and their parent widgets. Require both pins in the centered taskbar. Compare the width of “Sprout” and of the taskbar group between the two settings.
- From the focused entry use Win+T and Left/Right to wrap between the two pins. Use Win+S, supply the partial search “Peb”, press Win+R, supply “Sprout” and use Alt+B. Escape must return to Browse with the Run text intact. A second Escape must restore Search with its query. Select the result by keyboard, verify initial Cancel focus and dismiss back to the original pin without launching.

The first guest passed both 1280×720 checks, then the next Xvfb failed to start. The runner now waits up to 100 intervals of 0.1 seconds for the previous private display socket and lock to disappear. It never deletes a lock. I exposed server diagnostics and repeated the experiment from a fresh guest. The first failure's precise cause remains unconfirmed.

[Recorded checks](scaled.txt) in the fresh guest passed at both resolutions. “Sprout” measured 42 pixels at 100% and 64 at 150%. The centered group used 456 and 700 pixels respectively. Both applications passed the later Start, Search and Run checks and removal. I matched all 24 source digests and verified the guest package inventories, audits, signature and archive digest. Mesa again reported unavailable DRI3.

This checks a subset of W03.02–05. The layout run uses Tk widget bounds and requested sizes, list row rectangles and logical focus. It does not measure rendered focus rings, occlusion by other windows, long translations, high contrast, assistive technology or reference fidelity. It checks the launches at the original default size only. The seat-based [switching check](../switch/README.md) is separate. I used Codex, Google Antigravity for nested keyboard cancellation and GitHub Copilot for ancestor clipping checks. No upstream code imported.

## Two installed windows at once

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8248868638) · [Pair desktop](tasks.py) · [Guest driver](check_pair.py)

At [#142](https://github.com/bsmokeee/ConcordNT/pull/142) one worker holds the shell busy until the installed program exits. That made the second installed program unavailable. The [D01 switch comparison](../switch/README.md) used different, uninstalled clients. This opt-in experiment keeps the original installation and consent flow and lets Sprout and Pebble run together.

Use the same fresh guest recipe above with `concordnt.pair=1` instead of the scale flag. The pair runner uses its own 1280×800 session on private display 77. The original check ran Sprout and Pebble. The current driver also [installs Orbit](#installed-msi-in-the-two-task-desktop). Without this flag the serial path remains available.

| Interaction | What the driver checks |
| --- | --- |
| Install both samples, search Start and press Enter on each | Wait for readiness in each app's own channel. Both profile directories must reject an independent nonblocking exclusive lock. |
| Repeat Enter at launch and again while running | Keep the same task identity and launch directory. Keep Files and removal disabled. Refuse removal and shell exit while tasks live. |
| With focus in Start search, use Win+T, Enter twice, Right and Enter twice | Hide and restore one at a time. Wait for the program's own window-loop reply for each transition. Check the other task stays in its shown state with an empty channel. |
| Close the first task | Wait for its worker to return and its lock to release. Require search focus, Win+T and a hide/restore cycle on the surviving locked task. |
| Close the survivor and repeat in reverse order | Require the old Sprout close request to leave the new task and both channels untouched. Remove both registrations only after both programs exit. |

The shell reserves a package before launching and makes a shallow catalog copy for each worker. The immutable request ticket belongs to that copy. The shared measurements stay read-only during the pair. Two worker slots allow both original B03 launch paths to hold their separate locks. The Tk event loop owns the task map, control state and per-launch acknowledgments. A second launch of a live package is refused. A retired task cannot address a later launch merely by sharing its package name.

The first attempt stopped after installation because the shared channel checker lacked the current desktop. I bound it to the same shell as the driver. In the next guest the Sprout-first order passed. After restoring Pebble in the reverse order the shell had no keyboard focus for Right. Both workers then timed out. I added a return to the requesting task button on acknowledgment when it originally held focus, no shell dialog intervenes and no other shell widget has focus. This explicitly restores focus on an isolated Xvfb display without a window manager. The driver now checks focus after each toggle and requests cooperative closure on failure.

The [fresh guest](paired.txt) passed both orders. Each survivor handled another hide and restore after its peer closed. I checked four distinct launch IDs, both removals, 26 source hashes, the archive digest, the Wine signature and both package inventories and audits. DRI3 remained unavailable. The guest used Cairo.

For [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88) this exercises part of W03.03, the Windows 11-style centered taskbar target. It checks local keyboard traversal in the shell and client acknowledgments. It does not measure foreground typing into either app, compositor focus, app authentication, global shortcuts, physical input, crash recovery or visual parity. Both programs are trusted. A peer in the same account could interfere with the channel files. The Run and search checks above remain separate. I used Codex, Google Antigravity for keyboard return to the survivor and GitHub Copilot for separate claims and acknowledgment handling. No external code or assets imported.

## Returning to the right pin

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8249266858) · [Concurrent desktop](tasks.py) · [Guest checks](check_pair.py)

The [first pair test](https://github.com/bsmokeee/ConcordNT/pull/143) launched both applications from Start. It discarded the pin that started a program and focused Start search on exit. A Run panel opened from a task could also retain the button after that task closed. I now keep the launch origin on each task. A pin launch returns to its registered pin when available. If the task exits while its command panel is open, the panel keeps focus and gets a live return target for Escape.

Run the same isolated `concordnt.pair=1` recipe above with current sources. Keep the original four launches and add these four in the same guest before removal.

| First launch | Second launch | Expected return |
| --- | --- | --- |
| Pin Sprout, refresh the pins and use Win+T and Enter | Win+R with Pebble's quoted installed basename | Close Sprout. The pin replaces its running button and receives focus. Right reaches Pebble. |
| Pin Pebble, refresh the pins and use Win+T and Enter | Win+S and a partial Sprout search | Open Run from the Pebble task button. Request a cooperative Pebble exit through the fixture channel while Run is open. Keep focus in Run until Escape returns to the restored pin. Right reaches Sprout. |

In each case the driver first tries to reopen the pinned application from Run using uppercase text. That attempt must leave the existing task, launch directories and history intact. The driver snapshots history on the first synchronous task check, before reading the ready marker. Only the successful Run adds an entry. Both profiles must be locked during overlap. The survivor must hide and restore before closing, then release its lock and return to Start search.

The first trial restored the Sprout pin but failed the Pebble return after Escape. I had replaced only the command panel’s reference to the retiring button. Direct Win+R can also keep that button as the nested Run dialog’s return target. I now redirect that inner reference to its own search entry. In the [fresh run](routes.txt) the same button was recorded in both places. The driver confirmed the button had been destroyed, the Run entry still held focus and Escape reached the restored Pebble pin. All eight launches and both removals passed. I verified the 26 staged source hashes, package inventories, audits, Wine signature and archive digest. As before, Mesa reported unavailable DRI3.

These W03.02–05 checks cover synthetic Tk events and trusted peers on Xvfb. They leave physical input, foreground app typing, reference fidelity, assistive technology and hostile channel behavior open. The driver requests the second pin owner's exit through the existing guest channel. Spontaneous process exits remain untested. I used Codex, Google Antigravity for keyboard continuity and GitHub Copilot for history controls. No upstream code imported.

## Return to an unsaved note

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8249580292) · [Editor scenario in #83](https://github.com/bsmokeee/ConcordNT/issues/83)

Add `concordnt.note=1` alongside `concordnt.pair=1` in the private guest recipe above. The extra flag requires pair mode and compiles [Pebble](../native/pebble.c) with an editable GTK text view. Without it the sample still uses the original label. The [driver](check_pair.py) keeps the eight launches, independent locks, both pins, Run history checks, retirement under a dialog and both removals.

1. In the Pebble-first overlap, request a fixed three-line edit through the private channel. Check the complete text, unsaved status and unselected insertion point on line two. The [GTK offset](https://docs.gtk.org/gtk4/method.TextIter.get_line_offset.html) counts characters. The accented character before the caret makes the byte offset different.
2. Hide Pebble through Win+T and Enter. Wait for the unmapped acknowledgment. Launch Sprout and check both profiles remain locked while the draft stays hidden. Use the taskbar again to restore Pebble.
3. Require the original buffer by identity, no [content change](https://docs.gtk.org/gtk4/signal.TextBuffer.changed.html) during the switch and the same text, flag and caret. [Insert](https://docs.gtk.org/gtk4/method.TextBuffer.insert_at_cursor.html) an exclamation point at the current caret without positioning it again. Require the changed signal, exact new text and an offset change from 10 to 11. Keep Sprout running.
4. Check the next two Pebble launches start with empty, unmodified buffers. No note file is created. Only request and acknowledgment names cross the task channel. The trace omits the text.

These are synthetic taskbar keys on Xvfb and in-process GTK edits. They leave physical typing, input methods, compositor focus, game switching, audio and notification behavior, assistive technology and visual fidelity open. At this earlier revision, closing the sample discarded its synthetic edit. The [later close dialog](#keep-editing-after-a-taskbar-close) adds a choice to continue editing. There is still no file save or crash recovery. I used Codex, Google Antigravity for the line and caret check and GitHub Copilot for the fresh-process control. Original MIT work with no upstream source imported.

The [recorded run](notes.txt) passed. All four GTK launches started blank. The second logged edited, hidden, visible and continued in that order. All eight launches and both removals succeeded. I verified 26 staged hashes, both package inventories and audits, the Wine signature and archive digest. DRI3 remained unavailable under Cairo.

## Return after a failed launch

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8249762849) · [Failure scenario in #83](https://github.com/bsmokeee/ConcordNT/issues/83)

I extended the same pair and note recipe. The [shell](tasks.py) names an app that exits before the desktop confirms readiness, suggests checking the profile and offers Win+T when a peer can be controlled. It does not infer the exact cause from a generic worker failure. It removes only its own empty request directory after the worker returns. If a signal remains, the directory stays in the disposable guest.

The [driver](check_pair.py) holds Sprout’s profile lock while Pebble has a hidden unsaved draft. It approves Sprout once through Run. Require one rejected worker, no buttons or leftover request directory for that attempt, no pending origin or history, and focus in the shell search field. Pebble must remain hidden and locked. Win+T then Enter restores it without another launch. The driver releases the lock, hides Pebble again and explicitly opens Sprout through Start. Check the same draft and caret through both switches under the original edit test.

The [guest trace](blocked.txt) contains the expected `app-state: app busy` refusal and one failed launch ID alongside the eight distinct successful launches and both removals. I checked 26 staged hashes, the package inventories and audits, Wine signature, archive digest and exit zero. DRI3 remained unavailable under Cairo.

This covers one cooperative lock conflict and synthetic keys on Xvfb. A peer that hangs, an untrusted app, physical keyboard focus, a screen reader and game behavior remain untested. I used Codex, Google Antigravity for the explicit keyboard return and GitHub Copilot for stale state checks. No upstream code imported.

## Two tasks at 100% and 150%

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8249924171) · [Desktop integration](https://github.com/bsmokeee/ConcordNT/issues/27)

Use the private guest recipe above twice, with a fresh home each time. Both configurations require `concordnt.pair=1 concordnt.note=1`. Add `concordnt.pair-scale=1` only for 150%. The pair desktop now takes the same text and button scale as [the installed command panels](commands.py). The taskbar keeps the centered layout from W03.03. The existing serial mode stays separate.

For Sprout first and Pebble first, [the driver](check_pair.py) checks Start, Files and the two distinct show/hide and close pairs in packing order. It checks ancestor bounds, requested sizes and no horizontal overlap, with the group centered to within half a pixel. From Win+T, Left wraps to the second task and Right returns to the first. Right then Left must also return to the first. The driver uses the same arrow keys at both sizes without resetting focus inside this sequence. It rechecks the restored pin beside the surviving task and checks the error message, search box and surviving editor controls after the lock refusal.

My initial font assertion failed at 150%. I was reading the size of a cloned font, which can report points. The corrected test checks the button style’s requested pixel size and measures the label with that style directly.

| Guest | Shell text | Button font request | “Sprout” width | Two-task bar width |
| --- | --- | --- | --- | --- |
| 1280×800 | 100% | 13 px | 42 px | 684 px |
| 1920×1080 | 150% | 20 px | 67 px | 1050 px |

The two [guest traces](paired-scale.txt) include both launch orders, the denied opening, retained draft, keyboard return under Run and both removals. Each guest passed eight successful launches alongside the expected single lock refusal. I verified 26 staged hashes per guest, both inventories and audits, Wine signature and archive digest. DRI3 remained unavailable under Cairo.

These measurements cover synthetic Tk keys and English controls on private Xvfb. Display geometry and shell scale change together. X server DPI and child application fonts remain unchanged. Pixel rendering, independent display and scale combinations, accessibility tools and physical input remain open. I used Codex, Google Antigravity for the focus sequence and GitHub Copilot for the clipping checks. Original MIT work using the existing repository controls and fixtures.

## Transparent Start button

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8250426134) · [Desktop study](../../../prototypes/desktop/README.md#editable-sources-and-rights)

I reused the exact [Start cutout](../../../prototypes/desktop/start.png) from #148. I kept the original button, its Start text and its action. On the private desktop the image replaces the visible text when the pinned file is present. Missing, altered or undecodable artwork leaves the text visible. The shell does not fetch, repair or save the image. The original #94 artwork stays unchanged.

Repeat the two paired configurations above, adding `concordnt.start-emblem=1` to both. Stage the original PNG read-only at `/lab/prototypes/desktop/start.png`. The runner records its digest. This flag requires pair mode and enables the icon checks. Older guests without the file keep the text button.

The [test](check_pair.py) inspects the image on the button, checks opposite transparent corners and a visible center, and opens Start with Space. It requires focus in search, then switches back to Files. It repeats the keyboard route with empty input and a changed final byte. Both must show text. It restores the exact PNG and repeats the route before installing the two applications. Test inputs are supplied in memory.

The [two fresh guests](start-emblem.txt) passed. The square icon measured 22 px at 100% and 33 px at 150%. The centered two-task groups used 618 and 940 pixels respectively in either launch order. The measurements in the preceding section describe the original text button. In each run I verified 27 staged hashes, both inventories and audits, Wine signature, archive digest, eight successful launches, one expected lock refusal and both removals. DRI3 remained unavailable under Cairo.

I used Codex, Google Antigravity for the keyboard check and GitHub Copilot for fallback controls. The source is the project’s AI-assisted cutout. No new dependencies or external assets. This is a disposable Tk desktop with synthetic keys. Native compositor rendering, physical input, screen readers and release behavior remain open.

## Installed MSI in the two-task desktop

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8250708139) · [Task admission](tasks.py) · [Keyboard checks](check_pair.py) · [Guest trace](msi-pair.txt)

At [#149](https://github.com/bsmokeee/ConcordNT/pull/149), the command panel could find a registered Orbit but the two-task desktop accepted only Sprout and Pebble. I now use the same fixed package list as Start. The worker still checks the installed copy and acquires the app’s profile lock. The two-worker executor would queue a third launch, so the shell checks the two-task limit before allocating a ticket or directory. Starting, hidden and closing tasks still occupy their slots. A duplicate keeps its own error.

Repeat the 150% Start recipe above with current sources in a fresh guest. After the original eight launches, use Files to double-click the original `Orbit Setup.msi` and confirm installation. Keep Pebble open and run `"Orbit.exe"` through Win+R. Check both locks, both task buttons and the new history entry only after Orbit becomes ready.

1. Confirm `Sprout.exe` through Run. Expect a request to close one app. No launch, new directory, lock or history entry may appear.
2. Close Pebble. Use Win+T and Enter to hide and restore Orbit. Sprout must still be absent.
3. Start Sprout explicitly. Keep both Windows samples open in separate profiles. Close Orbit, repeat the keyboard check on Sprout, then close it. Check history and remove all three apps.

The 1920×1080 guest passed all eleven launches and three removals. Orbit’s MSI product state changed from 5 to −1. The earlier Sprout lock refusal still reached a worker. The later third-app refusal did not. I verified twelve distinct worker tickets including the lock refusal, all 27 staged hashes, both inventories and audits, the Wine signature and archive digest. The guest used Cairo without DRI3. I used the driver’s readiness signals and lock checks for overlap because a Windows sample’s buffered console output can appear after a later driver message.

I used Codex, Google Antigravity for the keyboard return check and GitHub Copilot for the deferred launch check. I reused the project’s original fixtures without new dependencies. This exercises W03.02, W03.03 and W03.05 with synthetic input in the private Tk shell. Files is the guest sample picker. Native Explorer, compositor focus, assistive technology and visual parity remain separate checks.

## Win+E with an installed app running

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8251379775) · [Existing Home contract](../HOME.md) · [Keyboard checks](check_pair.py) · [Guest trace](paired-home.txt)

The [installed desktop](tasks.py) now has an opt-in Win+E shortcut for Concord Explorer. I used the existing [Home provider](../home.c) with no arguments. It requires the explicit and effective folder selections to match and checks the command as data. Only the fixed GTK build can open. The shell supplies no draft text, filesystem path or alternate command. The Files installer and the separate Explorer installation driver have their own routes.

Repeat the 150% MSI recipe above with `concordnt.paired-home=1`. Include the existing pair, note, scale and emblem flags. Stage `home.sh`, `home.c`, `drive.h` and `home.py` under `/lab/tests/d04/` and the [Explorer sources and desktop entry](../../../apps/explorer/) under `/lab/apps/explorer/`. The [runner](run.sh) uses the [shared compiler steps](../home.sh) with the private headers and adds a Home marker directory. Only the test driver creates and changes synthetic handler choices. Keep the same offline guest, UID 1208, private Xvfb display and 860-second timeout.

I opened an unsaved Pebble draft and kept the same task, lock, channels and history through these checks.

| Action | Observed result |
| --- | --- |
| Send the shortcut to the shell with Run open | Run kept focus. No provider started. |
| Select another directory handler and press Win+E twice | One provider call. The shell reported the different selection and the alternate handler left no marker. |
| Select Explorer with a changed registration command | One call. Home stayed closed and the shell reported the failure. |
| Restore the exact registration and repeat | One call. The mapped GTK grid showed the Home marker with focus, then the test driver closed it. |

Each call preserved all three preference and registration files. The search field retained `pebble`, its selection and insertion point. The next synthetic key replaced the selected text with `x`, giving `pxble`. The existing editor check then resumed the same GTK buffer and advanced its caret from offset 10 to 11. The paired run passed eleven launches, one expected profile refusal and three removals. I checked 44 staged files, inventories, audits, the Wine signature and the evidence archive digest. In a separate fresh control guest I ran the original Home recipe with no arguments. All 23 staged source hashes matched. It passed both scale checks, six mapped Home views and the Run, search, history and refusal cases. Its evidence archive SHA-256 was `9176b36243ed72921e4e597faed850b8e0d59e8cff5fb4d1c69c1a13dbf247e9`.

I used Codex, Google Antigravity for the caret and typing checks and GitHub Copilot for the refusal check. I reused original MIT fixtures and the existing Start cutout. No new packages. This covers the local shortcut and Home workflow under W03.05 and W05.01. It assumes stable guest files. Cairo still reported unavailable DRI3. The focus check uses synthetic keys in a private display without a window manager. Global shortcuts, physical input, accessibility and visual parity remain open.

## Explorer through installed Search and Run

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8251688837) · [Installed panels](commands.py) · [Existing Home panel](../home.py) · [Guest trace](home-commands.txt)

In [#152](https://github.com/bsmokeee/ConcordNT/pull/152), Win+E opened Home but the installed command panels knew only the registered apps. With the same opt-in flag I now combine the installed app controls with the Home panel. Only the fixed Home aliases take that route. App confirmation, registration checks and the per-app launcher still handle the installed samples. Search and Run keep the panel alive during a Home request. A successful Run updates the desktop’s shared in-memory history. Search and failed attempts add nothing.

Repeat the preceding 150% guest recipe with the current sources. Leave the original draft open in Pebble.

1. In Win+S type `explor`, press Down and Enter. With a different directory handler selected, dismiss the error with Escape. Check the query and input focus. Restore the original preference, choose the same result and check focus returns to the result before leaving Search.
2. In Win+R try `explorer /`. Expect an error without starting the provider. Press Escape, End and Backspace twice to keep `explorer`. Refuse the different handler again. After restoring the preference, press Enter on the preserved command. Reopen Run and check that the one successful entry is recalled.
3. During each provider call try a second Open and an early close. Expect exactly one child, the original panel until completion, unchanged handler files and the same locked Pebble task. The private GTK driver must find the navigable Home marker with focus on each successful opening.

The command guest passed. Win+E, Search and Run mapped Home once each. The editor resumed the same unsaved text and caret. The other eleven application launches, expected lock refusal and three removals passed. I verified 44 staged hashes, both package inventories and audits, the Wine signature and archive digest. A second guest ran the original Home recipe and passed both scales and all six mapped views. Its 23 staged hashes matched. Its evidence archive SHA-256 was `21615d3d79dd25277d1b5965baa96a1c1cd1720ee1763b940bfb17b7cff9a934`.

I used Codex, Google Antigravity for keyboard correction and GitHub Copilot for history checks. I reused the existing MIT sources and Start asset without additional dependencies. W03.05 and W05.01 remain private-display checks under the same assumptions as Win+E. Start list integration, physical input, compositor focus, accessibility and visual parity remain open.

## Explorer in the installed Start list

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8251957273) · [Start checks](check_pair.py) · [Guest trace](home-start.txt)

I added **Concord Explorer** to Start alongside the installed apps. With `concordnt.paired-home=1`, [Start](tasks.py) calls the same fixed Home provider as Win+E. Explorer stays outside the package catalog. The shell passes no query, command or selected filename to the provider. The Start query and row survive both refusal and return from Home.

Repeat the [150% paired Home recipe](#wine-with-an-installed-app-running) from the previous checks with the current sources. Run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` in the private guest.

1. Before any task starts, compare Sprout and Explorer. Sprout offers pinning and removal. Explorer has Open, hides Pin and disables Uninstall. Invoking the package actions directly leaves the catalog and pins unchanged. Escape returns to the separate setup files.
2. Keep the Pebble draft open. Type `eXpLor` in Start, press Down and Enter with another folder handler selected. Check the refusal, unchanged selection and list focus. Restore the Explorer preference and press Enter again without moving focus.
3. Clear the filter by reopening Start. Double-click Explorer while another row is selected. When Home closes, press Enter again. Each attempt calls the provider once and retains the handler files, editor lock, task channels and Run history.

Six GTK Home views mapped in offline Ubuntu Base 26.04.1 amd64 with Wine 11.0, including three from Start. Pebble resumed the same draft and caret. Eleven installed launches, one expected lock refusal and three removals passed. I verified 44 staged hashes, package inventories, both audits, the Wine signature and archive digest.

I used Codex, Google Antigravity for keyboard return and GitHub Copilot for the package control comparison. I reused the original MIT fixtures and existing Start icon. These W03.02 and W05.01 checks use synthetic input and stable files on private Xvfb without a window manager. Cairo worked without DRI3 acceleration. Physical input, compositor focus, assistive technology and visual parity remain open.

## Explorer on the installed taskbar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8252303713) · [Taskbar checks](check_pair.py) · [Guest trace](home-taskbar.txt)

I placed **Concord Explorer** next to Start in the [paired desktop](tasks.py). **Setup files** opens the sample installers. Explorer opens the guarded Home provider and never enters the package pin list. The existing paired Home flag enables these changes.

Repeat the [150% guest recipe](#wine-with-an-installed-app-running) using the current files. Run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` on the private display.

1. With no app or pin, Win+T focuses Explorer. With apps or a pin, Win+T first focuses the existing app group. Try both directions around the bar with two apps. Right from the last app wraps to Explorer, then to the first app.
2. Leave the draft open and filter Start to `peb`. Use Win+T and Left to reach Explorer. A different directory handler causes one refusal. Restore the preference, click Explorer, then press Enter on return. Right returns to the running editor’s task button.
3. Check that Run and a pending provider call each disable the shortcut. Invoking it during either launches no additional process. The query, selected Pebble row, task lock, channels, Run history and handler files survive.

The offline Ubuntu Base 26.04.1 amd64 guest mapped eight GTK Home views, two from the taskbar. The bar stayed centered and its controls fit in both launch orders at 1920 × 1080. Each layout measured 1,145 pixels across. The unsaved text and caret survived. Eleven installed app launches, an expected lock refusal and three removals passed with Wine 11.0 and the native app. I checked 44 staged hashes, inventories, both package audits, the Wine signature and archive digest.

I used Codex, Google Antigravity for Win+T traversal and GitHub Copilot for the draft preservation scenario. Same MIT fixtures and Start artwork. W03.03 and W05.01 have synthetic input on private Xvfb with stable files and Cairo without DRI3. The shortcut has a text label. Icon treatment, compositor focus, assistive technology, reference parity and physical input remain open.

## Keyboard focus on the installed taskbar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8252505657) · [Button style](tasks.py) · [Pixel checks](check_pair.py) · [Guest trace](focus-cues.txt)

I added a dark blue border to focused buttons on the paired Home taskbar. The style uses the two existing Clam border lines, so focusing Start leaves the transparent emblem at its original size. Setup files, Explorer, pinned apps and the running app controls use the same style.

Repeat the [150% guest recipe](#wine-with-an-installed-app-running) with the current sources. Run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` on the private 24-bit Xvfb display.

| Starting state | Focus sequence |
| --- | --- |
| No apps or pins | Focus Start, Tab to Setup files, then Win+T to Concord Explorer |
| Sprout and Pebble running | Win+T to Hide Sprout, Right to Hide Pebble, Tab to Close Pebble |
| Sprout pinned | Win+T to Sprout, Left to Concord Explorer |

In each sequence the guest checks Tk focus and uses the existing X11 library to read only the test buttons. The outer two rows and columns must turn `#003366`, excluding four pixels at each end. The test requires at least 3:1 contrast between those pixels and the same positions before focus. It compares the button bounds and a horizontal center sample, checks that the other buttons in the sequence stay at their baseline and checks every sample again after returning focus. The pointer stays off the measured buttons. The trace records labels, counts and minimum ratios without storing images.

All eight transitions passed at 1920 × 1080. Start changed 368 sampled border pixels, Explorer changed 892 in each check and each remaining button changed 772. The minimum ratio was 4.49:1. Both two-app layouts remained 1,145 pixels wide. I also checked 44 staged hashes, inventories, package audits, the Wine signature and archive digest. The eight Home openings, eleven app launches, expected lock refusal and three removals still passed.

I used Codex, Google Antigravity for the border comparison and GitHub Copilot for the unfocused control. Same MIT fixtures and Start artwork, with no new dependencies. These W03.02 and W03.03 checks cover synthetic input and sampled pixels in the paired guest. Tab from Start reaches Setup files ahead of the visually adjacent Explorer button. Tab order, other scales, the desktop compositor, assistive technology and physical input remain open.

## Tab order on the installed taskbar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8252916466) · [Traversal checks](check_pair.py) · [Guest trace](tab-order.txt)

In [the previous run](focus-cues.txt), Tab skipped from Start to Setup files because Explorer was created after the other buttons. Tk uses sibling stacking order for keyboard traversal. I placed Explorer immediately after Start in that order on the [paired desktop](tasks.py). The existing key bindings and visual layout stay intact.

Repeat the [150% guest recipe](#wine-with-an-installed-app-running) with the current files. Run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. From the list, tab through the buttons shown below. Expect Open after the idle bar and the search field after a bar with running apps. Shift+Tab through the same controls in reverse and back to the list.

| State | Stops after Start and Concord Explorer |
| --- | --- |
| Setup files visible | Setup files |
| Two apps, in either launch order | Hide and Close for the first app, then Hide and Close for the second |
| One restored pin and the other app running | The pin, then Hide and Close for the remaining app |

All five paths passed. A running app disabled Setup files and removed it from keyboard traversal. The earlier Win+T, arrow and focus checks passed. The minimum contrast change over the sampled border pixels was 4.49:1. The centered two-app group remained 1,145 pixels wide in both orders. Eight Home openings, eleven installed launches, the expected busy refusal and three removals passed. I verified 44 staged hashes, package inventories, audits, the Wine signature and archive digest.

I used Codex, Google Antigravity for disabled controls and GitHub Copilot for checking both exits. Same original MIT fixtures and Start artwork. These W03.02 and W03.03 checks use synthetic input at 1920 × 1080 on private Xvfb. Other scales, physical keyboards, compositor behavior, assistive technology and reference parity remain open.

## Paired desktop at 1280 by 720

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8253103012) · [Runner](run.sh) · [Checks](check_pair.py) · [100% trace](compact-100.txt) · [150% trace](compact-150.txt)

I added `concordnt.pair-compact=1` to choose a 1280 × 720 guest display independently of the shell scale. Without the flag the paired runner keeps 1280 × 800 at 100% and 1920 × 1080 at 150%. The [earlier panel checks](check_scale.py) still run separately.

Start two fresh offline guests using the [paired Home recipe](#wine-with-an-installed-app-running). Include the compact flag in both, omit `concordnt.pair-scale=1` at 100% and include it at 150%. Run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` once per guest. Check the Start image dimensions and the width of “Sprout” in the taskbar font. Compare both launch orders and measure the space on either side of the whole button group. The checks also cover the idle bar, a failed launch beside a hidden task, restored pins and Orbit alongside each of the other two apps.

| Shell scale | Start image | “Sprout” width | Two-app group | Left and right margins |
| --- | --- | --- | --- | --- |
| 100% | 22 × 22 px | 42 px | 755 px | 262 and 263 px |
| 150% | 33 × 33 px | 67 px | 1,145 px | 67 and 68 px |

All eight measured layouts at each scale fit inside the display with no overlap between taskbar buttons. Both launch orders gave the same measurements. Each guest passed five bidirectional Tab paths, eight focus checks with a minimum 4.49:1 contrast change, eight Home openings, eleven installed app launches, one expected lock refusal and three removals. The 44 staged hashes, kernel, guest filesystem and QEMU executable matched across runs. I also checked both inventories, package audits, the Wine signature and archive digest.

I used Codex, Google Antigravity for clipping checks and GitHub Copilot for comparing icon sizes. I reused the MIT fixtures and Start artwork. The W03.02 and W03.03 measurements cover the English shell on private Xvfb. Shell scaling leaves the child applications and server DPI unchanged. Long translations, compositor behavior, assistive technology, physical input and visual parity remain open.

## Start from the keyboard

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8253433033) · [Shell](tasks.py) · [Keyboard checks](check_pair.py) · [Guest trace](start-keys.txt)

I added Ctrl+Escape to open Start with focus in its search field. Enter activates Start or Setup files when that button has focus. The existing paired Home option enables the bindings inside the test shell. A dialog keeps its grab until an ordinary Escape or a dialog action.

Repeat the [compact guest recipe](#paired-desktop-at-1280-by-720) at 150%. Run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` with the current files.

1. Focus Explorer on the taskbar. Ctrl+Shift+Escape leaves Start closed. Press Ctrl+Escape, then type `s` without clicking. Check that Start selects Sprout. Repeat Ctrl+Escape to clear the filter. Use Enter on Setup files and Start and check their focus destinations.
2. Open Sprout’s removal prompt. With the confirmation button focused, Ctrl+Escape must leave the prompt open and the catalog unchanged. Escape dismisses it.
3. While editing in Pebble, open Start from the task button. Check that typing works and Setup files remains disabled. Try Ctrl+Escape during Run, the folder handler errors and an outstanding Home request. Check the original query, focus and task after each handoff.

The first harness sent a synthetic Return while Start search still had focus. Sprout opened and the unexpected process check failed. I explicitly focused the disabled Setup files button and checked the task map, channels and child calls immediately afterward. All three checks passed on the corrected run. The five Tab paths, eight focus checks, eight GTK Home openings, eleven installed app launches, expected lock refusal and three removals also passed. I verified 44 staged hashes, both inventories, audits, the Wine signature and archive digest.

I used Codex, Google Antigravity for the first keystroke and GitHub Copilot for modal isolation. Same MIT fixtures and Start artwork. These W03.02 and W03.03 checks use synthetic input in a 1280 × 720 private Xvfb guest. System-wide shortcuts, compositor focus, assistive technology and physical input remain open.

## Return from Start to a running task

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8253770688) · [Keyboard return](tasks.py) · [Checks](check_pair.py) · [Trace](start-return.txt)

I fixed Escape when Start opens from a running task button. Previously Escape tried to show Setup files, which stays disabled while an app runs. The paired desktop now remembers the task object, search text and selected row. Escape restores the query and surviving row, then focuses the original task button if it is still available. Otherwise it focuses Start. A new app launch clears the saved return.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` on the private display.

1. From Pebble’s task button open Start with Ctrl+Escape. Type `p` and open Run. Dismiss Run with Escape. Press Down and Escape. Expect the original task button and query. The same draft must accept the next edit.
2. With two tasks, select a row below the first. From the second task open Start and type `z`. Escape must restore both the active and selected row, and focus the second task.
3. Repeat from the first task, then close it while Start is open. Escape must focus Start. Enter reopens the list without launching or changing the surviving app.

My first run stopped when a test variable for the selection replaced the saved Explorer entry bytes. I separated them and repeated the guest check. Both launch orders passed. The setup lock, channels and history held. All earlier shortcut, focus and layout checks passed alongside eight Home openings, eleven installed launches, one expected lock refusal and three removals. I checked 44 staged hashes, package inventories, audits, the Wine signature and archive digest.

I used Codex, Google Antigravity for target identity and GitHub Copilot for the Enter check after closing a task. Existing MIT fixtures and Start artwork. These W03.02 and W03.03 checks cover keyboard focus inside the test shell on private Xvfb at 1280 × 720 and 150%. Focusing a task button does not activate a client window. Compositor behavior, screen readers and physical input remain open.

## Quick links in the paired desktop

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8254053471) · [Shell](tasks.py) · [Checks](check_pair.py) · [Trace](quick-links.txt)

I added Win+X and a right-click on Start to the opt-in paired Home shell. The menu opens above Start and uses a local grab. It releases the grab and restores focus before calling the existing Home, Search or Run control. No text from the menu becomes a command.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` on the private display.

1. With an unsaved Pebble note, focus its task button. Press Win+X. Concord Explorer should be selected. Up wraps to the last item and Down returns to Explorer. In the original three-item trace the last item was Run. It is now [Desktop](#desktop-and-administration-in-quick-links). Escape returns to the task button.
2. Right-click Start and click Search. Close it with Escape. Use Win+X, Down, Down, Enter for Run. Check its last entry and dismiss it. Neither route should launch a program on its own.
3. Select Explorer with Enter, first with another folder handler selected, then with Concord Explorer selected. Expect a refusal followed by a Home window, one fixed provider call per attempt and no launch of the other handler. Check that the menu cannot replace Run or interrupt a busy Home request.

My first check caught Win+X typing into Run while its dialog held the grab. I blocked the shortcut at the Run and Search fields and checked that both retain typed text. The guest kept the task lock, search text, history and draft. Nine Home windows, eleven installed launches, one expected lock refusal and three removals passed. I checked 44 staged hashes, package inventories, audits, the Wine signature and archive digest.

I used Codex, Google Antigravity for keyboard navigation and GitHub Copilot for dispatch isolation. Existing MIT fixtures and original Start artwork. This covers three W03.05 destinations on private Xvfb at 1280 × 720 and 150%. Administrative tools, power actions, access keys, global shortcuts, visual matching, physical input, screen readers and compositor focus remain open.

## Access keys for quick links

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8254442301) · [Menu](tasks.py) · [Checks](check_pair.py) · [Trace](link-keys.txt)

I underlined the E in Concord Explorer, the S in Search and the R in Run. Each letter invokes the existing menu entry, even with a different row highlighted. Only the open menu handles these letters. The X11 mask allows lock states and excludes Shift, Ctrl, Alt and Super combinations.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`.

1. From Pebble, open Win+X. Try Z, Win+E, Ctrl+S, Alt+R and Shift+E. Expect the same menu, first row and local grab.
2. Press S and type `ers` in Search. Check the text. Escape should return to Pebble’s task button. Use Win+X then R. Check the prior Run value and dismiss it. Neither path should launch a program.
3. Press Win+X, Down and E. Search is highlighted when E opens Explorer. Check one provider call, unchanged handler files and history, then continue editing the same note.

I verified the underline indices and focus transitions on private Xvfb at 1280 × 720 and 150%. Ten Home windows, eleven installed launches, the expected lock refusal and three removals passed. I checked 44 staged hashes, package inventories, audits, the Wine signature and archive digest.

I used Codex and reused the focus and dispatch advice from Google Antigravity and GitHub Copilot on [#161](https://github.com/bsmokeee/ConcordNT/pull/161). Existing MIT fixtures and original Start artwork. These W03.05 results cover the English labels and supplied key events. Underline rendering, alternate layouts, lock-key behavior on hardware, compositor focus, assistive technology and reference parity remain open.

## Show the desktop with two running apps

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8254624249) · [Shell](tasks.py) · [Checks](check_pair.py) · [Trace](show-desktop.txt)

I added Win+D inside the opt-in paired Home shell. It asks the visible test windows to hide. The next press restores only windows the shortcut hid. The shell tracks each task object, so manually restoring and hiding one window leaves it hidden when its peer returns. Closing a task removes it from the return set. A failed request leaves that task’s membership unchanged.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`.

1. Open Sprout and Pebble. With the shell focused, press Win+D twice before the first acknowledgements. Both should hide once. Show Sprout with its own button, then hide it again. Win+D should restore Pebble alone.
2. Reverse launch order. Hide Pebble with an unsaved note. Toggle Win+D twice, waiting for Sprout to hide between presses. Pebble should stay hidden.
3. Restore Pebble. Hide and restore both with Win+D, then continue editing. Check the same draft, task locks, channels, history and search text. Try the shortcut in Run and during Home startup. Neither should hide the editor.

All three cases passed on private Xvfb at 1280 × 720 and 150%, alongside ten Home windows, eleven installed launches, an expected lock refusal and three removals. I verified 44 staged hashes, package inventories, audits, the Wine signature and archive digest.

I used Codex and the existing MIT fixtures and Start artwork. This exercises W03.03 and W03.06 through the guest clients’ existing request files. The shortcut stays local to the shell. Global input, physical keys, other applications, compositor stacking and focus, screen readers and visual parity remain open.

## Show desktop at the taskbar edge

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8254814466) · [Shell](tasks.py) · [Checks](check_pair.py) · [Trace](desktop-edge.txt)

I added a narrow button at the far right of the paired Home taskbar. It shares the Win+D action and sits outside the centered group. The button’s text and its hover or focus hint switch between Show desktop and Restore windows. The control is disabled while either task is changing state, a dialog is open, a worker is busy or no eligible windows remain.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`.

1. Start Sprout and Pebble in either order. Hover over the right edge and check the Show desktop hint. Click near the lower right corner. Both clients should hide.
2. Tab from the last Close button to Restore windows. Escape dismisses the hint and keeps the button focused. Enter restores both windows. Tab back to the button and press Ctrl+Escape. Start should take focus and leave both windows shown.
3. Check the same tasks, locks, channels, history and search text. In the Pebble-first run, continue the note in the same buffer. Try the button while Run is open and during a Home request.

Across eight layouts the 32 px edge button left at least 36 px clear of the centered group. The widest group stayed at 1,145 px with 67 and 68 px margins. All five forward and reverse Tab paths passed. I verified ten Home windows, eleven installed launches, one expected lock refusal, three removals, 44 staged hashes, package inventories, audits, the Wine signature and archive digest.

I used Codex and the existing MIT fixtures. The edge mark is an original vertical line drawn in Tk. This W03.03 check uses synthetic input on private Xvfb at 1280 × 720 and 150%. Physical pointer behavior, assistive technology, compositor focus and matching the reference taskbar remain open.

## Menu for a running task

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8255206516) · [Shell](tasks.py) · [Checks](check_pair.py) · [Trace](task-menu.txt)

I added a local menu to each running task button on the paired Home taskbar. Right-click or Shift+F10 offers Hide window or Restore window, followed by Close window. The menu shares the Win+X navigation and dismissal code. A choice goes to the existing task request path only if the same task object still has the state shown when the menu opened. The menu sends no process command.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`.

1. Open Sprout and Pebble in both orders. Focus the first task and press Shift+F10, Up, Escape. Expect focus back on its button and no request. Right-click, click Hide window, then use Shift+F10 and R to restore.
2. Open that menu again. The fixture sends a separate hide request and waits for its acknowledgement. Press C in the original menu. The stale Close must leave the hidden task and its peer alone. Reopen and press Enter to restore. Check the same task objects, locks, channels, history and query. In the Pebble-first order, continue the existing note.
3. With Orbit beside Sprout, use Shift+F10 and C on Orbit. Only Orbit should close. Return to Sprout with Win+T and exercise its existing hide and restore controls.

Both launch orders and the MSI case passed on private Xvfb at 1280 × 720 and 150%. Run and Home startup kept their guards. I verified ten Home windows, eleven installed launches, an expected lock refusal, three removals, 44 staged hashes, package inventories, audits, the Wine signature and archive digest.

I used Codex and reused the menu guidance from Google Antigravity and GitHub Copilot on [#161](https://github.com/bsmokeee/ConcordNT/pull/161). Existing MIT fixtures and Start artwork. These W03.03 and W03.06 checks cover cooperating clients. A matching final state cannot show every intervening change. Hardware Menu-key mapping, jump lists, physical input, assistive technology, compositor focus and visual matching remain open.

## When a task changes under its menu

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8255401054) · [Shell](tasks.py) · [Checks](check_pair.py) · [Trace](menu-lifetime.txt)

I added a per-task count of requests successfully sent through the shell. The original window can hide and return to the same visible state while its menu is open. Matching the phase alone would let an old Close through. A choice now requires the original object, phase and request count. When the shell notices a target exit it dismisses that button’s menu before removing the button.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`.

1. Open the first task’s menu, then use the fixture to hide and restore the task without closing the menu. Return keyboard focus to the menu. Press C. The menu should close without sending a third request. Focus should return to the task button.
2. Reopen the menu and hide the other task. Press H. Both should now be hidden. Restore both and check the same tasks, history, search text, locks and channels. Repeat in the opposite launch order. Continue the note in the Pebble-first order.
3. Beside Orbit, highlight Close in Pebble’s menu. Send the fixture’s independent client exit signal. Expect no shell request, no menu or grab, focus back in Start search and Orbit still shown and locked.

Both orders and the MSI case passed. I verified ten Home windows, eleven installed launches, one expected lock refusal, three removals, 44 staged hashes, package inventories, audits, the Wine signature and archive digest.

I used Codex and the existing MIT fixtures and original artwork. These W03.03 and W03.06 checks cover shell requests and observed exits on private Xvfb at 1280 × 720 and 150%. The count cannot detect client changes outside the request path. Physical input, compositor behavior, assistive technology and reference fidelity remain open.

## Switch to a visible installed window

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8255685319) · [Menu and requests](tasks.py) · [GTK client](../native/pebble.c) · [Win32 clients](../taskbar/sample.c) · [Private X11 handoff](guest_focus.py) · [Checks](check_pair.py) · [Trace](client-activate.txt)

I added **Switch to** to the running task menu for visible windows. This is a request to the selected client to focus its own window. The shell closes the menu first and waits for a reply. It requires a positive client report plus either loss of Tk focus or a successful X11 handoff. After the reply, the test independently checks that Tk has lost focus. A competing activation and Run are blocked during the wait.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Only the paired Home build enables `D04_ACTIVATE`. Each client checks focus for up to 20 timer callbacks after its request. This is a callback count. A client that stops ticking cannot guarantee a timely reply.

1. With Sprout and Pebble shown, focus a task button in the private shell and press Shift+F10, S. Check that both windows stay shown and that only the selected task receives a request. Return focus to the shell for the next shortcut. Repeat with the other task and the opposite launch order.
2. The Win32 fixture checks its visible top-level window against the foreground, active and keyboard focus handles. Pebble checks its mapped active window and the text view’s focus. In the Pebble-first order, continue the note in the same buffer after switching.
3. Check a hidden target and an old menu after its target hides. Both must refuse activation. Repeat the positive check for the installed MSI application Orbit beside Pebble.

My first run switched to Pebble but could not confirm Sprout. In the next run Sprout reported all three Win32 focus handles, yet Tk still had keyboard focus. I added a private display handoff for that disagreement. It uses the existing guest libxcb to find exactly one root child with the expected Sprout or Orbit title, checks that the shell still owns focus, requests focus and a raise, then reads back the focused window. The final check also requires Tk to report loss of focus. Pebble has no such fallback.

All five switches passed in the final run. Both launch orders kept the peer visible and the original note survived in the Pebble-first run. I verified ten Home windows, eleven installed launches, an expected lock refusal, three removals, 45 staged hashes, package inventories, audits, the Wine signature and archive digest.

I used Codex with the original MIT test clients and existing artwork. This W03.06 check uses trusted clients, synthetic input and private Xvfb at 1280 × 720 and 150%. The shared request files and title match do not authenticate arbitrary applications. The handoff assumes stable original windows. Concurrent replacement during the X11 calls is outside the check. It leaves global shortcuts, compositor focus policy, physical input, screen readers and visual parity open. The [Sway Alt+Tab experiment](../switch/README.md) uses separate clients.

## Numbered taskbar shortcuts

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8256137336) · [Bindings and task signals](tasks.py) · [Keyboard checks](check_pair.py) · [Trace](number-keys.txt)

I added Win+number to the paired desktop. When the shell has focus, Win+1 opens Concord Explorer. Numbers to its right follow the app buttons from left to right, including pins and running tasks. Start, Setup files, Close and the Show desktop edge don’t take a number. The order is read at each keypress. A closed app can expose its pin or move the remaining app left.

- A pin uses its normal launch checks. A visible task uses [Switch to](#switch-to-a-visible-installed-window).
- A hidden task receives Restore first. Only after that same task responds does the shell request focus. The shell stays busy across both requests. Ordinary Restore keeps its prior behavior.
- Missing numbers and shortcuts during a dialog, grab, launch or task transition have no effect. The binding accepts Mod4 with optional Caps Lock and Num Lock. It does not register global hotkeys.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In each launch order, check Win+3 on the second window, Win+2 on the hidden first window, then Win+2 on the survivor after closing the first. Repeat with a pin returning to slot two and the survivor staying at three. Check Win+1 with the wrong and correct folder handler, Win+2 with pinned Pebble, and the same keys during Run and Home.

I verified all eight numbered switches, including both restore sequences. Only the selected task received a request. The same unsaved Pebble note survived. The guest recorded eleven Home views, eleven app launches, one expected lock refusal and three removals. All 45 staged hashes, package inventories, audits, Wine signature and archive digest matched.

I used Codex, the original MIT fixtures and existing artwork. This W03.06 check uses synthetic keys, trusted clients and a private Xvfb display. The [focus handoff limits](#switch-to-a-visible-installed-window) still apply. Physical shortcuts, other keyboard layouts, global compositor dispatch, screen readers and reference parity remain open.

## Keyboard window switcher

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8256397367) · [Window cards](switcher.py) · [Shell](tasks.py) · [Checks](check_pair.py) · [Trace](installed-switcher.txt)

I added an Alt+Tab switcher for installed windows while the paired shell has keyboard focus. It shows the app name and Open or Hidden on each card. An outline, fill and numbered heading mark the selection. It uses no screenshots or window contents. A newly ready client or a confirmed shell switch puts that task first.

| Keys | Action |
| --- | --- |
| Alt+Tab | Select the first window. Keep Alt down and press Tab to cycle. Release Alt to switch. |
| Alt+Shift+Tab | Start at the other end or move back. |
| Ctrl+Alt+Tab | Keep the cards open after releasing Alt. Move with the arrows and press Enter to choose. |
| Escape | Return to the opener without sending a task request. |

The shell uses a local grab. A window exit dismisses the list. Each card refers to one task and its request count at opening. A changed task cannot accept an old choice. A hidden target follows the [restore and focus sequence](#numbered-taskbar-shortcuts).

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In each launch order check centering, uncropped cards, forward and reverse selection, Escape and release of Alt. Hide the first app, keep the switcher open with Ctrl+Alt+Tab, then select the hidden app with Left and Enter. Separately, exit Sprout with its card selected and verify Pebble stays open without receiving a request.

Both launch orders passed. Releasing Alt switched to the second app, and Enter restored and switched to the first. The selected exit released the grab and preserved the other task. The original Pebble note continued in the same buffer. I verified 46 staged hashes, eleven Home views, eleven app launches, the expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex with the original MIT clients, Tk controls and existing project artwork. This W03.06 experiment uses synthetic keys and trusted clients on isolated Xvfb. The cards stand in for live previews. Ordering reflects shell observations only. The [separate Sway binding](../switch/README.md) uses different apps. Global Alt+Tab from a focused client, compositor integration, physical input, assistive technology and visual parity remain open.

## Side-by-side installed windows

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8256699190) · [Shortcuts](tasks.py) · [Private display](guest_focus.py) · [Checks](check_pair.py) · [Trace](installed-snap.txt)

I added a local W03.06 placement check to the paired desktop. Focus a running task button using Win+T and the arrows. Win+Left or Win+Right places its visible window on that side of the display. Win+Down returns it to its original position and size, including after a move across the screen. Plain arrows still traverse the taskbar. Hidden windows don’t move.

The work area ends at the top of the full-width taskbar. I use the guest’s existing XCB library on the paired private display. Placement requires shell focus, a single matching title among root children, a viewable window without an X border or override redirect, and the same window ID at the move. The shell reads back the bounds. It retains the original rectangle if it cannot confirm a move. Focus transfer stays separate and retains the existing two Wine targets.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In both launch orders move the first task right and then left, place the second on the right and check the two rectangles together again after a 200 ms guest timer. Restore both. Verify the peer’s bounds after each command and reject an attempt with the wrong window ID.

The first run placed Sprout on the right, then failed because the shell no longer reported the original button as focused. Placement checks now separate the geometry readback from keyboard focus. The test explicitly returns focus to the shell when needed for a new inspection. A second 200 ms check follows the restores. This does not establish who retains keyboard focus.

Both launch orders gave two 640 × 657 windows above the 63-pixel taskbar. The original rectangles matched again after restore. The task channels and locks stayed intact and the Pebble note continued in the same buffer. I verified 46 staged hashes, eleven Home views, eleven app launches, the expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex, original MIT fixtures and existing artwork. The test uses synthetic keys and trusted, stable clients. It checks X11 geometry, without capturing client pixels. Titles and window IDs do not authenticate clients. Concurrent replacement, client rendering, compositor policy, global shortcuts, snapping by drag, physical input, screen readers and visual parity remain open.

## Window menu and maximize

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8257044831) · [Window controls](tasks.py) · [Checks](check_pair.py) · [Trace](window-menu.txt)

I added Alt+Space on the focused running task button. Win+T and the arrows reach that button. The existing [right-click task menu](#menu-for-a-running-task) remains separate.

| Key | Action when available |
| --- | --- |
| R | Show a minimized window or restore a placed window to its first recorded bounds. |
| N | Minimize a shown window. |
| X | Maximize above the taskbar. Win+Up uses the same path. |
| C | Ask the selected client to close. |
| Escape | Dismiss without a request. |

The menu lists available actions. A maximized window can return to its original bounds even after an intermediate snap. The menu needs its own local grab and focus to commit. After dismissal the shell checks that focus has returned to the same task button and that the task, phase and request count still match. A client exit retires the menu.

Use the [compact 150% guest recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In both launch orders snap the first window left, maximize through Alt+Space and restore. Then maximize the second with Win+Up and restore it. Check Escape, minimize and restore, then try an old Close after hiding and showing the same task. Separately close Sprout beside Pebble and check a client exit with its menu open.

Both launch orders passed. I checked both maximized rectangles above the taskbar and the restored bounds again after a 200 ms guest timer. The same note survived. Eleven Home views, eleven installed launches, one expected lock refusal and three removals passed. I verified 46 staged hashes, package inventories, audits, Wine signature and archive digest.

I used Codex with the original MIT fixtures and project artwork. These W03.06 checks use synthetic keys and stable clients on private Xvfb. The [geometry and focus limits](#side-by-side-installed-windows) still apply. The menu opens at the task button. Move and Size, client-side shortcuts, compositor integration, screen readers and visual parity remain open.

## Move and Size from the keyboard

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8257276712) · [Preview](placement.py) · [Menu and placement](tasks.py) · [Checks](check_pair.py) · [Trace](move-size.txt)

From a focused task button use Alt+Space, then **M** to move or **S** to resize. The commands are available for a shown, nonmaximized window that fits inside the work area. A small diagram shows the proposed bounds, with the position and size in pixels. It uses no client content.

- Arrows change the proposed position or edge by eight pixels. Hold Ctrl for one pixel. The first arrow along each axis chooses the edge for Size. Reverse the direction to shrink.
- The diagram stops above the taskbar. The size floor for the preview is 200 × 120 pixels, or the existing dimension if smaller. This fixture does not model application-specific constraints.
- Enter asks the shell to apply the change. Escape cancels without moving the window. The shell rechecks the task, request count, focus, work area and initial window geometry before applying. Restore still uses the original rectangle from before the first placement.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In both launch orders, snap the first window left. Cancel a move, then change its bounds between Enter and the deferred callback. Check the newer bounds survive. Move nine pixels right, resize from the right and top edges, maximize and restore. Check the second client after each change.

Both launch orders passed, including the intervening change. Each first window reached 633 × 648 at (9, 9) before maximization and exact restoration. The peer bounds, locks, channels and unsaved Pebble note were preserved. I checked 47 staged hashes, eleven Home views, eleven installed launches, the expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex, original MIT fixtures, Tk controls and project artwork. This W03.06 experiment uses synthetic input and trusted, stable clients on private Xvfb. The [geometry and focus limits](#side-by-side-installed-windows) still apply. A small preview substitutes for the desktop outline. Mouse dragging, live resize, arbitrary client constraints, compositor integration, screen readers and visual parity remain open.

## Pointer controls for the placement preview

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8257505040) · [Diagram](placement.py) · [Checks](check_pair.py) · [Trace](placement-drag.txt)

I added drag controls to the [Move and Size preview](#move-and-size-from-the-keyboard). In Move, drag the rectangle. In Size, drag one of the four edge or four corner handles. The preview measures each change from the start of the drag, including after a trip outside the diagram. It uses the same bounds and minimum dimensions as the arrow keys.

Releasing the pointer leaves the preview open. Choose **Apply** or press Enter to request placement through the existing checks. Choose **Cancel** or press Escape to close without applying. The diagram contains no client pixels.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In both launch orders, try dragging the center in Size, shrink to the minimum with a corner, release and cancel. Check that the original bounds remain. Then apply a move followed by a right-edge and upper-left resize. Verify the peer and the original restore position.

My first synthetic Cancel click left the dialog open. I switched to themed buttons and checked the pressed state at the center of each control. The final run passed both launch orders, cancellation after reaching the 200 × 120 minimum, movement, edge and corner resizing and exact restoration. The open Pebble note survived. I verified 47 staged hashes, eleven Home views, eleven app launches, one expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex with the original MIT fixtures, Tk controls and project artwork. This W03.06 check uses synthetic pointer events in the private Xvfb diagram. [Placement and focus limits](#side-by-side-installed-windows) still apply. Direct dragging of application borders, compositor integration, physical input, screen readers and visual parity remain open.

## Running task indicators

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8257829619) · [Taskbar](tasks.py) · [Checks](check_pair.py) · [Trace](task-indicators.txt)

I added a short mark below each running task button. A hidden window has the shortest mark. A shown window has a medium mark, or a longer blue mark if it was the target of the last confirmed shell switch. This records the last successful switch, which can differ from the application currently holding focus. A new launch alone does not change that record. Closing its target clears it.

Hover over a button or use Win+T and the arrows for the app name and text state. Escape dismisses the hint. A task menu temporarily replaces it. The marks use the existing space below the buttons and do not enter the tab order.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In both launch orders check the centered marks and text for shown and hidden tasks, switch to each app and check that a pointer hint doesn’t pull focus back to the shell. After switching to Orbit, launch Sprout and check the long mark stays with Orbit until it exits.

Both orders and all five Switch to checks passed. At 150% the centered marks measured 10, 22 and 36 pixels across. The seven-button group kept its 1,145-pixel width. The note continued in the same buffer. I verified 47 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex, original MIT fixtures, Tk controls and project artwork. This W03.03 check uses synthetic input and private Xvfb. The hints contain shell state only. Live window previews, compositor focus tracking, assistive technology, physical input and visual parity remain open.

## Minimize all and undo

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8258113051) · [Keys](tasks.py) · [Checks](check_pair.py) · [Trace](minimize-all.txt)

I added Win+M for visible paired windows while the shell has focus. Repeating it keeps the first group minimized and can add newly visible windows. Win+Shift+M restores only the windows hidden by that shortcut. A previous manual hide stays in effect. Manually restoring a window or closing it takes it out of the group. Win+D remembers its own group.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Try both launch orders. Minimize both windows, restore the first from its button and hide it with Win+D. Undo Win+M and check that only the second comes back. Win+D should bring back the first. In the pinned Search case, close Pebble during Run. After dismissing Run, undo should bring back only Sprout.

Both launch orders passed, including repeated minimize, early undo refusal, separate Win+D restoration and a previously hidden Pebble. The original note continued in the same buffer. I verified 47 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex, the existing MIT fixtures and project artwork. This W03.06 check uses synthetic keys in private Xvfb with cooperating clients. Each window responds independently. Global shortcuts, physical keyboard mapping, compositor behavior and screen readers remain open.

## Menu for a pinned app

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8258408029) · [Menu](tasks.py) · [Checks](check_pair.py) · [Trace](pin-menu.txt)

I added a menu to the taskbar pin for a closed app. Right-click it or use Win+T, the arrow keys and Shift+F10. Choose Open with O or Unpin from taskbar with U. Escape returns to the opener. Only Open is available while another client is running. A running app still has its own [window commands](#menu-for-a-running-task).

The action belongs to the pin even if Start has a different app selected. Open uses the existing pin launcher. Unpin requests removal of that specific preference and returns focus to Start when the pin disappears. Both actions recheck the package and preference through the existing catalog. Removing a pin leaves the installed app available.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. I checked Escape and removed each fixture’s pin behind the open menu. Sprout’s stale Open created no channel and Pebble’s stale Unpin left the pin absent. A fresh menu opened Sprout by pointer. Both restored pins offered only Open while the other app ran. Keyboard removal affected the intended pin even with the other app selected.

I verified 47 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex, original MIT fixtures and project artwork. This W03.03 check uses synthetic input on private Xvfb. Simultaneous file replacement during catalog operations, physical Menu-key behavior, jump lists, compositor focus and screen readers remain open.

## Menu for an installed Start item

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8258616357) · [Menu](tasks.py) · [Checks](check_pair.py) · [Trace](start-item-menu.txt)

I added a context menu for a closed installed app in the paired Start list. Right-click its row or focus the list and press Shift+F10. O opens the app, P pins or unpins it on the taskbar, and U opens the existing Uninstall confirmation. With one other client running, only Open is available. Setup files, empty space, running apps and Concord Explorer’s separate Home shortcut are outside this menu.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Start with a different app selected. Right-click Sprout and press Escape. Check the selected row, pin it, unpin it and back out of removal. Repeat with Pebble. In each launch order open the second app from its row menu. At the end confirm Orbit’s removal through the same menu.

Both orders passed. Changing the selection blocked Open and a changed pin caused a refresh. Both cancelled removals left the apps registered. The original note continued in the same buffer. I verified 47 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex, original MIT fixtures and project artwork. These W03.02 and W03.03 checks use synthetic input in private Xvfb. The menu checks the final selection and observed state. Replacement with identical state, concurrent catalog writes, physical keyboard input, screen readers and visual parity remain open.

## Notifications and quiet hours

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8258854463) · [Center](notices.py) · [Desktop](tasks.py) · [Checks](check_pair.py) · [Trace](notifications.txt)

In the paired shell, press Win+A or select the speech bubble next to Show desktop. The right-side panel keeps the last five app-ready notices, newest first. Space toggles Quiet hours, Tab reaches Clear all and Close, and Escape returns to the opener. Quiet hours suppresses ordinary banners until switched off or the session ends. The list still updates. Installation prompts, errors and status messages use their existing paths.

Each notice uses only the name of a fixture whose window reported ready. The banner sits beside the heading and closes after five seconds or when a shell dialog opens. The taskbar button uses an original Tk drawing. If the gap is too small for the button, Win+A remains available inside the shell.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Open each app first in turn. From its taskbar button use Win+A, enable Quiet hours and press Escape. Launch the second app. Click the speech bubble and check both messages with no second banner. Turn Quiet hours off and clear the list.

Both orders passed. The button fit beside all eight measured layouts. Run blocked the shortcut. Pebble kept its draft and caret through the exercise. The final list held the latest five launches. I verified 48 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex, the original MIT fixtures and project artwork. W03.07 here covers local shell notices on private Xvfb with synthetic input. There is no notification daemon, external sender, client content, audio routing or saved history. Physical shortcuts, compositor behavior, assistive technology and visual parity remain open.

## Dismiss one notification

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8259095605) · [Center](notices.py) · [Checks](check_pair.py) · [Trace](notice-dismissal.txt)

I added a selectable list to the [local notification center](#notifications-and-quiet-hours). Select a notice and click Dismiss selected, or press Win+A, Shift+Tab to the list, use the arrows and press Delete. The next notice takes its place. At the end of the list the previous item becomes selected. Removing the last item returns focus to Quiet hours and disables both removal buttons.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In the final five entries dismiss the older Sprout notice with the pointer, reopen the panel and verify that the newest Sprout remains first. Move down once and press Delete four times. Escape returns to the shell search field.

The exact order, selection and focus checks passed. I also let the first banner expire without clearing its history, reduced the space next to Show desktop to one pixel and opened the center with Win+A while its button was hidden. Restoring the gap restored the button. I verified 48 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex, original MIT fixtures and project artwork. These W03.07 checks use synthetic input and a deliberately constrained gap on private Xvfb. They cover local notices only. Physical input, screen readers, external senders, exact timer latency and compositor layout remain open.

## Switch to running apps from Start

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8259313172) · [Start](tasks.py) · [Checks](check_pair.py) · [Trace](start-switch.txt)

I extended the [installed Start item menu](#menu-for-an-installed-start-item) to running apps. Right-click a running app or focus its row and press Shift+F10. Choose Switch to for a visible window or Restore and switch for a hidden one. Both use S. This works with both task slots occupied. Running rows use the existing window request, with no launch, pin or uninstall action.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In each launch order switch to the second app from Start, hide the first and restore it through Start. Changing the selection or hiding and showing the target under an open menu should invalidate that choice.

My initial check expected a single request even for a hidden client. That client first acknowledges restoration, then receives activation. I corrected the check to require two requests for a hidden window and one for a visible window. Both orders passed. The peer, launch channels, Run history and ready notices stayed intact. Pebble continued editing the same draft. I verified 48 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex, original MIT fixtures and project artwork. These W03.02 and W03.06 checks use synthetic input on private Xvfb. The check compares the current selection and tracked task identities, phases and request counts. Unobserved changes, compositor focus, physical input, screen readers and visual parity remain open.

## Guest clock and calendar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8259634724) · [Clock and calendar](calendar_panel.py) · [Shared flyout](notices.py) · [Shell](tasks.py) · [Checks](check_pair.py) · [Trace](calendar.txt)

I added a read-only clock to the right of the centered group when there’s space before Notifications. It displays guest time in 24-hour format and the day and month beneath it. Win+Alt+D opens the calendar even when the taskbar is crowded. The calendar shares placement, focus return and dismissal with the notification center.

Click a date or use the arrows to move by day or week. Page Up and Page Down change months, stopping at the last day of a shorter month. Home or Today returns to the guest date. Escape closes the panel. Navigation changes only the selection. The upper line keeps the guest date and time.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Click the clock with one client open. Move through February in a leap year and a common year and across New Year. With two clients, open and close the panel from the task button with Win+Alt+D and check keyboard focus. Try the same shortcut during Run.

The first synthetic click missed the date because the test skipped pointer entry. I added Enter and Motion before pressing the Tk day button and Leave after release. Both launch orders passed. I checked screen bounds and tab order with and without space for the clock. The calendar left the app requests, notices and Run history unchanged. Pebble kept its draft. I verified 49 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest.

I used Codex, original MIT fixtures, project artwork, Tk and the Python standard library. These W03.07 checks use synthetic input on private Xvfb. The calendar uses Monday-first weeks and the guest locale for date labels. Locale preferences, clock synchronization, physical keys, screen readers, compositor behavior and visual parity remain open.

## Space for the clock with two running apps

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8259981300) · [Controls](tasks.py) · [Checks](check_pair.py) · [Trace](compact-close.txt)

I replaced the visible Close button text beside each running app with an original cross drawn in Tk. Each button retains its full action name. Hover over the cross or Tab to it for the label, including the target app. Escape dismisses the hint. Space or a pointer click still requests closure through the existing task channel.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Open Sprout and Pebble in each order. Check the clock with both windows shown, then hide both with Show desktop. Check Tab and reverse Tab across the bar, the focus border and the Close hint. Try Win+Alt+D with the gap before Notifications temporarily reduced to one pixel.

The two-app group measured 895 pixels across in both orders, down from 1,145. The 84-pixel clock fit in all eight measured layouts. In the tightest case it had 129 pixels available. Both Close controls measured 42 pixels wide. Pointer activation closed Pebble once and Space closed Sprout once. Each retired its hint.

The first run stopped before sampling focus pixels. On the fresh run Close Pebble still had the active state after earlier pointer work. I issued synthetic Leave events before the unchanged idle and focus checks. The Close focus border measured 4.49 to 1 against the idle border. The extra crowded-bar trace line matched the old calendar pattern, so I checked the exact five-line sequence against the same archive. The one-pixel shortcut and the original draft passed.

I verified 49 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex, original MIT fixtures and project artwork. These W03.03 checks use synthetic input in private Xvfb. Other widths, translations, physical input, screen readers and reference parity remain open.

## Keyboard access to the notification area

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8260392661) · [Controls](tasks.py) · [Checks](check_pair.py) · [Trace](status-keys.txt)

Press Win+B in the paired shell to focus the first available status control. Left and Right wrap between the clock and Notifications. Enter opens the focused panel. Escape closes it, then a second Escape returns to the control that had focus before Win+B. Tab out to leave that return path. The separate Show desktop strip stays in the Tab order. The shortcut leaves the query and the Run dialog text intact.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Try both launch orders with the original Sprout and Pebble fixtures. Check both flyouts, repeated Win+B, Ctrl-modified keys, Tab, Escape and a disabled clock. Temporarily narrow the gap before Notifications to one pixel while the clock has focus. Then try Win+B with the entire area hidden.

In the private guest, narrowing the gap moved focus to Notifications. Entering the area again skipped the hidden clock. With neither control visible the shortcut left focus on the running app button. Both orders kept the task request counts, command history, query, app channels and notification list unchanged during navigation. The draft survived.

I verified 49 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex, original MIT fixtures and project artwork. This covers local W03.03 and W03.07 keyboard routing with synthetic input on private Xvfb. Global shortcuts, additional tray services, compositor behavior, physical input, screen readers and reference parity remain open.

## Task View for installed windows

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8260636312) · [Window cards](switcher.py) · [Keys](tasks.py) · [Checks](check_pair.py) · [Trace](task-view.txt)

Press Win+Tab in the paired shell to see the open and hidden clients on Desktop 1. The overview uses the guest work area above the taskbar. Each card names the app and its state without reading window contents. Release the keys and the cards stay open. Select with the arrows, Tab or Shift+Tab and press Enter, or click a card. A hidden window restores before it gets the focus request. Escape or Win+Tab returns to the opener. With no clients Win+Tab leaves focus in place.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Open Sprout and Pebble in both orders. Try the second card by pointer. While the overview is open, have the fixture hide the selected first app. Press Enter on that old card, then reopen Task View and select the hidden app again. Check that the last window exiting dismisses its overview.

In the private guest both launch orders passed. A pointer click issued one activation. The stale card issued no request. The fresh selection issued one restore and one activation. Both apps retained their original channels and locks. The extra hide and restore brought Pebble to eighteen hide/show pairs in its edited run, including the final cycle after the draft check. The same buffer continued on line two. Run kept its pending text and grab. The separate Alt+Tab checks still passed.

I verified 49 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex and original MIT fixtures and controls. These W03.06 checks use synthetic input in private Xvfb. Virtual desktops, live previews, global shortcuts, physical input, compositor focus, assistive technology and reference parity remain open.

## Task View on the centered taskbar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8260971063) · [Button](tasks.py) · [Overview](switcher.py) · [Checks](check_pair.py) · [Trace](view-button.txt)

I drew two overlapping windows in Tk and put the button between Start and Concord Explorer. Hover or Tab to it for the label and Win+Tab hint. Click, press Enter or use Space to open the existing Task View. Escape dismisses the hint or returns from the panel. The button becomes available when at least one window is ready, including when both are hidden. It stays out of the numbered app slots and the Win+T ring.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Check both launch orders, keyboard and pointer entry, leaving the panel without switching, then choosing a window. Try the button with no windows, during Run, during a Home operation and while minimizing the pair. Check both directions through the Tab order and the gap before Notifications.

In the private guest the new button measured 42 pixels across. The two-app group grew from 895 to 945 pixels and stayed centered. The 84-pixel clock fit all eight measured layouts with at least 104 pixels available. The button’s focused border measured 4.49 to 1 against its idle border across 248 sampled pixels. Both orders switched to the intended app once and left its peer untouched. Win+Tab and Alt+Tab still passed and the edited buffer survived.

I verified 49 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex, original MIT fixtures and project artwork. These W03.03 and W03.06 checks use synthetic input and local button pixels on private Xvfb. Other widths, physical input, compositor focus, screen readers and reference parity remain open.

## Installed Search on the centered taskbar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8261278828) · [Button](tasks.py) · [Installed Search](commands.py) · [Checks](check_pair.py) · [Trace](search-button.txt)

I added a magnifier drawn in Tk between Start and Task View. Click it or Tab from Start and press Enter or Space. Its hint shows Win+S. Both routes use the installed catalog and the existing confirmation dialog. Search is available with no clients. During a pending window change, another local dialog or a Home operation, the button stays disabled.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Try the pointer before opening any apps. Repeat with the keyboard while Sprout and Pebble are running, once in each launch order. Type the first three letters of the first app, then press Down and Enter. Check the proposed file name and the default Cancel focus. Escape returns to the same query. A second Escape returns to the opener.

All three checks reached the intended confirmation and backed out without changing the channels, request counts, Start selection, filter or command history. The edited buffer survived. I narrowed the gaps beside the two icons and between each app and its Close control. The new button measured 42 pixels wide and the focus border measured 4.49 to 1 against its idle state. The centered group measured 979 pixels with two apps. In the tightest layout the 84-pixel clock had 87 pixels of space, one more than the minimum including its gap. Both launch orders retained the clock, Tab order in both directions, Win+T traversal and numbered app slots.

I verified 49 staged hashes, eleven Home windows, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex, original MIT fixtures and project artwork. These W03.03 and W03.05 checks use synthetic input in private Xvfb. Physical input, compositor focus, screen readers and reference parity remain open.

## Compare the installed taskbar at two scales

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8261687715) · [100% trace](bar-100.txt) · [150% trace](search-button.txt) · [Local comparison](evidence/compare_bars.py)

I used one fresh 100% guest and reused the [Search revision](https://github.com/bsmokeee/ConcordNT/pull/186) at 150%. Both used the same 1280 × 720 display, 49 staged file digests, QEMU, kernel, root image and D09 and D13 input digests. Each guest ran `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` with the [compact setup](#paired-desktop-at-1280-by-720). Only the larger run included `concordnt.pair-scale=1`.

| Shell scale | Sprout text | Two-app group | Search and Task View button width | Minimum spare space | Minimum focus ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100% | 42 px | 663 px | 30 px | 208 px | 4.49 to 1 |
| 150% | 67 px | 979 px | 42 px | 1 px | 4.49 to 1 |

Both launch orders gave the same group width at each scale. Spare space is the gap before Notifications less the clock width and its two-pixel separation. All eight layouts fit. At 150% even two extra pixels of clock width could hide the clock in the tightest layout. Win+Alt+D still opens the calendar in the crowded fixture. Focus ratios compare sampled focused and idle borders.

Run `python -B tests/d04/commands/evidence/compare_bars.py` from the repository root. It compares the two saved transcripts, including five Tab walks, ten focus samples, Search cancellation, Task View entry, draft continuity and the final launch and removal markers. It reads the records as text. It cannot authenticate the original runs or establish the behavior of a later build. I also checked ten in-memory changes covering file and image identities, geometry, traversal, contrast, button behavior and width, draft continuity and guest failure. Each comparison refused the changed record.

I verified the fresh archive digest, inventories, package audits and Wine signature. Eleven Home windows, eleven app launches, the expected lock refusal and three removals passed. I used Codex, original MIT fixtures and project artwork. W03.03, W03.05 and W03.06 remain limited to synthetic input in private Xvfb. Reference measurements, translations, compositor focus, physical input and screen readers remain open.

## Correct an unknown Run entry with Browse

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8261976769) · [Chooser](../shell.py) · [Installed names](commands.py) · [Checks](check_pair.py) · [Trace](run-browse.txt)

From a running app’s taskbar button press Win+R. Enter an unknown name and press Enter again on the error’s OK button. The text stays in the Open field. Alt+B opens Browse. Escape returns to the Browse button with the original text intact. Reopen the list and double-click a file name or select one with the keyboard and press Enter. The quoted name replaces the entry. Press Enter in Run to review the file with Cancel focused. Escape returns to the corrected text. Another Escape returns to the opener.

I added double-click to the same choice handler as Open and Enter. It checks the current chooser and its grab, the selection and the pointer’s position inside the selected label. The installed list supplies names. Picking a name leaves the launch decision to the existing confirmation path.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In each launch order I tried a retired chooser, a cleared selection and clicks below and beside the labels. The unknown entry stayed intact. The pointer and keyboard selected opposite apps, then swapped roles in the other order. Both confirmations named the intended file. The checks left task channels, request counts, Start selection, filter and history unchanged. The edited buffer survived.

I verified 49 staged hashes, eleven Home views, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex and original MIT fixtures. This W03.04 check for the fourth #83 walkthrough covers installed names and synthetic input in private Xvfb. The shared chooser’s separate console route, unrestricted filesystem browsing, physical input, compositor focus and reference parity remain outside this run.

## Unavailable tools in Start, Search and Run

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8262251594) · [Name table](../shell.py) · [Resolution](commands.py) · [Start](tasks.py) · [Checks](check_pair.py) · [Trace](unavailable-tools.txt)

From a running app’s taskbar button use Ctrl+Esc, Win+S or Win+R. Type one of the following and press Enter.

| Name | Alias |
| --- | --- |
| Device Manager | `devmgmt.msc` |
| Network Connections | `ncpa.cpl` |
| Registry Editor | `regedit` |
| Control Panel | `control` |
| Task Manager | `taskmgr` |

Start names the unavailable tool in its status line when there is no result. Search and Run show the same message in a dialog. Press Enter on OK to edit the retained text. Escape from the field returns to the taskbar button. The message uses the existing shell table with ASCII case matching, optional surrounding spaces and one optional pair of double quotes. I left Explorer on its existing Home route. These names add no installed rows, executable targets, command arguments or permissions. #41 owns the Control Panel implementation.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. With Pebble’s edited buffer and Sprout open, I checked the five aliases, five quoted mixed-case titles and four unknown entries in each surface. An unmatched quote, an extra argument and a non-ASCII lookalike kept the generic error, as did an unknown name. I checked focus, text, unchanged Start filter and selection, channels, request counts and history. The editor continued in the same buffer. The existing Home and installed-app routes still ran.

I verified 49 staged hashes, eleven Home views, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex and original MIT fixtures. This #83 check covers messages and synthetic input in private Xvfb. The applets, physical keyboard, assistive technology, compositor and reference parity remain unverified.

## Choose a remembered Run entry

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8262484307) · [Run](../shell.py) · [Installed names](commands.py) · [Checks](check_pair.py) · [Trace](run-history.txt)

Press Win+R from the desktop search field. In Open, press F4 to see this session’s recent entries. Move down once and press Escape to keep the original text. Press Down to reopen the list, then Down and Enter to copy the second entry into Open. Press Enter again to review that name against the current installed list. Escape dismisses the dialog with the text intact. Another Escape returns to the desktop search field.

I bound F4 in Open to the existing combobox’s Down key path. The binding leaves modified keys such as Alt+F4 alone. History still holds at most eight successful Run entries in memory for the session. An entry can outlive its app. The installed list and its existing registration checks still govern launch.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. I used the history from the preceding guest launches. I kept the quoted Orbit entry on Escape, recalled the quoted Pebble name and checked that the review named its file and focused Cancel. After uninstalling Pebble, the same recall showed the missing-app message with OK focused. Neither check started a task, changed history or disturbed the desktop search and selection.

I verified 49 staged digests, eleven Home views, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex and original MIT fixtures. This W03.04 run covers the paired desktop and synthetic input in private Xvfb. The separate console route, physical keyboard, assistive technology, compositor focus and reference parity remain unverified.

## Minimize other windows with Win+Home

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8262682429) · [Task controls](tasks.py) · [Checks](check_pair.py) · [Trace](minimize-others.txt)

In the paired guest desktop, focus a running taskbar button for a visible window. Press Win+Home to leave that window shown and minimize the other one. Press it again on the same button to restore the peer. A window hidden manually stays hidden. If you restore a peer yourself, the shortcut forgets that hide. Closing the original window also clears its association.

I kept the binding on the running task buttons. The shell checks the current task, focus, visibility, modifiers and outstanding actions. The hidden task remembers the exact task that requested the hide. Win+D and Win+M keep their separate groups. When a restore finishes, the shell checks the return button and leaves a new local focus or grab alone.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. I ran the shortcut from both Sprout and Pebble. I checked Ctrl and Shift variants, a repeat during each transition, Win+Home in Run, Escape and focus on undo. I used Win+D from Sprout and Win+M from Pebble to hide the remaining window, then restored each group independently. Both orders preserved a later manual hide, task identities, locks, history and search. Pebble continued in the same edited buffer.

I verified 49 staged hashes, eleven Home views, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex and original MIT fixtures. This W03.03 and W03.06 check uses synthetic input in private Xvfb. It covers at most two installed tasks. System-wide shortcuts, actual compositor focus, physical input, assistive technology and reference parity remain open.

## Concord Explorer on the centered taskbar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8262916451) · [Taskbar](tasks.py) · [Checks](check_pair.py) · [100% trace](explorer-button-100.txt) · [150% trace](explorer-button.txt)

I drew a tabbed folder with a dark rim and gold pocket in Tk for the original Concord Explorer button. Hover or focus it to see “Concord Explorer (Win+E)”. Escape dismisses the hint and keeps focus. Ctrl+Escape still opens Start. The button keeps its name, place in the Tab order and existing Home handler. The Start cutout is unchanged.

I used two fresh offline guests with the [compact 1280 × 720 recipe](#paired-desktop-at-1280-by-720) and `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. Only the 150% guest had `concordnt.pair-scale=1`. I compared the new traces with each other and measured the earlier [text-button traces](#compare-the-installed-taskbar-at-two-scales) separately.

| Shell scale | Folder icon | Button width | Two-app group before → now | Minimum spare clock space before → now |
| --- | ---: | ---: | ---: | ---: |
| 100% | 12 px | 30 px | 663 → 564 px | 208 → 257 px |
| 150% | 18 px | 42 px | 979 → 824 px | 1 → 78 px |

Spare space excludes the clock and the two-pixel gap before Notifications. At each scale I checked eight centered layouts, five Tab walks in both directions and ten focus borders with a minimum sampled contrast of 4.49 to 1. Both launch orders gave the same width. I checked the folder pixels, hover, Win+T, Escape, disabled state, handler refusal and return from pointer and keyboard launches. The edited buffer survived.

To compare this pair from the repository root, pass the new traces explicitly to the [comparison function](evidence/compare_bars.py). The script’s default inputs still cover the older pair.

```python
from pathlib import Path
import sys

folder = Path("tests/d04/commands")
sys.path.insert(0, str(folder / "evidence"))
from compare_bars import compare

print(compare((folder / "explorer-button-100.txt").read_text(encoding="utf-8"),
              (folder / "explorer-button.txt").read_text(encoding="utf-8")))
```

Both guests matched all 49 staged hashes and the same guest inputs. Each passed eleven Home views, eleven app launches, an expected lock refusal and three removals. I verified package inventories, audits, Wine signature and evidence digests. I used Codex and original MIT fixtures and artwork. These W03.03 measurements use synthetic input, English text and private Xvfb. Physical input, compositor rendering, screen readers, translation and reference parity remain open.

## Switch to a running app from Search

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8263281128) · [Search and task handling](tasks.py) · [Checks](check_pair.py) · [Guest trace](search-running.txt)

With both guest apps open, press Win+S, type the first letters of an app and press Down, then Enter. The dialog names the running app and its installed file. Cancel has focus. Escape keeps the search text. Choose Switch for a visible window or Restore and switch for a hidden one. A hidden window must acknowledge restoration before the shell requests focus.

I bound the choice to the original Search dialog, query, selected row and running task. On acceptance the shell checks the registered name again, along with the task identity, visibility and request count. A stale choice stops in Search. The switch path leaves Run history alone and cannot launch a replacement. Run, Explorer Home and opening an app that is absent from the taskbar keep their existing routes.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. I tried each launch order. I changed the query, supplied a withdrawn registration, substituted a copy of the task record and hid and restored a window while the dialog was open. Each attempt returned an error without a switch. The registration and identity substitutions were temporary test doubles. In my first run the restored client took X focus. For the visibility case I returned focus to the original Cancel button and checked the existing grab before invoking the stale confirmation. Fresh reviews switched once to the shown client and restored then switched to the hidden client. Both retained the task channels, locks, app history, notifications and desktop filter. Pebble continued in the same edited buffer.

I verified 49 staged hashes, eleven Home views, eleven app launches, an expected lock refusal, three removals, package inventories, audits, Wine signature and archive digest. I used Codex and original MIT fixtures. This W03.05 and W03.06 check covers synthetic input on a private Xvfb display with stable guest files. Physical input, compositor focus, screen readers and reference parity remain open.

## Switch to a running app from Run

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8269506408) · [Command handling](tasks.py) · [Checks](check_pair.py) · [Guest trace](run-running.txt)

In the paired guest, press Win+R and enter a running app’s name or use Browse to select its installed file. Run shows the app and file with Cancel focused. Escape returns to the entry with the text intact. Choose Switch for a visible window or Restore and switch for a hidden one. The shell waits for the client to acknowledge restoration before requesting focus. Switching leaves the launch history alone.

I reused the Search confirmation and bound it to the Run window and the exact entry text. Approval rechecks the installed registration, running task identity, visibility and request count. An outdated choice returns an error to the same dialog. A successful choice closes both Run and any enclosing Search before activation. A registered app with no running task keeps its launch review.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. The paired checks exercise both launch orders, quoted selections, an uppercase name, direct Win+R and Run opened from Search. Each route checks changed input, withdrawn registration, a copied task and a hide/restore cycle during review. The registration and task substitutions are test doubles. The checks compare request counts, channels, locks, history and the editor’s unsaved buffer.

Both launch orders passed. I verified 49 staged hashes, eleven Home views, eleven launches, one expected lock refusal, three removals, package inventories, audits and Wine inputs. I replaced random launch IDs with `<launch-id>` in the trace. This check used the original MIT fixtures and synthetic input on a private Xvfb display. Compositor focus, assistive technology, physical input and reference parity remain open.

## Review an app with Enter in Search

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8269797549) · [Search](tasks.py) · [Checks](check_pair.py) · [Guest trace](search-prefix.txt)

In the paired guest press Win+S, type `spr` and press Enter. When Sprout is the only result and is highlighted, Search shows its name and installed file with Cancel focused. Escape returns to the typed text. Choose Open for a new instance, Switch for an open window or Restore and switch for a hidden window. Previously a partial name required Down before Enter.

I limited completion to letters and digits in an ASCII prefix of the displayed app name. A match in the middle of a name, a partial Explorer alias or multiple results still require an explicit choice. Run keeps exact lookup. Before launch the shell checks that the text, result list and selection still match the review and that the app has no running task. It also rechecks the installed registration. A switch still requires the same task, visibility and request count.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. The changed-row case replaces the displayed item under an open confirmation while keeping the same selected index. The guest also exercises cancellation, an edited query, a cleared selection, a new launch and restoration in both launch orders.

Enter from the search field opened Sprout once and restored each hidden client in its respective run. The editor continued in the same unsaved buffer. I verified the 49 staged files, eleven launches, the expected lock refusal, three removals, package inventories, audits and Wine inputs. I normalized line endings and replaced random launch IDs with `<launch-id>`. I used Codex and the original MIT fixtures. This W03.05 check covers synthetic keyboard input on private Xvfb. Physical input, compositor focus, screen readers and Windows reference parity remain open.

## Keep Run launch confirmation tied to the displayed entry

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8270339538) · [Confirmation](tasks.py) · [Checks](check_pair.py) · [Guest trace](run-consent.txt)

In the paired guest, open Run with Win+R directly or from Search. Choose an installed app and press Enter. Cancel has focus. If the entry changes during review, Open now reports the change and returns to the edited field after OK. Press Enter again to review the current choice. This also applies when the new spelling resolves to the same app. Previously the launch path rechecked the original string alone.

The paired shell checks that the Open button belongs to the current confirmation and that the confirmation still holds the local input grab. Run compares the exact text. Search keeps its query, rows and selection checks. Both refuse a new launch if the app now has a task. The existing registration and file checks still apply.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. I moved the grab to the parent and invoked Open in direct Run, nested Run and Search. Each left the parent in control. After restoring the grab, I replaced the quoted Sprout file with Pebble in direct Run and with the uppercase Sprout title in nested Run. Both required a new confirmation. Escape preserved the outer Search query. The fixture changes the controls programmatically on private Xvfb. I did not observe a user typing through a modal prompt.

I checked unchanged task channels and history on refusal, fresh launches in both orders, the same unsaved editor buffer and three removals. The trace normalizes line endings and random launch IDs. I used Codex with existing original MIT fixtures. W03.04 and W03.05 remain open for physical input, compositor focus, assistive technology and Windows reference comparison.

## Restore then minimize with Win+Down

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8270836083) · [Keys](tasks.py) · [Checks](check_pair.py) · [Guest trace](down-minimize.txt)

Use Win+T and the arrow keys to focus a running app in the paired taskbar. Press Win+Up to maximize it. Win+Down restores the original window bounds first. Press Win+Down again on the focused button to minimize just that app. Space shows it again. I used the [Windows keyboard reference](https://support.microsoft.com/en-us/windows/keyboard-shortcuts-in-windows-dcc61a57-8ff0-cffe-9796-cb9706c75eec) for the minimize shortcut. The shell only handles it on the focused task button.

I kept the existing single-window hide request separate from group undo. A delayed menu Restore with no saved bounds still does nothing. The check supplies that call directly, tries Ctrl and Shift with Win+Down, then sends two plain Win+Down events before the hide completes. It requires exactly one hide. Another Win+Down and Win+Shift+M leave the app hidden. The other window keeps its bounds.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. I checked both launch orders with Sprout and Pebble, including task identity, locks, empty request channels after restore, unchanged history and the unsaved note. The trace normalizes line endings and random launch IDs. I used Codex with the original MIT fixtures. This W03.06 check uses synthetic input on private Xvfb. Physical keys, compositor shortcuts, assistive technology and Windows reference parity remain open.

## Switch directly with Alt+Esc

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8271287996) · [Keys](tasks.py) · [Checks](check_pair.py) · [Guest trace](alt-escape.txt)

With Sprout and Pebble both visible, use Win+T and the arrow keys to focus one running task button. Press Alt+Esc. The other app receives focus directly. Refocus its task button and repeat to return. Alt+Tab still opens the chooser. If either app is hidden, Alt+Esc from either button leaves it hidden.

I used the [Windows keyboard reference](https://support.microsoft.com/en-us/windows/keyboard-shortcuts-in-windows-dcc61a57-8ff0-cffe-9796-cb9706c75eec) for cycling in opening order. With two open windows, the next one is always the other app. The shell uses the existing activation request. It listens on the running buttons only, so a client holding focus keeps its own keyboard input.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. In each launch order I checked Ctrl+Alt+Esc, hidden windows, duplicate key events before the reply and a return trip with both lock bits set. Each successful switch sent one request. I checked task identity, focus, chooser order, locks, empty request channels, history and the unsaved note. The trace normalizes line endings and random launch IDs.

I used Codex with the original MIT fixtures. W03.06 remains open. The test uses synthetic input on private Xvfb. It does not cover larger window sets, system-wide key handling, physical input, assistive technology or Windows reference parity.

## Use keypad Enter to review a launch

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8271503583) · [Fields](tasks.py) · [Checks](check_pair.py) · [Guest trace](keypad-review.txt)

In the paired shell, open Search with Win+S and type `Spr` with Sprout as the single selected match. Press keypad Enter. The Open program dialog names Sprout and focuses Cancel. Escape returns to the field. Return opens the same review. For Run, use Win+R from the shell or from Search and enter the quoted installed filename.

Both keys check the active field, keyboard focus and the local grab. Caps Lock and Num Lock are allowed. Other modifiers leave the review closed. Run invokes its existing OK button so a blank entry remains disabled. Search keeps its existing rules for completing one selected name. Neither key accepts the confirmation from the entry field.

Use the [compact 150% recipe](#paired-desktop-at-1280-by-720) and run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. I checked all three routes with Ctrl+Shift, a released grab, both lock bits, cancellation and a second review. The edited-entry and displaced-confirmation checks still run. I checked that dismissal preserved the task channels and history.

I used Codex with the original MIT fixtures. The trace normalizes line endings and random launch IDs. These W03.04 and W03.05 checks use synthetic key events on private Xvfb. They cover the two text fields. Hardware key maps, assistive technology and reference Windows behavior remain unverified.

## Local AppData in Run and Search

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8271717156) · [Resolver](tasks.py) · [Checks](check_pair.py) · [Guest trace](local-folder.txt)

In the paired shell, use Win+R or Win+S after installation. Type `%LOCALAPPDATA%\Sprout.exe` or `"%LOCALAPPDATA%\Orbit.exe"` and press Enter. Both accept ASCII case changes and one pair of quotes. Review the app name and installed filename. Cancel has focus. An open app offers Switch or Restore and switch. Changing the entry while reviewing it requires a new confirmation.

The [Sprout installer](../../d03/fixture.c) and [Orbit installer](../../d03/orbit.wxs) both target [Local AppData](https://learn.microsoft.com/en-us/windows/win32/shell/knownfolderid#folderid_localappdata). I matched those two complete spellings to their registered filenames. The usual catalog check runs again at confirmation. The resolver reads no host environment values and never opens the typed path. General variable expansion, subfolders, other locations, arguments and installer names remain unsupported. The native Pebble fixture keeps its existing name.

Run the [compact 150% recipe](#paired-desktop-at-1280-by-720) with `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh`. I checked six unsupported inputs and an edit from the alias to the same basename in each field. Nested Run restored the same Sprout window. Orbit launched beside Pebble and kept its quoted entry in Run history. An initial check mistook Pebble’s removal for Orbit’s. I separated their checks and verified Orbit’s registration at both steps. Its entry still reached confirmation after Pebble’s removal and reported no match after Orbit’s own removal.

I used Codex with the existing MIT fixtures. The trace normalizes line endings and random launch IDs. This W03.04 and W03.05 evidence uses synthetic input on private Xvfb. It covers the local catalog only. Physical input, accessibility and Windows reference behavior remain open.

## Check a compact run against a checkout

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8272039139) · [Read-only checker](evidence/verify_pair.py) · [Example trace](local-folder.txt)

From the repository root, use Python 3 with a checkout containing the same staged bytes as the trace. For the [Local AppData revision](https://github.com/bsmokeee/ConcordNT/commit/73320b1e8cf05c577ac6f0dcf10032ec7e8dfc7a), the checker was added immediately afterward without changing those inputs.

```sh
python3 -I -B tests/d04/commands/evidence/verify_pair.py local-folder.txt
```

Pass a trace filename in this directory. The checker uses a fixed list of guest files and reads the corresponding repository files directly. It maps the guest’s `d03/app-state` to `tools/app-state` and the other `d03/` entries to `tests/d03/`. The D09 and D13 input list hashes are separate. Changed bytes, including line-ending conversions in staged source files, can cause a mismatch.

| A pass checks | Still needs separate evidence |
| --- | --- |
| 49 staged file hashes and both input lists | Actual package downloads, guest archive, signatures and build provenance |
| Both launch orders at 1280 × 720 or 1920 × 1080 at the declared 100% or 150% scale, lock and survivor messages, unsaved note and third-window refusal | Per-feature checks, pixel comparisons, physical input and accessibility |
| Eleven normalized successful process records, one refused Sprout record, three ordered removals and the terminal success records | Actual execution, complete privacy review and independent review of the exact change |

I used Codex and the original MIT fixtures. With the Local AppData files, the example passed and [the preceding trace](keypad-review.txt) failed on changed source. In a separate comparison I supplied source bytes from its own revision via `git show` and that trace matched. I checked 23 rejection cases in memory including the stale trace, altered or missing hashes, repeated and unlisted paths, an exposed launch ID, a changed app count, removal failure and truncated output. A directory argument was also refused.

This check compares selected records with local inputs. It cannot authenticate a trace. Use the [guest recipe](#paired-desktop-at-1280-by-720) to exercise changed runtime code. Keep the original trace with its own source revision.

## Compare Local AppData runs at two scales

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8272106130) · [100% trace](local-folder-100.txt) · [150% trace](local-folder.txt) · [Comparison](evidence/compare_bars.py)

I reused the reviewed 150% run from [#200](https://github.com/bsmokeee/ConcordNT/pull/200). I booted one fresh offline guest with the same image at 100%, keeping the compact flag and omitting only `concordnt.pair-scale=1`. I ran `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` per the [compact recipe](#paired-desktop-at-1280-by-720). All 49 staged file hashes, both input lists, QEMU, kernel and root image match across scales.

From the repository root at this revision, check each trace against the checkout and then compare the recorded measurements.

```sh
python3 -I -B tests/d04/commands/evidence/verify_pair.py local-folder-100.txt
python3 -I -B tests/d04/commands/evidence/verify_pair.py local-folder.txt
python3 -I -B tests/d04/commands/evidence/compare_bars.py --local-folder
```

| Scale at 1280 × 720 | Sprout text | Two-app group | Search and Task View button width | Minimum spare space | Minimum sampled focus contrast |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100% | 42 px | 564 px | 30 px | 257 px | 4.49 to 1 |
| 150% | 67 px | 824 px | 42 px | 78 px | 4.49 to 1 |

The group stayed centered within one pixel in all eight arrangements per scale. Spare space is the smallest remaining gap after allowing for the status controls and their spacing. The same ten focus samples and five keyboard walks matched by name and order. Both runs restored Sprout, kept the edited Pebble buffer and refused the Orbit history entry after its removal. Each ended with eleven successful launches and all three removals.

Without the option the comparator still uses the [earlier Search pair](#compare-the-installed-taskbar-at-two-scales). I checked mixed or invalid scale records and incompatible pairs in memory. I used Codex and the original MIT fixtures. This measures synthetic interactions on private Xvfb. The comparison does not cover 1920 × 1080, translated labels, screen readers, physical input or Windows reference parity.

## Compare both installed desktop sizes and scales

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8272286291) · [Guest runner](run.sh) · [Workflow](check_pair.py) · [Comparison](evidence/compare_bars.py) · [Design brief](https://github.com/bsmokeee/ConcordNT/issues/83)

I used one guest image and four fresh offline boots. Follow the [paired Home setup](#wine-with-an-installed-app-running) and select one size below. Add `concordnt.pair-scale=1` only for 150%. Run `timeout -k 10 860 /bin/bash /lab/tests/d04/commands/run.sh` once per boot. The runner and the Python checks both reject conflicting sizes. Without a size flag the paired runner retains its earlier defaults of 1280 × 800 at 100% and 1920 × 1080 at 150%.

| Trace | Display flag | Shell scale | Sprout text | Two-app group | Search and Task View button width | Minimum spare space |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [1280 × 720](display-compact100.txt) | `concordnt.pair-compact=1` | 100% | 42 px | 564 px | 30 px | 257 px |
| [1280 × 720](display-compact150.txt) | `concordnt.pair-compact=1` | 150% | 67 px | 824 px | 42 px | 78 px |
| [1920 × 1080](display-wide100.txt) | `concordnt.pair-wide=1` | 100% | 42 px | 564 px | 30 px | 577 px |
| [1920 × 1080](display-wide150.txt) | `concordnt.pair-wide=1` | 150% | 67 px | 824 px | 42 px | 398 px |

At each scale the wider display added 320 px of minimum spare room on the right. The group stayed centered within one pixel across eight arrangements per boot. Each trace recorded the same ten named focus samples with minimum contrast 4.49 to 1 and the same five forward and reverse Tab walks. Both launch orders, the unsaved Pebble edit, the Orbit history check after removal and all three removals passed each time.

From the repository root at [dd22856](https://github.com/bsmokeee/ConcordNT/tree/dd228563b98ac6849fba9771cfc97787da6010f2), compare the recorded layouts and use the [checkout checker](#check-a-compact-run-against-a-checkout) on each trace.

```sh
python3 -I -B tests/d04/commands/evidence/compare_bars.py --display-grid
for name in compact100 compact150 wide100 wide150
do
    python3 -I -B tests/d04/commands/evidence/verify_pair.py "display-$name.txt" || exit 1
done
```

I checked the 49 staged inputs, both input lists, guest binaries and root image across all four runs. I exercised all eight size and scale flag combinations in isolated shell and Python selection checks. The two conflicting combinations stopped. I also checked 50 mismatched comparisons and trace inputs in memory. The earlier comparator modes remain available.

I used Codex and the original MIT fixtures. The guest used synthetic input and private Xvfb. These measurements cover shell scale and the named focus samples. They leave physical monitors, per-monitor scaling, screen readers, long translated labels, high contrast, reduced motion and Windows reference comparisons open.

## Keep long taskbar hints on screen

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8272912725) · [Shell](tasks.py) · [Keyboard and pointer checks](check_pair.py) · [Design brief](https://github.com/bsmokeee/ConcordNT/issues/83) · [W03.03 and W03.05](https://github.com/bsmokeee/ConcordNT/issues/88)

At 1280 × 720 and 150%, the beginning of each single-line German hint fell outside the desktop. Search lost 189 px at the left edge. I set the line wrap target to 260 px at 100% and 390 px at 150%, plus the label's padding and border. Keeping the original font and wrapping the text preserves both the shortcut and the size of each icon button.

To measure the effect I used the same label twice per keyboard stop. I disabled wrapping to measure the previous layout, then restored it and checked the full label inside every parent and the screen. The table shows the left edge in pixels before and after wrapping. Negative positions extend past the left edge.

| Trace | Scale | Search (Win+S) | Task View (Win+Tab) | Explorer (Win+E) |
| --- | ---: | ---: | ---: | ---: |
| [1280 × 720](labels-compact100.txt) | 100% | 95 → 287 | 131 → 324 | 189 → 364 |
| [1280 × 720](labels-compact150.txt) | 150% | −189 → 129 | −139 → 168 | −59 → 211 |
| [1920 × 1080](labels-wide100.txt) | 100% | 415 → 607 | 451 → 644 | 509 → 684 |
| [1920 × 1080](labels-wide150.txt) | 150% | 130 → 449 | 180 → 487 | 260 → 531 |

At 150% the unwrapped widths differed by 1–3 px between displays. The wrapped Task View label measured 389 px and 391 px. The [comparison](evidence/compare_bars.py) checks that the center follows the icon by exactly 320 px on the larger screen and that the height stays the same at each scale. Both launch orders gave identical results on each display.

### Walk the three icons

1. With both Sprout and Pebble open, focus Start. Press Tab to reach Search, Task View and Explorer. At each stop check the complete German action and shortcut above the button. Escape hides the hint and leaves focus on the button.
2. Tab once more to the first running app. Use Shift+Tab to revisit the three hints and return to Start. Hover over each icon and leave it. Focus stays on Start.
3. Tab to Search. Enter opens the search field. Escape returns to the same button. The check restores the original captions and focus. It compares the button positions and widths, selection, filter, history, launch directories and task requests with their initial values.

I used the [same four boot options](#compare-both-installed-desktop-sizes-and-scales) with one rebuilt image. Both launch orders must produce the same readings. To compare these traces and check their inputs at [fa7cabe](https://github.com/bsmokeee/ConcordNT/tree/fa7cabeb2beaf3d9c7b2d462ff489aba5f106394), run the following from the repository root.

```sh
python3 -I -B tests/d04/commands/evidence/compare_bars.py --display-grid labels
for name in compact100 compact150 wide100 wide150
do
    python3 -I -B tests/d04/commands/evidence/verify_pair.py "labels-$name.txt" || exit 1
done
```

The earlier `--display-grid` option still compares [the original traces](https://github.com/bsmokeee/ConcordNT/tree/dd228563b98ac6849fba9771cfc97787da6010f2/tests/d04/commands). Use their own checkout for input verification.

I used Codex, original MIT samples and synthetic input under private Xvfb. The test supplies three German descriptions to the existing buttons. It leaves the default interface in English. Locale selection, other writing systems, screen readers, high contrast, reduced motion and comparisons against Windows remain open.

## Keyboard focus at the clock and desktop edge

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8273468653) · [Button style](tasks.py) · [Pixel checks](check_pair.py) · [Comparison](evidence/compare_bars.py) · [W03.03 and W03.07](https://github.com/bsmokeee/ConcordNT/issues/88)

With Sprout and Pebble running, focus the first task. Press Win+B to reach the clock, Right to reach Notifications and Tab to reach Show desktop. The test returns focus to the first task when the measurement finishes. The existing checks also exercise both flyouts, Escape, arrow navigation and skipping a disabled clock.

I changed the focused border from dark blue to black on enabled taskbar buttons. The minimum focus contrast for the ten samples from the [previous guest](https://github.com/bsmokeee/ConcordNT/tree/fa7cabeb2beaf3d9c7b2d462ff489aba5f106394/tests/d04/commands) rose from 4.49:1 to 7.48:1. The new status samples also measured 7.48:1 in each launch order. There was no earlier pixel measurement for the status controls.

| Guest trace | Scale | Clock pixels | Notifications pixels | Show desktop pixels |
| --- | ---: | ---: | ---: | ---: |
| [1280 × 720](contrast-compact100.txt) | 100% | 344 | 208 | 220 |
| [1280 × 720](contrast-compact150.txt) | 150% | 524 | 308 | 316 |
| [1920 × 1080](contrast-wide100.txt) | 100% | 344 | 208 | 220 |
| [1920 × 1080](contrast-wide150.txt) | 150% | 524 | 308 | 316 |

Each number counts sampled border pixels on one button. The guest compares two rows or columns at each edge, omitting the corners, against those same pixels without keyboard focus. It checks the unrounded ratio against a 7:1 target, button position and size, movement of the border between controls, and restoration of the idle appearance. The center scan skips the changing clock text. The test saves no screen images.

An initial keyboard test also sent pointer Leave events. Two 1280 × 720 runs at 100% stopped at the later Show desktop check. A diagnostic run recorded an enabled button, a hover and a visible hint while Search had focus. I removed the synthetic pointer events from the keyboard sample, checked the absence of a hover and hint after focus returned, and retained the later edge assertion and separate pointer test. I rebuilt the image and reran all four settings.

Use the [same four boot options](#compare-both-installed-desktop-sizes-and-scales) at [19aa182](https://github.com/bsmokeee/ConcordNT/tree/19aa1827f9b6f6b356be423ba4a04cff680b07cb). Then run these checks from that repository root.

```sh
python3 -I -B tests/d04/commands/evidence/compare_bars.py --display-grid contrast
for name in compact100 compact150 wide100 wide150
do
    python3 -I -B tests/d04/commands/evidence/verify_pair.py "contrast-$name.txt" || exit 1
done
```

I used Codex, original MIT samples and a private 24-bit Xvfb display. The measurement covers the change at the sampled pixels. Contrast against surrounding surfaces, a full high contrast theme, assistive technology, physical input and comparisons with Windows remain open.

## Keep editing after a taskbar close

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8274402426) · [Pebble](../native/pebble.c) · [Taskbar](tasks.py) · [Guest check](check_pair.py) · [Recorded workflow check](evidence/verify_pair.py)

Previously the taskbar's Close action discarded Pebble's unsaved test note immediately. In the installed desktop study the native GTK editor now checks its modified flag and asks whether to discard the note. **Keep editing** has initial focus and is the default. Closing the question also keeps the note. **Discard** closes the editor. An unchanged note closes without a question.

The editor owns the modal window and its buttons. The taskbar disables both actions for that task while waiting. A cancelled close returns the same running task to the bar after the editor has mapped its window again. The launcher keeps its lock. The taskbar does not read the buffer or infer a successful close from the initial request.

### Recorded sequence

| Step | What the guest checks |
| --- | --- |
| Open Pebble, make the fixed edit and switch to Sprout | Both app locks remain held. The original note has an insertion point at character 10 on line two. |
| Request Close and dismiss the question | The prompt is modal, belongs to Pebble and has both buttons mapped. Repeated Close sends no second request. The same task returns with the editor focused. |
| Request Close again and choose Keep editing | A leftover discard signal numbered for the first question stays untouched. The task buttons return. Sprout gets no new request. |
| Continue typing | GTK checks the same buffer object, exact unsaved text and caret with no intervening text change. One inserted character moves the caret to 11. |
| Request Close a third time and choose Discard | Pebble exits and releases its lock. Sprout remains usable. Three later Pebble launches each open a blank buffer. |

I used the [paired guest setup](#wine-with-an-installed-app-running) with `concordnt.note=1` and the [four display settings](#compare-both-installed-desktop-sizes-and-scales). From a trusted checkout run the [installed desktop check](../README.md#review-the-installed-desktop). It requires the decisions, acknowledgements, clean exits and blank starts in order alongside the earlier keyboard, layout and removal checks.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](draft-compact100.txt) | [Wide trace](draft-wide100.txt) |
| 150% | [Compact trace](draft-compact150.txt) | [Wide trace](draft-wide150.txt) |

I used Codex and the original MIT samples. In [#207](https://github.com/bsmokeee/ConcordNT/pull/207) I used synthetic taskbar keystrokes on private Xvfb. Pebble's own driver closed the dialog or emitted the chosen button's GTK signal after mapping. The [later paired runs](#keyboard-choices-for-an-unsaved-note) use keyboard events inside the question. The original driver uses numbered filenames in the trusted per-launch directory for the fixed edit. They distinguish these successive questions within a run and assume a trusted writer. The trace omits note text. No file save, crash recovery, hostile-writer protection, physical input or general application support is established. The guest still reports missing DRI3 acceleration under Cairo.

## Review the interrupted edit

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8274963164) · [Four recordings from #207](#keep-editing-after-a-taskbar-close) · [Installed desktop check](../README.md#review-the-installed-desktop)

Both launch orders include keyboard switching. Only the second has an unsaved note. I used Codex to check the following sequence between the edit and the first close question in each recording.

1. Pebble shows a banner and returns from Win+A. The editor hides before the one refused Sprout launch. Win+T and Enter restore the editor. The fixture hides it again and checks that the failure left no task or history entry.
2. Sprout opens beside Pebble. The guest checks Quiet hours, clearing notifications and returning from the status area with the keyboard.
3. Focus moves to Sprout and back to Pebble. Alt+Tab, Alt+Esc and Task View return to Pebble. Search, Run and Start restore the same editor before the [close decisions](#keep-editing-after-a-taskbar-close).

Previously I could move the failed launch before the edit or remove the keyboard return from a copy of any recording and still pass the check. Both changes now fail. I reused the four matching guest runs because the checker lives outside the staged image. It checks consistency of trusted logs. The exercise uses sample apps and synthetic input. It leaves real audio switching, a real game and physical input open.

## Change a simulated output while editing

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8275026275) · [Action center](notices.py) · [Guest check](check_pair.py) · [Installed desktop check](../README.md#review-the-installed-desktop)

While Pebble has an unsaved note and Sprout is running, open **Win+A**. The **Sound output (simulated)** section holds two example outputs in memory. Each starts at 54. Closing the panel retains both levels for the current desktop session. The later [taskbar Sound flyout](#open-sound-from-the-taskbar) shares those settings.

| With two notices and Quiet hours on | Result |
| --- | --- |
| From Quiet hours, Tab through Dismiss selected and Clear all to the output list. Press Down, Tab and Right. | Headphones changes to 55. Speakers stays at 54. |
| Press Shift+Tab, then Escape. | Focus returns from the output list to Pebble’s taskbar button. |
| Open Win+A again. Click Speakers. Tab to Volume. Press Home and Left, then End and Right. | Headphones was still selected at 55 on reopening. Speakers starts at 54 and stops at 0 and 100. |
| Click Headphones and press Escape. | Headphones is still at 55. Both tasks retain their locks and request counts. Quiet hours and notification history are intact. |

The [interrupted edit](#review-the-interrupted-edit) continues. The same editor buffer and insertion point survive both visits. The desktop check requires both sound records after the successful second launch and before clearing notifications.

I used the [paired guest setup](#wine-with-an-installed-app-running) and [four display settings](#compare-both-installed-desktop-sizes-and-scales) with the same options as the [draft runs](#keep-editing-after-a-taskbar-close). Each run checks that the panel fits above the bar and that the title, both list rows and the slider fit.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](sound-compact100.txt) | [Wide trace](sound-wide100.txt) |
| 150% | [Compact trace](sound-compact150.txt) | [Wide trace](sound-wide150.txt) |

I used Codex and original MIT fixtures on private Xvfb. The keys and pointer clicks are synthetic. These controls neither query nor change an audio device. The [D02 signal test](../../d02/README.md) is separate. Real routing, playback, a game, physical input, assistive technology and visual parity remain open.

## Keyboard choices for an unsaved note

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8275664975) · [Editor](../native/pebble.c) · [Guest focus and keys](guest_focus.py) · [Paired test](check_pair.py) · [Installed desktop check](../README.md#review-the-installed-desktop)

I used the same [paired guest setup](#wine-with-an-installed-app-running) and [four display settings](#compare-both-installed-desktop-sizes-and-scales) as the [sound runs](#change-a-simulated-output-while-editing). In this workflow Pebble owns the close dialog. Keep editing is both focused and the default each time. Escape closes the question and keeps the note, even with focus on Discard. GTK handles tabbing and button activation.

| From the taskbar's Close button | What happens in the editor |
| --- | --- |
| Space, Tab, Escape | Tab reaches Discard. Escape returns to the same editor without activating that button. |
| Space, Enter | Enter activates Keep editing. The same buffer still contains the original unsaved edit. Typing moves the caret from 10 to 11 on the second line. |
| Space, Tab, Space | Space activates Discard. Pebble exits and releases its lock. Sprout remains responsive. |

The taskbar uses synthetic Tk events. For the question itself the paired guest now sends the three fixed key sequences through XTEST on its private Xvfb display. The test first checks that a missing question refuses input. After the editor reports a mapped modal, the driver checks for a unique mapped editor and dialog with matching transient parent. It supplies focus on the bare display, checks the target before each key and supplies the return to the shell. The GTK trace records the decision key and focused control. Earlier note-only runs without the paired focus driver still use the [button signals](#keep-editing-after-a-taskbar-close).

On my first compact 150% run, all three decisions worked, but the driver then forced focus onto Sprout. That overrode the shell's return to Search. I changed the driver to use the shell’s remembered focus destination after exit and kept the existing Search assertion. After either decision to keep the note, the test driver returns to Pebble’s taskbar button.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](keys-compact100.txt) | [Wide trace](keys-wide100.txt) |
| 150% | [Compact trace](keys-compact150.txt) | [Wide trace](keys-wide150.txt) |

I used Codex, original MIT fixtures and the existing guest libraries. I staged no new dependencies. Run only in the disposable guest. Window titles and focus checks assume trusted clients on a private display. They do not authenticate a window or exclude a competing focus change. Physical input, window manager policy, assistive technology, visual parity, saving and crash recovery remain open.

## Play Rain Garden and return to the draft

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8276436586) · [Win32 sample](../taskbar/sample.c) · [Guest driver](check_pair.py) · [Installed desktop check](../README.md#review-the-installed-desktop)

I added a small offline game to the installed Sprout fixture for the [work, game and return scenario](https://github.com/bsmokeee/ConcordNT/issues/83). Use the arrows to move the green seedling, collect both blue drops and reach the gold flower. Stones block movement. **R** starts a new game.

| Starting board | | | | |
| --- | --- | --- | --- | --- |
| Seedling | Stone | · | · | Flower |
| · | Drop | · | Stone | · |
| · | Stone | · | Stone | · |
| · | · | · | Drop | · |

### Walkthrough

1. Leave the edited note open in Pebble. After the [failed launch and return](#review-the-interrupted-edit), open Sprout. Left hits the boundary and Right hits a stone. Down, Right collects the first drop at move 2.
2. Open Win+A. Change the [simulated output and volume](#change-a-simulated-output-while-editing) and check Quiet hours and notification history. Show, hide and restore the two apps. Return to Sprout using **Switch to**.
3. Down still hits the stone below the first drop. The same window retains the first drop and move count. Right, Down, Down, Right collects the second drop at move 6. Right and three Up presses reach the flower at move 10. A further Down leaves the completed board unchanged. R resets it.
4. Switch back to Pebble. The [close dialog](#keyboard-choices-for-an-unsaved-note) lets the editor keep the original buffer and insertion point. Continue typing, then deliberately discard the sample edit. Finish the existing removal checks.

### Reproduce in the disposable guest

Add `concordnt.garden=1` to the [paired keyboard runs](#keyboard-choices-for-an-unsaved-note), including `concordnt.paired-home=1`. The [build script](run.sh) adds the game only to Sprout. Without the option it retains the plain readiness label. Orbit and the D03 installer source stay unchanged. The guest uses its existing Win32 controls and GDI libraries.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](garden-compact100.txt) | [Wide trace](garden-wide100.txt) |
| 150% | [Compact trace](garden-compact150.txt) | [Wide trace](garden-wide150.txt) |

On the private Xvfb display the driver supplies initial focus to Sprout, then checks the original X window before each synthetic key. The game handles Win32 key messages for its own focused window. For each of the 15 inputs it must complete a board paint and report the expected tile, collected drops, move count and completion state on the existing per-launch test channel. No game progress is saved.

I used Codex and original MIT fixtures and drew the game with simple shapes. The test checks a single sample and trusted guest inputs. It leaves pixel accuracy, physical input, accessibility technology, real sound, frame timing, accelerated rendering and other games open.

## Type after returning to the note

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8277031192) · [Pebble](../native/pebble.c) · [Private keyboard driver](guest_focus.py) · [Review the installed desktop](../README.md#review-the-installed-desktop)

Use the [Rain Garden walkthrough and guest options](#play-rain-garden-and-return-to-the-draft) with the current sources. After the game, press Escape with Discard focused, then reopen the question and press Enter on Keep editing. Switch to the same Pebble window. The caret should still be after the word `draft` on line two of the fixed sample.

| Key | Expected word | Character offset within the line |
| --- | --- | --- |
| s | drafts | 11 |
| Backspace | draft | 10 |
| s | drafts | 11 |

Pebble creates the initial three-line sample in memory and places the caret at offset 10. The paired driver now sends the three fixed keys above through XTEST. It checks the focused X window before each key and waits for a separate acknowledgement before continuing. Pebble checks the active text view, original buffer, one change per key, entire expected text, caret and lack of a selection. The test channel carries acknowledgements without the note text. Sprout stays open with no further requests. The final [deliberate Discard](#keyboard-choices-for-an-unsaved-note) and removal checks still run.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](typing-compact100.txt) | [Wide trace](typing-wide100.txt) |
| 150% | [Compact trace](typing-compact150.txt) | [Wide trace](typing-wide150.txt) |

On compact 150% my first activation request after Keep editing failed the desktop switch check. The second attempt stopped at the existing Win32-only focus helper. Both stopped before typing. I kept the [ordinary switch policy](tasks.py) and added a test-only focus transfer to one mapped Pebble window on bare Xvfb. It refuses while a close question exists. After typing, the driver returns to Pebble’s taskbar button. Automatic focus return after the dialog remains open.

I used Codex and the existing MIT fixtures. Earlier note-only runs without paired activation still insert `!` directly into the buffer. Run this check only on the disposable guest’s private Xvfb display with trusted fixtures. Physical keyboards, input methods, assistive technology, saving and crash recovery remain open.

## Keep editing without a second switch

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8277893977) · [Pebble](../native/pebble.c) · [Focus checks](guest_focus.py) · [Installed desktop review](../README.md#review-the-installed-desktop)

Use the [Rain Garden guest options](#play-rain-garden-and-return-to-the-draft). Try to close Pebble from the taskbar after playing. On the first question, Tab to Discard and press Escape. On the second, press Enter on Keep editing. Both actions should put the caret back on line two at offset 10. Type **s**, press **Backspace**, then type **s** again. There is no intervening click or task switch. The third question still checks deliberate Discard.

In this paired fixture, Pebble requests focus once after dismissing the modal. It checks the mapped, active GTK view, original buffer, text and caret before acknowledging the return. The driver remembers the editor’s X window before each question and requires the same window twice. It checks the X server’s keyboard target after each dismissal and before and after every [edit](#type-after-returning-to-the-note). The editor check cannot set focus. It refuses with an outstanding question. The driver can still focus the taskbar for the next action and the matching dialog when necessary on the private display.

My first four compact 150% attempts stopped at the focus check. In the diagnostic runs GTK and the X server agreed on Pebble while Tk still reported its root or the invoking Close button, even after a wait. I removed the extra transfer to the shell during the question. The check now permits only the old Close button or no local Tk focus, with no shell dialog or grab. The Close button must receive zero key presses during the three edits. Each key must produce its exact change in Pebble.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](kept-compact100.txt) | [Wide trace](kept-wide100.txt) |
| 150% | [Compact trace](kept-compact150.txt) | [Wide trace](kept-wide150.txt) |

I used Codex with the existing MIT fixtures. The result covers the trusted private guest with synthetic input. Competing clients, hardware input, compositor behavior, assistive technology, saving and crash recovery remain open.

## Focus contrast inside and outside the ring

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8279066169) · [Style](tasks.py) · [Guest measurements](check_pair.py) · [Installed desktop check](../README.md#review-the-installed-desktop)

I found that the [earlier 7.48 ratio](#keyboard-focus-at-the-clock-and-desktop-edge) could coexist with two black pixels touching across the inner boundary. On the first compact 150% run, the Start button’s black focus ring met a black dot on the inside. The check stopped there at 1.00. I kept the two black border lines and changed the enabled focus dots to blue (`#356e96`). The button size, Start artwork and keyboard order stayed the same.

| Comparison to the black ring | Samples for each control | Minimum measured ratio |
| --- | --- | ---: |
| Change on focus | Same border pixels while unfocused | 7.48 |
| Inside | Adjacent line on all four sides, excluding four pixels at each end | 3.82 |
| Outside | One neighboring bar pixel above the center or immediately left of a status control | 18.66 |

I used 3 as the minimum for the two new comparisons before rounding. The guest takes the darkest inner sample and checks the outside point belongs to the taskbar frame before reading it. It discards the images and logs counts, colors and ratios. The guest still checks that other controls remain unchanged and that moving focus back restores the initial samples.

Each trace covers ten centered button samples plus the clock, Notifications and Show desktop in both launch orders. The [verifier](evidence/verify_pair.py) checks 16 pairs of measurements in order per display. The last column of `--installed` reports the change on focus. Look for `PASS adjacent focus` in the traces for the two neighboring colors.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](adjacent-compact100.txt) | [Wide trace](adjacent-wide100.txt) |
| 150% | [Compact trace](adjacent-compact150.txt) | [Wide trace](adjacent-wide150.txt) |

I used Codex and existing MIT fixtures in the [four private guests](../README.md#plan-fresh-installed-desktop-runs). These samples cover enabled buttons without hover or press. Corners, the rest of the outside perimeter, high contrast themes, physical displays, assistive technology and comparison with Windows remain open.

## Mute one output and keep its volume

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8279767341) · [Action center](notices.py) · [Guest check](check_pair.py) · [Installed desktop check](../README.md#review-the-installed-desktop)

Each [simulated output](#change-a-simulated-output-while-editing) has its own **Mute output** checkbox state. Moving the slider to zero leaves the checkbox alone. Changing the checkbox keeps the slider where you left it. Closing Action center retains both settings until the desktop session ends.

1. With the draft open and [Rain Garden](#play-rain-garden-and-return-to-the-draft) paused at move 2, open **Win+A**. Select Headphones and set Volume to 55. Press Tab and Space to mute. Press Shift+Tab twice to return to the output list, then Escape to return to Pebble’s taskbar button.
2. Reopen **Win+A**. Headphones still shows 55 with the box checked. Click Speakers. Its box stays clear as you move the slider from 54 to 0 and then 100. Click **Mute output** twice. Speakers returns to unmuted at 100. Select Headphones again and check that it remains muted at 55.
3. Close the panel, clear notifications, finish the game and switch back to Pebble. Both output settings survive. The [trace verifier](evidence/verify_pair.py) checks both mute records in order during the interrupted edit.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](mute-compact100.txt) | [Wide trace](mute-wide100.txt) |
| 150% | [Compact trace](mute-compact150.txt) | [Wide trace](mute-wide150.txt) |

I used Codex and original MIT fixtures in [four offline guests](../README.md#plan-fresh-installed-desktop-runs). The controls affect only the preview. Real audio routing, playback, device changes and persistence across sessions remain outside this check.

## Check mute at the volume slider

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8280353125) · [Action center](notices.py) · [Guest check](check_pair.py) · [Installed desktop check](../README.md#review-the-installed-desktop)

The simulated slider reads **Volume (muted)** as soon as you reopen Win+A with a muted output selected. The label uses the existing slider, so you can check the setting before tabbing to **Mute output**. You can change the level for later without unmuting.

1. Follow the [per-output mute steps](#mute-one-output-and-keep-its-volume) until you reopen the panel with Headphones muted at 55. Tab to the slider and press Right. The value becomes 56 and the label still says **Volume (muted)**.
2. Tab to **Mute output** and press Enter. The check clears once. The label returns to **Volume** and the value stays at 56. Press Shift+Tab and Left to restore 55, then Tab and Space to mute again.
3. Click Speakers. Its slider reads **Volume** even when you move it to zero. At 100, click the checkbox twice and watch the label change each time. Click Headphones to see **Volume (muted)** at 55. Continue the [game and draft return](#play-rain-garden-and-return-to-the-draft).

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](volume-compact100.txt) | [Wide trace](volume-wide100.txt) |
| 150% | [Compact trace](volume-compact150.txt) | [Wide trace](volume-wide150.txt) |

The [four offline guests](../README.md#plan-fresh-installed-desktop-runs) check the slider label and checkbox together. They compare the font width plus the two focus margins with the mapped slider width. Pixel rendering, screen reader announcements and actual audio remain unverified. I used Codex and original MIT fixtures. Kiro suggested showing mute near the slider.

## Open Sound from the taskbar

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8280965253) · [Sound controls](notices.py) · [Guest check](check_pair.py) · [Installed desktop check](../README.md#review-the-installed-desktop)

Click the speaker just left of the clock, or press **Win+B**, **Left**, **Enter**. The panel opens on **Volume**. Use **Shift+Tab** for the output list, **Tab** from Volume for **Mute output**, and **Escape** to close. With keyboard entry, press Escape again to leave the notification area. The speaker shows a cross when muted. The [volume label](#check-mute-at-the-volume-slider) also states when the output is muted.

Both panels use the same simulated outputs. During the [Rain Garden break](#play-rain-garden-and-return-to-the-draft), the pointer check opens Sound on muted Headphones at 55, reduces the level to 54 and unmutes. Win+A shows that change. Restoring mute at 55 there also restores the cross on the taskbar. Quiet hours and both notices survive the visit. The game and unsaved note continue.

In these [four offline guests](../README.md#plan-fresh-installed-desktop-runs), Sound takes 24 pixels at 100% and 36 at 150%, plus a two-pixel gap before the clock. In the crowded example, only one pixel remains before the clock. Sound hides, keyboard focus returns to the clock and Win+A still works. The later [More icons](#inspect-network-power-and-removable-devices) example uses some of the space before Sound.

The first compact run stopped because the keyboard check still expected Right from Notifications to jump directly to the clock. I updated the check to require Sound first and then the clock, and ran all four displays again. The smallest remaining gap was 40 pixels at 1280 × 720 and 150%. The original buttons kept their sizes.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](flyout-compact100.txt) | [Wide trace](flyout-wide100.txt) |
| 150% | [Compact trace](flyout-compact150.txt) | [Wide trace](flyout-wide150.txt) |

I used Codex and original MIT fixtures, including the speaker artwork. The check covers focus against the button and an adjacent taskbar pixel in both launch orders. Actual audio routing, screen reader output, physical input and comparison with Windows remain open.

## Inspect network, power and removable devices

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8281674913) · [Status panel](notices.py) · [Guest check](check_pair.py) · [Installed desktop check](../README.md#review-the-installed-desktop)

Click the up arrow beside Sound, or press **Win+B**, **Left** twice, then **Enter**. This opens **Status (simulated)**. Use Tab and Enter to inspect an example. **Back** or **Escape** returns to the same item. Escape from the list closes the panel. After keyboard entry, Escape again returns to the task that had focus.

| Example | Simulated state | Unavailable action |
| --- | --- | --- |
| Network | Offline, no network adapter | Connect |
| Power | Plugged in, no hardware controls | Power Mode |
| Removable devices | No drives attached | Eject |

Each page explains why the action is unavailable. The disabled buttons have no command and Tab skips them. These fixed examples never inspect a device, change a connection, apply [Power Mode](https://github.com/bsmokeee/ConcordNT/issues/91) or determine whether a real drive is safe to unplug.

Three early compact runs stopped on pointer navigation. In the last two, the list was hidden and the panel still held its local grab, but no widget had focus. I reproduced that loss with the panel alone on a private guest display. Moving focus before hiding the list was insufficient. The panel now checks focus again when Tk becomes idle, provided the same panel still owns the grab, the target is visible and the user has chosen no other control.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](hidden-compact100.txt) | [Wide trace](hidden-wide100.txt) |
| 150% | [Compact trace](hidden-compact150.txt) | [Wide trace](hidden-wide150.txt) |

I used Codex and original MIT fixtures, including the arrow. The [four offline guests](../README.md#plan-fresh-installed-desktop-runs) visit all three pages by keyboard and pointer. The check measures focus and spacing and follows the game and unsaved draft through the second visit. More icons hides before Sound when space runs out. Real device integration, assistive technology and visual comparison with Windows remain open.

## Settings and Task Manager shortcuts

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8282931227) · [Local keys](tasks.py) · [Name lookup](commands.py) · [Guest checks](check_pair.py)

With the installed desktop focused, press **Win+I** or **Ctrl+Shift+Esc**. The status line names the unavailable tool. Focus stays on the taskbar button or in the Start filter so you can continue typing. Ctrl+Esc still opens Start. Search and Run keep their text and focus when you press either tool shortcut inside their input fields.

| Tool | Local shortcut | Name accepted for an availability check |
| --- | --- | --- |
| Settings | Win+I | `Settings` or `ms-settings:` |
| Task Manager | Ctrl+Shift+Esc | `Task Manager` or `taskmgr` |
| Classic Control Panel | None added | `Control Panel` or `control` |

I kept Settings distinct from [Control Panel](https://github.com/bsmokeee/ConcordNT/issues/41). The existing [unavailable tool messages](#unavailable-tools-in-start-search-and-run) cover Start, Search and Run. A subpage such as `ms-settings:display` still gets the unknown-name error. No URI or executable is dispatched.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](shortcuts-compact100.txt) | [Wide trace](shortcuts-wide100.txt) |
| 150% | [Compact trace](shortcuts-compact150.txt) | [Wide trace](shortcuts-wide150.txt) |

I used Codex and original MIT fixtures. The [offline guest check](../README.md#plan-fresh-installed-desktop-runs) exercises six aliases, six quoted names and five unknown inputs per surface while Pebble has unsaved text and Sprout stays open. It checks focus, lock modifiers, extra modifiers, history, app channels and request counts. The editor then resumes in the same buffer.

[W06.02 and W11.01](https://github.com/bsmokeee/ConcordNT/issues/88) remain open. The shortcuts are local to this shell. Launching Settings or [the separate process view](../../d20/README.md), global keyboard handling, physical keys, screen readers and a Windows reference comparison remain unverified.

## Desktop and administration in Quick Links

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8283596679) · [Menu and desktop group](tasks.py) · [Checks](check_pair.py) · [W03.05](https://github.com/bsmokeee/ConcordNT/issues/88)

Open **Win+X** and press **D**, or right-click Start and choose **Desktop**. The menu shares the set of hidden windows with Win+D and the taskbar edge. A window you hid separately stays hidden.

| Starting state | First action | Next action | Result |
| --- | --- | --- | --- |
| Pebble already hidden, Sprout visible | Win+X then D | Win+D | Only Sprout returns |
| Both visible | Win+D | Right-click Start and choose Desktop | Both return |

I kept Explorer, Search and Run first, with the same E, S and R keys. The four marked unavailable rows explain the missing tool in the status line. Press M for Device Manager, W for Network Connections, T for Task Manager or N for Settings. The menu releases its local grab and returns focus to the opener. These entries send no command to an application or device.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](quickdesk-compact100.txt) | [Wide trace](quickdesk-wide100.txt) |
| 150% | [Compact trace](quickdesk-compact150.txt) | [Wide trace](quickdesk-wide150.txt) |

I used Codex and the existing MIT fixtures. The [offline guest checks](../README.md#plan-fresh-installed-desktop-runs) cover the eight labels and underlines, wrap, dismissal, local focus, modified keys, window requests, unchanged history and the return to the game and unsaved note. The menu remains a subset. The complete Windows menu order, administration tools, power actions, global input, physical devices, screen readers and reference parity remain open.

## Undo a change in Run

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8284292350) · [Run field](tasks.py) · [Checks](check_pair.py) · [W03.04 and W04.03](https://github.com/bsmokeee/ConcordNT/issues/88)

In the installed desktop press **Win+R**. In **Open**, press **Ctrl+A** and type a name. **Ctrl+Z** restores the previous text and **Ctrl+Y** reapplies the change. You can also undo a choice made in Browse. A new edit after Undo discards the redo choices. Restoring text moves the caret to the end. Press Enter separately to review the name.

I kept these edits separate from [recent successful commands](#choose-a-remembered-run-entry). The field groups writes from one selection replacement into one edit. It keeps up to 32 changes in the current dialog and clears the list on close. A recorded value longer than 512 characters clears the list without truncating the input. The field does not export its selection to X11 PRIMARY. Automatic editing history adds no file or clipboard writes.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](runedit-compact100.txt) | [Wide trace](runedit-wide100.txt) |
| 150% | [Compact trace](runedit-compact150.txt) | [Wide trace](runedit-wide150.txt) |

I used Codex and original MIT fixtures. The [private guest check](../README.md#plan-fresh-installed-desktop-runs) tests selected text replacement, blank input, the 32-change limit, an oversized entry and closing before the last edit settles. It reopens Run, checks both Browse choices, keeps the confirmation intact and verifies unchanged task requests and successful command history. The game and unsaved note stay open. Physical typing, input methods, screen readers and Windows reference behavior remain open.

## Check setup and removal in order

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8285019606) · [Verifier](evidence/verify_pair.py) · [Guest workflow](check_pair.py) · [Four recorded displays](#undo-a-change-in-run)

Run `python3 -I -B tests/d04/commands/evidence/compare_bars.py --installed` from the repository root. The check follows the recorded setup, process exits and removal in order. It reads the normalized trace without invoking an installer.

| Sample | Setup evidence | Later evidence |
| --- | --- | --- |
| Sprout, EXE | Create, copy and successful setup | Five successful taskbar exits, one expected refusal while locked, removal and successful uninstall |
| Pebble, native | Successful create | Five successful taskbar exits, uninstall and the remembered Run entry reporting the app missing |
| Orbit, MSI | Install, product state 5 and the installed check | One successful taskbar exit, Start removal request, uninstall, product state −1, the removed check and missing Run target |

At [#222](https://github.com/bsmokeee/ConcordNT/pull/222) I could remove Sprout’s copy record, change Pebble’s create result to failure, replace Orbit’s installed state with −1, remove its final product state or omit its Start removal request. Each separate edit passed on each display. I now reject all five. I also checked omissions, duplicates and swapped neighboring records across 48 selected lines per display.

I used Codex and existing MIT fixtures. The [guest inputs](../README.md#plan-fresh-installed-desktop-runs) and all four trace files are unchanged. This check tests consistency of the recorded workflow. A process exit records completion. It cannot establish launch time, prove a physical pointer action or authenticate an archive.

## Keyboard choices in setup and removal

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8285121635) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [W04.05](https://github.com/bsmokeee/ConcordNT/issues/88)

1. Double-click a sample installer. Check that **Cancel** has focus. Press Tab to reach **Install**, then Shift+Tab and Enter to cancel. Focus should return to the list.
2. Open the prompt again. Press Tab and Enter to install. After using the app, close it and choose **Uninstall**. Repeat both keyboard choices on the removal prompt.

I checked Sprout (EXE), Pebble (native) and Orbit (MSI). For Orbit I used the Start row menu to request removal. Before and after each cancellation I compared app registrations, recent commands, task channels and the filter. The second prompt opens on Cancel again. The [ordered check](#check-setup-and-removal-in-order) puts the recorded operation between dismissal and completion.

The earlier driver moved focus directly to the action button. The paired check now sends synthetic keys to the focused control inside each prompt. I still use synthetic targeting outside the prompts, including opening a menu and selecting an installer. On my first compact 150% run, dismissing Pebble’s install prompt left no focused widget. The paired shell now checks for missing focus at idle after dismissing a setup prompt that held focus and the local grab. A busy shell, running task, hidden list, other dialog, grab or new focus prevents the fallback.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](setupkeys-compact100.txt) | [Wide trace](setupkeys-wide100.txt) |
| 150% | [Compact trace](setupkeys-compact150.txt) | [Wide trace](setupkeys-wide150.txt) |

I used Codex and original MIT fixtures in the [private guest](../README.md#plan-fresh-installed-desktop-runs). The existing installer, permissions and action callbacks stay in place. These checks cover synthetic input under Xvfb. Physical keyboard navigation, a window manager, screen readers and Windows reference comparison remain open.

## Enter and keypad Enter in setup

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8285944910) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Ordered checks](evidence/verify_pair.py)

In the paired desktop, either Enter key activates the focused button only while the current setup dialog has the local keyboard and pointer grab and the shell is idle. Both buttons ignore Enter with Shift, Ctrl, Alt or Super. Caps Lock and Num Lock still allow a deliberate choice.

I checked [both prompts](#keyboard-choices-in-setup-and-removal) for each of Sprout, Pebble and Orbit. On **Cancel** and the action button I tried both keys with each modifier, then each key with the grab released. The prompt stayed open with focus on the same button. I restored the grab before choosing.

| Prompt | Cancel after Tab and Shift+Tab | Reopen, Tab and confirm with both locks on |
| --- | --- | --- |
| Install | Enter | Keypad Enter |
| Uninstall | Keypad Enter | Enter |

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](setupexec-compact100.txt) | [Wide trace](setupexec-wide100.txt) |
| 150% | [Compact trace](setupexec-compact150.txt) | [Wide trace](setupexec-wide150.txt) |

I used Codex and original MIT fixtures. The [offline guest](../README.md#plan-fresh-installed-desktop-runs) supplies synthetic Tk events under Xvfb. These checks leave physical keyboards, desktop-wide shortcuts and real installer behavior unverified.

## Open setup files and Start results with the keyboard

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8286613063) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Installed check](../README.md#review-the-installed-desktop)

1. Double-click a setup file and [cancel the prompt](#enter-and-keypad-enter-in-setup). With focus back in the file list, press Ctrl+Home and use Down to select the file. Press Enter or keypad Enter. The install prompt opens again with **Cancel** focused. Installing still requires a separate choice.
2. In Start, filter for an installed app. Press Down to move from the search field into the list. Select the app and press either Enter key. Check that it opens once and that another launch request leaves that same task running.

| List | Enter | Keypad Enter |
| --- | --- | --- |
| Setup files | Pebble (native) | Sprout (EXE) and Orbit (MSI) |
| Start with Caps Lock and Num Lock on | Pebble | Sprout |

For each case I cleared the selection in the driver and tried both keys. After selecting the row by keyboard I tried each key with Shift, Ctrl, Alt and Super separately, then while the list held a grab. These attempts left the dialog closed and the launch history and task channels unchanged. The focused list routes a plain press with one selection through the existing Open action. The search field and the list are separate controls.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](listenter-compact100.txt) | [Wide trace](listenter-wide100.txt) |
| 150% | [Compact trace](listenter-compact150.txt) | [Wide trace](listenter-wide150.txt) |

I used Codex and original MIT fixtures in the [private guest](../README.md#plan-fresh-installed-desktop-runs). The driver supplies the double-click, Start filter and Tk keys. System-wide keyboard behavior, screen-reader feedback and physical input remain open.

## Correct a typed Start filter

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8287365636) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Installed check](../README.md#review-the-installed-desktop)

1. Open Start. Type `pebx`. Down keeps focus in the filter when the list is empty. Either Enter key asks you to choose an installed app and keeps the text available for editing.
2. Press Backspace. Pebble becomes the only match. Keypad Enter opens it. A second request reports that the app is already open or starting. Only one new task channel appears.
3. With Orbit still running, try `sprx`, Backspace and Enter. Sprout opens beside Orbit. To [choose from the list](#open-setup-files-and-start-results-with-the-keyboard) instead, press Down when there is a selection.

In the paired Start filter, Down and both Enter keys ignore Shift, Ctrl, Alt or Super and a competing grab. I checked the text, caret, selected row, message, task list, channels and recent entries after each refused key. Caps Lock and Num Lock together allow a deliberate launch. I also checked both Enter keys in the existing [unavailable tool cases](#unavailable-tools-in-start-search-and-run). Run and the separate Search panel keep their own command handling.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](startfilter-compact100.txt) | [Wide trace](startfilter-wide100.txt) |
| 150% | [Compact trace](startfilter-compact150.txt) | [Wide trace](startfilter-wide150.txt) |

I used Codex and the original MIT fixtures. The [private guest](../README.md#plan-fresh-installed-desktop-runs) targets the Start button and sends synthetic Tk keys to the focused field. Physical layouts, input methods, desktop-wide shortcuts and screen readers remain unverified.

## Switch directly from Start results

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8288035100) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Ordered checks](evidence/verify_pair.py)

With Sprout and Pebble open, filter Start for one of them. Press Down to focus the result and press Enter. To bring back a hidden app, select its row and press keypad Enter. You can also double-click the row in the full list. The [context menu](#switch-to-running-apps-from-start) still offers the same actions. Pressing Enter while still in the filter keeps the existing duplicate-launch message.

| Selected window | What the driver checked in both launch orders |
| --- | --- |
| Visible | One activation request to the existing task. |
| Hidden | One restore request followed by activation after the client acknowledged restoration. |
| Other window | No requests. The same two tasks kept their locks, channels, history and notification messages. |

I tried Ctrl and a held list grab before keyboard activation. For the pointer check I double-clicked below the rows, then selected the other app before double-clicking the target. Only the intended row sent requests. The draft survived the switches. The [work and game checks](#play-rain-garden-and-return-to-the-draft) still returned to the same line and caret.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](startactivate-compact100.txt) | [Wide trace](startactivate-wide100.txt) |
| 150% | [Compact trace](startactivate-compact150.txt) | [Wide trace](startactivate-wide150.txt) |

I used Codex and original MIT fixtures. The [private guest](../README.md#plan-fresh-installed-desktop-runs) supplies synthetic input and checks client acknowledgements under Xvfb. Physical clicks, compositor focus policy and screen-reader announcements remain open.

## Use the action button in Start

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8288703183) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Installed check](../README.md#review-the-installed-desktop)

The button below the list used to say **Open** even when an app was running. It now follows the [selected row](#switch-directly-from-start-results).

| Selection | Button | Result |
| --- | --- | --- |
| Setup file | Open | Opens the installation question with Cancel focused. Escape leaves the app uninstalled. |
| Installed app that is closed | Open | Uses the ordinary launcher. |
| Running app with a visible window | Switch to | Requests focus once. |
| Running app with a hidden window | Restore and switch | Waits for the app to report that it is visible before requesting focus. |

The button is disabled during task transitions. I held a pointer press, changed the selection and changed it back, then released. I repeated the check while hiding and restoring the same app. Neither release sent a switch request. I checked both task orders and measured the button against its requested width. The driver targeted Sprout’s button with Enter and keypad Enter and clicked Pebble’s button. The other app received no requests.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](startaction-compact100.txt) | [Wide trace](startaction-wide100.txt) |
| 150% | [Compact trace](startaction-compact150.txt) | [Wide trace](startaction-wide150.txt) |

I used Codex and original MIT fixtures in the [offline guest](../README.md#plan-fresh-installed-desktop-runs). The driver supplies button focus and synthetic pointer events. System focus policy, physical input and assistive technology remain open.

## Preview high contrast in Start and Setup files

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8289477000) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Installed check](../README.md#review-the-installed-desktop)

In the installed desktop lab, focus the Setup files list, the Start list or the Start filter. Press Ctrl+Alt+H to preview white text on black with a yellow selected row. Press the shortcut again or press Escape in one of those controls to restore the previous colors. In Start, a second Escape resumes normal navigation. The preview stays in this pane until dismissed or the session ends. It leaves the taskbar, emblem, dialogs, apps and host settings alone.

I selected Sprout's installer and toggled the preview twice. In Start I typed `peb`, moved the caret left and canceled the preview with Escape. The focus, caret, selected and active rows, scroll position, installed apps, launch history and channels stayed the same. A grab or an additional Super modifier blocked the shortcut.

| Guest pixel sampled away from text | Ordinary | Preview | Restored |
| --- | --- | --- | --- |
| List background and Start filter | `ffffff` | `000000` | `ffffff` |
| Selected row | `1267ad` | `ffff00` | `1267ad` |

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](startcontrast-compact100.txt) | [Wide trace](startcontrast-wide100.txt) |
| 150% | [Compact trace](startcontrast-compact150.txt) | [Wide trace](startcontrast-wide150.txt) |

I used Codex and original MIT fixtures. The [offline guest](../README.md#plan-fresh-installed-desktop-runs) samples its own 24-bit Xvfb widgets with synthetic input and checks text colors through Tk. All 20 ordinary taskbar focus comparisons per display run after restoration. The preview is local to this lab. System-wide themes, physical keyboard access and screen-reader feedback remain open.

## Find the contrast button from either list

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8290144336) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Installed check](../README.md#review-the-installed-desktop)

Click **High contrast** beside the heading in Start or Setup files. The button changes to **Restore colors** and shows the [keyboard shortcut](#preview-high-contrast-in-start-and-setup-files). To reach it from the selected row, press Shift+Tab. Enter or Space toggles the preview. Escape cancels it. Tab takes you back to the list. In the Start filter, press Down first to reach the selected row.

I checked both labels against the pane edges, heading and next control. I sampled the top center of the focused button on the guest display. Its black border changed to cyan on the dark preview and returned to black on dismissal. Pressing the pointer button alone left the palette unchanged. Releasing it inside the control switched the palette. A local grab, a busy shell or removal consent blocked activation. The filter, selected result, app list and launch history survived each round trip.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](contrastbutton-compact100.txt) | [Wide trace](contrastbutton-wide100.txt) |
| 150% | [Compact trace](contrastbutton-compact150.txt) | [Wide trace](contrastbutton-wide150.txt) |

I used Codex and original MIT fixtures with synthetic input in the [offline guest](../README.md#plan-fresh-installed-desktop-runs). This lab control makes the local preview visible. Its placement departs from the reference shell. Physical input, assistive technology and system-wide preferences remain open.

## Choose a recent app in Start

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8290794184) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Installed check](../README.md#review-the-installed-desktop)

Open Start and click **Recent apps**. From a selected row, press Shift+Tab twice to reach the same button. Open the menu with Enter. Use the arrows and Enter, press an underlined initial or click a name. Escape returns to the button without changing the search. A choice puts the name in the filter and focuses the result. Press Enter on that row to [open or switch](#switch-directly-from-start-results).

The menu starts disabled and appears only in Start. A ready signal moves that app to the front once. Switching windows leaves the order alone. The menu uses the lab's three installed app names in memory for this session. It keeps Run commands, paths and document titles out of the menu. The shell checks registration both when opening the menu and when applying the choice.

| Guest action | Observation |
| --- | --- |
| Open Sprout then Pebble, then repeat in reverse | The newest launch came first in each menu. The second pair kept the unsaved draft. |
| Withdraw a registration between opening and choosing | The shell explained the change and kept the filter and selected row. |
| Choose each running app by keyboard or pointer | Focus moved to the result. Neither client received a request. Both locks, channels, notices and Run history stayed intact. |
| Remove Sprout, Pebble and Orbit | The session list shrank from three to zero. The button became unavailable again. |

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](startrecent-compact100.txt) | [Wide trace](startrecent-wide100.txt) |
| 150% | [Compact trace](startrecent-compact150.txt) | [Wide trace](startrecent-wide150.txt) |

I used Codex and original MIT fixtures in the [offline guest](../README.md#plan-fresh-installed-desktop-runs). I checked the button and local menu fit and separated the grab, busy and modified-key checks for the [contrast preview](#find-the-contrast-button-from-either-list). The recent menu is a lab shortcut. The full Start layout, recent documents, physical input and assistive technology remain open.

## Pin apps to Start for this session

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8291680159) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Installed check](../README.md#review-the-installed-desktop)

With the lab apps closed, right-click an installed app in Start or select its row and press Shift+F10. Choose **Pin to Start** or press S. The same command changes to **Unpin from Start**. P controls the [taskbar pin](#menu-for-a-pinned-app) independently. Setup files and the Explorer shortcut stay outside this menu.

Open **Pinned** beside [Recent apps](#choose-a-recent-app-in-start). From the list, Shift+Tab goes back through High contrast, Recent apps if available, then Pinned. Choose a name with the pointer or arrows and Enter. The result receives focus. Press Enter again to open it or switch to its window. Escape in the menu leaves the current search alone.

| Check | What I observed |
| --- | --- |
| Pin and unpin while the taskbar pin is present | The taskbar pin stayed in place. A changed row blocked an old Start pin request. |
| Pin Sprout, then Pebble, before any launch | Pinned kept this order through both launch orders. Recent apps followed the last launch. |
| Withdraw a registration while the menu is open | The shell kept the search and selected result. No client received a request. |
| Choose with both clients running | Both locks, channels, notification history and Run history survived. The draft remained editable. |
| Remove Sprout, then Pebble, then Orbit | The first removal kept Pebble. The second emptied the menu. Orbit had no pin. |

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](startpins-compact100.txt) | [Wide trace](startpins-wide100.txt) |
| 150% | [Compact trace](startpins-compact150.txt) | [Wide trace](startpins-wide150.txt) |

I used Codex and original MIT fixtures. The [offline guest](../README.md#plan-fresh-installed-desktop-runs) uses synthetic input. Start pins live in memory for one desktop session. The menu is a temporary layout. These recordings cover editing with the clients closed. See [pin a running app](#pin-a-running-app-in-start) for the later change. A persistent pinned grid and physical accessibility remain open.

I moved both buttons around the center after the first compact 150% run caught overlap with the heading. With that change, the first wide 100% run stopped during Task View on the return to Pebble. The combined dialog, grab and shell focus assertion failed after the busy flag cleared. I kept the failed run locally and repeated just that display with identical emulator, kernel, guest image and arguments. The linked trace is the passing repeat. The first run did not record which condition failed. Task View focus remains an open investigation.

## Check Task View focus after activation

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8292598720) · [Guest checks](check_pair.py) · [Editor focus query](guest_focus.py) · [Installed check](../README.md#review-the-installed-desktop)

I followed up on the [wide Task View failure](#pin-apps-to-start-for-this-session) with separate observations. In the guest, reach Task View with Tab, open it with Enter, dismiss it with Escape, reopen with Space and choose the first app with Enter. The driver checks the shell as soon as its existing wait for the busy flag ends. It reads the X server separately when returning to Pebble. This query never moves focus.

| Observation | What the driver requires |
| --- | --- |
| Shell | No dialog, grab, shell focus or visible hint. The status identifies the intended switch. |
| Clients | Both original tasks remain. The target is shown and received one request. The other task received none. |
| Pebble with an unsaved note | The unique mapped editor has X11 keyboard focus with no unsaved-note prompt. The [later typing check](#type-after-returning-to-the-note) still verifies the edit. |
| Sprout | This step checks release by the shell. It makes no separate probe of the game's focus. |

A failed assertion retains the observed flags, task phase, request counts and a short result category in the guest log. A failed send, a negative focus acknowledgement and focus retained by the shell have separate labels. I used synthetic inputs to check 29 failure cases in isolation.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](viewreturn-compact100.txt) | [Wide trace](viewreturn-wide100.txt) |
| 150% | [Compact trace](viewreturn-compact150.txt) | [Wide trace](viewreturn-wide150.txt) |

I used Codex with original MIT fixtures and read-only diagnostic advice from MotionParity. Only the guest driver changed among staged files. The two focus readings are sequential. The private Xvfb display uses a known fixture title, which cannot establish identity on a shared desktop. The earlier failure has no such readings and remains unexplained.

## Pin a running app in Start

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8293233390) · [Shell](tasks.py) · [Guest checks](check_pair.py) · [Installed check](../README.md#review-the-installed-desktop)

Right-click the running app in Start or select its row and press Shift+F10. Choose **Pin to Start** or **Unpin from Start** with the pointer or T. The row keeps focus and a hidden window stays hidden. Enter on the first command or S still switches to the app. With all apps closed, [the original menu](#pin-apps-to-start-for-this-session) still uses S for the Start pin.

I checked Pebble twice alongside Sprout, first visible and then hidden with an unsaved note. In each case I unpinned it by keyboard and pinned it again with the pointer.

| Check | Observation |
| --- | --- |
| Escape and Ctrl+T | Escape returned focus without a change. Ctrl+T left the menu open. |
| Change the selection, withdraw registration, replace the task or reverse the pin order before choosing | The old choice could no longer change the pins. |
| Edit a running app's pin | The filter, selection, launch order, taskbar preferences and both locks stayed intact. Neither client received a request. |
| Switch and continue editing | The channels, Run history and notices survived. The editor accepted more typing. Removing the apps later emptied Pinned. |

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](runningpins-compact100.txt) | [Wide trace](runningpins-wide100.txt) |
| 150% | [Compact trace](runningpins-compact150.txt) | [Wide trace](runningpins-wide150.txt) |

I used Codex and original MIT fixtures in the [offline guest](../README.md#plan-fresh-installed-desktop-runs). The driver uses synthetic input and simulates registration, identity and order changes. Pins last for this session. Physical input and assistive technology remain unverified.

The first version of my trace checker accepted a swap between the pin action and the editor reporting that it was visible again. I asked Nemotron Ultra through OpenRouter for public test advice. I now check the editor's own hidden and visible records on either side of the pin action, before the switch completes.

In my first compact 100% run the switch stalled after the visible pin check. Both clients timed out. The test temporarily replaced a task while processing events. I verified in isolation that a watcher seeing that replacement exits without scheduling its next check. The failed recording cannot establish the exact timing. I changed the test to open the menu synchronously with the temporary identity and restore the live task before processing events. I kept the failed recording locally and reran all four displays.

## Follow the private keyboard journey

Use the [offline check](../README.md#review-the-installed-desktop) to review the [four current traces](#verify-orbit-msi-installation-and-removal). The keys below describe synthetic input inside the disposable guest. Leave the host keyboard and display alone.

For each display size and scale, the [paired Rain Garden runner](run.sh) starts [the desktop](check_pair.py) four times. Each process gets a fresh private Xvfb display. The guest account and app profiles persist between processes.

| Order | Guest entry | What to look for |
| --- | --- | --- |
| 1 | `--check-desktop` | Start, Explorer selection, Quick Links and an idle exit. The first display retires before setup. |
| 2 | No option | The full automated journey includes [editing a note](#type-after-returning-to-the-note). Find `PASS eleven launches, all three removals`. This leaves the removed Pebble profile for the third session. |
| 3 | `--check-client` | The normal desktop loop restores Pebble, checks a blank note and a separate edited note, then removes Pebble. Follow the `PASS client loop` records. A fresh account lacks the required removed profile. |
| 4 | `--check-pointer` | [Pointer journey](#use-the-pointer-from-setup-through-removal) with fresh windows for Pebble, [Sprout](#install-and-remove-sprout-with-the-same-pointer) and [Orbit](#verify-orbit-msi-installation-and-removal). |

The separate `--desktop` option opens Setup files without a driver or an automatic exit. The runner never selects it. There is no interactive connection to the private display. Substituting it for a check would leave the guest waiting for input.

### Pebble from setup to exit

The shell gives the opening list focus. At each prompt, check which button has focus before following the next key.

| Keys in the third session | Expected result |
| --- | --- |
| Down to **Pebble.elf**, Enter | **Cancel** has focus in the Install prompt. |
| Tab to **Install**, Enter | The installer restores Pebble. Focus returns to Setup files. |
| Ctrl+Esc, type **pebx**, Enter | No result opens. The filter keeps focus and the query stays editable. |
| Backspace | **peb** selects Pebble. Open is available again. |
| Enter | The blank GTK editor opens below the one Start result and takes focus. Leave the note blank. |
| Win+T, then Tab | The running button gets focus first, then **Close Pebble**. The editor stays open. |
| Alt+F4 on **Close Pebble** | The shell says “Close the running apps first.” The editor still holds its profile lock. |
| Space | The editor closes once, releases its lock and returns focus to the Start filter. |
| Enter, then type **s** in the new note | A second editor session starts from the same filter. Wait for the running button and Close to appear. |
| Win+T, Tab, Space | Close opens **Pebble - Unsaved note**. |
| Esc | The question closes. The same editor has focus and keeps the lock. |
| Win+T, Tab, Space again | The note is still modified. Close asks again. |
| Tab to **Discard**, Space | The second editor exits and releases its lock. Keyboard focus returns to the Start filter. |
| Down, Shift+F10, **U** | The Uninstall prompt focuses **Cancel**. Pebble is still installed. |
| Tab to **Uninstall**, Enter | The filtered results are empty and have focus. |
| Esc, then Alt+F4 | Setup files returns, then the idle shell closes. |

Check for `PASS client loop private display retired`, `PASS pointer loop private display retired`, `D04 installed pair passed` and `B01_EXIT=0` in order. The [earlier keyboard runs](#use-the-keyboard-for-setup-and-removal) supplied focus on Close. The [current exercise](#return-to-the-taskbar-from-pebble) checks the transition from the editor itself.

I used Codex to check [this walkthrough](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8307923162) against the existing MIT fixtures and guest records. Physical keyboard and display access remain untested.

## Run the private desktop loop

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8294282590) · [Guest entry](check_pair.py) · [Display setup](run.sh) · [Installed check](../README.md#review-the-installed-desktop)

The [offline guest recipe](../README.md#plan-fresh-installed-desktop-runs) now opens a separate `PairDesktop` on its private Xvfb display before running the installation journey. This first window uses Tk's normal event loop. The display is invisible to the host. The exercise takes no host keystrokes.

The entry lives inside the disposable guest. It needs the paired shell with Rain Garden, the prepared sample directory, the unprivileged lab account, only loopback networking and the private display. Keep the guest setup and build steps in place.

| Guest entry | Behavior |
| --- | --- |
| `check_pair.py --desktop` | Opens Setup files and runs the loop without a driver. The lab has no interactive display connection yet. |
| `check_pair.py --check-desktop` | The guest script runs this exercise on the same loop with synthetic keys and a 15-second watchdog. |
| `check_pair.py` | After the first process exits and the private display retires, this runs the full paired workflow on a fresh display. |
| `check_pair.py --check-client` | The [third session](#follow-the-private-keyboard-journey) requires the removed profile from that workflow. |
| `check_pair.py --check-pointer` | On another private display, run the [pointer checks](#use-the-pointer-from-setup-through-removal) after the keyboard journey. |

1. Ctrl+Escape opens Start. Type **c** and press Down to focus Concord Explorer in the results. Escape returns to the original setup list.
2. Win+X opens Quick Links. Alt+F4 leaves the menu in place. Escape dismisses it and returns focus. Ctrl+Alt+F4 leaves the shell open.
3. Alt+F4 closes the idle shell. The exercise requires a root destruction event. A callback failure, early exit or watchdog expiry fails the run.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](desktoploop-compact100.txt) | [Wide trace](desktoploop-wide100.txt) |
| 150% | [Compact trace](desktoploop-compact150.txt) | [Wide trace](desktoploop-wide150.txt) |

I used Codex and original MIT fixtures. I checked the entry's argument, flag and environment logic separately with 31 refusal cases. I also exercised callback errors, early exit, watchdog expiry, unexpected return and the undriven close handler in isolation.

My first compact runs at 150% exposed two problems.

- The driver could ask for the Start filter before it received focus. One run showed Start open with focus still in the list. The driver now checks that the target is visible and owns focus before sending the next key. It can wait up to 100 turns at 20 ms each. It sets initial focus once and leaves subsequent focus changes to the shell.
- After the keyboard checks, closing the root raised a Tk error. A tray layout callback tried to measure the center group after its destruction. The [tray](notices.py) and [clock](calendar_panel.py) now check that the group exists before laying out a neighbor. I checked both callbacks in isolation, including a live widget error. The installation journey now checks for callback failures after closing its shell too.

These keyboard traces cover an idle shell. The later installation, gameplay and editor records in them come from the separate automated journey. The [next exercise](#close-the-editor-before-exiting-the-desktop) opens a client in the loop itself.

## Close the editor before exiting the desktop

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8295151488) · [Installed check](../README.md#review-the-installed-desktop)

I used the same offline guest and MIT fixtures with Codex. The [runner](run.sh) now starts a third process on a new private Xvfb display after the eleven launches and three removals. It keeps the guest account and its removed Pebble profile. The [client exercise](check_pair.py) runs inside the ordinary Tk loop with a 60-second watchdog.

1. Select the existing installer. The local dialog must focus **Cancel**. Tab to **Install** and press Return to restore the profile.
2. Open Start and type **peb**. Press Return. Check that the native GTK editor has a mapped window with positive dimensions, a taskbar button and a locked profile.
3. With the taskbar close button focused, Alt+F4 asks the shell to exit. Require “Close the running apps first.”, the same window and bounds, the lock and zero close requests.
4. Press Space on that button. Require one request, a clean process exit, an empty signal directory, no matching window, no lock and focus back in Search.
5. Invoke removal. Check **Cancel** again before Tab and Return confirm **Uninstall**. Require the removed profile, empty task list and idle shell. Alt+F4 then closes the shell and the runner retires the display.

| Shell scale | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| 100% | [Compact trace](desktopclient-compact100.txt) | [Wide trace](desktopclient-wide100.txt) |
| 150% | [Compact trace](desktopclient-compact150.txt) | [Wide trace](desktopclient-wide150.txt) |

The [trace check](evidence/verify_pair.py) requires the client session in order at the end of each run, plus a GTK ready record for each of the six Pebble launches. All four displays emitted the same two Mesa warnings about missing DRI3 acceleration before the last blank buffer. The check accepts that pair together in that position or no warnings there. I checked all three entry options and 46 argument, flag and environment refusals separately.

These are synthetic inputs. The driver selects the installer and invokes the removal control directly. It sets focus on the opening list, Start, the taskbar close button and the final list. It checks the other focus changes before continuing. A missing window probe alone would be ambiguous, so I also check process completion and lock release. Human navigation across windows, a visible display connection and physical accessibility remain open.

## What the editor covers in Start

I found two overlaps on every display in the [private client exercise](#close-the-editor-before-exiting-the-desktop). The process, lock and keyboard checks all passed. They couldn't tell me whether another window or a notification covered the controls.

- **Start and window placement** · After **peb** selected Pebble, I could see the filter, result and **Open**. After launch the GTK window started at (0, 0) on bare Xvfb. Its 320 × 160 rectangle was entirely white, covering the start of the heading, the query and the selected name. At 150% only “apps” remained of the heading. The [blank editor](../native/pebble.c) had no visible frame to separate it from the white list. Start itself used the full shell instead of the centered panel in [#83](https://github.com/bsmokeee/ConcordNT/issues/83).
- **Notification placement** · “Pebble is ready.” covered part of **High contrast** and its shortcut. The [notification](notices.py) anchors to the top right of the same header. The button was readable before launch. I didn't test clicking through the banner or infer that the shortcut failed.
- **Return path** · The focused close button, **Close Pebble** hint, clock and “Close the running apps first.” stayed visible. The full-width taskbar showed the ConcordNT mark and a centered group. **Setup files** and **Hide Pebble** were still text buttons. Space closed the editor once, then the removal prompt and idle exit worked.

| Guest | Taskbar top / height | Focused close button x, y / size | Pixels changed inside editor bounds | Notice x, y / size |
| --- | --- | --- | ---: | --- |
| 1280 × 720 at 100% | 672 / 48 | 814, 683 / 30 × 26 | 9,188 | 1140, 12 / 122 × 21 |
| 1280 × 720 at 150% | 657 / 63 | 895, 670 / 42 × 36 | 12,017 | 1085, 12 / 177 × 28 |
| 1920 × 1080 at 100% | 1032 / 48 | 1134, 1043 / 30 × 26 | 9,189 | 1780, 12 / 122 × 21 |
| 1920 × 1080 at 150% | 1017 / 63 | 1215, 1030 / 42 × 36 | 11,997 | 1725, 12 / 177 × 28 |

### Recheck the two views

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8295832460) I used Codex and the existing MIT fixtures at [#240](https://github.com/bsmokeee/ConcordNT/pull/240). I kept the frames and archives private. The [installed check](../README.md#review-the-installed-desktop) reads the original journey traces. It doesn't run this additional visual check.

1. In four fresh offline guests follow the [installed plan](../README.md#plan-fresh-installed-desktop-runs) through the third display's retirement. I checked all 55 staged destinations and matched all 20 focus samples per display to the original run.
2. In the same disposable account repeat the client exercise on a fourth private Xvfb display. I used two separate lab files for this step, a runner and an observer. I kept the original flags, environment, guest and consent checks, added `-fbdir` pointing to a new mode-0700 guest directory and wrapped [`client_keys`](check_pair.py) in the test process. Use only the synthetic guest with no host display, shared files or networking.
3. Pause before Return in the **peb** filter and before Space on the taskbar close button, after Alt+F4 refused to exit. At each pause allow eight 20 ms turns. Record focus, taskbar geometry and, at the second pause, the mapped editor bounds and lock. Read the guest's `Xvfb_screen0` twice one turn apart. The two reads matched at each pause. Finish the exercise and retire the display.
4. Compare the two states in RGB at native resolution, counting a pixel once if any component differs. Use the second state's editor bounds for both. I measured the blue banner by the outermost `#005a9e` pixels within the top-right 240 × 60 area. Coordinates start at the upper left.

The next checks should keep the banner clear of controls and give the editor a recognizable window boundary. These observations cover synthetic input with supplied focus and no window manager. Human navigation, production window placement, mixed-DPI behavior and Windows reference measurements remain open.

## Keep the ready notice clear of High contrast

I fixed the [header overlap](#what-the-editor-covers-in-start) in [Notices](notices.py). The ready message fits between **Recent apps** and **High contrast** with at least four pixels on each side. If there isn't enough room, the banner disappears and the message remains in Notifications. Making room again can bring the banner back only until its original timeout.

The [client check](check_pair.py) leaves keyboard focus on **Close Pebble**. While the profile stays locked it narrows the gap to 12 pixels, checks that the banner disappears, restores the gap and checks the banner again. The timer, history and focused button must stay the same. The [trace verifier](evidence/verify_pair.py) requires this check before the one taskbar close. The installed journey also checks the banner bounds, quiet mode, Win+A and timeout.

| Display and scale | Banner width | Gap after Recent apps | Gap before High contrast |
| --- | ---: | ---: | ---: |
| [1280 × 720 at 100%](readynotice-compact100.txt) | 112 | 214 | 4 |
| [1280 × 720 at 150%](readynotice-compact150.txt) | 167 | 9 | 4 |
| [1920 × 1080 at 100%](readynotice-wide100.txt) | 112 | 534 | 4 |
| [1920 × 1080 at 150%](readynotice-wide150.txt) | 167 | 329 | 4 |

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8296465335) I used Codex and the existing MIT fixtures. I repeated the [private view check](#recheck-the-two-views) in four fresh offline guests. I measured the blue banner in the right half of the header and the button edges on row 21, in pixels. From the left edge of **High contrast** to the right screen edge, the top 36 rows at 100% and 54 rows at 150% matched the prelaunch view exactly. In the earlier editor views the same regions differed by 2,562 and 4,956 pixels respectively. These measurements come from private frames. The linked traces cover the layout checks.

The taskbar focus, close hint and shell status stayed below the banner. The unframed editor still covered Start on bare Xvfb in these runs. The lab uses synthetic inputs and supplied focus.

## Open Pebble below its Start result

With **peb** in the filter, Pebble used to cover the [Start heading, query and selected name](#what-the-editor-covers-in-start). When the new editor is the only running app and the only result, [Start](tasks.py) tries once to place it 16 pixels below that row and 16 pixels from the left edge of the list. It leaves at least 16 pixels free on the right and below. If the editor won't fit, it stays in place.

The [guest helper](guest_focus.py) looks for one mapped, focused Pebble window at the origin and no unsaved-note dialog. It checks the window ID and size again before changing only X and Y, then checks the new bounds and focus. It sends no focus or stacking request. The title lookup assumes the trusted fixtures on the private display. It cannot identify an app on a general desktop.

The [client exercise](check_pair.py) checks the profile lock, selected result, gaps, editor focus and refusal of a second move. It then supplies focus to **Close Pebble** on bare Xvfb. Alt+F4 must leave the same editor in place. Space closes it once. The [verifier](evidence/verify_pair.py) requires the placement record before the close checks.

My first check expected the Start filter to keep focus after launch. GTK took focus instead. A centered placement then failed the later focus check twice at 1920 × 1080 and 100%, even with a turn of the event loop between checks. In a separate diagnostic I saw the same window at (800, 442), but the X server reported `PointerRoot` before the second move request. I changed the position and retained both focus checks. I couldn't establish what changed the focus.

| Guest trace | Editor origin in pixels | Editor size in pixels |
| --- | --- | --- |
| [1280 × 720 at 100%](editorplace-compact100.txt) | 34, 113 | 320 × 160 |
| [1280 × 720 at 150%](editorplace-compact150.txt) | 34, 137 | 320 × 160 |
| [1920 × 1080 at 100%](editorplace-wide100.txt) | 34, 113 | 320 × 160 |
| [1920 × 1080 at 150%](editorplace-wide150.txt) | 34, 138 | 320 × 160 |

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8303478511) I used Codex and existing MIT fixtures. The positions come from the [private guest views](#recheck-the-two-views). On all four displays the heading, query text and selected name matched the prelaunch pixels and differed from the [earlier editor views](#keep-the-ready-notice-clear-of-high-contrast). I compared the first 320 pixels of the heading, the query without the caret and the first 300 pixels of the selection from x = 20. The High contrast region still matched its prelaunch view. All 20 focus measurements per display matched the prior traces.

This covers synthetic keyboard input and guest windows. The blank editor still blended into the white list in these runs. The exercise uses no window manager or physical input.

## Identify the blank editor

I gave [Pebble](../native/pebble.c) a visible title and a one-pixel outline in the paired note exercise. The title comes from the window name. It stays out of the tab order, and the text view has the accessible label **Pebble note**. The title takes space inside the existing window. It has no buttons or drag action. The taskbar still handles window actions.

I checked the mapped title, its height, the text view and the window's focus widget before each ready signal. These runs recorded six frames per display. The [trace verifier](evidence/verify_pair.py) now requires seven in order, including the second launch in the [client loop](#keep-or-discard-a-typed-note). The installed journey still checks real edits to the guest buffer, returning from the unsaved-note question, switching tasks, closing and removing the app.

| Guest trace | Window origin in pixels | Outer size in pixels |
| --- | --- | --- |
| [1280 × 720 at 100%](editorframe-compact100.txt) | 34, 113 | 320 × 160 |
| [1280 × 720 at 150%](editorframe-compact150.txt) | 34, 137 | 320 × 160 |
| [1920 × 1080 at 100%](editorframe-wide100.txt) | 34, 113 | 320 × 160 |
| [1920 × 1080 at 150%](editorframe-wide150.txt) | 34, 138 | 320 × 160 |

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8305705860) I used Codex and existing MIT fixtures. I repeated the [private view check](#recheck-the-two-views) at the same positions as [the unframed editor](#open-pebble-below-its-start-result). After focus moved to **Close Pebble**, the entire perimeter was `#666666` on all four displays. A divider spanned the 318 inner pixels at row 29, counting from zero. I measured 1,560 changed pixels inside each window against the earlier view. The heading, query, selected name, High contrast region and all 20 focus measurements per display stayed unchanged.

These are synthetic guest results. The two scales affect the shell. The GTK frame retained the same pixel dimensions. I didn't measure the focused border color, screen-reader output, system contrast integration, native scaling or a general window manager.

## Use the keyboard for setup and removal

I changed the [desktop client exercise](check_pair.py) to navigate the list and menu with keys. I removed the driver's direct installer selection, call to the removal button and forced focus on Start and the final list. See the [current sequence](#pebble-from-setup-to-exit) for the keys and focus checks.

The first two diagnostic runs showed GTK holding X focus while Tk still reported the filter. Waiting for more turns didn't clear it. The [shell](tasks.py) now returns focus immediately when the focused confirmation button's own prompt had the grab, the shell is ready, the list is visible and no other task or focus choice intervenes. The original idle return remains for other dismissals. The editor still has to pass both X and Tk focus checks.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8306354471) I used Codex and existing MIT fixtures. The [verifier](evidence/verify_pair.py) checks the choices and their order in [compact 100%](clientkeys-compact100.txt), [compact 150%](clientkeys-compact150.txt), [wide 100%](clientkeys-wide100.txt) and [wide 150%](clientkeys-wide150.txt). All 20 focus samples per display matched the [framed editor runs](#identify-the-blank-editor).

I also repeated the [two private views](#recheck-the-two-views) and compared the editor rectangle pixel for pixel. It stayed unchanged. In this separate exercise I read the X input focus at the first Down, before each Tab, before Ctrl+Esc and Esc, and before the final exit. Each prompt had a different focus target from the shell. Both returns and the final exit matched the original shell target.

These were synthetic inputs on isolated Xvfb. In these runs the driver supplied focus to the opening list and for the crossing from GTK to **Close Pebble**.

## Return to the taskbar from Pebble

In the [keyboard setup exercise](#use-the-keyboard-for-setup-and-removal), press **Win+T** in the focused Pebble note. The running button takes focus. Press **Tab** to reach **Close Pebble**. Moving focus leaves the editor open. Space on Close remains a separate decision.

[The GTK text view](../native/pebble.c) handles the shortcut locally while the window is active. It creates a single empty file named `taskbar` in its private task directory. No key data, text or destination comes from the file. The [desktop](tasks.py) consumes the request on its existing task check. It uses the same first available taskbar choice as shell Win+T.

The desktop remembers the focused editor window when it becomes ready. It checks for the same shown task, no grab, a ready shell, a visible destination and the same focused editor without an unsaved-note question. Local focus must be absent except for the [remembered Close button](#keep-or-discard-a-typed-note). It discards late or malformed signals. If removal fails with an access error, it retires the stored window ID. A filename and window title cannot authenticate general clients. This assumes the trusted lab, stable task directory and private X display. The checks and focus change are separate operations.

I removed the [driver's](check_pair.py) direct focus request on **Close Pebble**. It now sends a fixed [guest shortcut](guest_focus.py) to the focused editor. After Tab, a second synthetic request must disappear without moving focus away from Close. Alt+F4 still refuses to exit the shell while the app is open. The profile stays locked until Space closes the editor once. Both setup prompts, the unsaved-note decisions and the edits in the longer journey remain covered.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8307173212) I used Codex and existing MIT fixtures. The [verifier](evidence/verify_pair.py) checks [compact 100%](editortaskbar-compact100.txt), [compact 150%](editortaskbar-compact150.txt), [wide 100%](editortaskbar-wide100.txt) and [wide 150%](editortaskbar-wide150.txt). In the [separate private exercise](#recheck-the-two-views), I checked the X focus against the original shell window before Tab left the running button. Both prompt returns still matched. The editor pixels and all 20 focus measurements on each display matched the earlier runs.

The opening list receives supplied focus. This is one guest app cooperating with the shell on Xvfb. Physical input, shortcuts from arbitrary apps and system-wide window management remain open.

## Keep or discard a typed note

In the [keyboard journey](#pebble-from-setup-to-exit), the second launch tests a note modified by one fixed key. The [driver](check_pair.py) waits for both taskbar buttons to appear before the shortcut. In a compact 150% run I sent it too early and the shell correctly declined the invisible destination.

Two separate focus problems showed up on that display.

- **After Escape**, X had returned focus to the editor but Tk remembered **Close Pebble**. Win+T did nothing. The [shell](tasks.py) now allows the remembered button for a close requested there. It still checks the original task, editor window and actual X focus before moving to the taskbar.
- **After Discard**, Tk reported Search but the X server had reverted focus to the bare screen. The shell now checks for that screen before returning focus to Search after a successful close. The rule is limited to a single selected Pebble result with no remaining task, dialog or grab. A different focused client does not qualify.

The [guest input helper](guest_focus.py) checks the mapped question, its parent and X focus. It sends no answer to an absent question or a different parent. It never moves focus to answer these two questions. The second prompt shows the note remains modified. The [separate editing test](#type-after-returning-to-the-note) checks exact content and caret position.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8307997139) I used Codex with original MIT fixtures. The earlier guest records are [compact 100%](draftfocus-compact100.txt), [compact 150%](draftfocus-compact150.txt), [wide 100%](draftfocus-wide100.txt) and [wide 150%](draftfocus-wide150.txt). Each retains the blank close, both setup decisions and the full installed journey. The final session exits only after removing Pebble.

In the [separate private exercise](#recheck-the-two-views), the original shell window held X focus before each of the three taskbar Tabs and after Discard. The blank editor pixels and all 20 paired focus measurements on each display matched the earlier [taskbar runs](#return-to-the-taskbar-from-pebble).

These checks use synthetic input and trusted clients on a private Xvfb display. Focus queries and changes are separate operations. Hardware input, a window manager, general client identification and saving notes remain open.

## Follow taskbar keys through the guest display

Win+T takes focus from Pebble to its running button. Tab moves to **Close Pebble**. Space requests a close. The first request closes a blank note. The next two bring up separate questions about a modified note. Escape keeps it open the first time. Tab and Space discard it the second time.

The [driver](check_pair.py) now sends the taskbar Tab and Space keys through the private X server on all three returns. The [input helper](guest_focus.py) checks the original focused shell window, the same visible task, the expected mapped and enabled button, Tk focus and the absence of a grab. It sends only the fixed key for that step. The driver waits for one press on the source and one release with the same keycode. Tab can finish on Close after focus moves. A missing release fails the check. The [verifier](evidence/verify_pair.py) requires the combined result after both questions and before removal.

The four taskbar runs are [compact 100%](taskbarevents-compact100.txt), [compact 150%](taskbarevents-compact150.txt), [wide 100%](taskbarevents-wide100.txt) and [wide 150%](taskbarevents-wide150.txt). Compare them with the [earlier note checks](#keep-or-discard-a-typed-note). Each retains the setup decisions and returns to idle before the final exit.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8309411465) I used Codex and the existing MIT fixtures. These are synthetic XTest events on a disposable Xvfb display. Focus checks and delivery are separate. Other shell steps still use direct Tk events. No host input, global shortcuts, physical keyboard or window manager were tested.

## Correct a missing Start result

In the [last desktop session](#pebble-from-setup-to-exit), type **pebx** after opening Start. There is no match. Open is disabled. Pressing Enter leaves the editor closed and shows “Choose an installed app for this lab.” Press Backspace once. The caret stays after **peb**, Pebble becomes the only selected result and Open is enabled. Press Enter separately to open the editor.

The [desktop](tasks.py) used to keep that hint after a correction. It now replaces it with “Search installed apps.” when a refresh restores a selection while the filter has focus. Other status messages stay intact. The paired tests check the change for each app exercised by the existing filter correction.

The [guest helper](guest_focus.py) sends Ctrl+Esc from Setup files, then the fixed query, the unsuccessful Enter and Backspace through XTest. It checks the original window, focused widget, expected text and caret, and requires an empty result for the unsuccessful Enter. The [driver](check_pair.py) waits for the final key release at each step. In these runs the successful Enter still used a Tk event. The [next exercise](#open-and-reopen-the-selected-result) routes it through the guest display. The [taskbar checks](#follow-taskbar-keys-through-the-guest-display) and both confirmation prompts remain in the journey.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8310097919) I used Codex with the existing MIT fixtures. The correction runs are [compact 100%](startfix-compact100.txt), [compact 150%](startfix-compact150.txt), [wide 100%](startfix-wide100.txt) and [wide 150%](startfix-wide150.txt). They use synthetic input in disposable Xvfb sessions. Focus can change between checking and delivery. Physical input, system-wide shortcuts, a window manager and assistive technology remain open.

## Open and reopen the selected result

1. After [correcting the query](#correct-a-missing-start-result), press Enter while **peb** still has focus. Pebble opens a blank note. Close it through the [taskbar](#follow-taskbar-keys-through-the-guest-display).
2. Press Enter again without retyping the query. The second note has its own task and private channel. Keep the modified note at the first question and discard it at the second.
3. Press Down in the filter. Focus moves to the one result. No third editor starts. The next action opens the menu, and removal still needs its own confirmation.

The [guest helper](guest_focus.py) keeps the unsuccessful Enter on an empty list separate from these three inputs. It checks the original shell window, filter focus, registration, enabled controls, selection and absence of a grab. The [driver](check_pair.py) waits for each release. Enter must finish on the filter, but the editor can already own focus when the next timer runs. Down may finish on the list. The driver checks the original shell and list focus again before opening the menu.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8310770526) I used Codex with the existing MIT fixtures. The two-launch runs are [compact 100%](startlaunch-compact100.txt), [compact 150%](startlaunch-compact150.txt), [wide 100%](startlaunch-wide100.txt) and [wide 150%](startlaunch-wide150.txt). Both launches and Down use synthetic XTest input on a private Xvfb display. In these runs Setup, the removal menu and confirmation steps still used Tk events. The display checks and input delivery are separate. Hardware input, other keyboard layouts, window manager behavior and assistive technology remain open.

## Walk the setup list with guest keys

In **Setup files**, press Down until **Pebble.elf** is selected. Press Enter. The Install question opens with Cancel focused. At this point Pebble is still removed. Tab and a separate Enter on Install are required to restore it in the [keyboard journey](#pebble-from-setup-to-exit).

After the two [launches from Start](#open-and-reopen-the-selected-result) and a separate removal decision, the filter still reads **peb**. The list is empty. Escape returns focus to the original setup list with its contents intact.

The [input helper](guest_focus.py) limits this route to a focused, enabled list in the original guest window. It checks the visible file names, active row, selection and registration before walking or opening the question. It requires no active task or grab. The [driver](check_pair.py) waits for each release and checks that the question is still pending after Enter.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8311468674) I used Codex with the existing MIT fixtures. The list runs are [compact 100%](setuplist-compact100.txt), [compact 150%](setuplist-compact150.txt), [wide 100%](setuplist-wide100.txt) and [wide 150%](setuplist-wide150.txt). The list keys use synthetic XTest input inside private Xvfb. The shell supplies initial focus. The menu and confirmation actions used Tk events in these runs. The check covers no host input, physical keyboard, general focus policy or screen reader.

## Check both confirmation prompts

The [keyboard journey](#pebble-from-setup-to-exit) starts each question with **Cancel** focused. Press Tab once. In the first question, focus moves to **Install**. In the second, it moves to **Uninstall**. Press Enter separately on that choice.

The [guest helper](guest_focus.py) checks the original local question, its X window, the focused button, the selected Pebble item and the registration state before each key. It requires both buttons to be visible and enabled and the same dialog to hold the local grab. The [driver](check_pair.py) waits for Tab to be released in that question. A missing release or a changed target stops the check before Enter.

The trace distinguishes sending Enter from completing the operation. The question must close and release the grab. The driver checks the worker result, registration, retained profile and return to the list. It does not require a destroyed button to receive the Enter release.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8312151128) I used Codex and the existing MIT fixtures. The prompt runs are [compact 100%](promptkeys-compact100.txt), [compact 150%](promptkeys-compact150.txt), [wide 100%](promptkeys-wide100.txt) and [wide 150%](promptkeys-wide150.txt). These are fixed synthetic actions for a disposable guest on private Xvfb. The removal menu used Tk events in these runs. The target checks and XTest delivery are separate. Hardware input, assistive technology and host installations remain outside the exercise.

## Request removal through the guest menu

In the [keyboard journey](#pebble-from-setup-to-exit), return to the only result for **peb** after discarding the draft. Press **Shift+F10**. The menu opens on its first command. Press **U** to request **Uninstall**. Pebble must still be registered when the menu closes and the [separate question](#check-both-confirmation-prompts) opens with **Cancel** focused.

The [guest helper](guest_focus.py) checks the original shell window and focused list before Shift+F10. Before U, it checks the selection and registration again, the menu’s list owner, local grab, Tk focus and enabled Uninstall command in fourth position. The same shell window must still have X focus. The [driver](check_pair.py) waits a bounded number of turns for the menu and the question. If the menu stays open or focus moves elsewhere, the check fails.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8312833693) I used Codex with the existing MIT fixtures. The menu runs are [compact 100%](menukeys-compact100.txt), [compact 150%](menukeys-compact150.txt), [wide 100%](menukeys-wide100.txt) and [wide 150%](menukeys-wide150.txt). The menu uses fixed synthetic XTest keys inside private guest Xvfb. Focus checks and delivery are separate. Alt+F4 used Tk events in these runs. This exercise covers no host input, hardware keyboard, screen reader or host installation.

## Check Alt+F4 with the editor running and after removal

Try **Alt+F4** twice in the [Pebble journey](#pebble-from-setup-to-exit). The focused control and the running app determine what happens.

| Focus | Expected result |
| --- | --- |
| **Close Pebble** while the blank editor is open | The shell says “Close the running apps first.” Alt is released on the same button. The editor stays visible at the same bounds and keeps its lock. Space closes the editor separately. |
| **Setup files** after removal and Escape | The idle shell closes. The trace requires the window’s destruction and then retirement of the private display. |

The [guest helper](guest_focus.py) checks the original shell window, local focus, readiness and registration before each chord. The [client driver](check_pair.py) checks both presses in order. It waits for the first Alt release, but the final press destroys the shell before it can process that release. The helper sends both releases to the private server.

Every key in this fixed `--check-client` journey now goes through guest XTest. The driver rejects a direct Tk key and supplies no fallback at exit. The shell still sets initial focus. Separate checks including `--check-desktop` still use Tk events.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8313713907) I used Codex and the existing MIT fixtures. The exit runs are [compact 100%](exitkeys-compact100.txt), [compact 150%](exitkeys-compact150.txt), [wide 100%](exitkeys-wide100.txt) and [wide 150%](exitkeys-wide150.txt). These checks use synthetic input inside disposable guests on private Xvfb. They cover no host input, hardware keyboard, global shortcuts, window manager or screen reader.

## Use the pointer from setup through removal

The fourth [guest session](#follow-the-private-keyboard-journey) begins with Pebble removed and its profile retained. Follow the `PASS pointer loop` records. The [runner](run.sh) waits for the keyboard display to retire before starting this one.

| Action | What to check |
| --- | --- |
| Double-click **Pebble.elf** in Setup files and click **Cancel** | The question starts on Cancel. The profile stays removed and Pebble stays unregistered. |
| Double-click the installer again and click **Install** | The guest restores the profile. A separate click on **Start** opens the unfiltered list. |
| Double-click **Pebble** | The real GTK editor in the guest opens a blank note, takes focus and holds its profile lock. |
| Click **Close Pebble** on the taskbar | One close request ends the editor. The lock is released and the search field gets focus. |
| Click **Uninstall**, then confirm in its own question | Pebble disappears from the list. Its removed profile remains. |
| Click **Setup files** | The original list returns. The [Sprout check](#install-and-remove-sprout-with-the-same-pointer) and [Orbit](#verify-orbit-msi-installation-and-removal) follow. |

In the first compact 150% check the original shell focus check failed after clicking Cancel. The [shell](tasks.py) now restores list focus when either button in the locally owned prompt held focus on dismissal. The driver waits for both the list and its X window before continuing.

Bare Xvfb has no window manager to move focus on a click. The taskbar now lets a left press on Close take focus from the matching, focused Pebble window. The press alone sends no close request. The existing button handles release.

The [driver](check_pair.py) checks the app, selection, local question and registration before accepting either change. The [pointer helper](guest_focus.py) uses fixed synthetic actions on private guest display 77. It checks the named row or enabled button, the window under the target point, current X focus and pointer position. Checks and delivery are separate. No host pointer, host application, physical keyboard, window manager or screen reader participated.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8314584394) I used Codex with the existing MIT fixtures. The native runs are [compact 100%](pointertrip-compact100.txt), [compact 150%](pointertrip-compact150.txt), [wide 100%](pointertrip-wide100.txt) and [wide 150%](pointertrip-wide150.txt). These earlier pointer runs covered the native Linux fixture. They exercised the Windows-compatible installers in the paired session.

## Install and remove Sprout with the same pointer

Stay in **Setup files** after [removing Pebble](#use-the-pointer-from-setup-through-removal). The same desktop can now open the original Windows-compatible game fixture. Look for the following steps after the native editor returns to Setup files.

1. Double-click **Sprout Setup.exe** and click **Cancel**. Sprout stays unregistered with its removed profile intact.
2. Double-click again. Confirm **Install** in the separate question. The trace records profile restoration, a copy and successful installer exit.
3. Click **Start** and double-click **Sprout** in the unfiltered list. The game window must be visible and the profile locked.
4. Click **Close Sprout** on the taskbar. Expect a single close request, a clean exit, an unlocked profile and focus back in Search with Sprout selected.
5. Click **Uninstall**, confirm and return to **Setup files**. The Pebble and Sprout profiles are now removed. Continue with Orbit.

The [driver](check_pair.py) checks the same shell window throughout both trips. Before the taskbar click, the [guest helper](guest_focus.py) requires a uniquely named, mapped Sprout window with X focus on that window or the original shell. A left press can move focus from Sprout to Close only while Sprout is the sole task. The [button](tasks.py) handles release. Window titles only identify fixtures in this isolated exercise.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8315518377) I used Codex and the existing MIT fixtures. The Sprout runs are [compact 100%](windowsclick-compact100.txt), [compact 150%](windowsclick-compact150.txt), [wide 100%](windowsclick-wide100.txt) and [wide 150%](windowsclick-wide150.txt). These are supported demo profiles on private guest Xvfb. Pointer checks and delivery remain separate. These runs covered Orbit’s MSI in the earlier paired session. Physical input, assistive technology and other applications remain untested here.

## Verify Orbit MSI installation and removal

The fourth [guest session](#follow-the-private-keyboard-journey) now takes three original fixtures through Setup files, Start, taskbar Close and removal in the same shell. After the native editor and Windows-compatible game, try the Windows Installer package.

| Action | Required evidence |
| --- | --- |
| Double-click **Orbit Setup.msi**, then choose **Cancel** | Orbit remains unregistered and the removed profile stays in place. |
| Double-click again and confirm **Install** | The profile returns. The installer exits successfully. Orbit’s separate check reports product state 5 and succeeds. |
| Open **Start** and double-click **Orbit** | Orbit appears once in the list. The window is mapped and the profile lock is held. |
| Click **Close Orbit** | One request closes the app. The process exits successfully, the lock is released and Search regains focus. |
| Click **Uninstall** and confirm | The installer removes Orbit. The product check reports state −1 and verifies removal. The profile moves back to its removed location. |
| Return to **Setup files** | All three profiles are removed, unlocked and unregistered. Guest Alt+F4 closes the idle shell. |

The [driver](check_pair.py) checks the profile and the [verifier](evidence/verify_pair.py) checks both product reports in order. The [focus helper](guest_focus.py) recognizes only the original Sprout and Orbit objects for the Windows fixture check. Titles identify windows only inside this isolated exercise.

For [this assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8316319294) I used Codex and the existing MIT fixtures. The current runs are [compact 100%](msiclick-compact100.txt), [compact 150%](msiclick-compact150.txt), [wide 100%](msiclick-wide100.txt) and [wide 150%](msiclick-wide150.txt). The pointer is synthetic and private to each offline guest. These are reinstalls with retained profiles. Fresh creation runs earlier in the paired session. Other packages, physical input and assistive technology remain outside these checks.

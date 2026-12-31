# D04 · Run and search for installed apps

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

I reused the [existing dialogs](../shell.py) through their program list and resolver. Their defaults still describe the [console lab](../README.md). The [installed extension](commands.py) supplies a list of registered identities at panel opening. Installed commands accept only exact ASCII app names and installed basenames, ignoring case and allowing a single pair of surrounding quotes. Browse returns a quoted basename. The panel keeps the internal installation path out of the command field and confirmation. A command line, installer, unmatched quote or arbitrary path has no route. Neither the text box nor the history supplies process arguments.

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

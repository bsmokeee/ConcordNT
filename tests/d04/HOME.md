# D04 · Win+E to Concord Explorer

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/27#issuecomment-8246601010) · [Shell #27](https://github.com/bsmokeee/ConcordNT/issues/27) · [D12 desktop contract](../d12/README.md#contracts-with-the-shell-and-application-launcher)

## Decision and acceptance plan

At [449e9a9](https://github.com/bsmokeee/ConcordNT/tree/449e9a90896e5296d959a0cdf446a9d1b1c2642c/tests/d04) the private [Run and search window](README.md) treats Explorer as unavailable. D12 already supplies a native Home view. A second file browser would duplicate it. I chose one opt-in shell extension with a fixed Home request. I want to see the existing GTK window actually display a unique directory from the synthetic home. A successful process start alone is insufficient.

- In the [extended window](home.py), use the local [Win+E shortcut](https://support.microsoft.com/en-us/accessibility/windows/keyboard-shortcuts-in-windows) or the **Concord Explorer** button. In search, select **Concord Explorer** and press Enter. In Run, enter `explorer`. All four routes target the same Home view. The shell supplies only the fixed desktop switch. User input supplies no arguments.
- Keep the existing dialog guards, search draft and successful Run choices. Refuse a competing selection, changed registration or extra argument. Prevent a second request while the first is pending. Check the originating selection or focus after closure. Leave the [base fixture](shell.py) and its console checks unchanged.
- Compare against [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88) W03.04–05 and W05.01. The [reference targets](../../prototypes/desktop/README.md#reference-sheet) use Windows 10 for the tool, Run and desktop search. Only Start and the centered taskbar use Windows 11.

## Handoff

The private [helper](home.c) runs outside Tk's event loop. Desktop [default resolution](https://specifications.freedesktop.org/mime-apps/latest/default.html) can consult multiple entries. This fixture requires one explicit directory choice in the lab user configuration and a matching [GIO effective choice](https://docs.gtk.org/gio/type_func.AppInfo.get_default_for_type.html). I compare the [command line](https://docs.gtk.org/gio/method.AppInfo.get_commandline.html) against the [existing entry](../../apps/explorer/org.concordnt.Explorer.desktop) as data. Only the fixed guest executable receives `--desktop`. Neither an alternative handler nor text from a registration is executed. No associations are set by the launcher.

This is a conservative subset of desktop configuration. Other providers, desktop-specific overrides, fallback lists and explicit paths need separate handling. The fixture assumes trusted, stable build files, registrations and environment. A matching name and command cannot establish binary integrity or protect against concurrent replacement. The helper runs without added privileges. The launcher and guest guards provide no sandbox. Isolation comes from the disposable VM.

## Reproduce

1. Use the [D04 isolated guest inputs](README.md#reproduce-inside-an-empty-lab), including A04, B01, D09 and D13 verification, both lab kernel flags and the low-privilege build environment. The offline Ubuntu Base 26.04.1 amd64 trial uses one TCG CPU, 12 GiB RAM, a temporary 8 GiB home, only loopback, no host shares and no physical passthrough. Never register this lab helper on a personal desktop.
2. Stage the LF sources from [apps/explorer](../../apps/explorer/) including its desktop entry, D13's dispatcher and D03 catalog at the existing guest paths. Include the Python, shell, C and header files from this directory in `/lab/tests/d04/`. In a fresh guest run `timeout -k 10 860 /bin/bash /lab/tests/d04/home.sh` as UID and GID 1208 with no supplementary groups or new privileges. This replaces the console trial for this run.
3. [home.sh](home.sh) builds the existing Explorer sources and embedded stylesheet with D09 headers, the real scanner and sidebar, and a [test-only driver](drive.h) in the existing EXPLORER_LAB hook. The hook waits for mapped widgets and populated cells. It checks a completed root listing, the navigable **Home marker** row and GTK focus before requesting window close. The [Tk checks](check_home.py) create private synthetic registrations, observe launches, compare all three preference and entry files byte for byte, and check process results and focus. No real user files, installers or Windows apps participate.
4. Require six Home observations, both scale checks, the search and Run result, `D04 Home checks passed` and zero guest exit. Keep only sanitized evidence. Discard the guest and all test registrations.

## Findings and limits

I checked the [recorded trace](home.txt) against 23 staged source hashes, both package inventories, the WineHQ signature and archive, the VM arguments and the evidence archive digest. The Home trial runs no Wine programs.

| Route | Observation | Remaining gap |
|---|---|---|
| Local Win+E and visible button | At 100% and 150% Tk scale the synthetic key and Space on the focused button each opened a mapped GTK Home window. The button fit its requested width. Search retained its draft and the initiating control regained focus. | No global shortcut, pointer, native window manager or GTK scale comparison |
| Different directory preference | Win+E with the other handler selected exited the helper with code 3. The error dismissed back to search. Both registrations stayed present during the positive controls. | No launch of other providers or general directory association support |
| Search and Run at 150% | Search returned to the result list. An extra argument made no provider request. A changed command returned code 4 without history. After correction, Run remembered the alias and returned to the list. | No arbitrary paths, persistent history or real desktop session |
| All nine submissions | Each made one helper request even when another open was attempted while busy. Six mapped root panes included the synthetic folder and had a GTK focus widget. All three association files matched after each return. | No claim about hardware focus, seat activation or the exact initial GTK control |

The first run reached Home and failed the combined draft and focus check on return. The private Xvfb server has no window manager. I added explicit focus return on successful close only when Tk has no target and the shell is visible, and split the assertions. The clean rerun passed. A real session needs compositor-managed activation and a separate check for user retargeting. Mesa reported unavailable DRI3 on each launch. The fixture uses Cairo rendering on Xvfb, with no acceleration requirement or performance claim.

This adds a visible button to the original Tk lab using the existing theme and the native GTK Explorer. No new artwork or third-party code. It changes no default shell or host binding. The runner exercises only Home. It does not prepare the earlier console catalog. Use the original [console trial](README.md) for those launches. A simultaneous session, Windows visual comparison, accessibility tools, Start, taskbar and application lifecycle remain open.

I used Codex for implementation and validation, Google Antigravity for focus considerations and GitHub Copilot for the competing handler control.

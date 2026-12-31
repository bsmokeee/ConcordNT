# D22 · Where Run reaches today

[First inventory assignment](https://github.com/bsmokeee/ConcordNT/issues/88#issuecomment-8246501474) · [Coverage tracker](https://github.com/bsmokeee/ConcordNT/issues/88)

**All three administration routes stop at Run in the working shell fixture.** The same names open interactive simulations in the desktop study. Keep these results separate. A successful console launch and a convincing properties dialog do not demonstrate a connected applet.

## How to read a row

Each ID extends an open tracker group. Read the steps in order within each tool, resetting to the stated fixture when switching routes. Keep IDs stable when adding routes or repeating measurements. The table heading supplies the common starting state, evidence and owners. Each row gives the next action and expected presentation, the observed result and the check still needed. **V / B / A** records visual, behavioral and accessibility evidence independently.

- **U** = unassessed. No measurement for that aspect in the cited run.
- **P** = prototype only. The browser study shows the named controls or state, simulates behavior or demonstrates a keyboard, focus or accessible-state check, respectively. No screen-reader result.
- **L** = partial. A limited offline guest path works, or keyboard focus was checked there. Global bindings, assistive technology and human usability still need testing.
- **X** = unsupported in the specified fixture. An explicit error or disabled control prevents the operation. The error interaction can have its own evidence.

No row is verified against Windows. The target for each tool and child dialog is Windows 10 Pro 22H2 [19045.4046](https://learn.microsoft.com/en-us/windows/release-health/release-information). Only Start and the centered taskbar use Windows 11 Pro 23H2 [22631.3155](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information). The [reference sheet](../prototypes/desktop/README.md#reference-sheet) records prototype rectangles. It contains no measurements from either Windows build.

### Evidence keys

- **G** · [D04 guest report](../tests/d04/README.md), [checks](../tests/d04/check.py) and [trace](../tests/d04/observed.txt) at [12ef252](https://github.com/bsmokeee/ConcordNT/tree/12ef252fc810ddbaf2318908e12f95e320c3f8db/tests/d04). Offline Ubuntu Base 26.04.1 amd64, Xvfb, Tk, synthetic input, 100% and 150%. Actual console dispatch at 150% only. Both Windows console runs printed an XDG runtime directory diagnostic and produced the expected output.
- **S** · [D18 checks](../prototypes/desktop/check.cjs) and [recorded results](../prototypes/desktop/README.md#checks-and-remaining-gaps) at [5f873da](https://github.com/bsmokeee/ConcordNT/tree/5f873da4d66f6ced3d8848367bc5062c5fa3f5d3/prototypes/desktop). Offline headless Edge 159.0.4402.78, 1280×720 and 1920×1080, 100% and 150% approximated with CSS viewports. Selected controls also ran with forced colors, reduced motion and longer labels. Use only the in-page controls here. The simulated tools never touch actual devices, connections or registry data.

## Run and the shell boundary

[Shell #27](https://github.com/bsmokeee/ConcordNT/issues/27) · [Study #83](https://github.com/bsmokeee/ConcordNT/issues/83). Begin in desktop search for G or an open document for S. The [study's Run dialog](../prototypes/desktop/README.md#run-and-device-manager) uses Ctrl+Shift+Space or Start search. The browser leaves Win+R to the host.

| ID | Route and target | V/B/A | Observed result | Next check |
|---|---|---|---|---|
| W03.04.open | G · Win+R → Open field | L/L/L | Local binding focused the field. Empty OK disabled. Dialog measured 394×158 and 601×223 | Global invocation, placement and text metrics |
| W03.04.browse | G · Browse → file list → Escape | U/L/L | Draft survived. Focus returned to Browse, reverse Tab reached Cancel | Native picker and inaccessible folders |
| W03.04.quote | G · Open a spaced PE path → confirmation | L/L/L | Browse returned a quoted choice. Escape from confirmation left no history or dispatch | Other quoting, file identity and prompt layout |
| W03.04.launch | G · Confirm registered Windows console | U/L/L | Expected output. Reopening Run selected the previous choice | Graphical child and persisted history |
| W03.04.alias | G · Quoted %USERPROFILE% alias → ELF | U/L/U | One fixed spelling resolved. No general variable expansion | Unknown names, environment scope and path variants |
| W03.04.changed | G · Changed file → error → correct and retry | U/L/L | Refusal preserved the alias and prior history. Restored file ran and both choices appeared | Concurrent replacements and timeout |
| W03.05.search | G · Win+S → query → console result | L/L/L | Focus returned from list to search. Both providers ran without changing Run history | System-wide shortcut and accessible results |
| W03.04.error | G · Unknown name → dismiss error | U/L/L | Run and search showed matching errors and retained input and focus. No dispatch | Localization and error announcement |
| W03.04.study | S · Alias with extra arguments → Browse | U/P/P | Refused text survived dismissal and Browse cancellation. Choosing an alias filled Run | Real picker, quoting and history beyond one remembered alias |
| W07.01.dispatch | G · devmgmt.msc → Device Manager | U/X/L | Unavailable in Run and search. Escape restored input focus | Native inventory provider |
| W08.01.dispatch | G · ncpa.cpl → Network Connections | U/X/L | Same refusal. No history or applet launch | Read-only connection provider |
| W12.01.dispatch | G · regedit → Registry Editor | U/X/L | Same refusal. No history or editor launch | Explicit runtime and user scope |

## Device Manager

S only · [Walkthrough](../prototypes/desktop/README.md#run-and-device-manager) · [Administration #41](https://github.com/bsmokeee/ConcordNT/issues/41) and [hardware #86](https://github.com/bsmokeee/ConcordNT/issues/86). Begin with one fictional Ethernet device and its category collapsed.

| ID | Route and target | V/B/A | Observed result | Next check |
|---|---|---|---|---|
| W07.01.open | Run → devmgmt.msc or Start → Device Manager | P/P/P | Focus landed on Network adapters | Other categories, connection view and badges |
| W07.01.tree | Right, Down → adapter → Shift+F10 | P/P/P | Selection exposed Properties. Pointer context menu also worked | Hidden devices, refresh and disappearing selection |
| W07.02.general | Enter → General tab | P/P/P | Properties focused General | Device identity and unavailable fields |
| W07.02.driver | Right → Driver tab | P/P/P | Driver selected, General hidden. Tab reached the page and OK | Real metadata, Details, Events, Resources and power pages |
| W07.03.update | Driver → Update Driver | P/X/P | Disabled and skipped in traversal | Explain policy and distinguish unavailable support from denial |
| W07.03.rollback | Driver → Roll Back Driver | P/X/P | Disabled and skipped in traversal | Prior driver availability and recovery result |
| W07.02.return | Escape or Cancel → adapter | P/P/P | Keyboard and pointer dismissal restored focus to the adapter | Return after provider refresh and screen-reader announcement |

## Network Connections

S only · [Walkthrough](../prototypes/desktop/README.md#network-connections) · [#41](https://github.com/bsmokeee/ConcordNT/issues/41) and [#86 capability plan](HARDWARE-CAPABILITIES.md). Begin with the fictional Ethernet defaults. Each child edits a draft. The outer Properties dialog alone accepts changes for this page.

| ID | Route and target | V/B/A | Observed result | Next check |
|---|---|---|---|---|
| W08.01.open | Run → ncpa.cpl or Start → Network Connections | P/P/P | Ethernet received focus | Multiple adapters with matching names and classic category route |
| W08.02.status | Shift+F10 → Status or Enter | P/P/P | Status offered Details and Properties | Missing link, actual speed and counters |
| W08.02.details | Details → Escape | P/P/P | Address, DNS and metric matched accepted values. Focus returned to Details | Stale service, unplug and unavailable fields |
| W08.02.properties | Status → Properties or adapter context menu → Properties | P/P/P | Binding list opened with IPv4 available | Configure, real bindings and authorization |
| W08.03.manual | IPv4 → Properties → manual address | P/P/P | Automatic fields initially disabled. Reverse Tab wrapped to Cancel | IPv6, extra addresses and native policy |
| W08.03.invalid | OK with invalid IP, mask, gateway or DNS | P/P/P | Error text, invalid flag and field focus. Correction cleared the error | Provider rules and spoken feedback |
| W08.03.metric | Advanced → manual metric → OK with zero | P/P/P | Error focused metric. Correcting to 77 removed the warning | Automatic calculation and route precedence |
| W08.03.escape | Escape from Advanced → IPv4 | P/P/P | Focus returned to Advanced. Address draft survived. Reopening showed automatic metric | Verify the very next Tab and reverse Tab stay in the parent |
| W08.03.parent | Accept child, cancel parent, reopen | P/P/P | IPv4 cancellation discarded the accepted metric. Outer cancellation left Details at defaults | Repeat with a concurrent provider change |
| W08.03.apply | OK through all three layers → Details | P/P/P | Page showed 192.0.2.91, DNS 192.0.2.54 and metric 77 | Authorized application and independent readback |
| W08.03.restore | Reopen → automatic choices → OK → Details | P/P/P | Page showed 192.0.2.42, DNS 192.0.2.53 and Automatic again | Real recovery remains separate from discarding a draft |

## Registry Editor

S only · [Walkthrough](../prototypes/desktop/README.md#registry-editor) · [#41](https://github.com/bsmokeee/ConcordNT/issues/41), [app state #15](https://github.com/bsmokeee/ConcordNT/issues/15) and [registry lifecycle #17](https://github.com/bsmokeee/ConcordNT/issues/17). Begin with four page objects and no external registry. Reset to the original strings before testing search or editing. Reopen the window without reloading to check persistence.

| ID | Route and target | V/B/A | Observed result | Next check |
|---|---|---|---|---|
| W12.01.open | Run → regedit or Start → Registry Editor | P/P/P | Current-user root focused | Additional roots, scope display and column sizing |
| W12.01.tree | Expand Software → ConcordStudy → Tab | P/P/P | Values pane showed names, REG_SZ types and string data | Large trees, keyboard selection and scaling |
| W12.01.path | Unknown address → dismiss | P/P/P | Text and correction focus stayed in the address field | Unavailable roots and permission errors |
| W12.02.copy | Copy Key Name → move → Go to copy | P/P/P | Returned to the test key using page memory | Actual clipboard permission and user separation |
| W12.02.find | Ctrl+F → Trail → F3 | P/P/P | Greeting then LastView. Next F3 reported the end and dismissal restored value focus | Search scope, filters and other data types |
| W12.02.cancel | Edit LastView → Escape | P/P/P | Original text and value focus survived | Other editors, deletion and confirmation |
| W12.02.edit | Accept string → close and reopen | P/P/P | Markup stayed literal and the modified string survived window close | Reload resets the page. Durable state and undo remain open |
| W12.03.denied | Restricted key → dismiss | P/P/P | Fixed access error returned to the prior key and tree focus | Native denial, authorization and unchanged state |
| W12.03.transfer | Import or export → file choice | U/U/U | No evidence in these fixtures | Formats, cancellation, partial failure and restore |

## Advancing a row

I recommend read-only adapter status as the first #41 integration check. Preserve the refusal until a real provider can identify the selected adapter and report missing fields. Never turn a simulated success into a system change. Test launch, query, edit, cancel, commit and recovery independently.

For each comparison record the exact edition, build, installed features, permissions, provider, resolution, scale, theme, language and input method on both sides. Start with light theme and en-US. Match the reference at each size. Check dimensions, typography, icons, focus, keys, pointer behavior, assistive output, errors and state after reopening. Keep ConcordNT branding, original or licensed assets, native authorization and accessibility differences visible. Publish only sanitized measurements from authorized disposable fixtures. No personal desktop or imported Windows assets.

A new build or discovery can reopen any result. Append rows for new routes, including unlisted features. The remaining tracker groups stay open. I used Codex for reconciliation, Google Antigravity for the next-Tab check and GitHub Copilot for separating prototype and guest results.

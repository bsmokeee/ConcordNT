# ConcordNT desktop study · Work → game → work

I built the first [D18](https://github.com/bsmokeee/ConcordNT/issues/83) journey as a **local simulation**. Open [index.html](index.html) from a checkout in an isolated browser. No build or server is needed. The Simulation button shows the keyboard guide. Use fictional text only. Save keeps a copy in the page. Reload discards everything.

The editor represents a Windows app, Concord Explorer a Linux app and Summit Run an offline game. All three are page elements. Game progress advances only when requested. Audio, quiet hours, files, the account, clock and power controls have no effect on a device. No app launches, login, file access, clipboard API, telemetry or remote resources are required. This adds no service, shell or release feature.

## Try it

1. Type in **Trail notes.txt** and select a few characters. Leave the change unsaved. Open Start with **Ctrl+Space** or its centered button. Type **Summit Run** and press Enter. Alternatively use the pinned tile or taskbar.
2. Press Enter to advance one checkpoint. The simulated banner leaves the game focused. Press **F6** and Enter to return to the editor. Check that typing replaces exactly the text you selected.
3. Open Start and search for **Notifications**. Press Enter, then Space to silence banners. Escape returns to the editor. Repeat with **Sound**. Press Down to choose headphones, Tab to reach volume, Right to increase it, then Escape. The tray buttons open the same controls.
4. Use the game taskbar button. Advance another checkpoint. Progress should continue and the second banner should stay hidden. Close the game. Use Start → Recommended → **Summit Run / Missing shortcut**. The error offers a way back to your app. The pinned game still works.
5. Open Documents through Concord Explorer. Choose Control Panel and try its Category and Large icons views. Close both. The original document and unsaved edit should still be present.

Start initially focuses Search. Tab proceeds through the list toggle, matching apps, recent entries if present, account and power. Shift+Tab reverses that order. Account and power explain why real actions are unavailable. Escape goes back one layer. F6 lists open windows, including minimized ones, with the previous app first. Tab to choose another. These in-page shortcuts avoid requiring the host Windows key or Alt+Tab. Browsers and input methods can reserve keys. Use the visible controls when needed.

## Run and Device Manager

Use **Ctrl+Shift+Space** in the page or search for **Run** in Start. The host retains Win+R. Enter `devmgmt.msc` and press Enter. The focused item is **Network adapters**. Press Right to expand, Down to select the fictional Ethernet adapter, Shift+F10 for the context menu, Enter for Properties and Right for Driver. Tab visits the page, OK and Cancel, skipping both disabled driver actions. Escape returns to the selected adapter. Left moves up to the category and Left again collapses it. Closing Device Manager returns to the previous app.

For the pointer route use Start search for **Device Manager** or **devmgmt.msc**. Select the category, right-click the adapter, choose Properties and open Driver. The Action menu provides another route. A single simulated Device Manager window is shared between routes. Returning to an open window retains its selection.

For error recovery enter an unknown name in Run. OK returns to the selected original text. Browse lists only the simulated aliases in [utilities.js](utilities.js). Escape backs out without changing the field. Open copies the selected alias into Run. Pressing OK there invokes the in-page action. Run remembers only the last successful alias in memory. It accepts an optional pair of surrounding double quotes, including `"Summit Run"`. Additional arguments and other text are rejected. The runner never passes the field to a shell, operating system or file picker.

The behavioral references are Microsoft's [Device Manager overview](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/using-device-manager) and [Run entry route](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/usbview). The adapter, provider and driver values are fictional. This prototype neither reads hardware nor changes any driver.

## Network Connections

Enter `ncpa.cpl` in Run or search for **Network Connections** in Start. Both focus **Ethernet**. Press Enter or use Shift+F10 → **Status**. **Details** shows the fictional address, gateway, DNS servers and metric. Escape returns to Details in the Status dialog. Choose **Properties**, select **Internet Protocol Version 4 (TCP/IPv4)** and open **Properties**. The adapter's right-click menu also goes straight to Properties.

1. Select manual addressing and try `192.0.2.91` with mask `255.0.255.0`. OK focuses the invalid mask. Try `255.255.254.0` and gateway `192.0.3.1`. Select manual DNS and enter `192.0.2.54`.
2. Open **Advanced**, turn off Automatic metric and try `0`. Correct it to `77`. Cancel returns to Advanced in IPv4, keeping the address draft. Open Advanced again and check that the metric is automatic.
3. Each OK passes a draft to its parent. Only OK in Ethernet Properties applies it to this page. Cancel or Escape at any layer discards that layer and its accepted children. Back out through IPv4 and Ethernet Properties. Details should still show `192.0.2.42`, `192.0.2.53` and Automatic. Repeat with OK all the way out to see the new values. Reload resets everything.

I used Microsoft’s [automatic and manual address settings](https://support.microsoft.com/en-gb/windows/experience/connectivity-networking/essential-network-settings-and-tasks-in-windows) and [interface metric concept](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/automatic-metric-for-ipv4-routes) as references. The latter describes Windows Server. The [study](network.js) uses its own simplified validation. Four decimal octets without padding, a contiguous /1–/30 mask, a host address and an optional distinct gateway in the same subnet are required for manual IP. Manual DNS needs one address and permits a different second one. Metrics range from 1 to 9999. These rules exercise entry and correction. No interface discovery, traffic, routing or host configuration occurs.

## Registry Editor

Enter `regedit` **in the study’s Run dialog** or search Start for **Registry Editor**. On a fresh launch, focus starts on **HKEY_CURRENT_USER**. Use fictional text only. The [complete key space](registry.js) is four objects in the page.

1. Press Right twice to expand and enter **Software**. Repeat to reach **ConcordStudy**. Left moves to the parent or collapses an expanded branch. Up, Down, Home and End navigate visible rows. With a pointer, use the arrows or double-click a parent.
2. **Copy Key Name** selects the displayed path and remembers the current key in the page. Move elsewhere and use **Go to copy** to return. The study never accesses the system clipboard. The address bar accepts a complete simulated path such as `Computer\HKEY_CURRENT_USER\Software\ConcordStudy`. Entering an unknown path returns to the original text after dismissal. Escape restores the selected key.
3. From the test key press Tab for the values pane. Up and Down change rows. Press **Ctrl+F** and enter `Trail`. The initial search starts at the first key and checks names and string data without case sensitivity. **F3** or **Find Next** moves from Greeting to LastView. Another F3 reports the end. Escape returns to the result.
4. Press Enter or double-click a value to edit its string. Cancel or Escape keeps the existing text. OK changes that row until reload, including across simulated window closes. Shift+Tab from the selected row returns to the tree. Choose **Restricted** to see a simulated access denial. Dismiss it to return to the prior key with values intact.

I used Microsoft’s [Registry Editor entry route](https://support.microsoft.com/en-us/windows/experience/system-configuration-tools-in-windows) and [string value type](https://learn.microsoft.com/en-us/windows/win32/sysinfo/registry-value-types) as behavioral references. This study never reads or writes a real registry. Its access error is a fixed fixture and exercises no actual permissions.

## Reference sheet

Comparison targets are Windows 10 Pro 22H2 [19045.4046](https://learn.microsoft.com/en-us/windows/release-health/release-information) for desktop surfaces and Windows 11 Pro 23H2 [22631.3155](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information) for Start and taskbar only. Both are February 2024 builds. The intended comparison uses stock components, light theme, en-US and the same screen, scale and input mode for each pair. Microsoft documents [Start](https://support.microsoft.com/en-us/windows/experience/personalization/customize-the-windows-start-menu), [taskbar alignment](https://support.microsoft.com/en-us/windows/customize-the-taskbar-in-windows-0657a50f-0cc7-dbfd-ae6b-05020b195b07) and [shortcuts](https://support.microsoft.com/en-us/windows/keyboard-shortcuts-in-windows-dcc61a57-8ff0-cffe-9796-cb9706c75eec). These are behavioral references. **No screenshots or measurements from those Windows builds were taken.** Exact parity remains unverified.

I measured these prototype rectangles in CSS pixels, rounded to the nearest pixel. Each entry gives left, top, width and height. I divided screen dimensions by scale and rounded down to obtain the browser viewport. This approximates available space and does not exercise Windows DPI handling.

The first five measurements use the initial page, the first opening of Start and the editor’s File menu. The center group includes three shell controls and four pinned apps.

| Screen and scale | Taskbar | Center group | Normal editor | Start | File menu |
| --- | --- | --- | --- | --- | --- |
| 1280×720 at 100% | 0,672,1280,48 | 477,677,326,40 | 243,101,691,450 | 330,62,620,600 | 244,155,175,60 |
| 1280×720 at 150% | 0,432,853,48 | 273,437,308,40 | 119,30,580,372 | 117,10,620,412 | 120,84,175,60 |
| 1920×1080 at 100% | 0,1032,1920,48 | 797,1037,326,40 | 365,155,850,520 | 650,422,620,600 | 366,209,175,60 |
| 1920×1080 at 150% | 0,672,1280,48 | 477,677,326,40 | 243,101,691,450 | 330,62,620,600 | 244,155,175,60 |

The second set covers the editor’s unsaved-close dialog, Documents in Explorer, Control Panel in Category view and its Hardware and Sound button. The last column measures the centered group after reload with forced colors, reduced motion, the longer label fixture and all three utilities open. The three extra buttons are Device Manager, Network Connections and Registry Editor.

| Screen and scale | Unsaved dialog | Explorer | Control Panel | Sound category | Three utilities (forced colors) |
| --- | --- | --- | --- | --- | --- |
| 1280×720 at 100% | 440,270,400,180 | 166,60,830,524 | 307,134,720,396 | 333,267,219,46 | 407,676,467,40 |
| 1280×720 at 150% | 227,150,400,180 | 111,39,572,337 | 205,86,589,255 | 231,219,219,46 | 207,436,440,40 |
| 1920×1080 at 100% | 760,450,400,180 | 250,93,830,555 | 461,206,720,425 | 487,339,219,46 | 727,1036,467,40 |
| 1920×1080 at 150% | 440,270,400,180 | 166,60,830,524 | 307,134,720,396 | 333,267,219,46 | 407,676,467,40 |

Run `node prototypes/desktop/check.cjs --measure` to print one row per configuration during the checks. Read across both tables in order, using the screen label once. The study checks that seven visible buttons initially and ten in the final layout stay centered within one CSS pixel and clear both the guide and the tray. These assertions use the unrounded rectangles. The printed dimensions record this run. They can change with browser or font metrics and are not Windows measurements.

I used 13 px system UI text, 15 px monospace document text, a 31 px title bar, 46 px caption controls, a one-pixel square frame and a 400 px launch dialog. Start has 34 px app icons and a six-column pin grid. Taskbar icons are 26 px in 44×40 buttons. A longer underline marks the active window. Menus, the window switcher, dialog and tray flyouts keep square corners. Focus uses a visible outline or text caret. There is no animated motion. An ordinary banner lasts four seconds, never takes focus and can be silenced.

## Checks and remaining gaps

I ran [check.cjs](check.cjs) on 2026-12-31 with Node 24.22.3, Playwright 1.62.1 and headless Edge 159.0.4402.78. Use an existing Playwright installation resolvable by Node and assign `D18_BROWSER` to the absolute browser executable if needed. Run from the repository root.

```text
node prototypes/desktop/check.cjs
Chromium 159.0.4402.78
1280 720 1 PASS
1280 720 1.5 PASS
1920 1080 1 PASS
1920 1080 1.5 PASS
```

The test launches a temporary sandboxed browser with offline contexts and blocks requests outside this directory except the exact local Start image. At each size it also reloads with forced colors, reduced motion and `?labels=de` for two long German controls. These are label stress cases only. I inspected the editor, Start, game, small high-contrast flyouts, Run, the Driver tab, the IPv4 mask error and the registry search result. No horizontal clipping appeared in the checked controls. Native select rendering, zoom, other fonts, real keyboards, assistive technology, touch, mixed displays and human usability remain unverified.

| [Coverage](https://github.com/bsmokeee/ConcordNT/issues/88) | Observed task and correction | Still open |
| --- | --- | --- |
| W03.02 · Start | All apps, pin and search reach the same game. Enter initially advanced a checkpoint during launch. Consuming Enter in Search keeps the counter at zero. | Full search, account and power behavior |
| W03.03 · Taskbar | Both button counts stayed centered within 1 px without side overlap. Running buttons minimize or restore the same window. | Grouping multiple windows of one app, previews and pin editing |
| W03.06 · Switching | F6 and the taskbar preserve progress, the edit and backward selection. Immediate typing confirms the caret. F6 initially focused the editor after minimizing the game. Putting the active app last by identity restores the previous game checkpoint. | Native switching, snapping, drag, resize and virtual desktops |
| W03.07 · Tray | Silence removes a visible banner and suppresses the next one. The second output and new volume survive reopening. | Complete notification history, audio stack, calendar and device policy |
| W04.01 · Window, menu and dialog | Maximize, restore, File menu dismissal, failed launch and unsaved close cancellation return to the document. | Full menus, system menu, other error paths and disabled states |
| W05.01 · Explorer | Documents opens the same note. Only named actions work. The folder tree is illustrative. | Ribbon, navigation, filesystem, permission and property dialogs |
| W06.01 · Control Panel | Category and Large icons reach the simulated controls directly. | Intermediate applets, Small icons, search and actual settings |
| W14.06 · Focus | A duplicate handler initially dropped Start on Escape from Power. Back now restores the originating control. Tab wraps in the dialog. | Human keyboard and screen-reader evidence, RTL and full translations |
| W03.04 · Run | A name with extra text was refused and preserved. Browse Cancel retained it. Browse Open returned a valid alias. Exact Run search wins over Summit Run. | Full history, environment expansion, real files and native shortcuts |
| W07.01 · Device Manager | Start and Run focus the network category on fresh entry. Keyboard expansion, selection, context menu, pointer and collapse passed. | Other categories, views, hidden devices, refresh and live inventory |
| W07.02 · Properties | General and Driver accept arrow keys and pointer input. Escape and Cancel restore the same adapter. Forced colors and reduced motion passed the Driver geometry check. | Other property pages, provider extensions and real hardware |
| W07.03 · Driver actions | Update and rollback were disabled and skipped in tab order. | Authorization, real changes, errors and restart behavior |
| W08.01 · Network Connections | Run and Start focus Ethernet. Shift+F10 and right-click expose Status and Properties. | Other adapters, Network and Sharing Center and full menus |
| W08.02 · Connection | Details reflects only applied values. Closing nested dialogs restores focus. Speed and counters are fictional. | Configure, editable bindings, live counters and adapter policy |
| W08.03 · IPv4 | Manual and automatic IP, DNS and metric, invalid inputs, focus wrap and nested cancellation passed. | IPv6, additional addresses, routes, DNS suffixes and native validation |
| W12.01 · Registry Editor | Start and Run focus the same root. Both tree routes, address correction and separate name, type and data columns passed. | Other roots, large trees and column resizing |
| W12.02 · Find and edit | A page-only copied path returns to the key. Search advances to a second string. Escape cancels the edit and accepted markup remains literal text. | Search filters, other types, favorites, creation, rename and deletion |
| W12.03 · Access errors | Opening Restricted reports denial and restores context. Reload clears edits. | Native enforcement, persistence, scope and import or export |

All four initial #83 utility routes have local walkthroughs. The reference comparison, wider surface coverage and user observations remain open. No inventory item is certified.

## Editable sources and rights

The [Start button assignment](https://github.com/bsmokeee/ConcordNT/issues/83#issuecomment-8250279639) uses the [approved static emblem](https://github.com/bsmokeee/ConcordNT/blob/801d8fccd3ae01812b2a2d5f49bb24493fc3d095/assets/branding/concordnt-gold-icon.png) from [#94](https://github.com/bsmokeee/ConcordNT/pull/94). Keep `assets/branding/concordnt-gold-icon.png` at the repository root alongside the `prototypes` tree. The original gold-on-black image is scaled proportionally to 32 CSS pixels inside the existing centered button. Its accessible name remains **Start**. There is no boot animation on the taskbar.

I tested with the exact #94 PNG in a local checkout layout. The check pins its SHA-256 and verifies the decoded image and position. From Simulation, Tab reaches Start. Enter opens search and Escape returns to the document. The same route works with Space in forced colors. All four configurations retained the 40 reference rectangles. I used Codex, Google Antigravity for the keyboard checks and GitHub Copilot for the local image checks.

[Markup and vector icons](index.html), [wallpaper](lake.svg), [styles](desktop.css), [interactions](desktop.js) and [test](check.cjs) are original MIT-licensed study files. Fonts resolve locally with generic fallbacks. No Microsoft artwork, fonts, binaries, sounds or screenshots are distributed. I used Codex for implementation including the Registry Editor and its offline tests, Google Antigravity for interaction pitfalls and GitHub Copilot for a draft selection test. I corrected its reversed selection offsets and checked the actual direction and replacement text. For Network Connections I used Google Antigravity’s nested-cancellation suggestions and adapted GitHub Copilot’s draft subnet-mask check.

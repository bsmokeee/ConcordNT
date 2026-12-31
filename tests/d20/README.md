# D20 · Which test app is busy?

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/85#issuecomment-8244798200) · [Accounting](../../apps/task-manager/accounting.py) · [Processes view](../../apps/task-manager/processes.py) · [Measurement method](../../docs/PERFORMANCE-METHODOLOGY.md)

## Scope and design

I checked `f3a4d1a455950fa4c20de9721734670223d7b706`. The [B03](../b03/README.md) launcher gives each application private configuration and a profile lock. [C03](../c03/README.md) shows process creation and observable exit. Neither provides a desktop overview or a trustworthy mapping of all compatibility processes. This first view uses an explicit fixture roster from the launcher. It never scans the host or guesses application membership from paths, command lines or process names.

I compared the system-wide [procps top](https://man7.org/linux/man-pages/man1/top.1.html) model, Linux [procfs](https://docs.kernel.org/filesystems/proc.html) and Microsoft’s [Task Manager overview](https://learn.microsoft.com/en-us/troubleshoot/windows-server/support-tools/support-tools-task-manager). I used kernel accounting directly for the registered children and [Tk's themed tree](https://docs.python.org/3/library/tkinter.ttk.html) for keyboard grouping. No procps code, proprietary controls or artwork were imported. The Windows reference describes grouping. It is not a measured 22H2 desktop reference.

- Launch the original Orbit workload and its short-lived child alongside the Notes Windows test client under the pinned Wine runtime. Both clients request the same local coordinator's readiness. Show that process once under Shared services. A known fixture without an app association stays Unattributed. The launcher also owns Gallery, a separate app that exits between samples. Do not infer what the rest of Wine, Xvfb or the session is doing. Those processes and the viewer itself are outside the roster.
- The trusted controller registers a small fixed set of **live, unreaped** children with stable logical labels. It supplies the Wine client launch PID, never a Windows PID mapped by name. Accept only one entry per Linux PID and an unprivileged real/effective user match. Check directory ownership before reading counters. Refuse an inaccessible registration and show missing values. Release descriptors when the view closes. No termination, priority control, privileged daemon, telemetry, command-line capture or process memory contents.
- Retain the original process directory descriptor and a Linux [pidfd](https://man7.org/linux/man-pages/man2/pidfd_open.2.html). Check the pidfd for exit before checking procfs ownership again. A procfs descriptor does not transfer to a reused PID. Compare start ticks and check for exit on both sides of an aggregate memory read. An exited or inaccessible registration stays retired. A new launch needs fresh registration and an initial CPU sample. The design assumes a trusted controller, stable credentials and no unrelated program replacing a live fixture. It does not classify arbitrary system processes.

## What the numbers mean

| Column | Computation and limits |
| --- | --- |
| CPU | Difference of user plus system ticks from [stat fields 14 and 15](https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html), divided by clock ticks per second, the **observed** per-process monotonic interval and the guest CPU count. Display percent of total logical CPU capacity. No waited-child times. A first reading has no rate. Very short intervals show quantization. |
| Memory (PSS) | [smaps_rollup](https://docs.kernel.org/filesystems/proc.html) aggregate PSS in KiB divided by 1,024 for MiB. Shared resident pages contribute proportional shares. Sum PSS only across live registered members. Raw RSS is recorded for comparison only. No memory values are read from the process address space. |
| Status | Running, Exited or Inaccessible. A group with both ended and live members counts running members. It excludes ended members from current totals. A lost interval is not reconstructed. One inaccessible member makes group totals unavailable. Missing counters propagate independently. The dash means unavailable and never stands for zero. |

Normal refresh is scheduled one second after the last update. The UI preserves rows and focus when values change. Use Up and Down to select a row, Right and Left to open, enter or back out of a group, Enter to toggle and F5 to refresh. View offers expansion, collapse and pause. Refresh now also works when paused. Only the test harness asks the fixtures to exit. #27 owns the shell entry point. #30 owns game benchmarks and #41 owns configuration.

## Accounting check

[The controller](check.py) surrounds each collection with two calls to an independent [native reference](reference.c) for the same live processes. For the comparison, let A and B be the native [process CPU clock](https://man7.org/linux/man-pages/man3/clock_getcpuclockid.3.html) readings bracketing the start sample, and C and D the corresponding readings at the end. The tick-derived CPU time must lie between C − B and D − A, allowing two clock ticks for separate user and system rounding. Require actual CPU progress on both foreground clients during load.

Compare the ending RSS with the adjacent [statm resident count](https://man7.org/linux/man-pages/man5/proc_pid_statm.5.html) times the guest page size. Report the signed difference in KiB. The kernel documents that statm is approximate. It cannot independently validate PSS. Require positive PSS no larger than the rollup RSS for every measured live fixture. Counter denial, foreign ownership and a changed start time use explicit doubles on these same test fixtures. No unrelated accounts are inspected.

The sampler records wall and process CPU nanoseconds for each collection, excluding the independent reference, formatting and UI. Use a nominal one-second wait in idle and load intervals. Keep timestamps for each role. The helper and Gallery exit before the load interval. Every measured workload block has the same independently calculated checksum. Check it before and after observation, and require normal exit after viewer close. This checks workload results, without assuming zero scheduling impact. The runs are functional observations under emulation, not matched hardware trials or a speed ranking.

## What I observed

[Sanitized observations](observed.txt) include source and build hashes, the private guest frame digest and all 20 measured counter rows. The one-vCPU guest reported 100 ticks per second. Six fixtures contributed to the idle samples, four to the load samples. The simulated denial has no counter row. All ten tick deltas reconciled with the native clock brackets at the stated tolerance.

Two earlier attempts exposed separate exit issues. The first check tried to add a retired child's missing PSS to the surviving app. The next run caught a retired child without the expected Exited state. I added an explicit pidfd exit check and kept strict assertions for the retired child, retired Gallery and surviving game. The current check compares both live members at idle and only the surviving member at load.

| Interval | Elapsed by role | Orbit CPU | Notes CPU | Collection wall time, first / last | Sampler CPU time, first / last |
| --- | --- | --- | --- | --- | --- |
| Idle | 1,008.04–1,010.25 ms | 0.0% | 0.0% | 5.14 / 7.75 ms | 5.03 / 7.72 ms |
| Load | 1,017.47–1,020.88 ms | 49.1% | 49.0% | 11.61 / 15.96 ms | 4.04 / 4.67 ms |

Both busy clients consumed 500 ms of CPU by ticks. Their respective native clock brackets were 492.18–501.66 ms and 492.08–500.86 ms. The other measured deltas were zero on both sources. All ten ending RSS differences were 0 KiB here. The two clients completed 217 and 196 blocks, respectively, with checksum 3698585861. The idle and load rosters differ, so these four collection costs cannot isolate the effect of load. The viewer ran after the load ended. At sample four the frame showed the expanded Orbit group, a live game, the exited helper, the unavailable group and the refresh button without visible clipping.

### Desktop coverage

[W11.01](https://github.com/bsmokeee/ConcordNT/issues/88) remains partial under [the desktop plan](https://github.com/bsmokeee/ConcordNT/issues/83). I used an original Windows 10-style detailed Processes tab, a View menu, an expandable table and text statuses with a light selection highlight. I checked the private 1024×768 guest frame and the widget geometry. The scripted test exercised Right, Down, Left, Enter, F5, the timer, pausing and the refresh button. The selected group kept focus and stayed expanded across refresh.

The display is limited to the fixed English fixture labels. I have no reference-machine comparison with Windows 10 22H2, assistive technology results, high-DPI or human usability measurements. The compact view, other tabs and Ctrl+Shift+Esc shell launch remain open. This slice grants no control over the listed processes.

## Reproduce in a disposable guest

Use the [D03 inputs](../d03/README.md), including the verified [B01 runtime](../../docs/experiments/b01-console-launch.md#reproduction-inputs), Ubuntu [snapshot](../../docs/experiments/a12-ubuntu-compiler-inputs.md), native compiler and MinGW-w64, Python 3.14, Tk, DejaVu and Xvfb. Verify the 122 Ubuntu Base 26.04.1 amd64 baseline rows, all 110 supplemental package hashes, 232 installed rows and both clean audits. Use one QEMU TCG CPU, 12 GiB guest memory and `concordnt.d20=1` on the command line. Keep the guest offline, with no host mounts, personal data, host display, input devices or graphics hardware.

Place [app-state](../../tools/app-state) as an executable in `/lab/d20/`. In the same folder place both Python modules from `apps/task-manager/` plus [work.c](work.c), [reference.c](reference.c), [run.sh](run.sh), [session.sh](session.sh) and [check.py](check.py). Use LF sources and read-only lab inputs. As in D03, begin as the ordinary temporary user with UID/GID 1208, no extra groups or privileges and fresh private tmpfs home `/home/a04` in the guest.

```sh
sha256sum /lab/d20/*
mkdir -m 700 "$HOME/rebuild" "$HOME/frame" "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab"
cd "$HOME"
timeout -k 8 550 xvfb-run -a -s '-screen 0 1024x768x24 -nolisten tcp -fbdir /home/a04/frame' /bin/bash /lab/d20/run.sh
```

The only display is the private X server. The UI test sends Tk events to its own window. The native test controller holds both profile locks, starts the shared coordinator and two clients, and requests normal exits after closing the view. Retain only the synthetic output and private test frame for review. Dispose of this guest including both profiles at shutdown. Do not use this harness on a live desktop.

The original Python and C code uses existing distribution libraries and tools. [Python](https://docs.python.org/3/license.html), [Tk](https://www.tcl-lang.org/software/tcltk/license.html), Wine, MinGW-w64, GCC and the guest fonts keep their respective notices. I used Codex for implementation and verification. Google Antigravity suggested keyboard behavior and unavailable cells. GitHub Copilot suggested checking the same interval against a native clock. I used a CPU clock for that check because elapsed wall time also includes waiting. Only public design questions were shared.

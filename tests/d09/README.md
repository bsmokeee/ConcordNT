# D09 · Concord Explorer native frontend

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/57#issuecomment-8242633929) · [source](../../apps/explorer/) · [input lock](inputs.tsv) · [observations](observed.txt)

This is a read-only, single-process Linux ELF browser for a stable, trusted local fixture tree. “This PC” denotes the selected root. The six shortcuts resolve **inside that tree**. Start with the directory containing the fixture folders, never a sensitive home, network mount or device tree. No service installation, background daemon, desktop replacement, account access or release artifact.

## Decision and limits

[D08](../../docs/experiments/d08-explorer/README.md) measured 377,696 bytes for independent enumeration versus 381,792 for the RustyFiles adapter build. Those console builds established a small independent option. Neither measured a GUI. I used independent C here so the enumerator can stream bounded batches with access relative to directory descriptors. I chose [GTK 4](https://www.gtk.org/docs/) for its [recycled list items](https://docs.gtk.org/gtk4/section-list-widget.html), [column view](https://docs.gtk.org/gtk4/class.ColumnView.html), multiple selection, accessibility APIs and Wayland integration. This is a development decision for #57. A matched comparison under #63 is still needed before a product choice or speed claim.

- A pane owns one worker, one replacement job and at most four queued pages of 64 rows. A new request increments the generation, empties the queue and wakes the worker. It checks cancellation between entries and again before publication. The UI takes at most one page per 16 ms callback and removes that source on settlement. Closing a split cancels the second scan. The two threads sleep while idle and join at process exit. A blocked kernel call can still delay that pane's next scan or shutdown.
- Each pane retains one model with at most 4,096 entries in filesystem enumeration order before sorting and filtering. The status line discloses truncation. GTK recycles cells. The sidebar lists up to 24 child folders. Each pane has eight tab slots and up to 32 backward and 32 forward path records per tab. Switching re-enumerates without retaining other tabs' rows. No thumbnails, persistent cache or index. Sorting, filtering and binding run on the UI thread within these limits.
- The caller supplies a trusted absolute root with stable ancestors and mount layout. Each worker opens it separately. Descendant directory opens are component-relative, limited to 32 levels and use `O_DIRECTORY|O_NOFOLLOW`. Empty interior components, dot and parent segments fail. Metadata uses `AT_SYMLINK_NOFOLLOW`. Links and special files cannot be launched or traversed from the list. Invalid UTF-8, control and formatting characters in directory entries cause escaped display and disable ordinary row navigation. Names are plain label text. There is no file-content reader, write path or privilege elevation. The browser does not defend against hostile mounts, root substitution or concurrent namespace changes. Copy as path writes the displayed root-relative path to the clipboard only on request.

## Interaction map and reference checks

I followed [#54](https://github.com/bsmokeee/ConcordNT/issues/54), [#83](https://github.com/bsmokeee/ConcordNT/issues/83), [#88](https://github.com/bsmokeee/ConcordNT/issues/88) and the [separate desktop study](../../prototypes/desktop/README.md). Windows 10 22H2 is the target here, including nested dialogs. No Start or taskbar work. Concord branding, independent icons, Linux permission reporting and accessible alternatives are intentional. No matching Windows build, side-by-side pixel comparison, locale matrix or statement of visual parity.

| Inventory | Implemented interaction | Remaining boundary |
| --- | --- | --- |
| W04.01–03, W05.01 | Square title strip and caption actions, File menu and Home, Share, View groups. Ctrl+F1 collapses the ribbon. Quick access, This PC, active ancestors and children, breadcrumbs, Alt+D or Ctrl+L for the address. Alt+Left/Right for history, Alt+Up for parent, F5 refresh. | Window management belongs to the compositor. No shell key or library integration. Path tree follows the active folder. No arbitrary expansion or path completion. |
| W04.02, W05.02 | Details view with resizable sortable columns, row activation, multi-selection, Ctrl+A, invert, Escape, hidden entries via Ctrl+H, current-folder name filter via Ctrl+F, Ctrl+E or F3. Open another tab with Ctrl+T, switch with Ctrl+Tab or Ctrl+Shift+Tab and close with Ctrl+W. View enables dual pane, F6 moves between panes. | One pane and hidden tab strip on first open. Folder names and suffixes supply type hints. Details uses existing metadata. No live watcher, preview reader, icon grid, grouping or indexed search. |
| W04.05, W05.03–07 | Shift+F10 or secondary click opens the item or background menu. Open directories, open in a new tab, copy path, sort, refresh and inspect General, Security and Details with Alt+Enter. Escape closes properties. | Out-of-scope commands such as transfer, deletion, restoring versions, sharing and launching are explicitly unavailable. File operations, device providers, full shell extensions and editable permission sheets require their respective services. |
| W04.06 | Loading, partial, empty and filtered results, errors and capped lists. Navigate away or retry with F5. | No simulated success on a failed open. #58, #59 and #60 retain their own implementations and checks. |

The UI check uses GTK's test accessibility backend. It checks the tree-grid role, accessible labels for the list and search field, keyboard focus on the list, visible selection behavior, grid and status bounds, split panes, a modal dialog, details and high-contrast styling. These checks do not substitute for an AT-SPI client, screen reader, contrast measurements, accessibility certification or real display testing. Keyboard-only navigation runs in the private headless seat. Pointer, touch, focus-ring geometry and exact menu parity remain unmeasured.

## Reading the observations

The first application launch in a fresh guest is called cold. The second is warm. Neither flushes system caches. The harness has already compiled both executables, created the files and started Sway. `us` starts at entry to main. `rows` is the first appended batch, `settled` the final delivery, and `first-list-paint` the first GTK after-paint callback with cells and list data. The eleven-row root fits in a single batch, so it can settle before the first painted list. The compositor's focused and visible xdg-shell window is checked separately before synthetic input. No physical presentation time is implied. Process CPU combines user and system microseconds since process start and peak RSS is in KiB. Exit includes test pacing, capture on the first run and teardown. The runner waits for both PIDs to exit and checks for residual application processes.

The separate test binary adds a 35-second cancellable wait only on the synthetic Slow path. The driver requires three UI ticks while that worker waits. It switches to a separate tab, navigates to Documents and sees exactly four ordinary entries, then returns to Slow and closes that tab. It checks a hidden item, search and selection, a second independent pane, a symlink to a directory, a parent segment and a missing directory. The 4,120-file fixture must produce intermediate results and stop at 4,096. Live cells count factory setups minus teardowns, including GTK overscan, across panes. A count below 16,384 checks that the view did not instantiate all four cells of every row at settlement. The partial sample count depends on scheduling.

Earlier probes exposed a missing development header set and a missed synthetic close on the warm launch. I pinned the development headers, kept a keyboard present on the guest seat and bounded the exit wait. An early capture was blank and one initial scale sample preceded the compositor resize. The final run waits for visible foreground ownership and verifies the actual surface scale and window size before each interaction series. The cold capture includes extra settling time.

| Guest observation | First launch | Second launch |
| --- | ---: | ---: |
| First rows from main (ms) | 658.806 | 443.167 |
| Settled model (ms) | 669.257 | 447.211 |
| First GTK list paint (ms) | 913.128 | 625.013 |
| Process CPU through that paint (ms) | 873.234 | 595.141 |
| Peak RSS through exit (KiB) | 48,148 | 48,168 |

I inspected the private captures. At 1280×720 and 100%, the default single pane shows the full ribbon, path, search field, four columns, eleven rows and status. At 1920×1080 and 150%, the second tab shows Documents, the Projects selection and focus ring, four items and one selection. At 1920×1080 and 200%, the driver checked the 960×540 logical window, keyboard actions and bounds. The ribbon can scroll horizontally at that width. All three synthetic 4,120-entry cases settled with 820 live cells. There was no second platform in this test.

## Reproducing the lab

Run only in a disposable guest prepared like [A04](../../docs/experiments/a04-build-method/UBUNTU.md) and [D01](../d01/README.md). Do not point this fixture runner at a desktop session. It starts its own compositor, synthesizes input and captures the fixture window. Use original fixtures only.

1. Start with the A04 Ubuntu Base 26.04.1 amd64 input set and exact 122 installed packages. Use the [A12 indexes](../../docs/experiments/a12-ubuntu-compiler-inputs.md) for the [Ubuntu snapshot](https://snapshot.ubuntu.com/ubuntu/20261228T000000Z/). Resolve each row of `inputs.tsv` by package, version and architecture, check the index SHA-256 and verify the downloaded archive against column four. Keep the packages and their notices external. The final column selects 172 `install` packages and 12 `headers` archives.
2. During private initramfs assembly add those groups as `/lab/extra/NAME.deb` and `/lab/headers/NAME.deb`, respectively. Add the LF contents of `apps/explorer/{*.c,*.h,explorer.css,build.sh}` under `/lab/apps/explorer` and `run.sh` and `drive.h` under `/lab/tests/d09`. Keep the files root-owned and readable. Include `/lab/extra.sha256` with column four and relative paths and `/lab/all.tsv` with the A04 expected installed rows plus the first three fields of install rows sorted by package in C locale.
3. Use the A04 kernel, init and private archive return, with the following guest steps in place of the second build after the A04 audit. Preserve errexit, pipefail, the A04 working directory `/lab` and the archive of `/lab/logs` and `/home/a04/rebuild`. The guest installs only its local archives. Development headers are extracted under the unprivileged temporary home.

```bash
echo A04_DESKTOP
sha256sum -c extra.sha256 >logs/extra
mkdir /lab/empty
touch /lab/empty.list
apt-get -o Acquire::Languages=none -o Dpkg::Use-Pty=0 -o APT::Install-Suggests=false --no-remove --no-install-recommends -o Dir::Etc::sourcelist=/lab/empty.list -o Dir::Etc::sourceparts=/lab/empty -o Acquire::Retries=0 -y install /lab/extra/*.deb >>logs/apt.log 2>&1
dpkg --audit >logs/desktop-audit
[[ ! -s logs/desktop-audit ]]
dpkg-query -W -f='${db:Status-Status}\t${Package}\t${Version}\t${Architecture}\n' | awk -F '\t' 'BEGIN {OFS="\t"} $1=="installed" {print $2,$3,$4}' | sort -t $'\t' -k1,1 >logs/desktop.tsv
cmp all.tsv logs/desktop.tsv
mount -t tmpfs -o size=1152m,uid=1208,gid=1208,mode=0700,nosuid,nodev tmpfs /home/a04
build=(setpriv --reuid=1208 --regid=1208 --clear-groups --no-new-privs /usr/bin/env -i HOME=/home/a04 PATH=/usr/bin:/bin LC_ALL=C TZ=UTC)
"${build[@]}" id | tee /lab/logs/id
"${build[@]}" /bin/bash -n /lab/tests/d09/run.sh
echo A04_BUILD
"${build[@]}" timeout -k 6 540 /bin/bash /lab/tests/d09/run.sh 2>&1 | tee logs/result
tail -n 3 logs/result
grep -Fxq 'D09 checks passed' logs/result
echo A04_DONE

```

4. Run one QEMU TCG pc guest with the A04 kernel (`7.3.0-23-generic`), one `max` vCPU and 6656 MiB, no default devices, display, monitor, NIC, hardware pass-through, shares or audio. Use a private serial log and command line `console=ttyS0,115200 panic=1 loglevel=4 rdinit=/init concordnt.d09=1`. Require guest exit 0, successful audit, matching package inventory, both executable hashes and `D09 checks passed`. Destroy guest state when done.

The [build script](../../apps/explorer/build.sh) uses the A04 compiler and versioned shared libraries in this lab. For a normal developer environment with GTK 4.12+ headers and pkg-config, the intended command in a fresh output directory is `bash /path/to/apps/explorer/build.sh` followed by `./explorer --measure /absolute/fixture-root`. That alternate toolchain path is unmeasured.

## Source and rights

The new application, test driver, synthetic names, CSS and Cairo glyphs are original MIT work. No upstream file manager code or artwork, Microsoft assets or production integration. I consulted the [GTK accessible API](https://docs.gtk.org/gtk4/class.Accessible.html) and [test helpers](https://docs.gtk.org/gtk4/func.test_accessible_has_role.html). I used Codex to implement and check this change. Google Antigravity suggested generation-based cancellation and bounded batches. GitHub Copilot suggested keyboard focus and selection, accessible names and high-scale checks. Both received public task material only.

I inspected the package manifest and retained the packaged copyright files for the 184 external inputs privately. They remain separate, unmodified evaluation inputs. The versions below identify the main boundaries. Consult the exact per-file notices, including generated code and data, before any packaging.

- [GTK](https://download.gnome.org/sources/gtk/) 4.22.4+ds-0ubuntu0.2 and [GLib](https://download.gnome.org/sources/glib/) 2.88.0-1ubuntu0.1 use LGPL-2.1-or-later principally, with separately licensed tools, tests and data. [Pango](https://download.gnome.org/sources/pango/) 1.57.0-1 includes LGPL-2.0-or-later and LGPL-2.1-or-later files. [Cairo](https://www.cairographics.org/) 1.18.4-3 offers LGPL or MPL terms. These are dynamic system libraries.
- [DejaVu](https://dejavu-fonts.github.io/) Sans 2.37-8build1 uses the Bitstream Vera terms with DejaVu additions and separate packaging terms. The system [Adwaita theme](https://gitlab.gnome.org/GNOME/adwaita-icon-theme) 50.0-1 includes work under CC BY-SA and LGPL terms with file-specific exceptions. No font files or theme assets are in the patch.
- [Sway](https://github.com/swaywm/sway) 1.11-3 (Expat and file-specific terms), [grim](https://github.com/emersion/grim) 1.4.0+ds-2build3 and [wtype](https://github.com/atx/wtype) 0.4-3build1 (Expat) are independent test processes. No binaries, captures or archives are distributed here. Preserve attribution, font and artwork conditions and applicable source and relinking obligations before considering distribution. No clearance follows from the experiment.

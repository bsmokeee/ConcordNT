# D12 · Explorer on the native desktop

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/60#issuecomment-8243688594) · [Component audit](../../docs/CONCORD-EXPLORER-AUDIT.md) · [Read-only browser](../d09/README.md) · [Local search](../d11/README.md)

## Decision and acceptance plan

At `9a2f4ffcf750904132b3d3afa1e44f7a43559c23`, Explorer requires an absolute root. Quick access assumes six English folder names. There is no desktop entry, session service or native volume monitor. I checked the following options before adding desktop support.

| Component | Evidence and choice |
| --- | --- |
| RustyFiles `43b9c39f8d17d134f45b6630b9a396e0b14d9c7a` | The [Linux service](https://github.com/gelenmedya/rustyfiles/blob/43b9c39f8d17d134f45b6630b9a396e0b14d9c7a/crates/rf-linux/src/dbus.rs#L637-L815) includes activation file and default-handler management. Its [device discovery](https://github.com/gelenmedya/rustyfiles/blob/43b9c39f8d17d134f45b6630b9a396e0b14d9c7a/crates/rf-linux/src/devices.rs#L283-L342) combines mountinfo, sysfs and udev. I reviewed source only. The [MIT license](https://github.com/gelenmedya/rustyfiles/blob/43b9c39f8d17d134f45b6630b9a396e0b14d9c7a/LICENSE) does not settle all workspace inputs. No code or assets imported. |
| Existing GTK and GIO | Use the [D09 Ubuntu packages](../d09/inputs.tsv) unchanged. GDBus handles the wire format, and [GVolumeMonitor](https://docs.gtk.org/gio/class.VolumeMonitor.html) supplies drives, volumes and mounts on the main thread. The browser needs neither a second D-Bus implementation nor its own block-device scanner. |
| Registration | [Desktop Entry](https://specifications.freedesktop.org/desktop-entry/latest/exec-variables.html) supports one URL or local path via `%u`. Offer `inode/directory`. Leave [MIME defaults](https://specifications.freedesktop.org/mime-apps/latest/default.html) with the user. Expose [FileManager1](https://wiki.freedesktop.org/Specifications/file-manager-interface/) only on explicit request in the session. Never replace a running provider or queue to take over later. |

In an isolated non-root session I checked selection by exact basename, including spaces and Unicode, a denied folder, hidden and missing names, out-of-root and remote URIs, a competing provider, an existing MIME preference and removal of synthetic media. I examined the actual pane and selection in addition to the D-Bus reply. I retained the keyboard and search checks. No clicks on host media, host desktop settings or user documents.

## Contracts with the shell and application launcher

- [#27](https://github.com/bsmokeee/ConcordNT/issues/27) owns Win+E, process launch, focus and error display. With Concord Explorer selected, launch `concord-explorer --desktop` for the home view. For an explicit directory, supply one absolute local path or local file URI as a separate argument. Preserve any other chosen handler. Never interpolate a path into a shell command.
- [#61](https://github.com/bsmokeee/ConcordNT/issues/61) owns document and application launch, installation and dialog interoperability. A reveal selects a name without running it. For sandboxed Open and Save requests, use the [FileChooser portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.FileChooser.html) with the initiating parent, an explicit user choice and a checked response. Cancellation, unavailable backend or denial grants no new access. A FileManager1 reply grants no file access. No picker backend or runtime DLL replacement here.
- [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88) still govern the Explorer surface. This development scope does not certify visual parity, complete shell integration or assistive technology coverage.

## Session contract

Build with [build.sh](../../apps/explorer/build.sh) in a new empty build directory as in D09. For desktop packaging the resulting `explorer` binary needs the name `concord-explorer` on the session PATH. The [original desktop entry](../../apps/explorer/org.concordnt.Explorer.desktop) belongs in the chosen XDG applications directory. It uses the session's icon theme. No shell, autostart, activation file or automatic change of defaults. Removing this registration means removing that entry and the corresponding executable, leaving unrelated associations alone. The fixture discards its entire private environment.

| Entry | Behavior |
| --- | --- |
| `explorer ABSOLUTE_ROOT` | Existing scoped UI. No FileManager1 export or new media source. |
| `concord-explorer --desktop [FOLDER]` | Use Home as the fixed scope. Local absolute paths and `file:///` URIs under Home are accepted. Invalid and out-of-scope requests display an error. No bus name claim. |
| `concord-explorer --file-manager ABSOLUTE_ROOT` | Explicitly serve one trusted root on the current user session bus for this window's lifetime. The service registers before [RequestName](https://dbus.freedesktop.org/doc/dbus-specification.html#bus-messages-request-name), requests no replacement and refuses a conflict. Exiting the process drops its connection. No system service. |

Use `org.freedesktop.FileManager1` at `/org/freedesktop/FileManager1`. Each method takes a URI array and startup ID. The current subset requires **one** local URI and ignores the startup ID. ShowFolders displays the directory, ShowItems selects the exact visible name in its parent, and ShowItemProperties opens the existing properties sheet after selection. The reply waits for the active pane's scan. A busy service, changed generation, timeout, unavailable target, permission failure or unselectable row returns an error. A failed request may already have navigated to the parent or shown a folder error. Timeout retires the requested selection, without interrupting a blocked filesystem call. The browser never launches the target.

- Desktop modes resolve the six standard user folders through GLib, skipping disabled and out-of-scope entries. Names of drives, unmounted volumes and out-of-scope mounts are informational. Only mounted native paths under the root get navigation buttons. Changes rebuild that list. Removal withdraws the shortcut. Existing open views retain the reader’s ordinary watch and manual refresh behavior.
- Use a stable trusted root and a trusted user session. Enabling the service permits peers on that bus to request navigation and infer whether an item can be shown. Do not enable it in an untrusted shared session. The reader opens the supplied root and uses no-follow opens for each descendant directory. A symlink can be selected as a directory entry. There is no mount, eject, device write, privilege prompt or file-content reader. [Native paths](https://docs.gtk.org/gio/method.File.is_native.html) can include locally mounted network storage. Use a local tree without automounts. Mount replacement, hostile races and sandbox isolation are outside this contract.
- No remote URI, opaque filename, multi-URI batch, shell activation token, cross-root reveal, or automatic permission expansion. Hidden items in FileManager1 requests remain subject to the view choice. Reveal is limited to the current 4,096-row view. Use [local search](../d11/README.md) for a later row. Scope also retains the reader’s 32-level descent limit. Device service availability depends on the installed GIO backend.

## Reproduction

Use only a disposable lab. This fixture writes private settings, creates synthetic files, changes permissions on its own denied directory and sends synthetic keyboard input. It must never run against a personal desktop, live bus, real media or user files.

1. Use [the D11 lab](../d11/README.md#reproduction-and-evidence) with the exact D09 lock, an empty unprivileged home, a 6,656 MiB one-vCPU TCG guest, no NIC, host display, shared folders, physical input, audio or passed devices. Add `concordnt.d12=1` alongside both earlier markers. The VM is test infrastructure only.
2. Include the LF files in `apps/explorer` including the desktop entry, prior D09 and D11 sources and runners, and `tests/d12/{choice.c,drive.h,run.sh}` under `/lab` read-only to the test user. Set the syntax check and 540-second timed command to [the D12 wrapper](run.sh). Require `D12 checks passed`, clean guest exit and the same source, package and archive checks as D11.
3. The wrapper sets `D12_FIXTURES=1` for the existing D11 and D09 process. The extra binaries are a [GIO chooser probe](choice.c) and a [GTK verifier](drive.h) with an in-process media double. The private entry uses the verifier so the test can inspect the selected path. A separate run of the normal binary uses the actual volume monitor on the empty guest seat. A private bus, settings directory and headless Sway session serve only the synthetic fixtures. No physical device behavior is inferred.

## Results and limitations

[Checked observations](observed.txt) include the source hashes, guest inventory and earlier regression runs. The GIO probe found the registered entry alongside a pre-existing handler and launched a folder with a space and Ω. The native window answered ShowFolders. A competing provider failed. The GTK driver verified selection of a name containing both # and Ω alongside a longer lookalike. Escape dismissed Properties. An unreadable directory produced a visible denial and the next valid call succeeded. Ten negative calls returned errors. The two desktop entries, user folders and preferred application settings remained byte-identical.

The first lab script checked the entire sidebar for the absence of the out-of-scope Pictures shortcut. The original D09 tree also contains an ordinary Pictures directory. I corrected the check to distinguish Quick access from the folder listing, and checked both. The synthetic removable drive and mount tested accessible labeling, Enter navigation and shortcut removal. The double replaces discovery, so these checks do not cover physical hotplug, specific mount backends or consent prompts. There was no installation on a personal desktop.

I used Codex for implementation and verification. Google Antigravity suggested restricting reveal to local paths within scope. GitHub Copilot suggested checking reversible removal and preserved choices. Both received public questions only. The implementation and fixtures are original MIT contributions.

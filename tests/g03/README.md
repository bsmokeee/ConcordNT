# G03 · Recover a document and two app settings

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/87#issuecomment-8244583208) · [App profiles](../b03/README.md) · [Path checks](../c04/README.md) · [Data boundaries](../../docs/SECURITY-DESIGN.md)

## Baseline and decision

I checked `677b4f17b67fc386c524d8d324444684c5929d25`. [app-state](../../tools/app-state) can reverse an uninstall by returning a whole retained profile. It cannot recover yesterday’s document or just one earlier setting. [D14](../d14/README.md) rolls back a test package. Neither operation provides user file history.

I checked [restic selection and restore targets](https://restic.readthedocs.io/en/stable/050_restore.html) and [Borg extraction and dry runs](https://borgbackup.readthedocs.io/en/stable/usage/extract.html). Both are useful references for a future archive provider. This experiment needs a much narrower contract. A restore must validate app-specific settings and publish three approved files together, under a new name, without merging a directory tree into a live profile. Keep the revision, file choices, preview and destination explicit. No third-party source, remote repository, production trust decision, real account or host path belongs in this test.

## Acceptance plan

- Use one ordinary disposable account and synthetic storage. Create two revisions of an original document and versioned display settings for an original native reader and a Windows-compatible reader. Include only the selected document and two typed settings. Leave prefixes, credentials, tokens, cache, unrelated user data and other settings out of the backup.
- Preview the exact revision, destination, included items, change status and access metadata without writing files or printing contents. Offer a separate folder only. Preserve both the current revision and any existing recovery destination, including an empty one. Use Linux [no-replace rename](https://man7.org/linux/man-pages/man2/rename.2.html) for the final local publication and refuse unsupported filesystems.
- Verify the full bytes and ordinary user access. Open recovered data in both readers. Check missing and damaged backups, incompatible settings, space exhaustion, cancellation and interruption. Create newer work before trying again. No partial folder may appear as a successful recovery.
- Keep Explorer (#54) and Control Panel (#41) as future consumers of the preview contract. This work does not update the OS, sign packages, roll back a system image (#28) or qualify production recovery.

I used Codex for the design, implementation and verification. Google Antigravity suggested a metadata-only preview and GitHub Copilot suggested checking a newer revision created after an interruption. Both received public design questions only.

## Recovery contract

[tools/file-history](../../tools/file-history) is a Linux development command for the two G03 readers. Use generated files in a new private guest only. No watcher, network service, background collection, administrator privileges, login data, registry export or automatic profile replacement. The only supported document is the explicitly prepared synthetic `Notes.txt`. Do not put private text in it. The tool cannot classify secrets in a document.

| Captured item, relative to the private home | File in the new folder | Validation |
| --- | --- | --- |
| `Documents/Notes.txt` | `Notes.txt` | At most 1 MiB of document bytes |
| `.concordnt-apps/native-reader/active/config/native.ini` | `native.ini` | Version 1 and one zoom setting |
| `.concordnt-apps/windows-reader/active/config/windows.ini` | `windows.ini` | Same schema, independently selected value |

The settings file has two LF-terminated lines. The first is `version=1`. The second is one of `zoom=80`, `zoom=100`, `zoom=120` or `zoom=140`. Reject additional fields. There is no recursive selection. The owner UID and GID must match the current effective IDs, directories must be 0700 and files 0600. Inputs must be regular, singly linked files. Inspect fixed components without taking paths from the backup. Use a stable private local filesystem. No other writer may change these directories during a command. Cooperative readers and writers must honor the B03 profile locks. The command refuses a busy profile. Keep the document quiescent while saving.

The caller supplies existing `.concordnt-history` and `Recovered` directories. A revision or destination name uses up to 48 ASCII letters, digits, hyphens or underscores, starting with a letter or digit. The following commands illustrate the guest interface. The automated scenario also checks interruption and rejection paths.

```sh
/lab/g03/file-history save r1
# After the synthetic editor changes all three files
/lab/g03/file-history save r2
/lab/g03/file-history preview r1 Copy1
/lab/g03/file-history restore r1 Copy1
```

Save publishes all three payloads and a canonical version-1 JSON manifest together in `.concordnt-history/REVISION`. The manifest contains the revision name, creation time in Unix nanoseconds, UID/GID and each name, mode, size and SHA-256. An existing revision cannot be overwritten. The reader reconstructs the expected manifest, checks all bytes and validates the settings schema. The hashes check accidental damage. Anyone able to replace both payload and manifest could rewrite the history. Keep it private. This is local history without encryption, off-device redundancy, authenticated archives or retention management.

Preview reports the revision, timestamp, new destination, names, byte counts, permissions, owner and comparison with live files. Missing originals remain recoverable. Preview does not write data. Restore repeats the preview and waits for the exact word `restore`. Declining or closing input cancels with status 2. The command uses the validated bytes shown in that invocation, writes and checks them privately, then publishes `Recovered/DESTINATION` as one directory. A successful copy returns 0. An error returns nonzero. A destination created during the prompt also wins. The original files and profiles stay in place.

A stopped process can leave an unpublished `.pending-*` directory. Readers use only explicit valid names. Check the requested destination before trying again after losing a reply. A second attempt cannot overwrite a completed result. The test covers process interruption before publication, not filesystem damage, hostile local writers, ACLs, extended attributes, cross-user restoration or power-loss durability. No import into a running app is implied.

## Recorded run

I verified the [sanitized transcript](observed.txt) against the returned archive, five staged source files, Wine package evidence, 232 installed package records and guest exit. The transcript normalizes Windows line endings. All files below were generated inside the guest.

| Check | Result |
| --- | --- |
| Revisions and preview | Both revisions retained the selected document and settings only. The first preview reported three differences. Cancelling created no result. The second preview matched current data. |
| Readability | The native ELF reader verified both documents and its 80 and 100 zoom values. The Windows x64 PE reader under Wine verified both documents and its 120 and 140 values. The final live hashes matched revision two. |
| Access | Owner and group 1208, folders 0700, files 0600. Unrelated files stayed out. The tool refused a linked setting, mode 0644, an extra setting field and a busy application. These are metadata and lock checks with one test account. |
| Conflicts | Duplicate revision, existing copy and an empty destination created after the prompt all survived unchanged. |
| Failures | Missing file, changed bytes, internally consistent version-2 settings and a full tmpfs each prevented recovery. Releasing space allowed a new copy with all live originals absent in that test home. |
| Interruption | A child process called the same publication function and exited immediately after the first real file readback. Only a private pending directory remained. I created newer work, then recovered the earlier revision to the intended new folder without changing the newer files. |

## Reproduce with disposable data

1. Use the [D03 guest inputs](../d03/README.md), including the [B01 verified Wine archive](../../docs/experiments/b01-console-launch.md#reproduction-inputs) and [Ubuntu snapshot](../../docs/experiments/a12-ubuntu-compiler-inputs.md). Preserve the unmodified native compiler, MinGW-w64, Wine 11.0, Python 3.14 and Xvfb. Use the private A04 Ubuntu Base 26.04.1 amd64 boot with one TCG CPU, 12 GiB RAM and `concordnt.g03=1` in the command line. No NIC, host input, host volumes, visible display, personal files or GPU. Verify the 122-package base and D03's 110 additional package hashes and installed inventory. Require empty package audits.
2. Under `/lab/g03` place the executable [app-state](../../tools/app-state) and [file-history](../../tools/file-history) plus [reader.c](reader.c), [scenario.py](scenario.py) and [run.sh](run.sh) with LF endings. Use read-only sources for the guest user. In guest init prepare a fresh 6 GiB tmpfs at `/home/a04` and a separate 128 KiB tmpfs at `/home/a04/small`, both 0700 and owned by UID/GID 1208. Use the D03 unprivileged lab identity with no supplementary groups, no new privileges and a minimal environment.
3. From that account prepare Wine and run the checks in a private X server.

```sh
mkdir -m 700 "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab"
cd "$HOME"
timeout -k 8 550 xvfb-run -a -s '-screen 0 1024x768x24 -nolisten tcp' /bin/bash /lab/g03/run.sh
```

Keep the Wine server inside its profile lock. Check the exit status, archive checksum and staged inputs against the intended revision. The preview timestamp and input hashes identify this run. Dispose of both tmpfs filesystems, including the interrupted staging directory, by shutting down the private guest. No host cleanup, profile modification or real account creation is part of this procedure.

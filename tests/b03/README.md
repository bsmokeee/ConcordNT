# B03 · Private application state and reversible uninstall

[Issue #15](https://github.com/bsmokeee/ConcordNT/issues/15) needs independent app configuration under each user's own account. I built [app-state](../../tools/app-state) as a small Linux command for trusted desktop and installer callers. It uses existing [Wine prefixes](https://manpages.debian.org/trixie/wine/wine.1.en.html) and [XDG directories](https://specifications.freedesktop.org/basedir/latest/). It requires Bash, coreutils, util-linux and a stable local filesystem supporting [directory locks](https://man7.org/linux/man-pages/man1/flock.1.html). Run as a standard user.

A shared default prefix would put these programs' registry values in the same namespace. Separate prefixes let stock Wine handle each application's registry and drive tree. I pair them with private configuration directories for Linux tools. This companion command leaves the immutable B01 launch adapter and its exact fixture checks unchanged.

## Contract

```bash
tool="$PWD/tools/app-state"
"$tool" create writer
"$tool" with writer /absolute/path/to/reviewed-foreground-launcher "document name"
"$tool" uninstall writer
"$tool" restore writer
```

Supply one stable ID per installed application, assigned by the caller. IDs are 1–48 ASCII characters starting with a lowercase letter, followed by lowercase letters, digits or hyphens. The caller supplies a trusted absolute command and argument vector. No command line is evaluated. The tool forwards the command's exit status. It rejects root and requires an absolute canonical home owned by the caller without group or other write permission.

Each user owns `$HOME/.concordnt-apps/ID/`. The tool checks the container and each managed directory for owner, mode 0700 and direct directory type. It holds a nonblocking exclusive lock on the ID directory during each operation. Another ID can run independently.

| Operation | Result |
| --- | --- |
| create | Prepare five private directories under a temporary sibling and rename the completed tree to `active`. Refuse an existing active or removed profile. |
| with | Select the active profile for one foreground command. Set `WINEPREFIX` to its `prefix` and XDG config, data, cache and state homes to the corresponding directories. |
| uninstall | Rename `active` to `removed` under the same ID. Normal launch and recreation are refused. Retain all state until explicit restoration. |
| restore | Rename `removed` back to `active`. Reject a conflict, missing tree or invalid managed path. |

This is the application-state part of uninstall. #23 owns package files, app registration and the complete installer workflow. No deletion, package changes or writes to global configuration are part of this tool. Keep documents outside managed state. An interrupted create can leave a private staging directory. Inspect it separately. There is no automatic deletion or power-loss durability guarantee.

## Reproduction

Use the [B01 verified Ubuntu and Wine environment](../../docs/experiments/b01-console-launch.md#reproduction-inputs). Use an LF checkout or transfer the exact four source files with executable permission on the tool. Use two fresh unprivileged accounts on the same disposable Linux system. For this test their otherwise empty home directories must permit traversal by the other account, but not listing or writing (0711). Supply the appropriate peer's absolute home. Do not change permissions on a real user's home.

Run each stage for both users before advancing. Use stable accounts and record the exact inputs.

```bash
tool="$PWD/tools/app-state"
timeout 60 bash tests/b03/lifecycle.sh "$tool" setup
# After both setup runs
timeout 60 bash tests/b03/lifecycle.sh "$tool" peer "$OTHER_HOME"
# After both peer runs
timeout 60 bash tests/b03/lifecycle.sh "$tool" restore
```

The [lifecycle test](lifecycle.sh) writes a distinct value to the same filename in each of five directories for both apps, checks exact argument and exit propagation, and attempts removal during use. Each account tries to access the other's file. Each owner verifies the markers again after the denied operations. Negative cases include invalid IDs, unknown profiles, duplicate creates, indirect directories, wrong modes and incomplete state. Discard the lab after use.

For the separate [Wine run](wine.sh), use a fresh private home with the B01 runtime unpacked under the same non-root account and the [B02 MinGW-w64 GCC 13-posix toolchain](../b02/README.md) installed. Set `CONCORDNT_WINE_BIN` to the verified absolute runtime directory. Use only the reviewed [original test source](profile.c).

```bash
timeout -k 8 490 bash tests/b03/wine.sh "$PWD/tools/app-state"
```

Writer and Paint are small console fixtures built twice each. Both write the **same** value name under `HKCU\Software\ConcordNT\B03` using different strings of the same length (`writer` and `paint1`). Each operation waits for the corresponding Wine server to stop before the app lock is released. Check both after saving, run Writer against Paint's prefix as a mismatch control, then check Paint while Writer is uninstalled and Writer again after restoration.

## Observations

I used a fresh offline Ubuntu Base 26.04.1 amd64 lab under QEMU with one virtual CPU, 12 GiB of RAM, no network and no host shares. The B01 kernel and package pins apply. I ran `bash -n` on all three scripts. An initial root `create` was refused with status 1. The lifecycle runs used UIDs 1208 and 1209 with no supplementary groups. The separate Wine run used UID 1208 and a new private home. I built both x64 fixtures twice. Each pair matched byte for byte. The final run exited 0.

```text
uid=1208 private-paths=10 nested=ok busy=refused argv-exit=42
uid=1209 private-paths=10 nested=ok busy=refused argv-exit=42
uid=1208 peer-read=denied peer-write=denied foreign-home=refused
uid=1209 peer-read=denied peer-write=denied foreign-home=refused
uid=1208 writer=removed+restored paint=unchanged
uid=1209 writer=removed+restored paint=unchanged
wine-11.0
wine: OK
wineserver: OK
3544aaacf49537a224253fe3e4c48dd7d06430d5d2a0e27eb681f12e3c6e9d1b  a/writer.exe
c3d41b1700ba949f50ad867682e8b1c0bb5d65c167f87bbd44d4279eee08c1b4  a/paint.exe
wine: writer=ok paint=ok mismatched-value=5 paint-after-removal=ok writer-after-restore=ok
```

I discarded an earlier run. The original markers differed in length and could fail the size check before the intended content comparison. The lab also redirected its failure output back into its own log. I separated that logging and reran with equal-length markers in a fresh lab. Only the corrected run is reported above.

## Scope and provenance

This is cooperative configuration separation and OS account isolation. Programs running as the same user still have that user's permissions. A Wine prefix is not a sandbox. The tool assumes trusted callers and environment, stable parents, a case-sensitive filesystem and no concurrent out-of-band changes. A killed supervisor can release its lock before a child exits. Check for outstanding processes before manual recovery. It does not confine hostile processes, cover apps that ignore these variables, or supervise detached children. The caller must keep the foreground command running until all state users are finished. App launch policy, confinement, authentication, system settings and production deployment remain separate work under #7, #12, #23 and #84.

I reused the unmodified runtime documented in B01 and checked the [Wine 11.0 audit](../../docs/audits/wine-11.0/README.md). Wine has an LGPL-2.1-or-later project license with component-specific notices. No external code or binaries were imported. The Windows fixtures use documented [registry write](https://learn.microsoft.com/en-us/windows/win32/api/winreg/nf-winreg-regsetvalueexw) and [read](https://learn.microsoft.com/en-us/windows/win32/api/winreg/nf-winreg-regqueryvalueexw) interfaces. GitHub Copilot drafted the state tool and Google Antigravity drafted lifecycle checks. I used Codex for integration, review, the original Wine fixtures, lab verification and documentation. The new files are MIT licensed.

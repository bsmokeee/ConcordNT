# C01 · Event handles across a process boundary

[Issue #16](https://github.com/bsmokeee/ConcordNT/issues/16) asks whether a program can trust the lifetime, rights and inheritance of its handles. I used the existing Wine server and one original x86-64 program that can launch itself as a child. A check that only creates an event would miss a dropped access mask, an accidental inheritance or a lost signal.

## How the checks work

- **Lifetime.** I create a fresh named manual-reset event, [duplicate its handle](https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-duplicatehandle), close the original with [NtClose](https://learn.microsoft.com/en-us/windows/win32/api/winternl/nf-winternl-ntclose) and reopen it by name. The duplicate sets the event. The reopened handle must see the signal both before and after the duplicate closes. Once the last handle closes, reopening the name must fail.
- **Access rights.** I reduce two duplicates to [SYNCHRONIZE and EVENT_MODIFY_STATE](https://learn.microsoft.com/en-us/windows/win32/sync/synchronization-object-security-and-access-rights) respectively. I close the full-access handle. The reader cannot signal, the writer cannot wait and the rejected set must leave the object unsignaled. The permitted set, wait and reset still have to work.
- **Invalid handles.** I pass a null handle to GetHandleInformation, WaitForSingleObject and NtClose. I compare both the failed return and the Win32 error where applicable. NtClose reports its own status.
- **Inheritance.** I pass two reduced handles to the same executable through an [explicit handle list](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute). The child cannot signal the wait-only event. It signals readiness through the second event, waits for the parent and then signals completion. The parent separately checks the child exit and the auto-reset of the second signal.
- **Exclusion.** A third, named event is marked inheritable but omitted from the list. After the child signals readiness and before the parent releases it, the parent closes its only handle to that event. The name must disappear. This tests the object itself without relying on an unused numeric handle value in another process.

The two-process handshake uses bounded waits. A failure exits nonzero, and a failed child cannot qualify by printing success. Run in an isolated, non-debugged test session without other processes opening the fixture's event names.

## Reproduction

I used the [B01 Linux environment and package verification](../../docs/experiments/b01-console-launch.md#reproduction-inputs), the [B02 toolchain](../b02/README.md) and a new private prefix. Work from an LF checkout in disposable standard accounts with stable, private directories. Keep binaries and captures outside Git. Wine is not a sandbox.

On Ubuntu Base 26.04.1 amd64 with the pinned MinGW-w64 GCC 13-posix toolchain, build twice. Both binaries must match the [reviewed manifest](expected.sha256). A different build needs fresh review and new observations on both systems.

```bash
set -eu
for n in a b; do
    bash tests/c01/build.sh "$HOME/$n"
    cmp tests/c01/expected.sha256 "$HOME/$n/build.sha256"
done
cmp "$HOME/a/c01.exe" "$HOME/b/c01.exe"
```

Follow [B01's prefix initialization](../../docs/experiments/b01-console-launch.md#run-the-fixture) through `wineserver -p8`. Keep the exported variables. Substitute the following for the A05 test and final wait. The runner checks the image, loader and server against their pins. It records results even on a failing case. The comparison below determines the verdict.

```bash
bash tests/c01/run-wine.sh "$HOME/a" "$HOME/c01-wine"
timeout -k 4 40 wineserver -w
```

Transfer the verified `c01.exe` to a private `build` folder and the nine result files to `c01-wine` without newline conversion. On x64 Windows with Python 3.12, run from the repository root. The first command checks the image and saves a new reference. The second works offline without running any executable from the captures.

```powershell
python -B tests/c01/check.py windows ..\build ..\c01-windows
python -B tests/c01/check.py compare ..\c01-windows ..\c01-wine
```

## Evidence

The Windows x64 10.0.19044 reference produced the following stdout with CRLF endings, empty stderr, exit 0 and no files in the working directory.

```text
lifetime: NtClose=0 duplicate=live reopen=signaled last-close=2
rights: denied-set=5 denied-wait=5 set-wait-reset=ok
invalid: info=6 wait=6 NtClose=c0000008
inheritance: wait-only=preserved omitted=absent ready-go-done=ok
```

The unknown argument must return 64, print `unsupported case` with CRLF to stderr and leave stdout and the working directory empty. The checker compares each record against the Windows expectations and compares the Wine results byte for byte with that reference. It rejects a missing record, an aliased capture directory and matching but incorrect transcripts. Like B02, this assumes trusted captures. File equality cannot establish their origin.

## Scope and provenance

I checked the [Wine 11.0 inventory](../../docs/audits/wine-11.0/README.md) at [db11d0fe](https://github.com/wine-mirror/wine/tree/db11d0fe6a169c457e23d007e20404643d067aa8). Relevant paths include `server/handle.c`, `server/event.c`, `server/process.c`, `dlls/kernel32/tests/sync.c`, `dlls/kernel32/tests/process.c` and `dlls/ntdll/tests/om.c`. I used the unmodified WineHQ 11.0.0.0~resolute-1 package. Wine has an LGPL-2.1-or-later project license and component-specific notices. I used Codex to write original MIT test code and adapted the repository's B02 lab scripts. No upstream source or binaries are included.

These checks cover events within a single account and one x64 parent-child pair. They do not qualify other object types, arbitrary process access, cross-user policies, concurrent close races or a particular synchronization backend. No compatibility matrix promotion or security approval follows from this lab.

# C03 · Memory, process and thread behavior

[Issue #18](https://github.com/bsmokeee/ConcordNT/issues/18) asks which Windows behaviors an application can rely on when running under Wine. I used one original x86-64 console program with the existing user-space runtime. I tested observable results through the public Win32 interfaces. No kernel change was needed for the fixture.

## What the fixture checks

- **Private memory.** [Reserve two pages](https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualalloc), commit just the second for reading and writing and check both regions. Read every byte, write a pattern and read it back. Decommit and recommit the page, then check every byte for zero. [A release with a nonzero size](https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualfree) must fail without changing either page's state. Release the whole reservation and query both addresses. The probe ignores [undefined fields](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-memory_basic_information) such as the protection of a reserved page.
- **Thread-local storage and synchronization.** One [TLS index](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-tlsalloc) must start empty for both threads. Each stores a distinct address. The worker signals readiness and waits for permission to continue. The parent verifies its own value and requires a zero-time [wait](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject) on the worker to time out. After release, the worker rechecks its value and exits with 37. The parent joins, checks that exit code and verifies its own value again. Each [TLS read](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-tlsgetvalue) starts with a nonzero last error and must clear it, including when the slot contains null.
- **Process lifecycle.** [Launch the same image](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw) with `--child`, an explicit executable path and no handle inheritance. Check that the process signals, that its [exit code](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getexitcodeprocess) is 23, and that a second zero-time wait still sees the signal. A separate unsupported argument must fail with exit 64. A launch alone cannot pass.

## Reproduction

Use the [B01 inputs, package checks and isolated environment](../../docs/experiments/b01-console-launch.md#reproduction-inputs) and [B02 toolchain](../b02/README.md). Work from a trusted LF checkout. Use a disposable unprivileged account, a new private Wine prefix and directories that other users cannot modify. Keep executables and local captures outside Git. A Wine prefix provides no sandbox.

In Ubuntu Base 26.04.1 amd64 with the pinned MinGW-w64 GCC 13-posix toolchain, run from the repository root.

```bash
set -eu
for n in a b; do
    bash tests/c03/build.sh "$HOME/$n"
    cmp tests/c03/expected.sha256 "$HOME/$n/build.sha256"
done
cmp "$HOME/a/c03.exe" "$HOME/b/c03.exe"
```

Initialize the prefix following [B01](../../docs/experiments/b01-console-launch.md#run-the-fixture) through `wineserver -p8`. Keep its environment and run these commands in place of the A05 test and final wait.

```bash
bash tests/c03/run-wine.sh "$HOME/a" "$HOME/c03-wine"
timeout -k 4 40 wineserver -w
```

Transfer the verified executable to a private `build` directory and the nine files from `c03-wine` to a separate capture directory without newline conversion. Use native x64 Windows and Python 3.12 in a standard, non-elevated session. Use short private paths so the full executable name fits in MAX_PATH.

```powershell
python -B tests/c03/check.py windows ..\build ..\c03-windows
python -B tests/c03/check.py compare ..\c03-windows ..\c03-wine
```

The Windows command checks the executable against [the manifest](expected.sha256) before running it. The Wine runner also checks its own loader and server. A different image needs a new review and captures on both platforms. The compare command only reads files. It checks the expected Windows result and the exact Wine result, including exit status, both streams and the working-directory listing. File equality alone cannot establish where a capture came from.

## Observations

I compared native x64 Windows 10.0.19044 (Python 3.12.16) against Wine 11.0 on Ubuntu Base 26.04.1 amd64. Two clean builds in each of two disposable Ubuntu roots produced the same 275,238-byte PE32+ file. SHA-256 was `023807d9c9c3b9110a306acec611808e56cce96f892c2245996d0057471dfdbc`. The first pair supplied the Windows reference image. The second pair reproduced that pin before the Wine run.

The following stdout was identical on both platforms, with CRLF line endings. Both returned 0, wrote nothing to stderr and left the test working directory empty.

```text
memory: reserve=2 commit=1 write=ok recommit=zero bad-size=denied release=free
thread: tls=isolated ready=ok join-before-go=timeout exit=37
process: child=23 repeat-wait=signaled
```

For `unknown`, both returned 64 with empty stdout and only `unsupported case` plus CRLF on stderr. Both working directories stayed empty. The nine capture files matched byte for byte.

I also checked that the Wine runner refused an altered test image even with its local hash regenerated. In temporary copies I verified 14 offline refusals. These covered the same directory used twice, each of the nine files changed in turn, an extra entry, a missing file, an identical wrong result on both sides and an altered executable.

## Limits and provenance

The fixture reserves at most 128 KiB explicitly, creates one worker and starts one child. Thread waits have 5-second bounds and the process wait has a 15-second bound. The runners allow 40 seconds per case. These limits do not describe the Wine runtime's total memory use. The Linux lab used a single virtual CPU, 12 GiB RAM, a private 6 GiB home directory, no network or host shares, and a non-root account with no new privileges. Virtualization was confined to the development lab.

I checked the [Wine 11.0 test inventory](../../docs/audits/wine-11.0/tests.tsv) at [db11d0fe](https://github.com/wine-mirror/wine/tree/db11d0fe6a169c457e23d007e20404643d067aa8), including `dlls/kernel32/tests/{virtual,thread,sync,process}.c`. I used the stock WineHQ 11.0.0.0~resolute-1 package. Wine carries an LGPL-2.1-or-later project license and component-specific notices. I adapted [C01](../c01/README.md)'s lab scripts. GitHub Copilot drafted memory checks and Google Antigravity drafted thread checks. I used Codex for integration, lifecycle checks, verification and documentation. The fixture is original MIT code. No third-party source or binaries are included.

This is one single-account x64 example. It cannot establish scheduler fairness, other memory states, stress behavior, cross-user isolation, a specific synchronization backend or production readiness. No compatibility rating changes follow from it.

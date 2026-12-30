# B02 · Windows x64 ABI checks

[Issue #14](https://github.com/bsmokeee/ConcordNT/issues/14) asks what the loader and ABI actually do. I tested one original PE32+ console program and one companion DLL. [B01](../../docs/experiments/b01-console-launch.md) already demonstrated console launch. Its launcher deliberately accepts only A05, so I left it unchanged and ran this pair through the same Wine 11.0 runtime separately.

## What I measured

I built the pair twice in separate directories. Both builds produced the exact [pinned files](expected.sha256). I compared those bytes on native Windows x64 10.0.19044 and in the B01 Ubuntu Base 26.04.1 amd64 lab with WineHQ stable 11.0.0.0~resolute-1. The table gives the complete text of the nonempty stream on each system. Every line ends in CRLF. The other stream and each case's working directory were empty.

| Argument | Exit | Observed on both systems |
| --- | ---: | --- |
| `imports` | 0 | `mix present, missing export error 127` |
| `relocation` | 0 | `distinct bases, both initialized pointers resolved` |
| `calling` | 0 | `mixed call 0x400000011, changed stack argument rejected` |
| `exception` | 0 | `raised, handled with 14 and 37, resumed, removed` |
| `tls` | 0 | `child initially empty, child value local, parent value retained` |
| `unknown` | 64 | `unsupported case` on stderr |

The executable imports its peer by name. I checked a present export and an absent name with [GetProcAddress](https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-getprocaddress). Both images request the same preferred base, `0x180000000`, so they cannot both occupy it. The build checks the [PE headers](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) and DIR64 records. Each image must also read a statically initialized pointer to its own data at the correct address. The result allows either image to move.

The [x64 call](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention) crosses the DLL boundary with four mixed register positions, two stack arguments and a 64-bit return. Changing just argument six must change the result. A [continuable software exception](https://learn.microsoft.com/en-us/windows/win32/api/errhandlingapi/nf-errhandlingapi-raiseexception) passes two values to one [vectored handler](https://learn.microsoft.com/en-us/windows/win32/api/errhandlingapi/nf-errhandlingapi-addvectoredexceptionhandler). The program checks resumption and handler removal. The [dynamic TLS](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-tlsgetvalue) case checks a fresh thread's empty slot, its separate write and the original thread's retained value after join.

## Reproduce

Use trusted, private inputs on disposable unprivileged accounts. The development guest had no network or host shares. The harness needs no special privileges or virtualization in the application path. Wine is not a sandbox. Keep binaries, prefixes and raw local captures outside Git. Use LF checkouts and new output directories. Start at the repository root.

1. Use the [B01 lab inputs and signature checks](../../docs/experiments/b01-console-launch.md#reproduction-inputs). I used the existing A04 GCC 13-posix MinGW-w64 cross compiler and GNU binutils. Build twice and check each pair against the reviewed hashes.

```bash
set -eu
for n in a b; do
    bash tests/b02/build.sh "$HOME/$n"
    cmp tests/b02/expected.sha256 "$HOME/$n/pair.sha256"
done
for image in b02.exe b02-peer.dll; do
    cmp "$HOME/a/$image" "$HOME/b/$image"
done
```

2. Use B01's fresh private prefix setup through `wineserver -p8`. Keep its exported variables and substitute these commands for the A05 test and server wait.

```bash
bash tests/b02/run-wine.sh "$HOME/a" "$HOME/wine-results"
timeout -k 4 40 wineserver -w
```

3. Copy only the two verified images into a private `build` directory and transfer the complete `wine-results` directory without newline conversion. On Windows run the following from the repository root with Python 3.12. The Windows runner verifies both hashes before launching anything and after execution. It stages only those two files in a fresh temporary directory with a minimal environment.

```powershell
python -B tests/b02/check.py windows ..\build ..\windows-results
python -B tests/b02/check.py compare ..\windows-results ..\wine-results
```

The first command checks the Windows reference against the expected outcomes. The second checks the reference again and compares both manifests, raw stdout and stderr, exit records and residual filenames. A missing file, unsupported response, timeout, unexpected exit or mismatched byte fails the comparison. The deliberate unknown command must fail with 64. Captures must come from separate trusted runs. File comparisons cannot authenticate their origin. If a toolchain change alters either image, review it and collect both references again before changing any pin.

## Scope and provenance

I used the [Wine 11.0 audit](../../docs/audits/wine-11.0/README.md) at [mirror revision db11d0fe](https://github.com/wine-mirror/wine/tree/db11d0fe6a169c457e23d007e20404643d067aa8). The inventory includes `dlls/kernel32/tests/loader.c`, `dlls/ntdll/tests/exception.c` and `dlls/kernel32/tests/thread.c`. Wine's project license is LGPL-2.1-or-later with component-specific notices. I used the unmodified packaged runtime and original MIT fixtures written with Codex assistance. I imported no upstream source and redistributed no runtime binaries.

These measurements cover five specific behaviors on one x64 pair. Static TLS callbacks, stack unwinding, C++ exceptions, arbitrary DLL search paths, other architectures, GUI apps and games remain untested here. This does not enable registry promotion, qualify real hardware performance or establish general Windows compatibility.

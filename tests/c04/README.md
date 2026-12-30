# C04 · File names, sharing and Linux permissions

I compared the same [original x64 fixture](files.c) on native Windows and stock Wine for [#19](https://github.com/bsmokeee/ConcordNT/issues/19), following [C01](../c01/README.md). The earlier A05 file check covered a round trip. Here a second handle has to observe the first handle’s sharing policy even with a different spelling, and a later open must work once that handle closes. I kept the existing runtime and measured its behavior before considering any change to path translation.

## Expected results

I used the [CreateFileW contract](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew), [file naming guidance](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file), [FindFirstFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-findfirstfilew) and [system errors](https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499-). Each negative open must fail with the specific code immediately captured by `GetLastError`. Unexpected success fails the run.

| Operation on a fresh directory | Required outcome |
| --- | --- |
| Create `Lab Ω.TXT` with a space and a non-ASCII character, write the marker, then open `.\lAB Ω.txt` | Same bytes, original spelling in the directory lookup |
| Exclusive reader, then second reader via that alias | Sharing violation (32) |
| Read-sharing handle, then second reader and separate writer attempts | Exact contents, writer refused (32) |
| Close the original reader, reopen for write without truncation | Success |
| Create a new file through the existing alias | File exists (80) |
| Read a missing leaf, then a leaf in a missing directory | File not found (2), path not found (3) |
| Read the original again, delete it and list the directory | Marker unchanged, no leftovers |

The Linux-only control uses a directory outside the prefix belonging to a different unprivileged account. The same Wine process identity that can read a public file should fail to open it for write and fail to read its owner's private file. The harness checks [Linux access](https://man7.org/linux/man-pages/man7/path_resolution.7.html) directly before the Win32 calls. It also checks that Linux sees no uppercase alias for the lowercase public filename. The owner checks mode, ownership, bytes and the directory listing before and after.

## Reproduction

Use the [B01 runtime and verified Ubuntu inputs](../../docs/experiments/b01-console-launch.md#reproduction-inputs) and [B02 toolchain](../b02/README.md). Use a trusted LF checkout and new private build and capture directories outside Git. Use only disposable accounts with no sensitive files or host shares. Run only the reviewed program. The runner captures unsuccessful results too. Require the final comparison, even if the shell command exited successfully. The Wine prefix does not confine a process. For example, a readable file outside it is deliberately visible here.

1. In the offline lab, as the unprivileged runner, use MinGW-w64 GCC 13-posix and binutils. I built two copies in each of three fresh roots. Check the [digest](expected.sha256) and imports before execution. A different build needs separate review.

```bash
src="$PWD/tests/c04"
bash "$src/build.sh" "$HOME/build"
bash "$src/build.sh" "$HOME/repeat"
cmp "$HOME/build/c04.exe" "$HOME/repeat/c04.exe"
(cd "$HOME/build" && sha256sum -c "$src/expected.sha256")
```

2. Transfer the verified executable into an otherwise private `build` directory. Use standard, non-elevated x64 Windows with Python 3.12 and a short private temporary path with default case behavior. Use absolute paths for `$src` and `$lab` on this machine. The [capture script](check.py) checks the image and gives it a fresh empty working directory. Only the common case runs on Windows.

```powershell
python -B "$src/check.py" windows "$lab/build" "$lab/native"
```

3. On the disposable Linux system use two standard accounts with separate homes and no supplementary groups. The peer’s fresh home needs traversal only for other users (0711). Never change permissions on a real user's home. In the peer account run `bash "$src/peer.sh" setup`. In the runner account set `peer` to the absolute path of the peer's new `c04-peer` directory. Use the B01 stock runtime with its default drive mappings. Set `CONCORDNT_WINE_BIN` to its verified absolute bin directory and use a fresh private prefix.

```bash
export LC_ALL=C.UTF-8 TZ=UTC
export XDG_RUNTIME_DIR="$HOME/xdg"
mkdir -m 700 "$XDG_RUNTIME_DIR"
export WINEPREFIX="$HOME/prefix" WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
export PATH="$CONCORDNT_WINE_BIN:$PATH"
timeout -k 5 120 wine wineboot -i
timeout -k 5 35 wineserver -w
wineserver -p8
bash "$src/run-wine.sh" "$HOME/build" "$HOME/wine" "$peer"
timeout -k 4 40 wineserver -w
```

4. Run `bash "$src/peer.sh" verify` as the owner. Copy only the nine regular capture files from `$HOME/wine` to `$lab/wine` without newline conversion. Require the [owner checks](peer.sh), [runner controls](run-wine.sh) and comparison to pass. The comparison alone cannot attest the two accounts or where a capture came from.

```powershell
python -B "$src/check.py" compare "$lab/native" "$lab/wine"
```

## Observed results

I ran Windows x64 10.0.19044 with Python 3.12.16 and Wine 11.0 (WineHQ stable 11.0.0.0~resolute-1) on Ubuntu Base 26.04.1 amd64. The offline QEMU lab had one virtual CPU, 12 GiB RAM and no host shares or networking. All six builds produced the same PE32+ console image. SHA-256 was `d17121f2104ccd75c409fcc7fe878e444fe08c77cae4afc68b8aa0410c34df77`. Only kernel32 and msvcrt were imported. The runner refused a copy with one byte appended before opening a case directory.

**Locale mattered.** With `LC_ALL=C` for both prefix initialization and Wine launches, the first create returned error 2. The common case exited 1, emitted only `create failed (2)` on stderr and left no file. The peer case passed. In a fresh root using `C.UTF-8` at both stages, all five common files matched the Windows reference byte for byte. The executable and test assertions stayed identical. I did not isolate the two locale changes from each other. To reproduce the earlier control, use a fresh prefix, set the initialization locale to `C`, and change the runner’s explicit `env -i` locale to `C` in a disposable copy. The comparison must flag the observed mismatch.

Wine’s [Unix code page initialization](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ntdll/unix/env.c#L262-L284) consults the locale. Its [Unix path conversion](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ntdll/unix/file.c#L3384-L3396) uses that conversion layer. The existing [fixture launcher](../../tools/launch-a05) forces `C` and only admits its own fixtures. I did not change it. For [Explorer #61](https://github.com/bsmokeee/ConcordNT/issues/61), check UTF-8 filename handling at actual process launch, preserving the user’s regional settings.

Windows and the UTF-8 Wine run both exited 0 with empty stderr, no directory entries left and this CRLF output.

```text
relative-case=ok spelling=preserved
exclusive-reader=32
shared-writer=32
shared-reader=ok writer-after-close=ok
duplicate=80
missing-file=2
missing-parent=3
content=unchanged cleanup=ok
```

The Wine peer run also exited 0 with empty stderr. The runner could read the other account’s public data outside the prefix. It could neither open that file for write nor read the private one. Only the original two files remained. The first two and last lines below come from the Linux scripts. I changed one capture file at a time in scratch copies. All nine altered sets failed the checker.

```text
owner=1209 setup modes=644,600 contents=ok
uid=1208 owner=1209 public=read-only private=denied
peer-read=ok
peer-write=5
private-read=5
owner=1209 verify modes=644,600 contents=ok
```

## Limits and provenance

The common comparison covers two handles in one process, ASCII case variation with the same Greek character and ordinary short relative paths. Cross-process sharing, case-sensitive Windows directories, non-ASCII case folding, normalization, network shares, reparse points, Windows ACL equivalence and hostile concurrent changes remain untested. The peer test covers Linux permissions on these files only. A separate sandbox policy would be necessary to hide other accessible user data.

I reused the C03 build and capture structure. The [Wine 11.0 audit](../../docs/audits/wine-11.0/README.md) pins [db11d0fe](https://github.com/wine-mirror/wine/tree/db11d0fe6a169c457e23d007e20404643d067aa8) and records `dlls/kernelbase/file.c`, `dlls/ntdll/unix/file.c` and `server/file.c`. Wine is LGPL-2.1-or-later with component-specific notices. I used the stock B01 package unchanged. I imported no external source or binaries. GitHub Copilot (gpt-6-luna) drafted the Win32 cases. I used Codex to correct and extend them, integrate both runners, verify the captures and document the results. New files are MIT licensed.

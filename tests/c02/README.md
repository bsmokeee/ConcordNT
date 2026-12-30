# C02 · Windows synchronization on Linux

For [#20](https://github.com/bsmokeee/ConcordNT/issues/20) I used the stock Wine 11.0 runtime from [B01](../../docs/experiments/b01-console-launch.md#reproduction-inputs) and the matching Ubuntu kernel's NTSync module. The [C01 handle check](../c01/README.md) covered event lifetime and inheritance. This lab adds a mixed wait, mutex and semaphore checks, a native Windows reference and evidence of which Linux path processed the workload. No fork, custom kernel or global launcher setting is required.

## What the program checks

The [fixture](sync.c) uses unnamed objects and a single worker. Cross-thread waits have a 15-second bound. All state probes use zero timeout. A failed assertion, wait error or unexpected worker exit fails the case.

- [Events](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createeventw). A manual event remains signaled through two waits until reset. Setting an already signaled automatic event yields just one token.
- [Semaphores](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-releasesemaphore). Post two to a limit of three. Posting two more must fail with `ERROR_TOO_MANY_POSTS` and leave exactly two successful waits.
- [Mutexes](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-releasemutex). Acquire twice and release once. The worker must fail to release with `ERROR_NOT_OWNER` and time out trying to acquire. Only then does the main thread release the last level. The worker acknowledges ownership and holds the mutex until explicitly signaled.
- [Wait for all](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitformultipleobjects). With the worker holding the mutex, the failed wait must preserve both the automatic event and the semaphore. Consume each separately, rearm and let the worker release the mutex. After checking its exit, the same wait must succeed, consume both tokens and leave the main thread able to release the mutex.

## Reproduction

Use the disposable offline B01 environment with its verified Ubuntu Base 26.04.1 amd64 root, Linux 7.3.0-23-generic and [B02 MinGW-w64 GCC 13-posix toolchain](../b02/README.md). I used QEMU on Windows for development with one virtual CPU, 12 GiB memory, no network adapter, desktop or host shares. All app runs were unprivileged. Use private paths, a trusted LF checkout and only the reviewed executable. A Wine prefix does not confine a program.

### Build and Windows reference

Use a new output directory for each build. Compare the two copies, verify the [pinned hash](expected.sha256) and inspect the imports before executing. I checked the x64 console PE32+ header and saw only kernel32 and msvcrt imports. A different binary requires a new review and captures.

```bash
src="$PWD/tests/c02"
bash "$src/build.sh" "$HOME/build"
bash "$src/build.sh" "$HOME/repeat"
cmp "$HOME/build/c02.exe" "$HOME/repeat/c02.exe"
(cd "$HOME/build" && sha256sum -c "$src/expected.sha256")
```

On standard non-elevated x64 Windows, transfer the verified image into a private `build` directory. Use Python 3.12 from the repository root with `$lab` set to a short private absolute directory outside Git. The [checker](check.py) uses a temporary working directory. No external input is needed.

```powershell
python -B tests/c02/check.py windows "$lab/build" "$lab/native"
```

### Stock Linux paths

I used these matching packages from the [Ubuntu snapshot](https://snapshot.ubuntu.com/ubuntu/20261228T000000Z/), verified against the main and updates indexes for the [A04 environment](../../docs/experiments/a04-ubuntu-inputs/README.md). The module is the packaged `kernel/drivers/misc/ntsync.ko.zst` for the running lab kernel. It has SHA-256 `46302e46d8f569de4d9a65b98166b13d1ac721c3c5f39044597fcb64103ee0dd`.

```text
0e135fe4a60de3f78a75ec45d578c3903de1c36eda9eb434821b71a9a89df106  linux-modules-7.3.0-23-generic_7.3.0-23.23~26.04.1_amd64.deb
5595fb6bb2fba1dc53e005e17d24a389450296bdc5defb19dbcc0aa0ae33ae91  kmod_34.2-2ubuntu2_amd64.deb
bb55dd5908866cf5b76b642ddfcb494ab35adb43ccba07431116398b373d4845  libkmod2_34.2-2ubuntu2_amd64.deb
7a9978fadf0940f45500ced0fba219cb5954f322a31068b7b32ad04f3ddc5c3f  libunwind8_1.8.3-0ubuntu1_amd64.deb
aa530bb652e46beaf92d5c916403182a5ac6b2ba79a94f18e5b9da45d1799ee5  strace_6.19+ds-0ubuntu5_amd64.deb
```

Start a fresh disposable guest where the optional module is unloaded. Keep the host unchanged. In the guest only, I unpacked the four tool and library packages with `dpkg-deb -x`. Use separate fresh guests for each condition. I ran the block with `mode=fallback` while the device was absent. For `mode=ntsync`, I loaded the verified module with the guest's packaged `insmod /lab/ntsync.ko.zst` and checked for the character device before prefix initialization. Do not unload an in-use module or change device permissions to force a result.

As the same guest standard account (UID 1208, no supplementary groups), use the verified Wine bin directory for `CONCORDNT_WINE_BIN`, an absolute source directory and a new prefix per mode. The [runner](run-wine.sh) uses a clean environment, checks image and runtime hashes and waits for each server to exit. It captures a traced semantic run, an untraced semantic run and an untraced timing run. Capture alone does not establish success.

```bash
umask 077
export LC_ALL=C.UTF-8 TZ=UTC WINEPREFIX="$HOME/$mode" WINEDEBUG=-all
export WINEDLLOVERRIDES='mscoree,mshtml=' XDG_RUNTIME_DIR="$HOME/xdg-$mode"
mkdir "$XDG_RUNTIME_DIR"
timeout -k 5 145 "$CONCORDNT_WINE_BIN/wine" wineboot -i
timeout -k 5 45 "$CONCORDNT_WINE_BIN/wineserver" -w
bash "$src/run-wine.sh" "$HOME/build" "$HOME/result-$mode" "$mode"
```

Keep traces private. Transfer the two result directories to `$lab/fallback` and `$lab/ntsync` without newline conversion. The comparison reads existing files only.

```powershell
python -B tests/c02/check.py compare "$lab/native" "$lab/fallback" "$lab/ntsync"
```

## Evidence and interpretation

I checked the [Linux driver interface](https://docs.kernel.org/userspace-api/ntsync.html) separately from the Win32 outputs. The traced pass follows only the fixture launch and its descendants with [strace](https://man7.org/linux/man-pages/man1/strace.1.html) and records `openat` and `ioctl` per thread. The checker uses the numeric requests from this x86-64 ABI. These local captures require trusted provenance.

- Fallback requires a failed device open with `ENOENT` and no NTSync requests. This establishes the tested absence path. Permission refusal and mid-run device loss are separate cases.
- The driver case requires successful opens and all three object creation requests on the same opened device descriptor in one thread. A thread must show successful event set/reset, semaphore release, mutex unlock, wait-any and wait-all operations, plus semaphore overflow and the ordered timeout/success wait-all pair on one descriptor. A different thread must show a refused mutex unlock. These checks use thread logs and descriptor numbers within one launch. They assume complete, unmodified traces and stable descriptors.

I saw one setup failure. The first guest had already finished the fallback block and joined the Wine server when I tried `kmod insmod`. That form was rejected by kmod 34.2 and the guest harness exited 1. I retained only the completed fallback records after checking the archive, inputs, completion marker, process exits and traces. I used the separate `insmod` entry point in a fresh guest for the driver run.

I used Windows x64 10.0.19044 with Python 3.12.16 and WineHQ stable 11.0.0.0~resolute-1. I built two identical copies in each of three clean lab roots including the initial reference build. All six images were 275,669 bytes, SHA-256 `a3babcecbd321c8177a09cc8cdd037e9845d13410d4f2309f908d66156c08bbe`. The runner rejected an altered executable before running it in both conditions.

The native case and both traced and untraced Wine cases had identical CRLF output. All case and timing exits were zero with empty stderr and no working files left behind.

```text
event manual=reset auto=one
semaphore overflow=refused tokens=2
mutex recursive=ok nonowner=refused handoff=ok
wait-all timeout=preserved success=consumed
```

I observed one missing-device probe and no NTSync requests on fallback. With the module loaded, one successful probe was followed by creation of all three object types. One thread made both wait-all calls in order, first `ETIMEDOUT` and then success. This matches the blocked and released states. I checked the comparisons using copies of the records. Swapping the mode labels, omitting traces, removing ten kinds of trace evidence one at a time, altering ten semantic or metadata records and supplying three malformed timing samples each produced refusal.

Each cell gives the three raw counter deltas in round order, followed by the median microseconds per pair in parentheses. Each run reported 10,000,000 ticks per second.

| Environment | Event | Mutex | Semaphore |
| --- | --- | --- | --- |
| Native Windows | 1154, 1142, 1210 (0.451) | 1177, 1190, 1172 (0.460) | 1145, 1145, 1141 (0.447) |
| Wine, device absent | 1095510, 990228, 1006060 (392.992) | 1104853, 1112992, 996421 (431.583) | 1060136, 1083615, 990556 (414.116) |
| Wine, NTSync available | 33893, 27347, 27556 (10.764) | 31759, 37740, 24017 (12.406) | 24867, 11739, 22254 (8.693) |

Each measurement uses [QueryPerformanceCounter](https://learn.microsoft.com/en-us/windows/win32/api/profileapi/nf-profileapi-queryperformancecounter) around a batch of 256 checked, uncontended pairs. The event is set then consumed, the mutex acquired then released, and the semaphore posted then consumed. Each round rotates the starting primitive. The timing process runs separately without tracing. The trace establishes backend activity for the instrumented process. It cannot certify every operation in a different process.

These are short, sequential lab samples. The Windows run was native and the Linux runs used a single virtual CPU under QEMU software emulation. Do not infer real hardware latency, speedups, frame times or relative OS performance. Cross-process contention, fairness, abandoned ownership, alerts, long-run stability and vendor or game compatibility remain open.

## Scope and provenance

I used Wine's existing [device selection and object creation](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/server/inproc_sync.c) and [wait implementation](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ntdll/unix/sync.c) as design references. The [Wine 11.0 audit](../../docs/audits/wine-11.0/README.md) records this revision. I used the packaged binaries unchanged. Wine is LGPL-2.1-or-later with component-specific notices. The lab uses the [documented Linux NTSync interface](https://docs.kernel.org/userspace-api/ntsync.html). No external source, headers, modules or binaries were imported into the repository.

I adapted the C03 harness. GitHub Copilot (gpt-6-luna) drafted Win32 checks. Google Antigravity reviewed the measurement plan. I used Codex for corrections, synchronization and timing code, integration, capture analysis and documentation. New files are MIT licensed.

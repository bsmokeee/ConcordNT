# C05 · A registry value and a service across Wine restarts

[Issue #17](https://github.com/bsmokeee/ConcordNT/issues/17) asks whether isolated application state survives server exit and whether a service can stop and recover from a worker failure. I used stock Wine, the existing [application-state tool](../../tools/app-state) and one original x64 fixture. No new service manager or registry implementation is proposed.

## What counts as evidence

[B03](../b03/README.md) already checks two programs’ registry values across prefix removal and restoration. [C01](../c01/README.md) checks named events and handle lifetime. Here I use the same executable in **two prefixes**. It requests the same HKCU key and service name each time. That makes a shared prefix visible even if the command reports success.

1. In the first fresh profile, require the fixture service to be absent. Create a new `HKCU\Software\ConcordNT\C05` key with `Owner` equal to DWORD 101. Register one stopped, demand-start, own-process service inside Wine.
2. In the second fresh profile, require that service to be absent and create the same key with DWORD 202. An existing key fails the test.
3. Return to the first profile after server exit. Check the registry type, length and value. Verify the saved service’s type, start policy and exact quoted executable and worker argument before starting it.
4. Require three transitions from running to stopped. First request a normal stop. Next signal the test worker to exit itself with code 73 without reporting stopped. Check Wine’s own stopped result and the process exit separately. Recheck the registry marker. Start again and request a normal stop. Only then mark the service for deletion, close its handle and check that opening it reports `ERROR_SERVICE_DOES_NOT_EXIST`.
5. Reopen the second and first profiles separately. Require each marker to retain its original value and both service lookups to report absence.

The [runner](run.sh) holds the corresponding profile lock through [wineserver -w](https://manpages.debian.org/trixie/wine/wineserver.1.en.html) after every client invocation, including failed clients. A wait timeout fails the run. The three cycles in step 4 intentionally share a manager. Each cycle first observes a running service that accepts STOP and an unsignaled process handle. The handle must signal on exit. A successful start or stop request alone cannot pass.

## Reproduce in the lab

Use only a fresh, disposable, offline Ubuntu guest without host shares. Follow the [B01 verification and package inputs](../../docs/experiments/b01-console-launch.md#reproduction-inputs) and [B02 compiler setup](../b02/README.md). Transfer the reviewed LF source files, including executable `tools/app-state`, as in B03. Use a non-root lab account with no supplementary groups or new privileges, a clean environment, an empty private home and the verified Wine tree unpacked separately under that account. Do not use an existing prefix. The test refuses native Windows and checks the controller opt-in. Those checks do not provide confinement.

From the checkout root in that guest, with `CONCORDNT_WINE_BIN` set to the verified absolute bin directory, run the following.

```bash
bash -n tools/app-state
bash -n tests/c05/run.sh
timeout -k 8 510 bash tests/c05/run.sh "$PWD/tools/app-state"
```

Discard the guest on completion or failure. A failed run may leave a registration or a worker in that disposable environment. Never repair or rerun a partial fixture against an existing application profile.

## Observed result · 2026-12-31 UTC

The service stopped cleanly, the next worker exited unexpectedly from the manager’s perspective, and a third worker started and stopped normally. Wine reported 1067 for the interrupted worker. The process itself exited with 73. Both final reads found their own DWORD and no registered service.

I ran the commands above in a new Ubuntu Base 26.04.1 amd64 guest, one emulated CPU under QEMU TCG, 12 GiB RAM, no NIC or shared directories. The unprivileged process ran as UID 1208 with only its primary group and no new privileges. The B01 input checks passed. Two MinGW-w64 builds with timestamps suppressed compared byte for byte. The guest test and VM exited 0. The following transcript normalizes line endings.

```text
wine-11.0
x86_64-w64-mingw32-gcc-posix (GCC) 13-posix
wine: OK
wineserver: OK
901f32d957a7f86384de04b884193cbea3dd341449b6c9b1606cf0f910018679  first/test.exe
seed-a marker=101 service=stopped
seed-b marker=202 service=absent
running -> stop -> stopped manager=0 process=0
running -> interruption -> stopped manager=1067 process=73
running -> stop -> stopped manager=0 process=0
exercise marker=101 service=absent
verify-b marker=202 service=absent
verify-a marker=101 service=absent
C05: independent prefixes, demand start, clean stop, worker exit, restart and removal passed
```

I checked the guest transfer digest and compared the three guest input hashes with the checkout. The shell runner and fixture hashes refer to LF files.

| SHA-256 input | Digest |
| --- | --- |
| `tools/app-state` | `9aa508f9ac0861f54611365b019dd9d64d8e2a37888cf6d2c317ec2ab43ac8fa` |
| `tests/c05/lifecycle.c` | `303560258b221011283c6fcc6fffdb9a8f1f8b5bb41e03a89f7dd01467ec9cf9` |
| `tests/c05/run.sh` | `03457558fbbd4e1310d11b8743cdc14107c3733d7c13a04b12318cd1aef97673` |

## Provenance and limits

I checked the [Wine 11.0 source audit](../../docs/audits/wine-11.0/README.md) and the public mirror at `db11d0fe6a169c457e23d007e20404643d067aa8`. Relevant paths are [registry saves](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/server/registry.c), [service dispatch](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/sechost/service.c), [control requests](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/programs/services/rpc.c) and [worker exit handling](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/programs/services/services.c). The last is the basis for expecting `ERROR_PROCESS_ABORTED` when a running worker exits without reporting stopped. Wine is LGPL-2.1-or-later with component-specific exceptions. No upstream source or binary is included here.

I used Microsoft’s public [registry write](https://learn.microsoft.com/en-us/windows/win32/api/winreg/nf-winreg-regsetvalueexw), [registry read](https://learn.microsoft.com/en-us/windows/win32/api/winreg/nf-winreg-regqueryvalueexw), [service creation](https://learn.microsoft.com/en-us/windows/win32/api/winsvc/nf-winsvc-createservicew), [control handler](https://learn.microsoft.com/en-us/windows/win32/services/service-control-handler-function), [status reporting](https://learn.microsoft.com/en-us/windows/win32/api/winsvc/nf-winsvc-setservicestatus), [status query](https://learn.microsoft.com/en-us/windows/win32/api/winsvc/nf-winsvc-queryservicestatusex) and [deletion](https://learn.microsoft.com/en-us/windows/win32/api/winsvc/nf-winsvc-deleteservice) contracts. I used Google Antigravity for expected stop and interruption cases, GitHub Copilot for cross-profile checks and Codex for the [original MIT fixture](lifecycle.c), harness and evidence.

Only this worker and two cooperative profiles were exercised. Recovery means the same controller explicitly restarted the worker. No automatic recovery policy, interrupted registry write, manager crash, reboot, real Windows comparison, device driver, access-control isolation or production behavior was tested. Separate configuration stores under one user do not provide a sandbox.

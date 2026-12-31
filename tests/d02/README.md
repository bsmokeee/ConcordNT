# D02 · Can a Windows program play back and record a synthetic signal through PipeWire?

[Issue #24](https://github.com/bsmokeee/ConcordNT/issues/24) follows the [D01 guest window test](../d01/README.md). The fixture has no access to a personal desktop, microphone or sound card. All signals stay inside a disposable Ubuntu guest. It exercises only the Windows multimedia waveform API. [#48](https://github.com/bsmokeee/ConcordNT/issues/48) owns the separate DirectX audio evaluation.

## Signal path and permissions

The [runner](run.sh) requires separate permission for virtual playback and for reading that sink’s monitor. A missing grant stops the test before it creates a prefix or starts audio services. These are explicit lab permissions. No production consent dialog, portal or per-application access enforcement is implied.

The runner starts PipeWire, WirePlumber and the [PulseAudio protocol server](https://docs.pipewire.org/page_man_pipewire-pulse_1.html) on a private session. A [null sink](https://docs.pipewire.org/page_pulse_module_null_sink.html) exposes its own monitor. Both the native client and the [original Windows fixture](loop.c) check the endpoints. The Pulse server must list only `D02Loop` and `D02Loop.monitor`. Wine’s Pulse driver adds default aliases at WinMM index zero. The fixture checks the aliases and the named pair at index one, then opens only that named pair. Unexpected counts or names stop the test. This assumes a stable, trusted guest with no other audio clients. Names alone cannot enforce isolation. The missing-device case asks for a device index just past the enumerated range. It does not open or disconnect the endpoint.

The sample generates two seconds of 48 kHz, stereo, 16-bit PCM. Every quarter second it switches between 750 and 1500 Hz. The monitor buffer holds three seconds to allow for startup and trailing silence. The process checks completion and samples in memory. It never exports an audio file.

For each 1,024-frame block, both channels must agree on a tone. Each channel needs at least 500 RMS in signed PCM units and a phase-independent normalized correlation above 0.9. Each tone needs at least four qualifying blocks and the alternating sequence must advance at least four times starting at 750 Hz. Silence and a 2250 Hz control must fail. The generated signal must pass. The check tolerates dropouts. It cannot measure continuous fidelity, latency, stereo separation, physical routing or microphone quality.

## Reproduce inside the disposable guest

Use [A04’s Ubuntu Base](../../docs/experiments/a04-ubuntu-inputs/README.md), [the B01 runtime verification](../../docs/experiments/b01-console-launch.md#reproduction-inputs) and the [Ubuntu snapshot indexes](../../docs/experiments/a12-ubuntu-compiler-inputs.md). Use QEMU TCG with one x86-64 CPU, 12 GiB guest RAM and no default hardware, sound adapter, host display, NIC, host filesystem mounts or device forwarding. Never run the fixture in a personal session.

1. Stage the original verified Wine package as `/lab/wine.deb` and the LF sources under `/lab/d02`. Match [ubuntu-extra.tsv](ubuntu-extra.tsv) by package, version, architecture and SHA-256 against the pinned snapshot metadata before staging the 108 additional packages. The TSV has four tab-separated fields per line, no header and SHA-256 `1f5aa63e5ec1367f4afbbc9247ddfa300c1f3a6dc7f281227aae0c45c16fca2a`. It includes B01 libraries. Use an offline apt source with only these local packages after checking the 122-row base. Require a clean package audit and compare the final inventory with the combined list.
2. Inside that guest only, initialize the disposable D-Bus machine identity. Use a fresh unprivileged account (UID 1208) with no supplementary groups, no new privileges and a private writable home. Keep the sources owned by the guest administrator. Unpack the verified Wine tree as the test user in a separate empty directory. Start with only `PATH=/usr/bin:/bin`, `LC_ALL=C`, `TZ=UTC`, `SOURCE_DATE_EPOCH=0` and `HOME` set. Point `CONCORDNT_WINE_BIN` at its `opt/wine-stable/bin`.
3. Run the following in that clean guest environment. The final invocation explicitly grants access only to the synthetic sink and monitor. Dispose of the entire guest on failure or timeout.

```bash
set -eu
export D02_GUEST=isolated
bash -n /lab/d02/run.sh
for only in --allow-virtual-playback --allow-virtual-monitor; do
    rc=0
    bash /lab/d02/run.sh "$only" || rc=$?
    [ "$rc" -eq 77 ] && [ ! -e "$HOME/d02" ] || exit 1
done
timeout -k 8 495 dbus-run-session -- /bin/bash /lab/d02/run.sh \
    --allow-virtual-playback --allow-virtual-monitor
```

## Results

I used Ubuntu Base 26.04.1 amd64, MinGW-w64 GCC 13-posix, Wine 11.0, PipeWire 1.6.2 and WirePlumber 0.5.13. My first prototype expected a single device in each WinMM list and stopped at discovery with exit 65. I checked the driver’s default aliases and explicitly selected the named endpoints in a fresh guest.

| Check | Observed in the final guest |
| --- | --- |
| Playback permission alone, monitor permission alone | Both exited 77 before the lab directory existed |
| Two x86-64 builds with PE timestamp insertion disabled | Identical bytes, SHA-256 `38f49a6cce8970e3ee85cfd908dd1f8bb522b2eb668478fdc5b3bc2738a38c15` |
| Device discovery | Two outputs and two inputs including the aliases |
| Missing output and input (index 2) | Both returned `MMSYSERR_BADDEVICEID` (2), expected fixture exit 66 |
| Silence and unrelated tone | Zero qualifying blocks each |
| Generated reference | 44 and 43 blocks at 750 and 1500 Hz respectively, eight ordered matches |
| Playback and monitor | Completed, 576,000 bytes, 44 and 43 qualifying blocks, eight ordered matches, exit 0 |

The runner waited for the Wine server, checked the graph again and unloaded the sink. Its exit trap stops its private services. I disposed of the guest. I verified the two staged source hashes, empty package audits, 230 package entries and guest exit zero. My local log archive SHA-256 was `228f0c59280b43cbb76c1f6486ba0bfa67dca265b6f1b4dc278119fa3e51c25a`. The digest identifies this run only. Exact block counts can vary with scheduling.

## Upstream audit

- The [Wine 11.0 audit](../../docs/audits/wine-11.0/README.md) and public revision `db11d0fe6a169c457e23d007e20404643d067aa8` cover [WinMM waveform entry points](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/winmm/waveform.c), [endpoint enumeration](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/mmdevapi/devenum.c) and [PulseAudio support](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/winepulse.drv/pulse.c). These are LGPL-2.1-or-later references. I used stock Wine.
- PipeWire revision `3181412573359289be7f18a160dc1e702095608a` documents the [server configuration](https://github.com/PipeWire/pipewire/blob/3181412573359289be7f18a160dc1e702095608a/src/daemon/pipewire-pulse.conf.in) and [MIT-licensed null sink implementation](https://github.com/PipeWire/pipewire/blob/3181412573359289be7f18a160dc1e702095608a/src/modules/module-protocol-pulse/modules/pulse-module-null-sink.c). See the [license ledger](../../docs/DEPENDENCY-LEDGER.md) for plugin-specific limits. These review pins do not identify every distribution patch or grant redistribution rights.
- Microsoft describes [playback](https://learn.microsoft.com/en-us/windows/win32/api/mmeapi/nf-mmeapi-waveoutopen), [capture](https://learn.microsoft.com/en-us/windows/win32/api/mmeapi/nf-mmeapi-waveinopen) and the invalid device result for [output](https://learn.microsoft.com/en-us/windows/win32/api/mmeapi/nf-mmeapi-waveoutgetdevcapsw) and [input](https://learn.microsoft.com/en-us/windows/win32/api/mmeapi/nf-mmeapi-waveingetdevcapsw). No upstream code or binaries imported. Original sources use MIT.

# E10 · Windows game audio on two virtual outputs

[Issue #48](https://github.com/bsmokeee/ConcordNT/issues/48) builds on the [D02 PipeWire guest](../d02/README.md). The [original x64 test](mix.c) sends two synthetic mono streams to one stereo output and checks both virtual monitors. The only sound sources are generated inside an offline, disposable Linux guest. There is no physical sound device, audio forwarding, microphone or saved recording.

## Signal and permissions

The [runner](run.sh) needs separate playback and monitor grants before setup. It checks that its private PipeWire PulseAudio server exposes exactly the two named [null sinks](https://docs.pipewire.org/page_pulse_module_null_sink.html) and their monitors. The PE also requires the guest grant and opens named monitors through WinMM. These guards rely on a trusted guest, clean environment and stable endpoint graph. Device names alone cannot enforce access policy. There is no production permission broker here.

Each stream contains two seconds of signed 16-bit PCM with a period of 32 samples. The left stream uses 24 kHz (750 Hz), the right 48 kHz (1500 Hz). XAudio2 uses two source voices and explicit channel matrices. DirectSound uses separate secondary buffers panned to opposite sides. Both feed a 48 kHz stereo output. Replaying the left samples at twice the intended rate or reversing channels would fail the frequency check.

Each monitor must finish a fresh three-second capture of 576,000 bytes. Within each 1,024-frame window, each channel needs an RMS of at least 500 PCM units and a normalized projection above 0.9 onto the expected tone, allowing any phase. At least eight windows must pass on both channels simultaneously. The unused monitor must stay within two PCM units of zero throughout. An in-memory reference must pass every whole window. Silence, a missing right voice and exchanged channels must score zero. This is a signal and routing check. Gaps outside qualifying windows, resampler accuracy, latency, clipping and live device loss require separate tests.

## Results and API boundaries

The same PE ran in three new Wine processes. The server default and the process’s PulseAudio settings changed together. I waited for the Wine server to exit between runs. Each run used both virtual monitors. The strict controls below are part of the lab and do not grant real device access.

| API and default output | Matching stereo windows | Other monitor peak | Expected error observed |
| --- | ---: | ---: | --- |
| XAudio2 2.9 on E10A | 93 | 0 | Second mastering voice returned `XAUDIO2_E_INVALID_CALL` (0x88960001) |
| XAudio2 2.9 on E10B | 93 | 0 | Same refusal |
| DirectSound 8 on E10A | 92 | 0 | Both invalid pan requests returned `DSERR_INVALIDPARAM` (0x80070057) |

Only the listed playback paths passed. All three runs passed the reference and negative controls. The loader traces show Wine’s built-in `XAudio2_9.dll` or `DSOUND.dll` and `winepulse.drv`. Because the PE imports both playback APIs, the trace alone cannot identify which one played. The separate execution branches, distinct errors and monitor results supply that evidence. Window counts can vary with scheduling.

**Endpoint limit.** In the reviewed Wine source, [the shared XAudio2 implementation](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/xaudio2_7/xaudio_dll.c) passes a null device ID to FAudio for version 2.8 and later. I used the default output and changed it between separate processes. I would leave explicit XAudio2 endpoint selection unavailable until an independent test proves the requested device receives the signal. [#44](https://github.com/bsmokeee/ConcordNT/issues/44) should keep these distinctions and recheck them on runtime changes.

| Other interface | Source review only | Still untested |
| --- | --- | --- |
| XAudio2 2.8 and earlier | [2.8 build](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/xaudio2_8/Makefile.in) shares source with later versions | Other versions, legacy indexes and caller-specific device IDs |
| X3DAudio | [Wine wrapper](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/xaudio2_7/x3daudio.c) calls [F3DAudio](https://github.com/FNA-XNA/FAudio/blob/4ea8afea6ba857c24e40877f487d000d559b196d/src/F3DAudio.c) | Spatial calculations and channel layouts |
| XAPO | [Wine effects](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/xaudio2_7/xapo.c) use FAudio effect objects. See [FAPO base](https://github.com/FNA-XNA/FAudio/blob/4ea8afea6ba857c24e40877f487d000d559b196d/src/FAPOBase.c). | Effect chains, reverb, metering and third-party objects |
| XACT3 | [Wine 3.7 engine](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/xactengine3_7/xact_dll.c) forwards initialization to [FACT](https://github.com/FNA-XNA/FAudio/blob/4ea8afea6ba857c24e40877f487d000d559b196d/src/FACT.c) | Sound banks, cues, authored projects and other versions |
| DirectMusic | [Wine 8 interfaces](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/dmusic/dmusic.c) include port discovery and creation. [Port code](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/dmusic/port.c) still marks some operations as stubs. | Port operation, synthesis, scheduling and MIDI |

## Reproduce

1. Reuse [D02’s verified package inputs and account setup](../d02/README.md#reproduce-inside-the-disposable-guest), including the [108 additional package pins](../d02/ubuntu-extra.tsv), Wine 11.0, PipeWire 1.6.2, WirePlumber 0.5.13 and MinGW-w64 GCC 13-posix. Use a fresh Ubuntu Base 26.04.1 amd64 QEMU TCG guest with no sound card, NIC, host shares, host display or device forwarding. Initialize the guest D-Bus identity. Stage the LF sources in `/lab/e10` and the verified Wine package at `/lab/wine.deb`, both administrator-owned.
2. Start with the D02 clean environment as UID 1208 with no supplementary groups or new privileges. Run only inside this isolated guest and discard the entire guest on success, failure or timeout.

```bash
set -eu
bash -n /lab/e10/run.sh
mkdir -m700 "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab" E10_GUEST=isolated
cd "$HOME"
for only in --allow-virtual-playback --allow-virtual-monitor; do
    rc=0
    bash /lab/e10/run.sh "$only" || rc=$?
    [ "$rc" -eq 77 ] && [ ! -e "$HOME/e10" ] || exit 1
done
timeout -k 8 565 dbus-run-session -- /bin/bash /lab/e10/run.sh \
    --allow-virtual-playback --allow-virtual-monitor
```

Both single grants exited 77 before creating the lab directory. Two independent compiler invocations produced identical PE bytes. I verified the staged sources, empty package audits, the 230 installed package records, module traces and guest exit zero. The runner unloads its sinks and stops the private services. The guest was discarded. These SHA-256 values identify the binary and my local evidence from this run.

```text
b06a3b2f451a1137533215fcd08b893d5cea57e564dc39b934f1022e1ad188f7  first.exe
81222e6eabff16b14ec8bfe4224b9eff588ac2f5b664ea8005187c2b6343da65  evidence.tar.gz
```

## Sources

- I reviewed Wine 11.0’s [2.9 build](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/xaudio2_9/Makefile.in), [DirectSound buffers](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/dsound/buffer.c) and [Pulse driver](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/winepulse.drv/pulse.c) under LGPL-2.1-or-later. See the [Wine audit](../../docs/audits/wine-11.0/README.md) for separate component licenses.
- I matched Wine’s bundled [FAudio version macros](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/libs/faudio/include/FAudio.h) to 25.12. Its [core file](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/libs/faudio/src/FAudio.c) and license text matched those at the upstream [FAudio 25.12 revision](https://github.com/FNA-XNA/FAudio/blob/4ea8afea6ba857c24e40877f487d000d559b196d/src/FAudio.c) with [zlib-style terms](https://github.com/FNA-XNA/FAudio/blob/4ea8afea6ba857c24e40877f487d000d559b196d/LICENSE). That comparison covers two source files. The runtime evidence identifies the stock Wine package and loaded modules. It does not attest every build input or qualify redistribution.
- Microsoft documents [mastering voices](https://learn.microsoft.com/en-us/windows/win32/api/xaudio2/nf-xaudio2-ixaudio2-createmasteringvoice), [source voices](https://learn.microsoft.com/en-us/windows/win32/api/xaudio2/nf-xaudio2-ixaudio2-createsourcevoice), [channel matrices](https://learn.microsoft.com/en-us/windows/win32/api/xaudio2/nf-xaudio2-ixaudio2voice-setoutputmatrix), [errors](https://learn.microsoft.com/en-us/windows/win32/xaudio2/xaudio2-error-codes), [waveform input](https://learn.microsoft.com/en-us/windows/win32/api/mmeapi/nf-mmeapi-waveinopen) and [DirectSound buffers](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/ee416967(v=vs.85)). These MIT fixtures include no third-party code, binary or audio asset.

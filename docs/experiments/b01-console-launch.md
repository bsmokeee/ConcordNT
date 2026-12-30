# B01 console reference and launch lab

I used the two original [A05 binaries](https://github.com/bsmokeee/ConcordNT/issues/10#issuecomment-8231279801) built at `68e37317ff2770eb608b15c19a642008fd7244e5`. The unmodified Windows PE32+ is the test subject. The ELF64 program runs directly on Linux as the control. The [expected cases](a05-fixtures/expectations.json) define the arguments and input. The linked Windows and Linux measurements supply the reference bytes.

| Artifact | SHA-256 |
| --- | --- |
| console.exe | `e55fe4c14f82ea5a87a05982b6e1dcea47668635fb3f24850e8a286f88e3d2be` |
| console | `68e1448542dfe1898fe7d373e59bf5b5746d13f8ecccc4202f02a8c4267bf6c6` |

## Reproduction inputs

I used a fresh disposable [A04 Ubuntu Base 26.04.1 amd64 root](https://github.com/bsmokeee/ConcordNT/issues/8#issuecomment-8230861156) for each run. The Linux kernel was 7.3.0-23-generic. The development harness used QEMU on Windows with a single virtual CPU, 12288 MiB, no host shares, no network adapter and no desktop. I mounted a private 6 GiB tmpfs at the test account’s home for the unpacked runtime and prefix. An earlier attempt using only the default root with 6144 MiB guest RAM exhausted temporary space and produced no valid result. The launcher itself requires only Linux user space. The lab contained no personal files, credentials or host mounts. Wine runs programs with the user's access. **Use a disposable unprivileged account with no sensitive data.** Wine prefixes do not sandbox programs.

I checked the original 122 installed rows and used 38 additional library and font packages from the same [Ubuntu snapshot](a12-ubuntu-compiler-inputs.md), checking the .deb sizes and SHA-256 values against the signed indexes. The additional package names are below. Select the exact versions in that snapshot, amd64 or all, without recommended packages.

<details><summary>Console lab additions</summary>

```text
fontconfig-config fonts-dejavu-core fonts-dejavu-mono libasound2-data libasound2t64
libbrotli1 libexpat1 libffi8 libfontconfig1 libfreetype6 libgnutls30t64 libhogweed6t64
libidn2-0 libncurses6 libnettle8t64 libp11-kit0 libpng16-16t64 libtasn1-6 libunistring5
libunwind8 libx11-6 libx11-data libxau6 libxcb1 libxcomposite1 libxcursor1 libxdmcp6
libxext6 libxfixes3 libxi6 libxinerama1 libxkbcommon0 libxkbregistry0 libxml2-16
libxrandr2 libxrender1 libxxf86vm1 xkb-data
```

</details>

For the [ADR](../adr/0001-baseline.md) I evaluated the [WineHQ stable Ubuntu package](https://dl.winehq.org/wine-builds/ubuntu/pool/main/w/wine/wine-stable_11.0.0.0~resolute-1_amd64.deb) unchanged. I used the packaged loader and server. This is a scoped console evaluation with a locally extracted runtime and a subset of the complete package dependencies. The [11.0 upstream source audit](../audits/wine-11.0/README.md) covers tag `wine-11.0` at `db11d0fe6a169c457e23d007e20404643d067aa8` and the LGPL-2.1-or-later project license. A distribution build may have packaging changes. I did not rebuild its binaries from that source. No Wine code, packages or assets are included. Component licensing, notices, corresponding source and redistribution review remain separate.

I verified the [signed Release](https://dl.winehq.org/wine-builds/ubuntu/dists/resolute/InRelease) from 2026-12-19 via gpgv and the [WineHQ key](https://dl.winehq.org/wine-builds/winehq.key) pinned to fingerprint `D43F640145369C51D786DDEA76F1A20FF987672F`. I checked its [amd64 index](https://dl.winehq.org/wine-builds/ubuntu/dists/resolute/main/binary-amd64/Packages) and the package against the authenticated sizes and SHA-256 values. The live index changes. Use the recorded package only with verified provenance and stop on mismatches.

```text
52ee159baf3ef33c163de714eae88dfd52104c2313e6fb447bfb97ac57ee7f64  InRelease
eb6a73041298d332ef318d05429465de77b5691acd13fb1badb1a566378a8d5d  Packages (309374 bytes)
3ea2463584eb0891f3e1230c3d1d71d09c9f3a03f696d46d98d79bce17808194  wine-stable_11.0.0.0~resolute-1_amd64.deb (237892976 bytes)
```

## Run the fixture

Use the same clean account for these commands. I used UID 1208, `/usr/bin:/bin`, `LC_ALL=C`, `TZ=UTC`, a fresh prefix and no network connectivity. Supply absolute paths to the authenticated .deb and the reference artifacts. The Wine initialization step runs once, outside the measured cases. I disabled optional Mono and Gecko installation for this console-only run.

```bash
set -eu
umask 077
export LC_ALL=C TZ=UTC
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export WINEPREFIX="$HOME/prefix" XDG_RUNTIME_DIR="$HOME/xdg"
export WINEDLLOVERRIDES='mscoree,mshtml=' WINEDEBUG=-all
mkdir "$HOME/stock" "$XDG_RUNTIME_DIR"
test ! -e "$WINEPREFIX"
dpkg-deb -x "$DEB" "$HOME/stock"
export PATH="$CONCORDNT_WINE_BIN:/usr/bin:/bin"
wine --version
timeout -k 5 120 wine wineboot -i
timeout -k 5 35 wineserver -w
wineserver -p8
bash tests/test_launch_a05.sh "$ELF" "$PE" "$HOME/results"
timeout -k 4 40 wineserver -w
```

Once provisioned, an individual invocation from the repository root takes this form.

```bash
tools/launch-a05 "$PE" args 'alpha beta' ''
```

The [launcher](../../tools/launch-a05) checks the PE and two entry-point hashes before forwarding the argument vector. It requires absolute paths, rejects root and needs an initialized prefix. A rejected input exits 126. An accepted run replaces the launcher process with the existing loader and inherits stdin, stdout and stderr. There is no PE parser, new kernel interface, system file association or service installed by the launcher. The loader and server matched these SHA-256 values.

```text
0f3a7085de3c80201caa35015d70304f88872727e709002b2f73b5537b796c7b  wine
5cd165352a18c7992b10bcf66aa5a0df8d6f00dbe03271f03d4f56dbd84d5673  wineserver
```

Only use trusted, stable paths in this lab. The checks catch mismatched inputs. They cannot authenticate a live prefix, already running server, supporting modules, changed working-directory contents or files replaced between checking and use. The test also calls the loader directly. Verify the complete runtime package and use new disposable directories before running it.

## Observations

I evaluated the upstream package first, separately from the adapter. The PE matched Windows C01–C07 including CRLF output, and both Linux controls matched the native LF reference. The separate run covered 21 observations. The installed inventory SHA-256 was `2f469784d893f3776423828a44e36be696ce3c46559be8aae2b278d55fbb6776` (160 sorted package, version and architecture TSV rows). The private stock evidence archive SHA-256 was `ba3f5844740cf855361ce4e8140c68080a7e22974e2e288420cf2c71f77f7677`.

I used a second clean root for the [combined test](../../tests/test_launch_a05.sh). I checked the exact arguments (including the empty argument), input bytes followed by EOF, raw output, error bytes, exits and empty working directories against the actual A05 records. The adapter run used a copy of the PE in a path with spaces. All 28 observations matched byte for byte without newline conversion.

| Direct Linux before | Direct Wine | B01 launcher | Direct Linux after |
| --- | --- | --- | --- |
| 7/7 LF | 7/7 CRLF | 7/7 CRLF | 7/7 LF |

Each group returned 0, 0, 0, 0, 37, 64, 64. The fixture hashes were stable throughout. The test retained each raw record in the new results directory. I checked five explicit refusals with status 126 for the ELF as input, a relative path, an absent prefix and substituted loader and server files. The combined private evidence archive SHA-256 was `313cbfe3caceadfe25f583956e956830e608d7092bb4a1c5e0969f721b096c08`.

The first combined run could reuse the direct run's Wine server. Google Antigravity identified that gap during a text-only review of the test sequence. I added a bounded `wineserver -w` before the first adapter case and repeated the test in a fresh root. The existing server exited before C01, with the prefix still initialized. All 28 observations matched the first run and all five refusals passed. The updated private archive SHA-256 was `7dfb64d5a1da223dee18bd68232baaf3526f775bf622898645b0c86a989159a4`.

This measures a single original console program on the development baseline. General PE loading, GUI behavior, desktop integration, a standalone installation, bare-metal behavior and performance remain untested. I used Codex for the launcher, test and measurements.

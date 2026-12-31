# E06 · A shared graphics runtime for two applications

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/44#issuecomment-8246159967) · [Open lifecycle work](https://github.com/bsmokeee/ConcordNT/issues/44)

## Test plan

I checked the accepted [D3D11](../e01/README.md), [D3D12](../e02/README.md) and [shared DXGI](../e07/README.md) evidence. This first development step reuses the same x86-64 inputs on software Vulkan in one disposable Ubuntu guest. The two original programs have distinct hashes. Select each profile by content. Require one set of component pins, one DXGI version, exact loader paths and separate [B03 state](../b03/README.md). Refuse unknown programs, unsupported architecture and version conflicts before creating state. Compare both applications’ original output checks and verify retained user data after refusal. No global overrides or new desktop launcher. Signed installation, updates and rollback remain separate.

## Resolution contract

- The development image supplies [profiles.tsv](profiles.tsv) and [runtime.sha256](runtime.sha256) read-only to the app account. A profile row contains the SHA-256 of the PE, B03 identifier, ABI, component set and ordered native module list. Only the two reviewed x86-64 binaries qualify. A basename, an app’s own configuration or a request for a different ABI cannot add a route. Reject missing and duplicate matches.
- Both records require Wine 11.0, DXVK 2.6 and VKD3D-Proton 3.2. The manifest pins the Wine archive, loader and server, DXGI, D3D11, D3D12 and D3D12Core bytes. Check the set as a unit. This intentionally rejects a partial install even if a particular app needs fewer files. These trusted image inputs are fixed for this run. Hashes cannot authorize new releases.
- The [runner](run.sh) uses the existing [B03 supervisor](../../tools/app-state) to own each private prefix and its configuration, data, state and cache directories. It resolves again under the lock and checks the selected profile. The same backing files supply the application directories, with separate byte-checked copies of only the required DLLs. Thus the two applications use identical DXGI bytes, with no claim of a single resident mapping or disk deduplication.
- Keep DLL preference local to the target Wine invocation. Check the native module paths in its loader trace and the application results independently. Wait for the matching server before releasing the profile on normal completion. A timeout or incomplete cleanup fails the lab. Destroy the whole guest before trying again.
- The environment assumes trusted fixtures and stable directories under one cooperative lab controller. Wine is extracted once into the test account's private tree. The catalog and input archives belong to the guest administrator. This arrangement cannot enforce isolation from malicious applications or guarantee the integrity of writable copies between checks.

## Reproduction

1. Follow [E01](../e01/README.md#reproduction) for the private Ubuntu Base 26.04.1 amd64 guest and [107 package pins](../e01/ubuntu-extra.tsv). Use one TCG CPU, 12 GiB RAM, loopback only, no host shares, host display, audio, physical GPU or input passthrough. Append `concordnt.e06=1` to the guest command line. Verify the 122 base and 229 total package records, both package audits and the signed [WineHQ inputs](../../docs/experiments/b01-console-launch.md#reproduction-inputs).
2. Stage the two unmodified x64 DLLs under `/lab/vkd3d` as in [E02](../e02/README.md#reproduction). Supply the verified Wine archive at `/lab/wine.deb`. Copy [frames.c](../e01/frames.c) to `/lab/e01/`, [scene.c](../e02/scene.c) to `/lab/e02/`, executable `tools/app-state` to `/lab/app-state` and the runner and both manifests to `/lab/e06/`. Use LF and keep those inputs read-only to the guest user. Record the SHA-256 of all six repository inputs.
3. Use UID and GID 1208, no supplementary groups, no new privileges, a fresh home at `/home/a04` and the clean E02 environment. Run only inside this disposable guest.

```bash
set -eu
cd /
sha256sum /lab/app-state /lab/e01/frames.c /lab/e02/scene.c /lab/e06/* /lab/vkd3d/*
bash -n /lab/e06/run.sh
(cd /usr/lib/dxvk/wine64 && sha256sum *.dll.so)
mkdir -m700 "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab" E06_GUEST=isolated
cd "$HOME"
"$CONCORDNT_WINE_BIN/wine" --version
x86_64-w64-mingw32-gcc-posix --version | head -1
timeout -k 8 820 xvfb-run -n 77 -s "-screen 0 640x480x24 -nolisten tcp" /bin/bash /lab/e06/run.sh
```

Require `E06 checks passed`, exit zero, a matching guest evidence digest, expected source and executable hashes and both loader traces. Discard the guest and its copies. No need to run the full E01 or E02 suites.

## Result

The first run stopped before the D3D12 result. The harness had omitted the original fixture's required guest marker. I supplied each program's marker only in its own verified offline guest context and repeated the full pair from scratch. The unchanged samples still check their environment. The marker documents intent and cannot establish isolation.

The [second guest record](observed.txt) includes the repository input hashes, selected output and loader lines. The rebuilt binaries matched the earlier E01 and E02 hashes. Both loaded their own native copy of the same DXGI. D3D12 reported the same adapter identity as DXGI, completed fence 1 and returned 523 red, 672 green and 1,766 blue pixels. All three D3D11 frames matched 3,072 pixels each and rejected the wrong expectation. Both applications exited zero on llvmpipe.

The resolver refused a requested i386 ABI, a conflicting set identifier and unregistered content before and after both launches. No profile existed after the first refusals. At exit the two prefix directories were distinct, their registry files were populated and each retained its own data marker. Both DXGI copies compared equal. These checks cover version selection and ordinary profile separation only. The internal locked test step relies on its supervisor for verification and locking. It provides no independent authorization.

## Rights and limits

I reused the [E01 provenance and license checks](../e01/README.md#upstream-evidence-and-limits) for Wine 11.0 (LGPL-2.1-or-later), Ubuntu `dxvk-wine64 2.6+ds-1` (Zlib plus separately licensed material), Mesa `26.2.4-1ubuntu1~26.04.1` and Vulkan loader `1.4.341.0-1`. [E02](../e02/README.md#upstream-and-scope) records the VKD3D-Proton 3.2 release, upstream commit, LGPL-2.1-or-later declaration and independent dependency terms. This is scoped evaluation with the same bytes. No third-party code or binaries are distributed. [License review](../../docs/LICENSE-POLICY.md) remains required for packaging and redistribution.

The new fixture is original MIT work. I used Codex for implementation and Google Antigravity for a shared DXGI control. GitHub Copilot received a public evidence question and supplied no verifiable result. The offscreen checks make no presentation, hardware, protected game, performance or broad compatibility claim. PE32 and WoW64 are untested. #44 stays open for system-owned runtime installation, version migration, authenticated atomic updates, interrupted activation, rollback and user-state recovery under [F01](../../docs/SECURITY-DESIGN.md), #28 and #32. This work grants no production or release approval.

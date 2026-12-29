# A04 independent build-method research

**Date:** 2026-12-29. **Scope:** non-root, offline, original ELF build-method probe only; not the accepted ConcordNT baseline, PE/ELF conformance suite, system image, kernel or Wine build.

[Issue #8](https://github.com/bsmokeee/ConcordNT/issues/8) requires a clean reproducible development build on the accepted baseline. [Issue #5](https://github.com/bsmokeee/ConcordNT/issues/5) is open and [PR #37](https://github.com/bsmokeee/ConcordNT/pull/37) explicitly does not authorize implementation or approve production pins. Its dependencies #1 and #4 are also awaiting acceptance. This experiment is independent owner-directed research; keep #8 open. Do not merge this draft or begin product implementation before prerequisite acceptance and human review.

## What was actually tested

A small, original, MIT-licensed C probe prints a fixed line and exits successfully. There are no NT APIs, external programs to execute besides the existing toolchain and original probe, or runtime integration. The observed isolated developer environment was x86-64 Debian GNU/Linux 13.7 (trixie), Linux host 6.18.64, effective UID 1000, GCC 14.2.0 (Debian 14.2.0-19), GNU binutils 2.44, glibc 2.41, Bash 5.2.37 and coreutils 9.7. This is **not** the proposed Linux 7.3.11 / Ubuntu Base 26.04.1 / Wine 11.0 configuration. The target userland, Wine and MinGW cross compiler were not available in the observed environment. No package installs, network downloads, privileged operations or host security changes were performed.

The preinstalled tools are identified by their reported versions and 56 observed SHA-256 file fingerprints in [toolchain.sha256](toolchain.sha256) (compiler, assembler, linker, helpers, compiler internals, the probe's compiler-reported include dependencies, CRT and selected libraries). The environment's dpkg package database returned no installed records (zero lines from `dpkg-query -W` and no matches for the compiler/libc/binutils packages). Thus package provenance, exact signed package artifacts, complete runtime/build dependency closure and an independently reconstructible environment were not verified. The fingerprint is an observed-input check for this experiment, **not** a trusted package lock, signature, attestation or production release pin. For example, it does not completely capture all libraries of the build tools, environment differences or symlink resolution. Do not regenerate checksums just to make a failed verification pass; investigate mismatches and record a separately approved environment.

## Repeat the experiment

On an isolated matching non-root x86-64 Linux development environment, review the original source, script and observed fingerprints. No administrator or kernel changes are needed.

```sh
cd docs/experiments/a04-build-method
bash -n verify-build.sh
env -i PATH=/usr/bin:/bin bash verify-build.sh
```

The script verifies the observed toolchain files first. Each invocation uses two fresh separate temporary source/build trees, fresh process environment, fixed locale/timezone, research epoch 0, path normalization for compiler-generated metadata, debug info, fixed GCC flags, and normal PIE/RELRO linker options. It verifies ELF64 x86-64 format, executes the two original outputs with an empty environment and compares the artifacts byte-for-byte. Temporary trees are cleaned on exit. No binary is committed. This is not a sandbox for untrusted source or applications; use only the original reviewed probe.

### Observed results

| Check | Result |
|---|---|
| Non-root build | PASS (UID 1000) |
| Bash syntax check | PASS |
| Selected toolchain fingerprint verification | PASS, 56 entries |
| Two separate clean builds | PASS; both correct ELF64 x86-64 PIE outputs |
| Local execution | PASS, same expected output and exit 0 |
| Bit-for-bit artifact comparison | PASS |
| Repeat invocation from a separately copied source folder | PASS; two further outputs identical to the first pair; stdout logs identical |
| Negative check: deliberately corrupted first checksum in a **temporary copy** of the manifest | PASS; script rejected with exit 1, no compilation started |
| Rebuild on independently provisioned accepted baseline | NOT RUN |
| Full source/dependency/signature verification | NOT RUN |
| Kernel/Wine build, Windows application execution, PE conformance | NOT RUN |
| Root refusal test at effective UID 0 | NOT RUN (no elevation attempted) |

All four successful generated executables had SHA-256:

```text
ec315ae350175a717b0282a45f4227998c0f017f49ae22761f06190c568fd243
```

Source SHA-256: `1d3701ecd0a3c9659828943eaaece1ebff227f59511329956b403e95ca20cb21`.

Raw outputs: [evidence.log](evidence.log) and [negative.log](negative.log). The repeat run's stdout was exactly equal to evidence.log (both SHA-256 `539a793ed002fa2c684f535a90850f14f829fdd44d4a8495c9114cafdfd204d7`); the duplicate log is not committed.

Repeat-copy/negative check procedure used:

```sh
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cp probe.c verify-build.sh toolchain.sha256 "$tmp/"
env -i PATH=/usr/bin:/bin bash "$tmp/verify-build.sh" > "$tmp/second-run.log"
cmp evidence.log "$tmp/second-run.log"
# Change only a temporary copy of the checksum list.
sed -i '1s/^[0-9a-f]\{64\}/0000000000000000000000000000000000000000000000000000000000000000/' "$tmp/toolchain.sha256"
set +e
env -i PATH=/usr/bin:/bin bash "$tmp/verify-build.sh" > "$tmp/negative.log" 2>&1
status=$?
set -e
test "$status" -eq 1
! grep -q '^compile_' "$tmp/negative.log"
! grep -q '^result=PASS' "$tmp/negative.log"
```

The repeat log comparison assumes the same observed host attributes and toolchain; on a different host compare artifact digests and functional results rather than requiring identical ancillary log text. Same-host repeatability is not yet an independently reproducible build under [the Reproducible Builds definition](https://reproducible-builds.org/docs/definition/).

## A04 accepted-baseline build plan (not implemented)

Once #5 is accepted, recheck the target configuration against the actual accepted ADR, #1 and #4 code/license decisions, and security review. Do not assume any proposed versions in PR #37 are approved. A04's output should be a small developer build, not a release ISO or a claim to run Windows.

1. **Authenticated immutable inputs.** Pin accepted Linux source/revision and full resolved config hash, minimal userspace artifact and package snapshot with signed metadata, accepted Wine source/revision and build configuration, exact compiler/binutils/C library development and runtime dependencies, and any reviewed build tools. Record canonical signatures, verified SHA-256 hashes, provenance, applicable licenses and package/source dependency graph. No imported upstream code or binaries until authorized. If the package database or snapshot cannot establish provenance, stop.
2. **Rootless build recipe.** Evaluate the accepted distribution's native build tools in a pre-provisioned isolated non-root developer environment. Use existing package ecosystem and lockfiles rather than inventing a new package manager. Alternative: audited pinned rootless container/image or unprivileged sysroot with the accepted distribution packages, if available and approved; document its exact artifact digest and security boundary. No root installation, guest Windows, host policy changes, privileged containers or arbitrary module loading. Isolation during development does not introduce a VM into the product runtime.
3. **Build stages and records.** Materialize verified sources and packages into developer-owned paths; configure and build out of tree, define target architecture, compiler/linker versions and flags, deterministic paths/timestamps/locale and dependency order. After approval, capture clean build logs, resolved config, input/dependency manifests, output SHA-256, and full license inventory. Keep product-runtime integration (#12), formal PE/ELF conformance (#10), system image/recovery (#28), and performance tests separate; coordinate with their owners. No Windows drivers or protected vendor binaries.
4. **Independent reproduction.** Build a base original fixture on at least two independently provisioned instances of the accepted environment, not just two folders on this host. Compare exact artifact bytes and expected behavior; report all discrepancies instead of ignoring them. If the accepted task requires building additional runtime components, record their actual build outcome separately and do not mark an unbuilt dependency as verified.
5. **Review gates.** Verify the accepted baseline, authenticated inputs, independent human review, no root installation, logs and reproducible hashes on accepted environment; update #8 only with actual evidence. Do not promote the research fingerprint to a production lock.

## References and provenance

- [GCC 14.2 overall options](https://gcc.gnu.org/onlinedocs/gcc-14.2.0/gcc/Overall-Options.html) — existing compiler's documented options; no imported GCC source.
- [SOURCE_DATE_EPOCH guidance](https://reproducible-builds.org/docs/source-date-epoch/) — deterministic timestamp convention.
- [Reproducible Builds definition](https://reproducible-builds.org/docs/definition/) — distinction between local repeatability and independent reproducibility.
- [Project license policy](../../LICENSE-POLICY.md) and [contributor instructions](../../../AGENTS.md) govern any future dependency adoption. References reviewed 2026-12-29. Existing local compiler, linker, headers and C library were used for the original probe; no third-party source, headers, libraries or executables are included in this contribution. No dependency import or redistribution approval is implied.

AI-assisted original source, build script and documentation use the repository's MIT documentation/orchestration policy. Independent review required. This is useful evidence that a rootless local build method works, not proof that ConcordNT itself is buildable.

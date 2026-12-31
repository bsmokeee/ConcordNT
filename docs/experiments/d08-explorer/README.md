# D08 · Native directory browser build boundary

[Issue #56](https://github.com/bsmokeee/ConcordNT/issues/56) · Development evaluation · 2026-12-31 · [Build log](observed.txt)

## Decision

I built a read-only x86-64 Linux console fixture to qualify one small RustyFiles component against an independent implementation. It lists the names and kinds of the immediate children in two synthetic directories, then compares the escaped listings. A difference identifies a byte in the listing. Equal names and kinds can hide completely different contents. The fixture deliberately demonstrates this.

| Option | Dependency cost | Decision |
| --- | --- | --- |
| Whole [rf-core](https://github.com/gelenmedya/rustyfiles/blob/43b9c39f8d17d134f45b6630b9a396e0b14d9c7a/crates/rf-core/Cargo.toml) or [rf-linux](https://github.com/gelenmedya/rustyfiles/blob/43b9c39f8d17d134f45b6630b9a396e0b14d9c7a/crates/rf-linux/Cargo.toml) | Core alone declares 13 normal dependencies. The Linux crate also brings conversion, images, document archives and remote access. | Exclude from this evaluation. I did not run the workspace. |
| One unchanged source file with a thin adapter | One local rlib, no registry or git dependency resolution. Its stream scan requests two 64 KiB buffers. | Build and compare in the private lab. |
| Independent listing and comparison | Same directory model, using a slice comparison with no additional crate. | Keep as a control and the smaller source boundary for this in-memory use. |

This choice follows the [D07 audit](../../CONCORD-EXPLORER-AUDIT.md). The upstream stream interface can also accept readers. I only tested in-memory slices. There is no reason to adopt the complete desktop graph for this operation. No GPUI, display server, input stack, fonts, icons, thumbnails, indexer, update client, remote share, Wine, PE, shell service or second kernel is needed to run either ELF. The VM is disposable build infrastructure only. There is no graphical browser yet. [#83](https://github.com/bsmokeee/ConcordNT/issues/83) and [#88](https://github.com/bsmokeee/ConcordNT/issues/88) still govern the eventual accessible Explorer UI.

## Selected components and notices

- [browse.rs](../../../tests/d08/browse.rs), [run.sh](../../../tests/d08/run.sh) and [verify.py](verify.py) are original MIT development fixtures. The adapter calls only `filediff::first_difference`. The versioned inputs below form the dependency lock. Direct [rustc](https://doc.rust-lang.org/rustc/command-line-arguments.html) invocations make the two edges explicit. Both executables use the pinned standard library. Only the adapter links the additional rlib. No Cargo, workspace hooks, build scripts, procedural macros or downloaded crates run.
- I pinned [filediff.rs](https://github.com/gelenmedya/rustyfiles/blob/43b9c39f8d17d134f45b6630b9a396e0b14d9c7a/crates/rf-core/src/filediff.rs) at `43b9c39f8d17d134f45b6630b9a396e0b14d9c7a`, blob `131cf7fb1a53a1eae352c77871ba8d731df813b9`, 25,754 bytes. No modifications. The file uses only std. I found no file-specific license override. The [MIT license](https://github.com/gelenmedya/rustyfiles/blob/43b9c39f8d17d134f45b6630b9a396e0b14d9c7a/LICENSE) credits Özer Güzel (gelenmedya), 2026. Preserve the full copyright and permission notice with source and outputs. I staged that file alongside the source and copied it to both build directories. No upstream source or binaries are checked in.
- [Workspace](https://github.com/gelenmedya/rustyfiles/blob/43b9c39f8d17d134f45b6630b9a396e0b14d9c7a/Cargo.toml) edition 2024 declares Rust 1.100 under workspace package metadata. This isolated file built on 1.97.1. That does not establish workspace compatibility. The patched GPUI fork at `2189ed2e9d157f60d22d2d2e846168f0433ebf51`, FilmCraft at `c2f65871e998cca4700a74dbcf9348cab51fb06b`, archive and media modules and [Inal Sans, Lucide and Hugeicons](https://github.com/gelenmedya/rustyfiles/blob/43b9c39f8d17d134f45b6630b9a396e0b14d9c7a/THIRD-PARTY-NOTICES.md) are all outside the selected graph and have no reuse approval here. Rexplorer and Arke remain reference-only.
- The [eight package pins](ubuntu-extra.tsv) total 111,284,674 compressed bytes. Each tab-separated row gives package, version, architecture, Ubuntu suite, pool path, byte count, package SHA-256 and SHA-256 of `usr/share/doc/<package>/copyright`. They supplement the [122 installed A04 records](../a04-ubuntu-inputs/expected-installed.tsv) by extraction into a private compiler directory. They are not installed into the base. Compiler-only library lookup stays inside the compile function.
- The three Rust packages share a notice file. [Rust](https://rust-lang.org/policies/licenses/) uses MIT or Apache-2.0 with file-specific exceptions. LLVM includes Apache-2.0 with LLVM exceptions and additional terms. The other packages include libedit (BSD-3-Clause), libffi (Expat and other terms), libxml2 (MIT and ISC) and Z3 (Expat plus packaging terms). Keep the full package notices. No blanket licensing of the linked standard library, libc, libgcc or toolchain follows from the MIT test. Distribution would require a separate review of linked material, notices, source obligations and packaging.
- Before the build, independent non-author Codex reviewer `d08_intake` passed the exact source and license, blob IDs, package lock and eight package/notice pairs for private A04 evaluation only. The input lock digest is `ddd1bbe8754921ef4ff5338f4b955100aaa0a4827c594e91e4b75fc2ead3db43`. The review relied on the [A12 archive evidence](../a12-ubuntu-compiler-inputs.md) for signed index provenance. No new signature, legal clearance or production approval is claimed.

## Reproduction

1. Recreate the [offline Ubuntu guest](../a04-build-method/UBUNTU.md) and check its installed set and package audit before the fixture. Use Linux 7.3.0-23-generic, Ubuntu Base 26.04.1 amd64, TCG with one CPU and 3 GiB RAM. Disable networking, hardware passthrough, shared directories, display and audio. Provide a fresh, executable, private 896 MiB tmpfs for the unprivileged guest home, UID and GID 1208. The initial setup exhausted the root filesystem extracting the compiler, before any build.
2. Before boot, verify the [snapshot](https://snapshot.ubuntu.com/ubuntu/20261228T000000Z/) against A12. Resolve the eight exact `pool/` paths under that URL and verify the package and copyright hashes. Put only the eight files named `<package>.deb`, unmodified `filediff.rs` and its `LICENSE` together. Run `python3.11 -B docs/experiments/d08-explorer/verify.py INPUT_DIRECTORY` with Python 3.11 or later and LF sources.
3. Embed those verified packages in `/lab/rust/`. Stage the two upstream files plus LF copies of the two original fixture files in `/lab/d08/`. Make these inputs root-owned and read-only to the test user. Check the staged hashes again. Use an empty environment with no extra groups and no new privileges. Run the following inside the guest, as the test account.

```bash
env -i PATH=/usr/bin:/bin HOME=/home/a04 LC_ALL=C TZ=UTC D08_GUEST=isolated \
    timeout -k 8 390 /bin/bash /lab/d08/run.sh
```

Discard the VM after collecting the logs, including on failure. The fixture assumes a stable private tree. It refuses a symlink as a root and lists child links without following them. This is not protection against concurrent replacement. It has no arbitrary path input or production path policy.

## Results and limitations

I checked the real Ubuntu package set, the no-network guest boundary and the [guest transcript](observed.txt). Both clean build directories produced byte-identical outputs for each artifact. These results establish repeatability at different paths on one provisioned root. A second machine, other toolchains and release reproducibility remain untested.

| Artifact | Bytes | Role |
| --- | ---: | --- |
| libfilediff.rlib | 329,588 | Unmodified external leaf, private build only |
| adapter | 381,792 | Original frontend with one upstream comparison call |
| independent | 377,696 | Same frontend using Rust slice comparison |

The adapter adds 4,096 file bytes here. File size says nothing about startup speed, resident memory or the cost of large directories. Both stripped outputs use the x86-64 ELF loader, libc and libgcc_s. The [A04 package list](../a04-ubuntu-inputs/expected-installed.tsv) pins libc6, libgcc-s1, the GCC 15 linker driver and binutils. Rust 1.97.1 reported LLVM 22.1.2.

Three intermediate checks shaped the final runner. The versioned GCC driver could not find a generic linker, so a private dispatch directory selects the pinned architecture-specific `ld`. The first pair of rlibs differed across directories. Remapping each build path to `/build/d08` produced matching bytes. The initial dynamic dependency expectation omitted the Linux loader itself. I checked the interpreter path and included that exact additional NEEDED entry for both builds.

Both variants run on a nested directory, a hidden name, a dangling link, a name containing a newline and a raw invalid UTF-8 byte. The expected rows are byte-sorted, escaped and nonrecursive. A file changed to a directory gives byte 7. An empty peer gives byte 0. Wrong arguments, a missing peer, a symlink root and the 257th child must fail with no partial listing. These are fixture bounds. [#57](https://github.com/bsmokeee/ConcordNT/issues/57) owns graphical navigation, scaling and accessibility, [#58](https://github.com/bsmokeee/ConcordNT/issues/58) owns file actions and [#63](https://github.com/bsmokeee/ConcordNT/issues/63) owns benchmarks.

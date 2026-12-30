# Wine 11.0 source audit

[A13 / #70](https://github.com/bsmokeee/ConcordNT/issues/70) · 2026-12-30 UTC · AI-assisted research by `a13-wine-1230` · [Reproduction and raw results](reproduce.md)

**The signed archive and pinned mirror agree on all 11,069 files.** The detached signature verified against the exact public key independently published by Debian and Arch. The review below identifies notice and dependency questions for [#8](https://github.com/bsmokeee/ConcordNT/issues/8). Package contents remain unmeasured. Source import, building, modifications, redistribution and release remain unapproved.

## Release and trust decision

[WineHQ's release list](https://list.winehq.org/hyperkitty/list/wine-releases%40list.winehq.org/message/UL6L2GJ55VYUJ5KUMBZ3TZSXRFJ52QG6/) identifies Alexandre Julliard's 13 January 2026 stable release and the exact archive. The [WineHQ directory](https://dl.winehq.org/wine/source/11.0/) lists the detached signature alongside it. The [news page](https://www.winehq.org/news/2026011301) returned HTTP 403 to curl. The official release message supplied the link independently. No challenge was bypassed.

| Retrieved input | Bytes | Measured SHA-256 |
| --- | ---: | --- |
| [wine-11.0.tar.xz](https://dl.winehq.org/wine/source/11.0/wine-11.0.tar.xz) | 33,172,240 | `c07a6857933c1fc60dff5448d79f39c92481c1e9db5aa628db9d0358446e0701` |
| [wine-11.0.tar.xz.sign](https://dl.winehq.org/wine/source/11.0/wine-11.0.tar.xz.sign) | 833 | `854cf21b1fdb3f01f581413e5c9a50b3150d692895b15f5c58c190aff1adacfa` |
| ASCII-armored public key from each of the two sources below | 3,082 | `5a089944d06785a4d6a97a61d2fb6b7ec94bf55daaecbeec05c364b4639f646e` |

- Debian's Wine team [maps WineHQ tarballs to .sign files](https://salsa.debian.org/wine-team/wine/-/raw/4bd10ae61f3c939942b94e70231b0576c4a0286c/debian/watch) and maintains this [upstream signing key](https://salsa.debian.org/wine-team/wine/-/raw/4bd10ae61f3c939942b94e70231b0576c4a0286c/debian/upstream/signing-key.asc). The [Arch 11.0-1 packaging record](https://gitlab.archlinux.org/archlinux/packaging/packages/wine/-/raw/f5508966ed61e8fe655a0ac2fc87559f565766b5/PKGBUILD) independently allows fingerprint `DA23579A74D4AD9AF9D3F945CEFAC8EAAF17519D` for the signed Git tag. Its [key file](https://gitlab.archlinux.org/archlinux/packaging/packages/wine/-/raw/f5508966ed61e8fe655a0ac2fc87559f565766b5/keys/pgp/DA23579A74D4AD9AF9D3F945CEFAC8EAAF17519D.asc) matched Debian's byte for byte. Arch's tag policy alone would leave the tarball link open.
- For this research I relied on those two independently maintained public-key pins fetched over certificate-checked HTTPS. The pinned primary key identifies Alexandre Julliard. Its RSA-4096 signature over the compressed archive with SHA-512 verified, with signed creation time 2026-01-13 15:57:02 UTC. Removing one byte caused verification to fail. The [FreeBSD port update](https://lists.freebsd.org/archives/dev-commits-ports-main/2026-January/176541.html) independently reports the same archive length and SHA-256.
- The two packaging snapshots were accessed over HTTPS. Their commit signatures and the full OpenPGP certification chain were outside this check. A separate packet inspection of the [OpenPGP](https://keys.openpgp.org/vks/v1/by-fingerprint/DA23579A74D4AD9AF9D3F945CEFAC8EAAF17519D) and [Ubuntu](https://keyserver.ubuntu.com/pks/lookup?op=get&search=0xDA23579A74D4AD9AF9D3F945CEFAC8EAAF17519D) keyserver responses found the same primary key and no revocation packet. Those responses cannot establish a complete revocation history. The local trust decision rests on the pinned public key bytes, independent of keyserver results and the old SHA-1 user-ID certification. Revalidate the key and review the trust decision before any use beyond this audit.

## Exact comparison

The archive's `VERSION` reads `Wine version 11.0`. [Mirror commit db11d0fe6a16](https://github.com/wine-mirror/wine/commit/db11d0fe6a169c457e23d007e20404643d067aa8) records tree `c143c87e72ecf5e6795b7bd802983bec54c345f4`. Rebuilding every directory object from the [untruncated tree response](https://api.github.com/repos/wine-mirror/wine/git/trees/db11d0fe6a169c457e23d007e20404643d067aa8?recursive=1) gave that root. Stripping only the archive's `wine-11.0/` prefix gave 319,673,544 file bytes across 11,039 regular non-executable and 30 executable files. Paths, lengths, Git blob IDs and executable modes matched. There were zero added, missing or changed files. This compares Git file content and modes, excluding tar timestamps, ownership and directory metadata.

The original [ledger snapshot](https://github.com/wine-mirror/wine/tree/4b6832c74120862389b8a273a68a00efd1fbc288) stays separate. Its root `NOTICES.md` is absent from both audited inputs. Keep the [original evidence and approvals](../../DEPENDENCY-LEDGER.md) intact. The default Ubuntu Wine 10 package and other Wine releases cannot substitute for the [proposed baseline](../../adr/0001-baseline.md).

## How to read the inventory

| Disjoint file set, assigned in this order | Rows |
| --- | ---: |
| [Any path containing /tests/](tests.tsv) | 1,519 |
| [Remaining dlls/](dlls.tsv) | 6,085 |
| [libs/ and fonts/](libraries-fonts.tsv) | 1,401 |
| [All other files](other.tsv) | 2,064 |

Each record gives the case-sensitive path, SHA-256 over unmodified file bytes, byte count, Git mode, generation hint and local evidence. For text, letters point to the first matching one-based line in each category. Inspect the whole file at the [pinned tree](https://github.com/wine-mirror/wine/tree/db11d0fe6a169c457e23d007e20404643d067aa8) before assigning terms. A match may be a reference or example. Later clauses and exceptions require separate review.

| Code | Evidence to inspect |
| --- | --- |
| S, L, G, A | SPDX identifier, Lesser/Library GPL, GPL, Apache license wording |
| M, R, P, Z | Permission grant, redistribution clause, public domain, altered-source wording |
| C, N, B | Copyright, license wording, Bitstream reference |
| TTF | Selected TrueType name IDs present. 0 identifies copyright, 13 license text and 14 a license URL. |
| NUL, - | Embedded zero byte outside the TTF check, or no matching text respectively. Rights remain unresolved. |

The scan found LGPL wording in 6,082 files and SPDX markers in 37. These groups may overlap. **3,288 files had no matching text**, including 532 C source or header files. Another 932 had embedded zero bytes, including images, locale data and media fixtures. Neither silence nor a nearby notice resolves individual rights. The 146 generation hints come from the first 4,096 bytes. Even generated files such as `configure` already match the mirror. Generator versions, source inputs and reproducibility remain open.

## Notice review queue

Use the listed file paths together with the TSV hashes. Root `LICENSE` lines 4–7 give LGPL-2.1-or-later, with `COPYING.LIB` and `AUTHORS`. `LICENSE.OLD` identifies historical terms. Both `loader/main.c` and `server/object.c` have local LGPL wording at line 14. Review imported components and assets individually.

The archive contains 1,373 files under 29 `libs/` directories. The following paths are relative to `libs/`. Keep component author lists with the notices where present.

| Directory | Notice files and review points |
| --- | --- |
| capstone | `LICENSE.TXT`, `LICENSE_LLVM.TXT`, `CREDITS.TXT`. Distinguish Capstone and LLVM portions, source and binary attribution, and endorsement language. |
| compiler-rt | `LICENSE.TXT` offers Illinois and MIT alternatives. Record the chosen terms and contributor attribution. |
| faudio, zlib | Each `LICENSE` addresses origin, altered versions and retention. Check embedded third-party code separately. |
| fluidsynth | `AUTHORS`, `COPYING.md`. LGPL reference links externally. Pin the applicable upstream text before relying on it. |
| gsm, jpeg | `gsm/COPYRIGHT` includes additional permission. `jpeg/LICENSE` separates source and binary documentation conditions. |
| jxr, tiff | `jxr/LICENSE` covers source and binary notices. `tiff/COPYRIGHT` also covers publicity. |
| lcms2 | `AUTHORS`, `COPYING`. Track permission and copyright notices. |
| ldap | `COPYRIGHT` points to the OpenLDAP terms in `LICENSE` version 2.8. |
| mpg123 | `AUTHORS`, `LICENSE`. Review the LGPL 2.1 default, exceptions and About text. |
| musl | `COPYRIGHT` identifies MIT terms and component details. Preserve file-specific attribution. |
| png | `AUTHORS`, `LICENSE`. Check PNG Reference Library License v2 and earlier contributor notices. |
| tomcrypt | `LICENSE` presents a public-domain option and WTFPL. Refer choice and applicability for review. |
| vkd3d | `AUTHORS`, `COPYING` list LGPL-2.1-or-later. Reconcile this bundled code separately from VKD3D-Proton. |
| xml2, xslt | Both include `AUTHORS` and `COPYING`. Inspect `xml2/hash.c`, `xml2/list.c` and any trio code for separate notices. Check libxslt and libexslt separately. |

The remaining directories lack these standalone notice names. Inspect headers and generation inputs under `adsiid`, `dmoguids`, `dxerr8`, `dxerr9`, `dxguid`, `mfuuid`, `strmbase`, `strmiids`, `uuid`, `wbemuuid` and `wmcodecdspuuid`. Other boundaries include the Apache-2.0 OR MIT expression in `include/wine/vulkan.h` line 8, GPL terms and exceptions in `tools/config.guess` and `tools/config.sub`, and a multi-license header in `dlls/jscript/tests/sunspider-string-base64.js`. The directory name alone cannot establish a complete bundled dependency list.

### Fonts

The 13 source and TrueType pairs in `fonts/` include 12 TrueType files with name IDs 13 and 14. Their license strings mention 2.1 and later versions. `fixedsys_jp.ttf` has ID 0 only among the three checked IDs, and `fixedsys_jp.sfd` has a copyright line without a matched license. Confirm its terms and generated font rights separately. Both Tahoma sources reference Bitstream Vera Sans at line 6. Review the original font terms, renaming and notices. The 17 test TTFs have only ID 0 among the selected IDs. Fifteen test SFDs accompany the collection. Resolve test asset provenance separately from the runtime fonts.

## Remaining decisions

1. **Isolated evaluation.** Obtain independent technical and qualified provenance/license review of this exact key, archive, per-file exceptions and unresolved assets. Confirm approval for a bounded source intake and the proposed build inputs. Keep the [ledger](../../DEPENDENCY-LEDGER.md) and [license policy](../../LICENSE-POLICY.md) gates in place.
2. **Build and measurement.** [#69](https://github.com/bsmokeee/ConcordNT/issues/69) owns the toolchain. [#8](https://github.com/bsmokeee/ConcordNT/issues/8) must resolve enabled choices in `configure.ac` lines 29–92, including MinGW, font libraries, TLS, media, graphics and display backends. Pin actual transitive build and runtime dependencies, generators and options, then compare the authorized package manifests and notices to these rows. No compiler, libraries, executable behavior or first-launch result has been measured here.
3. **Modifications and distribution.** Before [#32](https://github.com/bsmokeee/ConcordNT/issues/32), have qualified reviewers decide applicable license alternatives, modification records, corresponding source, replacement or relinking arrangements, notice placement, font redistribution and third-party dependency obligations for the actual delivery method. Keep redistribution and release blocked pending explicit approval.

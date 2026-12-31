# D17 · Reading the same document in two applications

[Assignment](https://github.com/bsmokeee/ConcordNT/issues/66#issuecomment-8245137581) · [Evidence policy](../../docs/compatibility/README.md) · [Runtime](../../docs/experiments/b01-console-launch.md#reproduction-inputs) · [D09 inputs](../d09/inputs.tsv)

I checked `ab5b497f1b32f9deb071eec40e36b4791ed1edc4` before starting. [E09](../e09/README.md) covers adjacent text APIs in its research. It supplies no paired multilingual rendering result. Font selection alone cannot show that a run rendered correctly. This comparison uses original clients and public interfaces, with no upstream implementation imported.

## Fixed inputs

I checked the signed [Ubuntu snapshot inputs](../../docs/experiments/a12-ubuntu-compiler-inputs.md). For the second package I used the same resolute main amd64 index and checked its signed size and digest, then the package size and digest. The paths below identify members of those archives. Keep the complete notices alongside the fonts in the private guest. No font files are distributed here.

| Input | Version and source | SHA-256 |
| --- | --- | --- |
| [DejaVu](https://dejavu-fonts.github.io/) | fonts-dejavu-core 2.37-8build1 in D09 | `f4606b12eb41ddf7932d3a1ebc2019f9bbf90d0824943a2dc0c77a00f43019f2` |
| Bitstream Vera license with public-domain DejaVu changes | /usr/share/doc/fonts-dejavu-core/copyright | `63d3ba759d12804c5b31a9d5940d855c1820d1f5999e6b0872eb1c7ff045fbc9` |
| DejaVu Sans | /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf | `b4c632e3cdf9acc7f28758fb5a323c8524d7fc6660d46904d9b6cbe2809c419c` |
| [Noto CJK](https://github.com/notofonts/noto-cjk) | [fonts-noto-cjk 1:20240730+repack1-1build1](https://snapshot.ubuntu.com/ubuntu/20261228T000000Z/pool/main/f/fonts-noto-cjk/fonts-noto-cjk_20240730+repack1-1build1_all.deb) · 61,175,182 bytes | `be378a571b8f49b4b9146f7d13b31990950d35ee3e0bf1999f554c3ed5670dc0` |
| SIL Open Font License 1.1 | /usr/share/doc/fonts-noto-cjk/copyright | `849f4ea9c214fa4ac3593b770c699f387534b11ce671264c1b10d85bdcb5997b` |
| Noto Sans CJK | /usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc | `b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a` |

## Expected behavior

Use a private font set and the same Unicode strings, base direction, language tags, scale and size. Trace actual [DirectWrite glyph callbacks](https://learn.microsoft.com/en-us/windows/win32/api/dwrite/nf-dwrite-idwritetextrenderer-drawglyphrun) alongside [bitmap rendering](https://learn.microsoft.com/en-us/windows/win32/api/dwrite/nf-dwrite-idwritebitmaprendertarget-drawglyphrun). On Linux inspect the shaped [Pango runs](https://docs.gtk.org/Pango/struct.GlyphItem.html) of the layout used for drawing. Check the selected face, clusters, advances, glyph presence and visible output together. Do not require equal glyph numbers across different faces.

- Expect Albanian, German and Cyrillic to stay readable in DejaVu Sans. Compare composed and decomposed accents by their visible base and mark placement.
- For a left-to-right paragraph `A بب 12 B`, expect the visual positions of A, 1, 2, the second beh, the first beh and B in ascending order under [Unicode bidi rules](https://www.unicode.org/reports/tr9/). Compare connected beh forms against an isolated beh.
- Use distinct Chinese and Japanese runs with language tags. Compare the requested regional Noto face against a DejaVu request that needs fallback for the Han character in `A中B`. Identify the actual fallback, keeping A and B in the requested face.
- Include one character absent from both fonts. Keep a visible placeholder and distinguish that negative control from a supported glyph. Untested cases retain the registry's untested status. No Windows reference or product promotion follows from the guest.

## What the two apps drew

![Native Pango samples on the left and DirectWrite samples under Wine on the right](comparison.png)

The left column contains the native ELF client's results. The right column contains the Windows PE client's results under Wine 11.0. Both clients render the same [14 inputs](corpus.h) in the order shown. I compared the output visually and used separate glyph, cluster and pixel checks. The table covers this experiment only.

| Lines | Input and expectation | Observed |
| --- | --- | --- |
| 1–2 | Albanian, precomposed and combining cedilla or diaeresis | Both show the four letters and all marks. Native pairs agree pixel for pixel. Under Wine the two forms use different glyph sequences and slightly different mark placement. |
| 3–4 | German, both diaereses and sharp s | Both show the umlauts and sharp s. Only the native pair is pixel-identical. |
| 5 | Russian, six Cyrillic letters | Both show Привет in DejaVu Sans, in order. |
| 6–7 | Isolated beh, then two joining behs between Latin letters with the number 12 | Joining works on both. The number and joined pair exchange places. See the mismatch below. |
| 8–9 | Simplified Chinese in SC and Japanese with kana in JP | Both use SC for 简体中文 and JP for 日本語かな, with no missing glyphs. |
| 10–11 | Automatic fallback for 中, Chinese then Japanese | Native selects JP both times. Wine selects SC both times. Both keep DejaVu for A and B. A language tag alone did not select the matching regional face in both cases. |
| 12–13 | Select SC then JP explicitly after checking the primary lacks 中 and the second family covers it | Both clients render the requested alternate at the middle position and retain DejaVu for the outer letters. |
| 14 | No face covers U+A500 | Unsupported in both. Pango draws a box showing the code point. Wine draws the empty outline for glyph zero. The surrounding A and B remain visible. |

### Reading order

In an LTR paragraph, [UAX #9 W2](https://www.unicode.org/reports/tr9/#W2) resolves the European digits following the Arabic letters to the Arabic number type. At resolved levels 0 0 1 1 1 2 2 0 0, [L2](https://www.unicode.org/reports/tr9/#L2) first reverses the two digits at level 2, then the entire level-1-or-higher sequence. Ignoring spaces, the expected visual order in zero-based **input positions** is 0, 5, 6, 3, 2, 8. This keeps the digits in order and places them to the left of the joined pair.

Pango places the digits before the joined pair. DirectWrite under Wine draws positions 0, 3, 2, 5, 6, 8. This **fails the expected order**. Both traces show odd embedding levels on the two Arabic letters, distinct contextual glyphs 5259 and 5258 instead of isolated 1366, and a visible joining stroke across the two advances. Correct shaping and embedding levels did not suffice for correct final placement. A supplementary [HitTestTextPosition](https://learn.microsoft.com/en-us/windows/win32/api/dwrite/nf-dwrite-idwritetextlayout-hittesttextposition) call at position zero returned `E_NOTIMPL` (80004001) under Wine. The comparison uses the actual draw positions and bitmap. Caret behavior is unverified.

### Interpreting the result

The test runner checks the evidence, including the explicitly recorded ordering discrepancy. It rejects an unrelated permutation. It reports a correct permutation separately if the runtime changes. The log's success line applies to the checks. It does not certify equivalent rendering. For each accent pair I require the sum of absolute pixel differences to stay below 5% of the composed line's ink mass, in addition to visible marks and correct inputs. That tolerance is specific to these small rows. It was chosen after inspecting the first pair of bitmaps. It is not an independent legibility metric.

I kept the raw [DirectWrite cluster map](https://learn.microsoft.com/en-us/windows/win32/api/dwrite/ns-dwrite-dwrite_glyph_run_description) in the MAP rows. The composed Albanian callback reports `0 1 1 3 3 5 5` for seven characters even though its seven glyphs exactly match the font's character map in sequence. I label positions by character only for LTR runs with that one-for-one match (`cmap`). For contextual and mark runs, `cluster` identifies the first source index for each mapped group. The raw MAP row remains available to reproduce the discrepancy. Do not infer caret boundaries from those labels.

An earlier attempt stopped because the profile launcher requires an absolute path. Another exposed an inverted copy from the private bitmap storage and the cluster ambiguity above. I switched to a logical-coordinate copy into an explicitly top-down DIB and checked a dark sample in every row against the source DC. The next attempt isolated the unsupported caret query. The final run retains its error code without using it to position glyphs.

I ran these as development experiments against the pinned runtime. No licensed Windows reference, production desktop, cross-DPI behavior, IME, assistive technology, complete language repertoire or user readability study was tested. The [#11 registry](../../docs/compatibility/README.md) remains unchanged. Keep [#88](https://github.com/bsmokeee/ConcordNT/issues/88) W14.01 and W14.06 open for fallback and RTL follow-up.

## Reproduction

1. Use a disposable [A04 guest](../../docs/experiments/a04-build-method/UBUNTU.md) with the [B01 WineHQ inputs](../../docs/experiments/b01-console-launch.md#reproduction-inputs). I used Ubuntu Base 26.04.1 amd64, a single QEMU TCG vCPU, 12 GiB RAM, a private 8 GiB tmpfs home and `concordnt.d17=1` on the guest kernel command line. Disable networking, host shares, physical devices, audio, host input and host display. Use only the guest's Xvfb for Wine.
2. Check all 122 base records. Add the [D09 packages](../d09/inputs.tsv) and [D13 additions](../d13/inputs.tsv) excluding libxtst6. Verify all 232 supplemental hashes against the authenticated snapshot. Leave the 12 header packages in `/lab/headers/*.deb` for private extraction. Install the other 220 offline. Check the full 342-package inventory and both package audits. Verify the signed WineHQ inputs for Wine 11.0 and place the checked archive in `/lab/wine.deb`. Place the checked Noto package in `/lab/cjk.deb` without installing it.
3. Use a read-only `/lab/d17` containing executable [app-state](../../tools/app-state), [corpus.h](corpus.h), [native.c](native.c), [windows.c](windows.c), [run.sh](run.sh), [session.sh](session.sh) and [check.py](check.py), all UTF-8 with LF line endings. Use ordinary UID/GID 1208 with no supplementary groups, no new privileges and an empty private home. Run the following **inside the disposable guest**.

```sh
env -i PATH=/usr/bin:/bin HOME=/home/a04 LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=0 \
    timeout -k 10 860 /bin/bash /lab/d17/run.sh
```

The runner checks each font and notice, compares the file set from Fontconfig with the two expected paths and builds an ELF64 binary and a PE32+ binary. The Windows client runs inside a new [B03](../b03/README.md) profile with the lock held through server shutdown. Both clients use an LTR paragraph at 38 pixels per em and a 96 dpi scale of one. Process locale is `C.UTF-8` with explicit per-line language tags. No window capture is needed. Each fixture writes its own offscreen bitmap and tab-separated trace in `/home/a04/rebuild`. Retain the comparison and traces for review, then discard the guest and both font copies.

## Reading the evidence

In [the raw log](observed.txt), each CASE gives the language, exact input, requested family and optional alternate. A RUN is an actual glyph callback or shaped run, with its start and length, resolved bidi level, family, file and collection face index. Only the two pinned paths and matching family/index combinations are accepted. DejaVu Sans is version 2.37. Noto Sans CJK is version 2.004, including JP at index 0 and SC at index 2. Those versions come from name record 5 of the pinned fonts.

GLYPH includes the input cluster, glyph ID, missing flag, horizontal advance center and advance in pixels. The common strings contain only BMP characters. The native client converts UTF-8 byte indices to character offsets to match DirectWrite's UTF-16 indices. Centers use advance geometry, independent of where the ink starts. Combining marks may share a cluster. A missing DirectWrite glyph has ID zero. Pango can also set its unknown-glyph flag. The sample uses U+A500 VAI SYLLABLE EE between two visible letters as a negative control.

The comparison preserves each image's green channel at one pixel per sample. It adds a one-pixel divider outside each line. The check covers input equality, source spans, actual faces, glyph coverage, interior ink, outer margins, reading order and the joined stroke. Accent deltas sum absolute channel differences within each engine. Visual review complements those checks. Equal pixels across the two engines are unnecessary.

I used Codex to implement and check this comparison. Google Antigravity suggested checking visual cluster order and GitHub Copilot suggested inspecting the selected face around a single Han character. Both received only public design questions.

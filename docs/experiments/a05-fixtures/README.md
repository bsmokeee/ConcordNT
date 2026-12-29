# A05 original PE/ELF fixture research

**2026-12-29 — draft, independent research only.** [Issue #10](https://github.com/bsmokeee/ConcordNT/issues/10) depends on [#8](https://github.com/bsmokeee/ConcordNT/issues/8); [PR #39](https://github.com/bsmokeee/ConcordNT/pull/39) is a local build-method experiment, not an accepted baseline. #5 is still open. No actual ConcordNT runtime, Windows reference testing, full conformance, approved toolchain or prerequisite acceptance claimed here. Keep #10 open pending the accepted build and independent review.

## Original fixtures and scope

All four source files and the harness are original AI-assisted MIT work, using documented public APIs. No copied third-party code, DLLs, SDK, kernel drivers, installers, images, or external executables are committed. No product loader, Windows emulation, security bypass, vendor testing or configuration changes are included.

| File | Purpose | Required tools / execution target |
|---|---|---|
| [console.c](console.c) | Same simple standard C console source for ELF and Windows PE: output, quoted/empty arguments, redirected input and EOF, binary file round trip, intentional and invalid-mode exit status | Native C compiler / approved MinGW-w64 x86-64 compiler |
| [gui-win.c](gui-win.c) | Small original Windows GUI app with title, text, paint cycle, and ordinary close/message loop | Approved MinGW-w64, Windows headers and import libraries; authorized Windows or future ConcordNT desktop |
| [gui-elf.c](gui-elf.c) | Matching original native Linux Xlib window, paint, WM close | Native compiler and X11 development dependencies, authorized X11/Xwayland desktop |
| [pe-format.S](pe-format.S) | **Static PE32+ format-only** probe (two benign instructions, no CRT/imports) — generate and inspect locally with GNU binutils | GNU as, objcopy, ld with i386pep, objdump; **never execute this probe** |
| [expectations.json](expectations.json) | Expected values (test oracle), including seven console cases and manual GUI behavior; predictions only until measured | JSON |
| [run-fixtures.py](run-fixtures.py) | Non-root Linux build/test research harness | Python 3, preinstalled reviewed tools |
| [evidence.json](evidence.json) | Raw actual local build/test observations with separately recorded expected results | Machine-readable JSON |

The normal PE console/GUI recipes use a proper Windows-target compiler and libraries. The format-only probe uses the installed GNU assembler, object conversion and PE linker support solely to demonstrate header inspection; it is **not** an alternate Windows loader, standard Win32 app, behavioral fixture, or proof of Windows compatibility. Its return instruction has no claimed Windows behavior. Do not pass the format-only probe to Wine, Windows, or the future loader for execution. No general-purpose binary parser or untrusted binary execution is included.

## Run locally

Use only the provided reviewed original sources in an isolated non-root x86-64 Linux development environment. The accepted A04 lock and toolchain should eventually govern the full suite; for this independent experiment only, the preinstalled host tools were used. No installs, network downloads, or system changes.

```sh
cd docs/experiments/a05-fixtures
python3 -m py_compile run-fixtures.py
python3 run-fixtures.py > local-evidence.json
```

The harness creates fresh temporary source/build directories, builds each available target twice, compares bytes, and inspects headers; only the original locally built **native ELF console** is executed, in a fresh empty working directory per case. It records raw stdout/stderr as hex and compares text after CRLF-to-LF normalization (no other normalization), exact exit code and any leftover files. The file case uses a fixed temporary working-directory-relative filename and declines an existing readable file; never run it in a working directory with important data. GUI source build checks occur only if requisite tools are available, and manual GUI execution is always NOT_RUN in the harness. PE console/GUI builds require actual MinGW-w64, not the format-only probe. Missing tools result in explicit NOT_RUN. Available test failure returns nonzero; exit zero and PARTIAL_LOCAL_RESEARCH_ONLY explicitly mean only the available checks passed, **not** all cases passed on all platforms. Do not use this partial status as a release/CI conformance gate.

Successful build commands are logged; temporary binaries are not committed. There is a bounded per-process timeout. Build file hashes are not a full authenticated dependency lock. The format inspector is limited to locally generated fixture headers and not a claim of complete PE validation.

## Actual observed results (not predictions)

Environment: non-root UID 1000, Debian 13.7 x86-64, Linux host 6.18.64, GCC 14.2.0 (Debian 14.2.0-19), GNU binutils 2.44, Python 3.12.16. This is not #5's proposed production baseline. MinGW-w64 x86-64, Wine, X11 development headers/metadata, and a GUI session were not available. The prior A04 experiment recorded missing installed package database information; no signed dependency provenance or independent host reconstruction is established here.

| Target/check | Actual status | Evidence |
|---|---|---|
| Native ELF console build | PASS | Two clean original outputs identical, x86-64 ELF64 PIE |
| Native ELF console C01–C07 | PASS (7/7) | Exact exit code and normalized stdout/stderr; raw bytes recorded; file cleanup verified |
| Static PE32+ format probe | PASS | Two clean outputs identical; AMD64 machine 0x8664, optional magic 0x20b, console subsystem 3, timestamp 0; independent objdump identifies pei-x86-64 |
| Repeat run from copied source directory | PASS | Four more builds; same complete report byte-for-byte, including seven repeated ELF behavior cases |
| Normal PE console build | NOT_RUN | Cross compiler missing |
| Normal PE GUI build | NOT_RUN | Cross compiler missing |
| Native ELF GUI build | NOT_RUN | X11 development dependencies unavailable |
| All GUI execution | NOT_RUN | No authorized desktop test session |
| Licensed Windows reference behavior | NOT_RUN | No licensed reference Windows environment available |
| ConcordNT PE/ELF execution / Wine baseline | NOT_RUN | No accepted baseline or runnable ConcordNT runtime |

Observed identical artifact SHA-256 (each four local builds over two invocations):

- Native ELF console: `8c8bb867e97ba0b8305528d244aa25bfe58b44ae518cebbf93d0a24d08744b3c`
- Static-only PE32+ probe: `97cd71d0d6da4052f30d45205fefa1dc5790f04aafe7964638382e01d2213049`

[evidence.json](evidence.json) is the first observed report, SHA-256 `e2a91b2d437451e35dbfa6fab5324a8edb7d6f7c54665e2d6506537260970040`. A separate invocation from a copied source folder produced an identical report (not duplicated), verified with cmp. Python syntax and report consistency checks passed. This is local repeatability, not independent reproduction on the accepted target.

Repeat procedure (same toolchain/host and Python 3):

```sh
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cp console.c gui-win.c gui-elf.c pe-format.S expectations.json run-fixtures.py "$tmp/"
python3 "$tmp/run-fixtures.py" > "$tmp/second-run.json"
cmp local-evidence.json "$tmp/second-run.json"
```

## Future reference and ConcordNT validation (not performed)

1. After A04 acceptance, provision an isolated dev environment with verified pinned compiler, headers, libraries, architecture and runtime depending on the accepted ADR. Compile both normal targets and both GUI fixtures. Archive source revision, exact commands, compiler and dependencies, SHA-256, raw results and any discrepancies. No unreviewed dependency imports or proprietary redistribution.
2. For Windows reference, use a **licensed, authorized** Windows installation (same architecture), approved tools and original fresh artifacts only. Record Windows build number, architecture and compiler version, source and executable hashes; collect all C01–C07 stdout/stderr raw bytes, exit codes, and working-directory state with the exact argument arrays and input in expectations.json. Use a process API that preserves empty arguments, captures byte streams and waits for exit; compare only CRLF-to-LF as specified. The genuine PE executable is the MinGW build of console.c, **not** pe-format.S. This step requires a real reference host; no predictions substitute for observation.
3. For GUI, use the original compiled app from gui-win.c, and the Xlib app from gui-elf.c, on their respective permitted reference desktop sessions. Observe the same title and marker, resize/uncover/repaint, close normally and confirm exit 0. Record actual results, OS/display configuration and optionally anonymized fixture-only screenshots. Do not assume GUI support from a process start or a console success. Native ELF X11 fixture is useful on Xwayland but is not a Wayland-native toolkit conformance test.
4. Once #12 delivers the approved PE launch adapter, run the original PE console through it on the accepted Linux baseline and ELF console natively. Compare results against reference Windows and native Linux, not solely the predicted oracle. Then validate GUI through #21. Keep observed results separate for native Linux, authorized Windows, stock Wine baseline and ConcordNT; if an app fails, record failure/unsupported, not silent success. The suite tests a small behavioral subset only, not all NT/Win32 APIs. No live protected games, drivers or anti-cheat in this suite.
5. Independent human review and repeatability on the accepted build are required before #10 acceptance; record evidence and limitations. #11 uses the resulting evidence for its compatibility matrix. No merging this draft to bypass dependency gates.

## Public documentation and provenance

Accessed 2026-12-29. These are public references for API behavior and file format, not copied code or imported dependencies:

- [Microsoft PE/COFF format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) — public format fields for the static check.
- [Microsoft Win32 window creation](https://learn.microsoft.com/en-us/windows/win32/learnwin32/creating-a-window) and [GetMessageW contract](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getmessagew) — public API contract, including error vs quit message.
- [X.Org Xlib C interface](https://www.x.org/releases/current/doc/libX11/libX11/libX11.html) — public Xlib API documentation.
- [GNU ld manual](https://sourceware.org/binutils/docs/ld.html) — PE linker options; retrieved manual is newer than installed 2.44, so actual local ld -V and successful invocation are the evidence for this host.
- [Project license policy](../../LICENSE-POLICY.md) and [AGENTS.md](../../../AGENTS.md).

Original MIT source and test expectations, AI-assisted. No third-party code imported; upstream headers/libraries, when used by future builds, retain their original licenses and need reviewed provenance per #1. Independent review required.

# Roadmap

Dates are not promised. Progress is gated by evidence, not by lines of code or API stub counts.

| Gate | Goal | Acceptance |
|---|---|---|
| A — Foundation | Legal/provenance audit, upstream pinning, reproducible build and evidence | Reviewed architecture, reference baselines, issue dependencies, build instructions |
| B — Native minimum | Linux boots, basic PE application and ELF application run together | Original console fixture, repeatable tests without guest OS or VM dependency; clear error reporting |
| C — NT semantics | Handles, memory, processes, files, registry, synchronization | Conformance tests, cross-process correctness, isolation, crash recovery, no silent stub results |
| D — Desktop and installation | Native Linux desktop integration, GUI apps, simple MSI workflows | Reproducible user-level windowing, clipboard, audio/input, file operations and reversible installation |
| E — Gaming | Existing DXVK/VKD3D/Proton components work through integrated runtime | Offline or expressly supported benchmarks, frame times/input latency/RAM, valid graphics output |
| F — Trusted ecosystem | Secure tooling and vendor-supported integrations | Independent security review, vendor approval and verified compatibility status |
| G — Release | Testable Linux-based distribution, recovery and update workflow | Bare-metal supported-device matrix, signed artifacts, rollback, reproducibility and licence inventory |

Anti-cheat vendor collaboration and security review begin in Gate A, not after gaming implementation. No timeline can guarantee universal vendor acceptance.

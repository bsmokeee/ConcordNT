# Issue index

Published 2026-12-29. The [GitHub issue tracker](https://github.com/bsmokeee/ConcordNT/issues) is the authoritative live status. The stable task IDs below map to the corresponding GitHub issue. Do not start blocked work without maintainer approval.

| ID | Priority | Work package | Dependencies |
|---|---|---|---|
| [A01 #4](https://github.com/bsmokeee/ConcordNT/issues/4) | P0 | Audit Longene RC2 and identify modern replacement interfaces | — |
| [A02 #1](https://github.com/bsmokeee/ConcordNT/issues/1) | P0 | Review upstream licensing and establish dependency ledger | — |
| [A03 #5](https://github.com/bsmokeee/ConcordNT/issues/5) | P0 | Decide upstream baseline Linux and userspace runtime | [A01 #4](https://github.com/bsmokeee/ConcordNT/issues/4), [A02 #1](https://github.com/bsmokeee/ConcordNT/issues/1) |
| [A04 #8](https://github.com/bsmokeee/ConcordNT/issues/8) | P0 | Create reproducible nonprivileged development build | [A03 #5](https://github.com/bsmokeee/ConcordNT/issues/5) |
| [A05 #10](https://github.com/bsmokeee/ConcordNT/issues/10) | P0 | Build native PE/ELF conformance fixture suite | [A04 #8](https://github.com/bsmokeee/ConcordNT/issues/8) |
| [A06 #11](https://github.com/bsmokeee/ConcordNT/issues/11) | P0 | Define NT ABI compatibility matrix and error reporting | [A05 #10](https://github.com/bsmokeee/ConcordNT/issues/10) |
| [A07 #2](https://github.com/bsmokeee/ConcordNT/issues/2) | P0 | Establish contributor and review governance | — |
| [A08 #3](https://github.com/bsmokeee/ConcordNT/issues/3) | P0 | Establish authorized vendor collaboration plan | — |
| [A09 #13](https://github.com/bsmokeee/ConcordNT/issues/13) | P1 | Set performance and resource baseline methodology | [A03 #5](https://github.com/bsmokeee/ConcordNT/issues/5), [A05 #10](https://github.com/bsmokeee/ConcordNT/issues/10) |
| [A10 #6](https://github.com/bsmokeee/ConcordNT/issues/6) | P1 | Survey new upstream candidates and pin reviewed repositories | [A02 #1](https://github.com/bsmokeee/ConcordNT/issues/1) |
| [B01 #12](https://github.com/bsmokeee/ConcordNT/issues/12) | P0 | Integrate native PE32+ loader and launch adapter | [A03 #5](https://github.com/bsmokeee/ConcordNT/issues/5), [A04 #8](https://github.com/bsmokeee/ConcordNT/issues/8), [A05 #10](https://github.com/bsmokeee/ConcordNT/issues/10), [A02 #1](https://github.com/bsmokeee/ConcordNT/issues/1) |
| [B02 #14](https://github.com/bsmokeee/ConcordNT/issues/14) | P0 | Validate native ABI boundary and loader semantics | [B01 #12](https://github.com/bsmokeee/ConcordNT/issues/12) |
| [B03 #15](https://github.com/bsmokeee/ConcordNT/issues/15) | P1 | Implement desktop-independent prefix and configuration model | [B01 #12](https://github.com/bsmokeee/ConcordNT/issues/12) |
| [C01 #16](https://github.com/bsmokeee/ConcordNT/issues/16) | P0 | Validate NT handles and object lifecycle | [B02 #14](https://github.com/bsmokeee/ConcordNT/issues/14), [A06 #11](https://github.com/bsmokeee/ConcordNT/issues/11) |
| [C02 #20](https://github.com/bsmokeee/ConcordNT/issues/20) | P1 | Integrate NTSync where supported | [C01 #16](https://github.com/bsmokeee/ConcordNT/issues/16) |
| [C03 #18](https://github.com/bsmokeee/ConcordNT/issues/18) | P0 | Validate memory, process and thread semantics | [B02 #14](https://github.com/bsmokeee/ConcordNT/issues/14), [C01 #16](https://github.com/bsmokeee/ConcordNT/issues/16) |
| [C04 #19](https://github.com/bsmokeee/ConcordNT/issues/19) | P1 | File/path semantic layer and permissions | [C01 #16](https://github.com/bsmokeee/ConcordNT/issues/16) |
| [C05 #17](https://github.com/bsmokeee/ConcordNT/issues/17) | P1 | Registry and service lifecycle | [C01 #16](https://github.com/bsmokeee/ConcordNT/issues/16), [B03 #15](https://github.com/bsmokeee/ConcordNT/issues/15) |
| [C06 #22](https://github.com/bsmokeee/ConcordNT/issues/22) | P1 | Design immutable narrow userspace/kernel interface policy | [A01 #4](https://github.com/bsmokeee/ConcordNT/issues/4), [A03 #5](https://github.com/bsmokeee/ConcordNT/issues/5), [C02 #20](https://github.com/bsmokeee/ConcordNT/issues/20) |
| [D01 #21](https://github.com/bsmokeee/ConcordNT/issues/21) | P1 | Integrate Wayland/Xwayland window and input routing | [B02 #14](https://github.com/bsmokeee/ConcordNT/issues/14), [C01 #16](https://github.com/bsmokeee/ConcordNT/issues/16) |
| [D02 #24](https://github.com/bsmokeee/ConcordNT/issues/24) | P1 | Integrate audio and device discovery via Linux services | [D01 #21](https://github.com/bsmokeee/ConcordNT/issues/21) |
| [D03 #23](https://github.com/bsmokeee/ConcordNT/issues/23) | P1 | Design reversible MSI application workflow | [B03 #15](https://github.com/bsmokeee/ConcordNT/issues/15), [C04 #19](https://github.com/bsmokeee/ConcordNT/issues/19), [C05 #17](https://github.com/bsmokeee/ConcordNT/issues/17) |
| [D04 #27](https://github.com/bsmokeee/ConcordNT/issues/27) | P2 | Build original unified desktop integration | [D01 #21](https://github.com/bsmokeee/ConcordNT/issues/21), [D03 #23](https://github.com/bsmokeee/ConcordNT/issues/23) |
| [E01 #25](https://github.com/bsmokeee/ConcordNT/issues/25) | P1 | Integrate DXVK for offline D3D fixtures | [D01 #21](https://github.com/bsmokeee/ConcordNT/issues/21), [B02 #14](https://github.com/bsmokeee/ConcordNT/issues/14) |
| [E02 #29](https://github.com/bsmokeee/ConcordNT/issues/29) | P1 | Integrate VKD3D-Proton for D3D12 fixtures | [E01 #25](https://github.com/bsmokeee/ConcordNT/issues/25) |
| [E03 #30](https://github.com/bsmokeee/ConcordNT/issues/30) | P1 | Run comparative performance and memory tests | [E01 #25](https://github.com/bsmokeee/ConcordNT/issues/25), [A09 #13](https://github.com/bsmokeee/ConcordNT/issues/13) |
| [E04 #31](https://github.com/bsmokeee/ConcordNT/issues/31) | P2 | Create gaming compatibility registry | [E01 #25](https://github.com/bsmokeee/ConcordNT/issues/25), [E02 #29](https://github.com/bsmokeee/ConcordNT/issues/29), [A06 #11](https://github.com/bsmokeee/ConcordNT/issues/11) |
| [F01 #7](https://github.com/bsmokeee/ConcordNT/issues/7) | P0 | Review threat model and trusted update design | [A03 #5](https://github.com/bsmokeee/ConcordNT/issues/5) |
| [F02 #9](https://github.com/bsmokeee/ConcordNT/issues/9) | P1 | Evaluate documented vendor-approved security integration requirements | [A08 #3](https://github.com/bsmokeee/ConcordNT/issues/3), [F01 #7](https://github.com/bsmokeee/ConcordNT/issues/7) |
| [F03 #26](https://github.com/bsmokeee/ConcordNT/issues/26) | P1 | Define approved driver-dependent software support policy | [F01 #7](https://github.com/bsmokeee/ConcordNT/issues/7), [C06 #22](https://github.com/bsmokeee/ConcordNT/issues/22) |
| [G01 #28](https://github.com/bsmokeee/ConcordNT/issues/28) | P2 | Design reproducible bare-metal image and recovery workflow | [D03 #23](https://github.com/bsmokeee/ConcordNT/issues/23), [F01 #7](https://github.com/bsmokeee/ConcordNT/issues/7) |
| [G02 #32](https://github.com/bsmokeee/ConcordNT/issues/32) | P2 | Create release compatibility and license manifest | [E04 #31](https://github.com/bsmokeee/ConcordNT/issues/31), [G01 #28](https://github.com/bsmokeee/ConcordNT/issues/28), [A02 #1](https://github.com/bsmokeee/ConcordNT/issues/1) |

Read [AGENTS.md](../AGENTS.md). For complete scopes and acceptance criteria see [issues.json](issues.json); GitHub is authoritative for current status. Start with unclaimed tasks whose dependencies are satisfied.

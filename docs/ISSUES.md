# Proposed issue backlog

These are stable internal issue IDs; map them to actual GitHub issue numbers when published. Dependencies are by internal ID.

| ID | Priority | Work package | Depends on |
|---|---|---|---|
| A01 | P0 | Audit Longene RC2 and identify modern replacement interfaces | — |
| A02 | P0 | Review upstream licensing and establish dependency ledger | — |
| A03 | P0 | Decide upstream baseline Linux and userspace runtime | A01, A02 |
| A04 | P0 | Create reproducible nonprivileged development build | A03 |
| A05 | P0 | Build native PE/ELF conformance fixture suite | A04 |
| A06 | P0 | Define NT ABI compatibility matrix and error reporting | A05 |
| A07 | P0 | Establish contributor and review governance | — |
| A08 | P0 | Establish authorized vendor collaboration plan | — |
| A09 | P1 | Set performance and resource baseline methodology | A03, A05 |
| A10 | P1 | Survey new upstream candidates and pin reviewed repositories | A02 |
| B01 | P0 | Integrate native PE32+ loader and launch adapter | A03, A04, A05, A02 |
| B02 | P0 | Validate native ABI boundary and loader semantics | B01 |
| B03 | P1 | Implement desktop-independent prefix and configuration model | B01 |
| C01 | P0 | Validate NT handles and object lifecycle | B02, A06 |
| C02 | P1 | Integrate NTSync where supported | C01 |
| C03 | P0 | Validate memory, process and thread semantics | B02, C01 |
| C04 | P1 | File/path semantic layer and permissions | C01 |
| C05 | P1 | Registry and service lifecycle | C01, B03 |
| C06 | P1 | Design immutable narrow userspace/kernel interface policy | A01, A03, C02 |
| D01 | P1 | Integrate Wayland/Xwayland window and input routing | B02, C01 |
| D02 | P1 | Integrate audio and device discovery via Linux services | D01 |
| D03 | P1 | Design reversible MSI application workflow | B03, C04, C05 |
| D04 | P2 | Build original unified desktop integration | D01, D03 |
| E01 | P1 | Integrate DXVK for offline D3D fixtures | D01, B02 |
| E02 | P1 | Integrate VKD3D-Proton for D3D12 fixtures | E01 |
| E03 | P1 | Run comparative performance and memory tests | E01, A09 |
| E04 | P2 | Create gaming compatibility registry | E01, E02, A06 |
| F01 | P0 | Review threat model and trusted update design | A03 |
| F02 | P1 | Evaluate documented vendor-approved security integration requirements | A08, F01 |
| F03 | P1 | Define approved driver-dependent software support policy | F01, C06 |
| G01 | P2 | Design reproducible bare-metal image and recovery workflow | D03, F01 |
| G02 | P2 | Create release compatibility and license manifest | E04, G01, A02 |

For complete scopes and acceptance criteria, see [issues.json](issues.json). Start with P0 tasks that have no dependency; do not assign every agent to the same issue.

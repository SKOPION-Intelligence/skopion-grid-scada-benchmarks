# Technical Partner Brief — `HORIZON-CL3-2027-01-SSRI-01`

**Applicant Entity:** SKOPION Intelligence (Mönchengladbach, Germany) | **EU PIC:** `861665939` *(participant registration; formal beneficiary validation occurs prior to grant agreement if selected)*  
**Principal Investigator:** Bartosz Joachimiak (`ORCID: 0009-0002-1713-9490`) | **Target Call:** `HORIZON-CL3-2027-01-SSRI-01` *(opens `2027-05-05`, deadline `2027-11-04`; orientational `2028-2030` conditional on evaluation and GA signature)*  
**Program / Engine:** SKOPION Power-SCADA Resilience (`skopion-grid-scada` `v0.5.1`) | **Maturity:** Self-assessed **TRL 3** research prototype | **Web:** https://skopion.de/en/research-innovation/power-scada-resilience

---

## 1. Operational Problem Addressed
Transmission System Operator (**TSO**) security analysis during compound cyber-physical grid events requires remedial action selection when primary electrical outages coincide with partial **SCADA observability loss and remote-actuation lockouts** (substation auxiliary power loss, RTU UPS drain, concentrator failure). Conventional dispatch optimizers either assume uncorrupted full telemetry or exceed tight real-time security budgets (`<= 2.0 s`), creating risk of stale switching commands, unverified AC infeasibility, or cascading line trips.

## 2. Verified Engine Architecture (`v0.5.1`)
`skopion-grid-scada` integrates a coupled AC Quasi-Steady-State (QSS) grid + SCADA failure simulator with a three-stage **fail-closed verification gate** and deterministic wall-clock enforcer:
- **V0 (SCADA Executability Gate):** Enforces physical availability and active RTU reachability masks; blocks commands routed through offline concentrators or stale/locked buses.
- **V2 (Formal Z3 SMT Interval Gate):** Verifies linearized thermal and injection bounds across the declared telemetry-staleness interval `U_t` (`z3-solver`), accelerated in `v0.5.1` via sparse-angle DC-OPF and sparse-LU PTDF pruning.
- **V1 (AC QSS Validation Gate) & Deadline Enforcer:** Confirms post-action AC Newton-Raphson convergence (`pandapower`, `enforce_q_lims=True`) at nominal and high-load points. Any timeout or failed check fails closed cleanly to local protection (`B0_default`).

## 3. Verified Single-Thread CPU Benchmark Results (`v0.5.1`)
Evaluated on strictly disjoint topology splits (`OMP=1`, `MKL=1`, `OPENBLAS=1`) with **zero retraining or tuning** between validation and blind zero-shot test:

| Benchmark Stage | Budget | Policy / Baseline Comparison | Demand Not Served (DNS) | Secondary Trips & Speed | Statistical & Safety Notes |
| --- | ---: | --- | --- | --- | --- |
| **Validation (`case118` + `case300`, `N=40`)** | `2.0 s` | `M1_coupled_hgnn` vs Fair `B2_highs_milp` | `38.539 MW` vs `61.049 MW` (**`+36.872%`**, `P95: 132.100 vs 238.241 MW`) | `31/40` vs `32/40` approved; `0.462 s` vs `0.927 s` | 95% CI `[+3.15, +47.89] MW` (`GO_UNLOCK_GATE2`) |
| **Blind Test (`case1354pegase`, `N=100`)** | `0.5 s` | All policies vs `B0_default` | `831.690 MW` (`0/100` approved; fail-closed `B0`) | `690` trips | `0` late executions, `0` violations |
| **Blind Test (`case1354pegase`, `N=100`)** | `2.0 s` | `M1_coupled_hgnn` vs `B2_highs_milp` vs `B0` | `342.596 MW` (`-58.8%` vs `B0`) vs `351.539 MW` (`-57.7%`; `P95 1177.4 MW` both) | `82/100` (`1.195 s`, `185` trips `-73.2%`) vs `84/100` (`1.296 s`, `191` trips) | Statistical tie: `+2.54%`, 95% CI `[-37.94, +56.70] MW`; `0/100` worse than `B0` both (`B3`/`M1_pure`: `0/100`) |
| **Blind Test (`case1354pegase`, `N=100`)** | `10.0 s` | `B2_highs_milp` vs `M1_coupled_hgnn` | **`281.148 MW`** (`-66.2%` vs `B0`, `P95 744.4 MW`) vs `348.900 MW` (`P95 1074.6 MW`) | **`95/100`** (`80` trips `-88.4%`, `2.717 s`) vs `92/100` (`122` trips, **`1.539 s`**, `1.77x` faster) | `B2` statistically outperforms zero-shot `M1` (95% CI `[-113.36, -28.45] MW`; `B2 0/100` vs `M1 6/100` worse than `B0`) |

- Across all **`2,520`** combined `v0.5.1` runs (`720` validation `N=40` + `1,800` blind zero-shot `N=100`, with exact `20/20` prefix continuity from `N=20`): **`0` `VERIFIER_UNKNOWN`**, **`0` late decision executions**, **`0` verified post-action violations**, and **`0` numerical-unknown reference AC steps**.

## 4. Proposed Work-Package Contribution (`TRL 3 -> TRL 4-5`)
Seeking TSO/DSO, national grid research laboratory, and industrial SCADA consortium coordinators for `HORIZON-CL3-2027-01-SSRI-01`:
1. **WP — Compound Power-SCADA Contingency Engine:** Extend telemetry-loss, cyber-delayed actuation, and remedial verification models onto partner grid topologies and anonymized state-estimator snapshots.
2. **WP — Formal + AC Verification Gate (`V0/V2/V1`):** Integrate bounded SMT interval certificates and hard deadline fail-closed wrappers into offline security-analysis toolchains and operator-training simulators.
3. **WP — Air-Gapped Reproducible Demonstrator:** Package deterministic offline CPU containers (controlled partner access under NDA / consortium agreement) with SHA-256 audit manifests (`VerificationCertificate`) aligned with European critical-infrastructure resilience traceability.

## 5. Explicit Scope Limits & Licensing Separation
- **Scope Limits:** Current validation covers synthetic IEEE cases (`BSD-3-Clause`) and European FP7 PEGASE `case1354pegase` (`CC BY 4.0`, Josz et al. 2016) under QSS steady-state AC modeling; electromagnetic transients (EMT), closed-loop live SCADA control, and commercial customer TSO deployments are explicitly outside `TRL 3` claims.
- **Licensing & IP Boundary:** Public benchmark evidence packs, frozen split hashes, and verification logs are released under `CC BY 4.0`, with standalone read-only audit verification tooling under `Apache-2.0`; the core `skopion-grid-scada` engine, offline demonstrator container, and trained Gate 1 `.pt` checkpoints remain proprietary Background IP of SKOPION Intelligence (available to qualified TSO/DSO/consortium partners under NDA). Third-party network data (`case1354pegase` `CC BY 4.0`, IEEE `BSD-3-Clause`) and solver attribution are strictly separated in `DATA_LICENSES.md` and `CITATION.cff`.

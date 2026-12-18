# SKOPION Power-SCADA Resilience (`skopion-grid-scada`) — Verified Benchmark & Audit Evidence Pack (`v0.5.1`)

<p>
  <a href="https://doi.org/10.5281/zenodo.25384642"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25384642.svg" alt="DOI: 10.5281/zenodo.25384642" /></a>
  <a href="https://zenodo.org/communities/skopion-intelligence/"><img src="https://img.shields.io/badge/CERN_Zenodo_Community-SKOPION_Intelligence-024b80" alt="CERN Zenodo Community" /></a>
  <a href="https://orcid.org/0009-0002-1713-9490"><img src="https://img.shields.io/badge/ORCID-0009--0002--1713--9490-A6CE39" alt="ORCID" /></a>
  <a href="https://skopion.de/en/research-innovation/power-scada-resilience"><img src="https://img.shields.io/badge/EU_PIC-861665939-003399" alt="EU PIC 861665939" /></a>
  <a href="https://transparency-register.europa.eu/apply-or-update/organisation-detail_en?id=6754991107431-09"><img src="https://img.shields.io/badge/EU_Transparency_Register-6754991107431--09-003399" alt="EU Transparency Register" /></a>
</p>

- **Version:** `0.5.1` (public benchmark & formal-verification evidence release)
- **Owner:** SKOPION Intelligence (Mönchengladbach, Germany; EU PIC `861665939` participant registration)
- **Principal Investigator:** Bartosz Joachimiak (`ORCID: 0009-0002-1713-9490`)
- **Maturity:** Self-assessed **TRL 3** research prototype (synthetic IEEE / PEGASE offline benchmarks)
- **Web Brief:** https://skopion.de/en/research-innovation/power-scada-resilience
- **Benchmark Repository:** https://github.com/SKOPION-Intelligence/skopion-grid-scada-benchmarks
- **CERN / Zenodo Open-Science Evidence Archive (`Dataset`):** https://doi.org/10.5281/zenodo.25384642
- **Partner Brief:** [HORIZON_SSRI_01_PARTNER_BRIEF.md](docs/HORIZON_SSRI_01_PARTNER_BRIEF.md)

This archive publishes the complete deterministic verification outputs, disjoint network split hashes, raw per-scenario CSV traces (`5,040` runs across `7` benchmark stages), and a standalone Python standard-library audit verifier (`scripts/verify_evidence_pack.py`) for `skopion-grid-scada` `v0.5.1`.

---

## Conceptual Architecture (`v0.5.1`)

`skopion-grid-scada` evaluates remedial grid control actions when electrical transmission contingencies coincide with partial SCADA observability loss and remote-actuation lockouts:

1. **Coupled AC QSS Power-SCADA Simulation Model:** Simulates multi-step Quasi-Steady-State (QSS) AC Newton-Raphson power flow (`pandapower`, `enforce_q_lims=True`, distributed slack) coupled with substation auxiliary power, regional SCADA router UPS discharge, RTU telemetry staleness ages, and actuation lockouts, plus deterministic secondary thermal trips and Under-Voltage Load Shedding (UVLS) protection timers.
2. **Three-Stage Fail-Closed Verification Gate (`V0` / `V2` / `V1`):**
   - **V0 (SCADA Executability Gate):** Rejects remedial actions targeting offline routers, locked RTUs, or de-energized grid elements.
   - **V2 (Formal Z3 SMT Interval Gate):** Verifies linearized thermal and injection bounds over the declared telemetry-staleness box `U_t` (`z3-solver`), accelerated in `v0.5.1` with sparse-angle DC-OPF and sparse-LU PTDF pre-pruning.
   - **V1 (AC QSS Validation Gate):** Confirms post-action AC Newton-Raphson convergence, thermal margins, and bus voltage limits at nominal and high-load points.
3. **Hard Wall-Clock Deadline Controller:** Enforces `compute_budget_s` over preparation, candidate generation, and independent verification; any timeout or rejected proposal fails closed to local protection (`B0_default`), preventing late executions and unverified switching actions.

---

## Verified Benchmark Results (`v0.5.1`, Single-Thread CPU)

All benchmark runs were executed under single-thread BLAS/OpenMP locks (`OMP=1`, `MKL=1`, `OPENBLAS=1`) over strictly disjoint topology splits (`benchmarks/splits.json`).

### Stage A — Unseen Validation Split (`case118` + `case300`, `N=40` Paired Scenarios, `2.0 s` Budget)

| Policy | Mean DNS [MW] | P95 DNS [MW] | Approved | Fallback/Timeout | Sec Trips | Verifier UNK / Violations | Mean Loop [s] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `B0_default` | 66.060 | 194.357 | 0/40 | 0 / 0 | 136 | 0 / 0 | 0.000 |
| `B1_sensitivity` | 63.215 | 194.357 | 17/40 | 23 / 0 | 83 | 0 / 0 | 0.307 |
| `B2_highs_milp` | 61.049 | 238.241 | 32/40 | 5 / 3 | 25 | 0 / 0 | 0.927 |
| `B3_simple_gnn` | 65.987 | 194.357 | 1/40 | 39 / 0 | 128 | 0 / 0 | 0.170 |
| `M1_pure_neural` | 62.039 | 194.357 | 4/40 | 36 / 0 | 125 | 0 / 0 | 0.300 |
| **`M1_coupled_hgnn`** | **38.539** | **132.100** | **31/40** | 8 / 1 | 47 | **0 / 0** | **0.462** |

- **Gate 1 -> Gate 2 Criterion (`2.0 s`):** `M1_coupled_hgnn` achieves **`+36.872%`** mean DNS reduction over Fair `B2_highs_milp`, with paired bootstrap 95% CI **`[+3.1467, +47.8910] MW`** (`ci95_low_mw > 0`, `5-0` wins, `35` ties) -> **`GO_UNLOCK_GATE2`**.

### Stage B — Blind Zero-Shot Test (`case1354pegase`, `N=100` Paired Scenarios, Frozen Weights, Zero Tuning)

Expanded from the initial `N=20` pilot (`20/20` exact scenario manifest continuity at `seed=42`, `60/60` exact `B0_default` parity, `120/120` exact `10.0 s` parity across all policies, and `359/360` identical DNS/trip outcomes with `1` real wall-clock `2.0 s` deadline fallback on `B2_highs_milp` failing closed to `B0`) to **`N=100` unseen paired scenarios** (`1,800` single-thread CPU runs) with zero code or weight modifications:

| Budget | Policy | Mean DNS [MW] | P95 DNS [MW] | Approved | Sec Trips | Mean Loop [s] | Notes |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `0.5 s` | All policies (`B0..M1`) | 831.690 | 1611.246 | 0/100 | 690 | - | 100% fail-closed to `B0_default` within budget (`0` late executions). |
| `2.0 s` | `B0_default` | 831.690 | 1611.246 | 0/100 | 690 | 0.000 | Unmitigated local cascade baseline. |
| `2.0 s` | `B1_sensitivity` | 791.051 | 1611.246 | 4/100 | 670 | 0.712 | `374` Z3 formal-counterexample rejections; `0/100` worse than `B0`. |
| `2.0 s` | `B3_simple_gnn` / `M1_pure_neural` | 831.690 | 1611.246 | 0/100 | 690 | 0.730 / 1.052 | `0/100` approval without coupled MILP polish (`400`/`600` Z3 rejections). |
| `2.0 s` | `B2_highs_milp` | 351.539 | 1177.366 | **84/100** | 191 | 1.296 | **`-57.7%` vs `B0`**, **`-72.3%` trips**, `0/100` worse than `B0`. |
| `2.0 s` | **`M1_coupled_hgnn`** | **342.596** | **1177.366** | 82/100 | **185** | **1.195** | **`-58.8%` vs `B0`**, **`-73.2%` trips**, `0/100` worse than `B0`; statistical tie vs `B2` (`+2.544%`, 95% CI `[-37.94, +56.70] MW`, `13` wins / `24` losses / `63` ties). |
| `10.0 s` | **`B2_highs_milp`** | **281.148** | **744.374** | **95/100** | **80** | 2.717 | **`-66.2%` vs `B0`**, **`-88.4%` trips**, `0/100` worse than `B0`; statistically outperforms zero-shot `M1`. |
| `10.0 s` | `M1_coupled_hgnn` | 348.900 | 1074.555 | 92/100 | 122 | **1.539** | **`-58.0%` vs `B0`**, **`-82.3%` trips**, **`1.77x` faster** than `B2`; vs `B2` `-24.098%` (95% CI `[-113.36, -28.45] MW`, `6` wins / `31` losses / `63` ties; `6/100` approved fallbacks worse than `B0`). |

- **Zero-Shot Scaling Findings (`N=100`, `2,520` total `v0.5.1` runs = `720` validation + `1,800` blind test):**
  - Pure neural policies (`B3_simple_gnn`, `M1_pure_neural`) obtain **`0/100`** verifier approvals across all budgets (`0.5 s / 2.0 s / 10.0 s`), showing deterministic verifier rejection of uncoupled neural proposals.
  - Under the operational **`2.0 s`** budget on 1,354 buses, zero-shot `M1_coupled_hgnn` (`342.596 MW`, `1.195 s`, `0/100` worse than `B0`) and sparse-exact `B2_highs_milp` (`351.539 MW`, `1.296 s`, `0/100` worse than `B0`) statistically tie; under relaxed **`10.0 s`**, full sparse `B2_highs_milp` (`281.148 MW`, `95/100`, `0/100` worse than `B0`) statistically outperforms zero-shot `M1` trained only on `case30/39/57`.
  - **Safety & Determinism Invariants (`2,520` total `v0.5.1` runs + earlier `N=20` pilot):** **`0` `VERIFIER_UNKNOWN`**, **`0` late decision executions**, **`0` verified post-action violations**, and **`0` numerical-unknown reference AC steps**.

---

## Independent Audit Verification (Pure Python Stdlib `>= 3.10`)

Re-verify `RELEASE_MANIFEST_SHA256.txt`, disjoint `benchmarks/splits.json`, all `7` benchmark stages (`5,040` CSV rows), `20/20` scenario manifest & `60/60` `B0_default` & `120/120` `10.0 s` parity (`359/360` DNS outcome match + `1` fail-closed `2.0 s` wall-clock boundary fallback), and `0`-violation invariants with zero external dependencies:

```bash
python3 scripts/verify_evidence_pack.py
```

---

## Proprietary Engine & Controlled Partner Access Disclosure

- **What Is Published Here:** Verification summaries, raw anonymized scenario CSV traces (`v0.3.0` to `v0.5.1`), progression tables (`benchmarks/public_results/`), disjoint topology hashes (`benchmarks/splits.json`), `RELEASE_MANIFEST_SHA256.txt`, and the standalone read-only audit script (`scripts/verify_evidence_pack.py`).
- **What Remains Proprietary (`0` Engine Code & `0` Weights Released):** Zero core `skopion-grid-scada` engine source files, zero test harnesses, zero container build recipes, and zero trained Gate 1 `.pt` checkpoints are included in this repository or Zenodo archive. The simulation/verification engine, air-gapped offline TSO demonstrator container, and trained model checkpoints remain proprietary Background IP of **SKOPION Intelligence**, available to qualified utility, TSO/DSO, and European consortium partners under NDA for pilot evaluations (`O-CEI` / `HORIZON-CL3-2027-01-SSRI-01`).

---

## Scope & Non-Claims

- **Modeling Envelope:** Steady-state and Quasi-Steady-State (QSS) AC Newton-Raphson power flow with bounded telemetry-staleness SMT verification; does **not** perform EMT electromagnetic transient stability simulation or full nonlinear AC global optimality proofs across all points of `U_t`.
- **Synthetic Networks Only:** Validation and test results use public synthetic IEEE cases (`BSD-3-Clause`) and European FP7 PEGASE `case1354pegase` (`CC BY 4.0`). Zero customer or live operational TSO grid data is included.

---

## Licensing, Security & Citation

- **Evidence & Documentation:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (`Copyright 2026 SKOPION Intelligence`); see [LICENSE](LICENSE) and [DATA_LICENSES.md](DATA_LICENSES.md).
- **Standalone Verification Script (`scripts/verify_evidence_pack.py`):** `Apache-2.0` (`SPDX-License-Identifier: Apache-2.0`).
- **Core Engine & Weights (Unreleased):** All Rights Reserved — Proprietary Background IP of SKOPION Intelligence.
- **Security Policy:** See [SECURITY.md](SECURITY.md).
- **Citation:** See [CITATION.cff](CITATION.cff).

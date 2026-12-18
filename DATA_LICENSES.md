# DATA LICENSES & IP BOUNDARIES

This public evidence pack strictly separates open benchmark evidence, standalone verification tooling, proprietary Background IP, and third-party network dataset attribution.

## 1. Archive & IP Boundaries
| Artifact Group | License / Status | Scope |
| --- | --- | --- |
| Benchmark reports, CSV traces, split hashes, partner brief (`benchmarks/**`, `docs/**`, `README.md`) | `CC BY 4.0` | Public verification evidence produced by SKOPION Intelligence |
| `scripts/verify_evidence_pack.py` | `Apache-2.0` | Standalone Python stdlib read-only audit script |
| Core `skopion-grid-scada` engine, offline demonstrator container, trained Gate 1 `.pt` checkpoints | **Proprietary Background IP (Unreleased)** | All Rights Reserved to SKOPION Intelligence; NDA partner access only |

## 2. Solver & Library Toolchain Recorded in Evidence Runs
The archived deterministic evidence was executed offline on single-thread CPU (`OMP=1`, `MKL=1`, `OPENBLAS=1`) with the following upstream open-source dependencies (recorded for provenance; not redistributed in this archive):

| Package | Version | Upstream License | Role |
| --- | --- | --- | --- |
| `pandapower` | `3.5.6` | `BSD-3-Clause` | Steady-state / QSS AC power flow solver and case loaders |
| `highspy` | `1.16.0` | `MIT` | HiGHS MILP/LP C++ Python bindings with `setSolution` warm-start |
| `z3-solver` | `4.15.4.0` | `MIT` | Independent bounded formal verification (`SMT-LIB` / LRA) |
| `scipy` / `numpy` / `networkx` | locked runtime | `BSD-3-Clause` | Linear algebra, sparse PTDF/LODF calculations, islanding |

## 3. Benchmark Network Data Attribution

### `case1354pegase` (Frozen Test Split Only)
- **License:** **Creative Commons Attribution 4.0 International (`CC BY 4.0`)** — https://creativecommons.org/licenses/by/4.0/
- **Origin:** European FP7 **PEGASE** (*Pan European Grid Advanced Simulation and State Estimation*), distributed via MATPOWER and `pandapower.networks.case1354pegase()`.
- **Original Authors / Citation:**
  - C. Josz, S. Fliscounakis, J. Maeght, P. Panciatici, *"AC Power Flow Data in MATPOWER and QCQP Format: iTesla, RTE Snapshots, and PEGASE"*, arXiv:1603.01533, 2016.
  - S. Fliscounakis, P. Panciatici, F. Capitanescu, L. Wehenkel, *"Contingency ranking with respect to overloads in very large power systems taking into account uncertainty, preventive and corrective actions"*, IEEE Trans. Power Systems, 28(4):4909–4917, 2013.
- **Scope Notice:** `case1354pegase` is a synthetic/fictionalized 1,354-bus European 380/220 kV benchmark topology and does **not** represent live operational TSO grid data.

### Standard IEEE Test Cases (`case30`, `case39`, `case57`, `case118`, `case300`)
- Synthetic IEEE/MATPOWER validation topologies (`BSD-3-Clause` distribution via `pandapower.networks`), not live customer networks.

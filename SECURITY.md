# Security Policy

## Repository Scope

| Artifact | Version | Status |
| --- | --- | --- |
| `skopion-grid-scada-benchmarks` | `0.5.1` | Supported public benchmark & verification evidence pack |
| Core engine & Gate 1 `.pt` weights | Proprietary | Excluded from public repositories (NDA partner access only) |

## Operational Notice (`TRL 3` Evidence Archive)

This public archive contains static benchmark results (`CSV`/`JSON`), disjoint topology hashes (`benchmarks/splits.json`), documentation, and the standalone standard-library audit verifier (`scripts/verify_evidence_pack.py`). It ships zero core engine source code, zero live SCADA/RTU adapters, zero trained model weights, and zero operational utility grid data.

## Reporting an Audit Discrepancy or Security Concern

If you discover a checksum discrepancy, statistical inconsistency, verification bug in `scripts/verify_evidence_pack.py`, or any sensitive metadata concern, please report it privately to **SKOPION Intelligence (Mönchengladbach, Germany)**:

- **Contact:** `kontakt@skopion.de`
- **Target Initial Response:** Within `72` hours on business days.
- **Please Include:** File path / SHA-256 reference, Python version, and exact `scripts/verify_evidence_pack.py` output.

# SPDX-License-Identifier: Apache-2.0
"""Standalone read-only audit verifier for the SKOPION Power-SCADA Resilience public evidence pack.

This script uses Python's standard library only to independently verify manifest integrity,
disjoint topology splits, CSV-to-JSON metric reconciliation across all published benchmark stages,
20/20 to N=100 prefix continuity, and fail-closed safety invariants.

The proprietary `skopion-grid-scada` core engine source code, offline demonstrator container, and
trained Gate 1 `.pt` checkpoints are excluded from the public evidence archive.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

_STAGE_SPECS: tuple[tuple[str, str, str], ...] = (
    ("v0.3.0_gate1_val", "gate1_report.json", "val_runs.csv"),
    ("v0.4.0_gate2_pegase", "gate2_report.json", "test_runs.csv"),
    ("v0.5.0_gate3_val", "gate1_report.json", "val_runs.csv"),
    ("v0.5.0_gate3_pegase", "gate2_report.json", "test_runs.csv"),
    ("v0.5.1_gate3_val", "gate1_report.json", "val_runs.csv"),
    ("v0.5.1_gate3_pegase", "gate2_report.json", "test_runs.csv"),
    ("v0.5.1_gate3_pegase_n100", "gate2_report.json", "test_runs.csv"),
)

_PROGRESSION_STAGE_MAP: dict[tuple[str, str], str] = {
    ("v0.3.0", "val_case118_case300"): "v0.3.0_gate1_val",
    ("v0.4.0", "frozen_test_case1354pegase"): "v0.4.0_gate2_pegase",
    ("v0.5.0", "val_case118_case300"): "v0.5.0_gate3_val",
    ("v0.5.0", "frozen_test_case1354pegase"): "v0.5.0_gate3_pegase",
    ("v0.5.1", "val_case118_case300"): "v0.5.1_gate3_val",
    ("v0.5.1", "frozen_test_case1354pegase"): "v0.5.1_gate3_pegase",
    ("v0.5.1-N100", "frozen_test_case1354pegase"): "v0.5.1_gate3_pegase_n100",
}

_EXPECTED_SPLITS: dict[str, set[str]] = {
    "train": {"case30", "case39", "case57"},
    "val": {"case118", "case300"},
    "frozen_test": {"case1354pegase"},
}


class EvidenceVerificationError(AssertionError):
    """Raised when any evidence archive integrity or statistical check fails."""


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest().lower()


def _verify_manifest(root: Path) -> int:
    manifest_path = root / "RELEASE_MANIFEST_SHA256.txt"
    if not manifest_path.is_file():
        raise EvidenceVerificationError(f"Missing manifest file: {manifest_path}")

    manifest_entries: dict[str, str] = {}
    for line_no, raw_line in enumerate(manifest_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or not _SHA256_RE.fullmatch(parts[0]):
            raise EvidenceVerificationError(f"Malformed manifest line {line_no}: {raw_line!r}")
        expected_hash, rel_posix = parts
        target = root / rel_posix
        if not target.is_file():
            raise EvidenceVerificationError(f"Manifest entry missing on disk: {rel_posix}")
        actual_hash = _sha256_file(target)
        if actual_hash != expected_hash:
            raise EvidenceVerificationError(
                f"SHA-256 mismatch for '{rel_posix}': expected {expected_hash}, got {actual_hash}"
            )
        manifest_entries[rel_posix] = expected_hash

    benchmarks_dir = root / "benchmarks"
    if not benchmarks_dir.is_dir():
        raise EvidenceVerificationError(f"Missing benchmarks directory: {benchmarks_dir}")
    for disk_file in sorted(benchmarks_dir.rglob("*")):
        if not disk_file.is_file():
            continue
        rel_posix = disk_file.relative_to(root).as_posix()
        if rel_posix not in manifest_entries:
            raise EvidenceVerificationError(f"Benchmark artifact omitted from manifest: {rel_posix}")

    return len(manifest_entries)


def _verify_splits(root: Path) -> None:
    splits_path = root / "benchmarks" / "splits.json"
    if not splits_path.is_file():
        raise EvidenceVerificationError(f"Missing splits file: {splits_path}")
    payload = json.loads(splits_path.read_text(encoding="utf-8"))
    splits = payload.get("splits")
    if not isinstance(splits, dict):
        raise EvidenceVerificationError("Invalid splits.json structure: missing 'splits' mapping")

    seen_cases: set[str] = set()
    seen_hashes: set[str] = set()
    for split_name, expected_cases in _EXPECTED_SPLITS.items():
        entries = splits.get(split_name)
        if not isinstance(entries, list):
            raise EvidenceVerificationError(f"Missing split group '{split_name}' in splits.json")
        actual_cases: set[str] = set()
        for entry in entries:
            case_name = entry.get("case_name")
            sha = entry.get("sha256")
            if not isinstance(case_name, str) or not isinstance(sha, str) or not _SHA256_RE.fullmatch(sha):
                raise EvidenceVerificationError(f"Invalid split entry under '{split_name}': {entry!r}")
            actual_cases.add(case_name)
            if sha in seen_hashes:
                raise EvidenceVerificationError(f"Duplicate topology SHA-256 across splits: {sha}")
            seen_hashes.add(sha)
        if actual_cases != expected_cases:
            raise EvidenceVerificationError(
                f"Split '{split_name}' cases mismatch: expected {sorted(expected_cases)}, got {sorted(actual_cases)}"
            )
        overlap = seen_cases & actual_cases
        if overlap:
            raise EvidenceVerificationError(f"Split overlap detected for cases: {sorted(overlap)}")
        seen_cases.update(actual_cases)


def _load_csv_rows(csv_path: Path) -> list[dict[str, str]]:
    if not csv_path.is_file():
        raise EvidenceVerificationError(f"Missing benchmark CSV: {csv_path}")
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _verify_stage(stage_dir: Path, report_name: str, csv_name: str) -> tuple[dict[str, Any], int]:
    report_path = stage_dir / report_name
    if not report_path.is_file():
        raise EvidenceVerificationError(f"Missing stage report JSON: {report_path}")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    summary_overall = report.get("summary_overall")
    if not isinstance(summary_overall, dict) or not summary_overall:
        raise EvidenceVerificationError(f"Missing 'summary_overall' in {report_path}")

    rows = _load_csv_rows(stage_dir / csv_name)
    grouped: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in rows:
        budget_key = f"{float(row['compute_budget_s']):.1f}s"
        policy_name = row["policy_name"]
        grouped.setdefault((budget_key, policy_name), []).append(row)

        if row.get("last_verifier_verdict") == "VERIFIER_UNKNOWN":
            raise EvidenceVerificationError(f"VERIFIER_UNKNOWN row in {stage_dir.name}: {row['scenario_id']}")
        if row["late_decision_executed"] != "False":
            raise EvidenceVerificationError(f"Late execution detected in {stage_dir.name}: {row['scenario_id']}")
        if row["verified_post_action_violation"] != "False":
            raise EvidenceVerificationError(f"Post-action violation in {stage_dir.name}: {row['scenario_id']}")
        if int(row["numerical_unknown_steps"]) != 0:
            raise EvidenceVerificationError(f"Numerical unknown steps in {stage_dir.name}: {row['scenario_id']}")

    expected_pairs = {
        (budget_key, policy_name)
        for budget_key, policies in summary_overall.items()
        for policy_name in policies
    }
    if set(grouped) != expected_pairs:
        raise EvidenceVerificationError(
            f"CSV/JSON (budget, policy) key mismatch in {stage_dir.name}: "
            f"extra={sorted(set(grouped) - expected_pairs)}, missing={sorted(expected_pairs - set(grouped))}"
        )

    for (budget_key, policy_name), group_rows in grouped.items():
        stats = summary_overall[budget_key][policy_name]
        row_count = len(group_rows)
        if row_count != int(stats["n"]):
            raise EvidenceVerificationError(
                f"{stage_dir.name} ({budget_key}, {policy_name}) count mismatch: CSV={row_count}, JSON={stats['n']}"
            )
        mean_dns = sum(float(r["final_dns_mw"]) for r in group_rows) / row_count
        if abs(mean_dns - float(stats["mean_dns_mw"])) > 1e-3:
            raise EvidenceVerificationError(
                f"{stage_dir.name} ({budget_key}, {policy_name}) mean_dns_mw mismatch: "
                f"CSV={mean_dns:.6f}, JSON={stats['mean_dns_mw']}"
            )
        approved_count = sum(1 for r in group_rows if r["decision_status"] == "APPROVED")
        if approved_count != int(stats["approved_count"]):
            raise EvidenceVerificationError(
                f"{stage_dir.name} ({budget_key}, {policy_name}) approved_count mismatch: "
                f"CSV={approved_count}, JSON={stats['approved_count']}"
            )
        trips_total = sum(int(r["tripped_lines_count"]) for r in group_rows)
        if trips_total != int(stats["secondary_tripped_lines_total"]):
            raise EvidenceVerificationError(
                f"{stage_dir.name} ({budget_key}, {policy_name}) trips mismatch: "
                f"CSV={trips_total}, JSON={stats['secondary_tripped_lines_total']}"
            )

        for zero_field in (
            "verifier_unknown_count",
            "late_decision_executed_count",
            "verified_post_action_violations",
            "numerical_unknown_total_steps",
        ):
            if int(stats[zero_field]) != 0:
                raise EvidenceVerificationError(
                    f"Non-zero safety invariant '{zero_field}' in {stage_dir.name} ({budget_key}, {policy_name}): "
                    f"{stats[zero_field]}"
                )

    return report, len(rows)


def _outcomes_match(row_a: dict[str, str], row_b: dict[str, str]) -> bool:
    return (
        abs(float(row_a["final_dns_mw"]) - float(row_b["final_dns_mw"])) <= 1e-6
        and int(row_a["tripped_lines_count"]) == int(row_b["tripped_lines_count"])
        and abs(float(row_a["total_uvls_shed_mw"]) - float(row_b["total_uvls_shed_mw"])) <= 1e-6
    )


def _verify_prefix_continuity(results_dir: Path) -> dict[str, int]:
    n20_dir = results_dir / "v0.5.1_gate3_pegase"
    n100_dir = results_dir / "v0.5.1_gate3_pegase_n100"

    m20 = json.loads((n20_dir / "test_manifest.json").read_text(encoding="utf-8"))
    m100 = json.loads((n100_dir / "test_manifest.json").read_text(encoding="utf-8"))
    if len(m20) != 20 or len(m100) != 100 or m20 != m100[:20]:
        raise EvidenceVerificationError("Prefix continuity mismatch between N=20 and N=100 test_manifest.json")

    rows20 = _load_csv_rows(n20_dir / "test_runs.csv")
    rows100 = _load_csv_rows(n100_dir / "test_runs.csv")
    index100: dict[tuple[str, str, str], dict[str, str]] = {
        (r["scenario_id"], f"{float(r['compute_budget_s']):.1f}s", r["policy_name"]): r for r in rows100
    }
    b0_ref: dict[tuple[str, str], dict[str, str]] = {
        (r["scenario_id"], f"{float(r['compute_budget_s']):.1f}s"): r
        for r in rows100
        if r["policy_name"] == "B0_default"
    }

    b0_exact = 0
    exact_10s = 0
    outcome_dns_matched = 0
    wallclock_dns_flips = 0
    total_shared = 0

    for r20 in rows20:
        budget_key = f"{float(r20['compute_budget_s']):.1f}s"
        key = (r20["scenario_id"], budget_key, r20["policy_name"])
        r100 = index100.get(key)
        if r100 is None:
            raise EvidenceVerificationError(f"Missing N=20 row in N=100 CSV: {key}")
        total_shared += 1

        if r20["policy_name"] == "B0_default":
            if r20["decision_status"] != r100["decision_status"] or not _outcomes_match(r20, r100):
                raise EvidenceVerificationError(f"B0_default physics mismatch between N=20 and N=100 for {key}")
            b0_exact += 1

        if budget_key == "10.0s":
            if r20["decision_status"] != r100["decision_status"] or not _outcomes_match(r20, r100):
                raise EvidenceVerificationError(f"10.0s parity mismatch between N=20 and N=100 for {key}")
            exact_10s += 1
        else:
            if r20["decision_status"] != r100["decision_status"] or not _outcomes_match(r20, r100):
                if "DEADLINE_EXCEEDED" not in {r20["decision_status"], r100["decision_status"]}:
                    raise EvidenceVerificationError(f"Non-deadline divergence between N=20 and N=100 for {key}")
                b0_row = b0_ref[(r20["scenario_id"], budget_key)]
                for side_label, side_row in (("N20", r20), ("N100", r100)):
                    if side_row["decision_status"] != "APPROVED" and not _outcomes_match(side_row, b0_row):
                        raise EvidenceVerificationError(
                            f"Fail-closed fallback mismatch vs B0_default on {side_label} for {key}"
                        )

        if _outcomes_match(r20, r100):
            outcome_dns_matched += 1
        else:
            wallclock_dns_flips += 1

    if total_shared != 360 or b0_exact != 60 or exact_10s != 120:
        raise EvidenceVerificationError(
            f"Unexpected prefix slice counts: total={total_shared}, b0={b0_exact}, exact_10s={exact_10s}"
        )

    return {
        "prefix_manifest_scenarios_matched": 20,
        "prefix_b0_rows_exact": b0_exact,
        "prefix_10s_rows_exact": exact_10s,
        "prefix_360_outcome_dns_matched": outcome_dns_matched,
        "prefix_360_wallclock_dns_flips": wallclock_dns_flips,
    }


def _verify_progression(results_dir: Path, reports: dict[str, dict[str, Any]]) -> int:
    prog_path = results_dir / "version_progression_v0.3_to_v0.5.1.json"
    if not prog_path.is_file():
        raise EvidenceVerificationError(f"Missing progression JSON: {prog_path}")
    prog = json.loads(prog_path.read_text(encoding="utf-8"))
    rows = prog.get("rows")
    if not isinstance(rows, list) or len(rows) != 11:
        raise EvidenceVerificationError(f"Expected 11 progression rows, got {len(rows) if isinstance(rows, list) else None}")

    for row in rows:
        slug = _PROGRESSION_STAGE_MAP.get((row["engine_version"], row["split"]))
        if slug is None or slug not in reports:
            raise EvidenceVerificationError(f"Unknown progression stage key: {row['engine_version']} / {row['split']}")
        budget_overall = reports[slug]["summary_overall"][row["budget"]]
        b0 = budget_overall["B0_default"]
        b2 = budget_overall["B2_highs_milp"]
        m1 = budget_overall["M1_coupled_hgnn"]
        if int(row["n_scenarios"]) != int(m1["n"]):
            raise EvidenceVerificationError(f"Progression n_scenarios mismatch on {slug} {row['budget']}")
        if abs(float(row["b0_mean_dns_mw"]) - float(b0["mean_dns_mw"])) > 1e-6:
            raise EvidenceVerificationError(f"Progression b0_mean_dns_mw mismatch on {slug} {row['budget']}")
        if abs(float(row["b2_mean_dns_mw"]) - float(b2["mean_dns_mw"])) > 1e-6:
            raise EvidenceVerificationError(f"Progression b2_mean_dns_mw mismatch on {slug} {row['budget']}")
        if abs(float(row["m1_mean_dns_mw"]) - float(m1["mean_dns_mw"])) > 1e-6:
            raise EvidenceVerificationError(f"Progression m1_mean_dns_mw mismatch on {slug} {row['budget']}")
        for invariant_key in ("safety_violations", "late_executions", "verifier_unknowns"):
            if int(row[invariant_key]) != 0:
                raise EvidenceVerificationError(f"Progression invariant {invariant_key} != 0 on {slug} {row['budget']}")
    return len(rows)


def verify_evidence_pack(root: str | Path) -> dict[str, Any]:
    """Run all read-only audit checks against an unpacked public evidence directory."""
    root_path = Path(root).resolve()
    manifest_files_verified = _verify_manifest(root_path)
    _verify_splits(root_path)

    results_dir = root_path / "benchmarks" / "public_results"
    reports: dict[str, dict[str, Any]] = {}
    total_csv_rows = 0
    for slug, report_name, csv_name in _STAGE_SPECS:
        report, row_count = _verify_stage(results_dir / slug, report_name, csv_name)
        reports[slug] = report
        total_csv_rows += row_count

    prefix_summary = _verify_prefix_continuity(results_dir)
    progression_rows = _verify_progression(results_dir, reports)

    return {
        "status": "PASS",
        "root": str(root_path),
        "manifest_files_verified": manifest_files_verified,
        "stages_verified": len(reports),
        "progression_rows_verified": progression_rows,
        "total_csv_rows_verified": total_csv_rows,
        **prefix_summary,
        "safety_violations": 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify manifest integrity, CSV/JSON metrics, and safety invariants of the public evidence pack."
    )
    parser.add_argument(
        "--root",
        default=None,
        help="Root directory of the public evidence pack (defaults to repository/archive root).",
    )
    args = parser.parse_args(argv)
    root_dir = Path(args.root).resolve() if args.root is not None else Path(__file__).resolve().parent.parent
    try:
        summary = verify_evidence_pack(root_dir)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, indent=2), file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

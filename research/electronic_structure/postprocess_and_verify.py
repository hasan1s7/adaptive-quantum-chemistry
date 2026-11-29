"""Document reporting corrections and audit executed results without new chemistry.

The primary and numerical-retry runners/protocols are immutable inputs. This
postprocessor changes descriptive metadata only and adds cumulative accounting,
a flat CSV, and checks derived from the retained raw outputs.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n")


def main():
    primary = read(ROOT / "results/electronic_structure_results.json")
    target = ROOT / "results_resolved"
    result_file = target / "electronic_structure_results.json"
    history = ROOT / "metadata_history"
    history.mkdir(exist_ok=True)
    original_derived = history / "resolved_before_metadata_correction.json.gz"
    if not original_derived.exists():
        original_derived.write_bytes(gzip.compress(result_file.read_bytes(), mtime=0))
    before_raw = gzip.decompress(original_derived.read_bytes())
    result = json.loads(before_raw)
    protected_keys = ["protocol", "geometries", "records", "curves", "envelope_summary", "grid_checks", "uks_sensitivity", "numerical_retries", "verification"]
    protected = {k: json.dumps(result[k], sort_keys=True) for k in protected_keys}
    protocol = read(ROOT / "protocol.json")
    amendment = read(ROOT / "retry_protocol.json")
    assert digest(ROOT / "run_electronic_structure.py") == protocol["code_sha256"]
    assert digest(ROOT / "retry_numerical.py") == amendment["retry_source_sha256"]
    assert digest(ROOT / "protocol.json") == result["metadata"]["protocol_sha256"]
    assert digest(ROOT / "retry_protocol.json") == result["metadata"]["numerical_amendment"]["protocol_sha256"]
    assert digest(ROOT / "results/electronic_structure_results.json") == result["metadata"]["numerical_amendment"]["original_primary_results_sha256"]

    originals = primary["records"]
    selected = result["records"]
    retries = result["numerical_retries"]
    orig_index = {(r["geometry_id"], r["method"]): r for r in originals}
    selected_index = {(r["geometry_id"], r["method"]): r for r in selected}
    fci = [r for r in selected if r["method"] == "FCI"]
    failed_fci = [r for r in originals if r["method"] == "FCI" and not r["converged"]]
    retry_fci = [r for case in retries for r in case["retry_attempts"]]
    method_times = {m: sum(r["wall_seconds"] for r in originals if r["method"] == m) for m in ("RHF", "PBE", "PBE0", "B3LYP", "FCI")}
    orig_diag = sum(r.get("diagnostics_seconds", 0) for r in originals)
    retry_rhf = sum(r["fresh_rhf_dependency"]["wall_seconds"] for r in retries)
    retry_compute = sum(r["wall_seconds"] for r in retry_fci)
    retry_diag = sum(r["diagnostics_seconds"] for r in retry_fci)
    retry_work = retry_rhf + retry_compute + retry_diag
    original_work = sum(method_times.values()) + orig_diag
    grid_work = sum(r["wall_seconds"] for r in result["grid_checks"])
    uks_work = sum(r["wall_seconds"] for r in result["uks_sensitivity"])
    primary_wall = read(ROOT / "results/run_completion.json")["wall_seconds"]
    retry_wall = read(ROOT / "retry_results/completion.json")["wall_seconds"]
    scf_attempts = [a for r in originals if r["method"] != "FCI" for a in r["attempts"]]
    accounting = {
        "units": "wall-clock seconds on this host; two CPU threads",
        "interpretation": "Cumulative executed work, including unsuccessful originals. Per-record workflow sums are nested within whole-run wall time; do not add the sums to the run totals.",
        "primary_run_wall_seconds": primary_wall,
        "retry_run_wall_seconds": retry_wall,
        "total_measured_run_wall_seconds": primary_wall + retry_wall,
        "primary_original_method_workflow_seconds": method_times,
        "primary_original_fci_diagnostics_seconds": orig_diag,
        "primary_original_all_method_work_plus_fci_diagnostics_seconds": original_work,
        "retry_fresh_rhf_workflow_seconds": retry_rhf,
        "retry_fci_transform_and_kernel_seconds": retry_compute,
        "retry_fci_diagnostics_seconds": retry_diag,
        "total_retry_recorded_work_seconds": retry_work,
        "primary_and_retry_all_method_work_seconds": original_work + retry_work,
        "primary_and_retry_reference_rhf_fci_work_seconds": method_times["RHF"] + method_times["FCI"] + orig_diag + retry_work,
        "grid5_sensitivity_workflow_seconds": grid_work,
        "uks_sensitivity_workflow_seconds_including_fresh_rhf": uks_work,
        "all_recorded_workflows_including_sensitivities_seconds": original_work + retry_work + grid_work + uks_work,
        "primary_run_unallocated_overhead_seconds": primary_wall - original_work - grid_work - uks_work,
        "retry_run_unallocated_overhead_seconds": retry_wall - retry_work,
        "counts": {
            "geometry_basis_cases": len(result["geometries"]),
            "original_primary_method_records": len(originals),
            "primary_scf_attempts_including_failed_attempts_and_stability_following": len(scf_attempts),
            "primary_scf_failed_attempts": sum(not a["converged"] for a in scf_attempts),
            "original_fci_nonconverged_records": len(failed_fci),
            "grid5_method_records": len(result["grid_checks"]),
            "grid5_scf_attempts": sum(len(r["attempts"]) for r in result["grid_checks"]),
            "uks_method_records": len(result["uks_sensitivity"]),
            "uks_fresh_rhf_dependencies": len(result["uks_sensitivity"]),
            "retry_fci_attempts": len(retry_fci),
            "retry_fresh_rhf_dependencies": len(retries),
            "retry_rhf_scf_attempts": sum(len(r["fresh_rhf_dependency"]["attempts"]) for r in retries),
        },
        "timing_definitions": {
            "SCF_wall_seconds": "Includes all recorded initial guesses, permitted recovery attempts and stability checks for that workflow.",
            "FCI_wall_seconds": "Orbital transformation plus FCI kernel and small intervening overhead; excludes separate diagnostics and upstream RHF.",
            "FCI_diagnostics_seconds": "Spin, one-particle occupations, CI norm and explicit Hamiltonian-residual diagnostics.",
            "UKS_wall_seconds": "Includes the fresh single-start RHF used for initial orbitals, UKS solve, and spin calculation; these components were not separately timed.",
            "selected_timing_summary": "Successful selected records only. It substitutes successful retries and is not cumulative execution cost. FCI diagnostic time is outside its total_wall_seconds.",
            "unallocated_overhead": "Geometry and object setup, integral export, JSON/checkpoint writing, derivation, logging, and remaining unseparated code time.",
        },
        "excluded_from_run_totals": "Package installation, prior development feasibility runs, independent dense verification, browser work, and this postprocessing step.",
    }
    save(target / "execution_accounting.json", accounting)

    independent_dir = ROOT / "independent_verification"
    independent_dir.mkdir(exist_ok=True)
    review_dir = ROOT.parent / "serious_review"
    for name in ("independent_dense_ed.py", "independent_quantum_verification.json"):
        if (review_dir / name).exists():
            shutil.copyfile(review_dir / name, independent_dir / name)
    independent = read(independent_dir / "independent_quantum_verification.json")
    for fixture in independent["fixtures"]:
        path = ROOT / "results/integral_exports" / Path(fixture["fixture"]).name
        assert digest(path) == fixture["fixture_sha256"]
    checks = {
        "frozen_primary_source_hash_unchanged": True,
        "frozen_retry_source_hash_unchanged": True,
        "original_raw_results_hash_unchanged": True,
        "all_resolved_method_records_converged": all(r["converged"] for r in selected),
        "all_resolved_fci_residuals_le_1e_9_hartree": all(r["fci_residual_norm"] <= 1e-9 for r in fci),
        "all_resolved_fci_abs_spin_square_le_1e_6": all(abs(r["spin_square"]) <= 1e-6 for r in fci),
        "all_resolved_fci_no_higher_than_same_basis_rhf": all(r["energy_hartree"] <= selected_index[(r["geometry_id"], "RHF")]["energy_hartree"] + 1e-9 for r in fci),
        "all_resolved_fci_natural_occupation_sums_match_electrons": all(abs(sum(r["natural_occupations"]) - sum(r["nelec"])) < 1e-9 for r in fci),
        "all_grid5_checks_converged": all(r["converged"] for r in result["grid_checks"]),
        "all_uks_sensitivity_records_converged": all(r["converged"] for r in result["uks_sensitivity"]),
        "all_three_independent_dense_checks_pass": len(independent["fixtures"]) == 3 and all(r["passed"] for r in independent["fixtures"]),
        "all_43_geometry_checks_pass": read(ROOT / "geometry_verification.json")["all_distance_angle_torsion_checks_passed"],
        "four_anchors_excluded_from_envelope_denominators": sum(x["n_nonanchor_complete_points"] for x in result["envelope_summary"]) == len(result["geometries"]) - len(result["curves"]),
    }
    factor = result["metadata"]["units"]["HARTREE_TO_KCAL_MOL"]
    max_relative_mismatch = 0.0
    max_reference_mismatch = 0.0
    for row in selected:
        anchor = selected_index[(row["anchor_geometry_id"], row["method"])]
        ref = selected_index[(row["geometry_id"], "FCI")]
        refanchor = selected_index[(row["anchor_geometry_id"], "FCI")]
        relative = row["energy_hartree"] - anchor["energy_hartree"]
        refrelative = ref["energy_hartree"] - refanchor["energy_hartree"]
        max_relative_mismatch = max(max_relative_mismatch, abs(relative - row["relative_energy_hartree"]), abs((relative - refrelative) * factor - row["relative_error_kcal_mol"]))
        max_reference_mismatch = max(max_reference_mismatch, abs(row["reference_energy_hartree"] - ref["energy_hartree"]))
    checks["all_derived_relative_energies_recompute"] = max_relative_mismatch < 1e-9
    checks["all_reference_links_use_resolved_fci"] = max_reference_mismatch == 0
    assert all(checks.values()), checks
    quality = {
        "checks": checks,
        "all_checks_pass": all(checks.values()),
        "original_failures_remain_failures": len(failed_fci),
        "original_failed_fci_residual_range_hartree": [min(r["fci_residual_norm"] for r in failed_fci), max(r["fci_residual_norm"] for r in failed_fci)],
        "max_resolved_fci_residual_hartree": max(r["fci_residual_norm"] for r in fci),
        "max_resolved_abs_spin_square": max(abs(r["spin_square"]) for r in fci),
        "max_retry_energy_change_hartree": max(abs(r["energy_change_hartree"]) for r in retries),
        "max_grid4_to_grid5_energy_shift_hartree": max(abs(r["grid5_minus_grid4_hartree"]) for r in result["grid_checks"]),
        "max_independent_dense_energy_difference_hartree": max(r["absolute_difference_hartree"] for r in independent["fixtures"]),
        "independent_dense_scope": independent["limits"],
        "independent_dense_report_sha256": digest(independent_dir / "independent_quantum_verification.json"),
        "geometry_report_sha256": digest(ROOT / "geometry_verification.json"),
    }
    save(target / "quality_report.json", quality)

    correction = {
        "kind": "Descriptive metadata correction and cumulative-cost accounting; no new electronic-structure calculation or scientific-value change",
        "source_sha256": digest(Path(__file__)),
        "input_resolved_before_metadata_sha256": hashlib.sha256(before_raw).hexdigest(),
        "changes": [
            "Clarified that primary DFT calculations are restricted, while nine separately labeled UKS sensitivities are unrestricted.",
            "Added full cumulative execution accounting; original failed FCI work and diagnostics are charged.",
            "Preserved the frozen retry amendment's early approximate residual description; exact completed-run failed residual range is 4.462641954325997e-8 through 7.122983810456474e-8 Hartree.",
            "Added selected timing-summary scope, independently checked QA, and a 215-row flat CSV.",
        ],
        "unchanged": "All absolute energies, geometries, methods, convergence flags, relative energies, curves, envelope outcomes, primary/retry protocols and their source files.",
    }
    result["metadata"]["limitations"][2] = "Primary DFT calculations use a restricted closed-shell ansatz. External instabilities are recorded; nine separate UKS sensitivity calculations do not replace the primary restricted curves."
    result["metadata"]["postprocessing_correction"] = correction
    result["metadata"]["timing_summary_scope"] = accounting["timing_definitions"]["selected_timing_summary"]
    result["execution_accounting"] = accounting
    result["quality_report"] = quality
    for row in result["timing_summary"]:
        row["scope"] = accounting["timing_definitions"]["selected_timing_summary"]
    assert all(json.dumps(result[k], sort_keys=True) == protected[k] for k in protected_keys)
    save(result_file, result)
    (target / "electronic-structure.js").write_text("window.ERKIDU_ELECTRONIC_STRUCTURE=" + json.dumps(result, separators=(",", ":"), allow_nan=False) + ";\n")
    save(target / "summary.json", {k: result[k] for k in ("metadata", "envelope_summary", "timing_summary", "verification", "execution_accounting", "quality_report")})
    save(history / "postprocessing_correction.json", correction)

    fields = ["stage", "geometry_id", "panel_id", "system", "basis", "coordinate_name", "coordinate_value", "coordinate_unit", "method", "ansatz", "anchor_geometry_id", "resolution_source", "converged", "original_primary_converged", "energy_hartree", "original_primary_energy_hartree", "reference_energy_hartree", "relative_energy_hartree", "reference_relative_energy_hartree", "relative_error_kcal_mol", "absolute_error_hartree", "internal_stability", "external_stability", "wall_seconds", "solver_seconds", "diagnostics_seconds", "dependency_rhf_wall_seconds", "combined_rhf_fci_wall_seconds", "original_primary_wall_seconds", "original_primary_diagnostics_seconds", "spin_square", "fci_residual_norm", "original_primary_fci_residual_norm"]
    with (target / "method_records.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for r in selected:
            row = {k: r.get(k) for k in fields}
            old = orig_index[(r["geometry_id"], r["method"])]
            row.update(stage="resolved_primary", internal_stability=r["stability"]["internal"], external_stability=r["stability"]["external"], original_primary_converged=old["converged"], original_primary_energy_hartree=old["energy_hartree"], original_primary_wall_seconds=old["wall_seconds"], original_primary_diagnostics_seconds=old.get("diagnostics_seconds"), original_primary_fci_residual_norm=old.get("fci_residual_norm"))
            writer.writerow(row)
    manifest = {}
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or set(path.relative_to(ROOT).parts) & {".venv", "__pycache__"} or path.name in {"deliverable_manifest.json"}:
            continue
        manifest[str(path.relative_to(ROOT))] = {"bytes": path.stat().st_size, "sha256": digest(path)}
    save(ROOT / "deliverable_manifest.json", {"files": manifest, "file_count": len(manifest), "total_bytes": sum(x["bytes"] for x in manifest.values()), "scope": "All study artifacts except installed virtual environment, Python cache and this manifest itself."})
    print(json.dumps({"stable_final_bundle": str(result_file), "bundle_sha256": digest(result_file), "bytes": result_file.stat().st_size, "all_quality_checks_pass": quality["all_checks_pass"], "total_measured_run_wall_seconds": accounting["total_measured_run_wall_seconds"], "recorded_reference_work_seconds": accounting["primary_and_retry_reference_rhf_fci_work_seconds"], "file_count": len(manifest)}, indent=2))


if __name__ == "__main__":
    main()

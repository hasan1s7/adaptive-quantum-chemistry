# Peroxide basis and reference sensitivity

This study asks whether the fixed-geometry peroxide result and its screening consequences survive a change of orbital basis and correlated comparator. It is development evidence on one exposed molecule. The original STO-3G scan is retained unchanged.

## Fixed design

The 13 Cartesian geometries are copied exactly from the original study: H–O–O–H torsion 0° through 180° in 15° steps, O–O 1.45 Å, O–H 0.97 Å, H–O–O 100°. This is a rigid scan, not optimized conformers, an experimental torsional barrier, or a complete-basis calculation.

New calculations use all-electron restricted HF, PBE, PBE0, B3LYP, CCSD and perturbative triples with cc-pVDZ and cc-pVTZ. A new STO-3G CCSD(T) bridge is compared with the archived FCI curve. No frozen core, ECP or density fitting is used. Each method's curve is shifted by its own energy at the same 90° geometry; screening instead uses that method's own sampled minimum. These are different normalizations for different questions.

`protocol.json` and `freeze.json` were sealed before any new quantum outcome. This is a local freeze, not an externally registered protocol. A complete cc-pVTZ 90° case is measured as feasibility, kept separately, and repeated in the primary roster. The TZ roster is then chosen from a fixed 13/7/4-point sequence using elapsed times only. The 4-point branch is diagnostic and does not support the full screening endpoint. Every comparison records its common angle roster.

`analysis_code_seal.json` records the analysis-code freeze after execution began and before the analyst inspected new numerical energies. Its endpoints and policies had already been specified in the earlier scientific protocol. Subsequent corrections, if any, must be recorded as amendments and must not overwrite the frozen evidence.

## Endpoints

- Sampled reference minimum and skew-region-versus-trans energy contrast.
- Relative-energy errors, DFT method spread, and its discrepancy from the same-basis comparator.
- Complete competitive-set retention for tolerances 0.1, 0.5 and 1 kcal/mol.
- Single-functional top-1/top-2 and windows, union of windows, unanimous dominance and retain-all.
- Cross-basis screening against cc-pVTZ CCSD(T), evaluated on a common executed roster.
- Component-sum cost replay with all required model calculations and retained reference workflows charged once. The main run includes feasibility, diagnostics, retries and grid sensitivity separately.

CCSD(T) is nonvariational and approximate. T1/D1 and orbital-stability diagnostics are reported as warnings; passing them is not an accuracy certificate. The STO-3G bridge does not bound the error of CCSD(T) in a larger basis. There are no iid confidence intervals or chemical generalization claims from these correlated scan points.

## Files

- `run_basis_stress.py`: frozen executed runner.
- `protocol.json`, `freeze.json`: physical choices, numerical settings, roster and decision endpoints.
- `results/cases/`: atomic per-case records; original failures and numerical continuation attempts remain visible.
- `results/logs/`: raw PySCF output.
- `results/run_start.json`, `run_completion.json`, `roster_decision.json`: environment, total time and timing-only roster choice.
- `results/raw_results.json`: complete raw bundle, including feasibility and sensitivities.
- `analyze_basis_stress.py`: descriptive analysis and declared screening policies.
- `analysis.json`, `energies.csv`: derived workbench data and flat record export, produced after execution.
- `RESULTS.md`: executed findings, interpretation, numerical checks and limits.
- `verify_results.py`, `verification.json`: source identity, physical record consistency, normalization and endpoint checks; these do not establish chemical accuracy.
- `SHA256SUMS`: recorded study-file checksums, excluding the checksum file itself and Python bytecode caches.
- `review/`: independent referee protocol and primary sources.

`geometry_id` preserves the original coordinate-provenance identifier, which contains the string `sto3g`. The record's `basis` field is authoritative for the new electronic calculation, and `case_id` identifies its phase, actual basis and angle. CCSD(T) orbital-stability flags refer to its underlying RHF determinant; no nuclear stability or force calculation is implied.

## Reproduction

Install the pinned dependencies in an isolated environment. The parent file at `../electronic_structure/results_resolved/electronic_structure_results.json` must have the SHA-256 recorded in the protocol. Use a fresh copy of the research directory and move its supplied `results/` to `results_recorded/` before execution; the runner deliberately refuses to overwrite a prior run.

```bash
python run_basis_stress.py --run
python analyze_basis_stress.py
python verify_results.py
```

Do not rerun `--freeze` over this protocol. A changed design needs a new study identity and a separate freeze. Numerical energies should be compared with appropriate convergence tolerances; wall times depend on the machine and concurrent load. The instrumented run clock starts after Python imports. Installation and import startup were not instrumented and are excluded from experiment timing totals.

Policy costs replay the measured SCF attempts and orbital stability work, plus the required RHF, CCSD and triples components. The case and whole-run ledger also includes molecule construction, file output and diagnostic overhead that is not assigned separately to a policy. Stability analysis can dominate the DFT workflow in this small example; these cost ratios do not establish a general ordering of bare DFT and CCSD(T) energy-evaluation costs.

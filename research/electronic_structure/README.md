# Erkidu: matched-geometry electronic structure

This is an executed local quantum-chemistry study. It compares RHF and three restricted Kohn–Sham density functionals with spin-singlet full configuration interaction (FCI) on exactly the same atomic coordinates and finite orbital basis. It contains no trained interatomic potential, invented DFT label, molecular dynamics run, experimental result, or claim of scientific novelty.

## Scope and reproducibility

The primary manifest contains **43 geometry–basis cases representing 33 distinct nuclear geometries**, with five method records per case:

| Panel | Fixed scan | Basis | Fixed relative-energy anchor |
|---|---|---|---|
| H₂ bond stretch | 0.50, 0.60, 0.74, 0.90, 1.10, 1.30, 1.60, 2.00, 2.50, 3.00 Å | STO-3G | 0.74 Å |
| H₂ basis sensitivity | Same ten distances | cc-pVDZ | 0.74 Å |
| H₄ rectangle | Width 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.6, 1.8, 2.0 Å; height 1.2 Å | STO-3G | Width 0.8 Å |
| H₂O₂ unrelaxed torsion | 0° through 180° in 15° steps; O–O 1.45 Å, O–H 0.97 Å, H–O–O 100° | STO-3G | 90° |

Every molecule is neutral. Primary RHF and DFT use a restricted closed-shell ansatz. FCI targets the spin singlet and explicitly reports its spin expectation and residual norm. Atoms are fixed throughout a case; no geometry optimization occurs.

`protocol.json` stores every coordinate, anchor, method, tolerance and source hash. It was frozen after explicitly labeled feasibility calculations and before the primary scan. Two scan geometries were already encountered in feasibility work. This is a transparent development experiment, not independent validation or an external preregistration.

The official PyPI wheel installed PySCF 2.15.1 and h5py 3.16.0 into an isolated virtual environment. The run used Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, LibXC 7.1.2 and two CPU threads. `installation_report.json` preserves the actual package source and wheel hashes.

To reproduce after installing `requirements.txt`, run from this directory without regenerating the protocol:

```bash
python run_electronic_structure.py --out results
python retry_numerical.py
python independent_verification/independent_dense_ed.py results/integral_exports/*.json --output independent_verification/independent_quantum_verification.json
python postprocess_and_verify.py
```

The second command uses `retry_protocol.json` and retains the original `results/` outputs. It produces resolved outputs in `results_resolved/` plus a full numerical retry ledger in `retry_results/`. The source-hash checks intentionally reject an edited runner under an unchanged protocol. The third command reruns the independent dense verification. The fourth audits the retained records, adds cumulative execution accounting, and corrects descriptive metadata without changing any scientific values. Reproduce in a fresh copy containing the source, frozen protocols, requirements, coordinate-verification report and independent verifier; do not copy `metadata_history/resolved_before_metadata_correction.json.gz` from the published run. That exact original-run snapshot should instead be created from the reproduction's own retry output.

Wall times are hardware- and run-dependent. Numerical energies should be compared at the documented convergence tolerances, not by byte equality of a file containing measured timings.

## Electronic-structure definitions

The Hamiltonian is nonrelativistic, all-electron and clamped-nuclei, with no pseudopotential or frozen core. FCI is exact **within the chosen finite basis and recorded numerical tolerance**. It is not a complete-basis or experimental reference. STO-3G is a minimal basis, so the study does not establish chemical accuracy.

The DFT strings are exactly `PBE`, `PBE0` and `B3LYP`; the protocol preserves their LibXC IDs and exchange coefficients. B3LYP resolves to LibXC 402, the Gaussian-style alias, and is distinct from PySCF's `B3LYP5` alias. The primary integration grid is PySCF level 4, with level-5 checks at six predefined geometry–basis cases.

Each restricted SCF method starts independently from `minao` and `atom` density guesses. The workflow chooses the lowest-energy converged result. If neither converges, it permits one Newton fallback. Internal and external stability are assessed; at most two internal instability-following restarts are permitted. External instabilities remain visible. A converged restricted solution is not automatically the lowest unrestricted stationary state.

For example, the H₄ square's initially converged RHF solution was internally unstable. Following that mode lowered its energy from approximately −1.70593 to −1.78236 Hartree. Reporting only the first convergence flag would have missed a substantial variational improvement. The complete attempt ledger remains in the data.

FCI uses the complete selected RHF molecular-orbital space and `direct_spin0.FCI`. Its requested energy tolerance is 1e−12 Hartree, requested residual tolerance 1e−9, maximum Davidson cycles 300 and initial subspace limit 40. Diagnostics include an explicit Hamiltonian residual, spin expectation, CI norm and one-particle natural occupations.

## Relative energies and the DFT envelope

For method m and geometry x, the reported relative energy is

`ΔE_m(x) = E_m(x) − E_m(x_anchor)`.

The FCI reference uses the same predetermined coordinate anchor. Anchors were not selected by searching the FCI energy minimum. Raw total energies are retained separately. Relative-energy errors are reported in kcal/mol of molecules; they are not eV per atom.

At each nonanchor coordinate, the **DFT envelope** spans the minimum and maximum of the three anchored RKS predictions. Inclusion of FCI in this envelope is a descriptive diagnostic. It is not a confidence interval, prediction interval or calibrated uncertainty claim. The anchor's zero-width agreement follows from the definition and is excluded from inclusion counts. Neighboring scan points are correlated, so no i.i.d. significance claim is made from their count.

## Numerical retry history

The original H₂O₂ FCI calculations returned `converged=false` at residuals of order 1e−8–1e−7 Hartree, although their energies were already nearly stationary. PySCF's Davidson routine removed the remaining small search directions under its default linear-dependence threshold. Those results and flags are preserved unchanged.

The completed original-run failed residual range was 4.4626419543e−8 through 7.1229838105e−8 Hartree. The frozen numerical amendment's earlier approximate range was written while primary results were arriving and is retained verbatim; the exact completed range is recorded in the quality report. All thirteen cases resolved at the first retry setting, with maximum energy change 5.68434e−14 Hartree. Original failures remain labeled as failures in the preserved primary outputs.

`retry_protocol.json` was frozen before numerical retries. It tightens Davidson's linear-dependence threshold to 1e−20, with a second predeclared attempt at 1e−24 and a larger subspace only if needed. It does not change coordinates, basis, electron count, singlet targeting, energy/residual targets, functionals, anchors or scientific endpoints. Fresh RHF orbitals only change the representation of the same complete finite basis.

A retry is accepted only if the solver reports convergence, the independently recomputed Hamiltonian residual is at most 1e−9, and absolute spin-square is at most 1e−6. Each resolved row embeds its original primary result, numerical settings, energy change and resolution source. `all_original_primary_converged` and `all_resolved_records_converged` are deliberately separate fields.

## Sensitivity calculations

At stretched H₂, square H₄ and the H₂O₂ anchor, an additional UKS calculation for each functional uses opposite alpha/beta HOMO–LUMO rotations of ±0.2 radians from fresh RHF orbitals. These are separate sensitivity calculations. They never replace the primary RKS curves. Their spin expectations are reported because unrestricted Sz=0 determinants can be spin contaminated and need not represent a pure singlet.

The six grid checks evaluate the same fixed cases on level 5 and compare them with level 4. Differences are numerical sensitivity measurements, not a statement about complete integration-grid convergence.

## Timing and independent checks

Each SCF record contains individual attempt wall times, total workflow time and stability-diagnostic time. FCI records separate orbital transformation, kernel, diagnostics and the upstream RHF dependency. Combined RHF+FCI cost is reported in addition to incremental FCI time. These are actual local wall times in a fixed run order; caching and tiny-system overhead matter. They do not establish a general cost ordering for larger molecules.

The compact `timing_summary` describes the selected resolved records only. Its FCI `total_wall_seconds` is transformation plus kernel time; it excludes FCI diagnostics and replaced original failures. It must not be presented as the cumulative cost of executing the study. `execution_accounting.json` charges original failed solves, all recorded initial guesses and retries, diagnostics, the level-5 checks, and the UKS sensitivity workflows.

| Recorded scope | Wall seconds |
|---|---:|
| Whole original run, including sensitivities and overhead | 180.739443885 |
| Whole numerical-retry run | 11.661821957 |
| Total measured run elapsed time | 192.401265842 |
| All timed workflow components, including sensitivities | 191.851857255 |
| Original plus retry RHF/FCI reference workflows and FCI diagnostics | 21.340448912 |

The retry component sum is 11.548513920 seconds; the remaining 0.113308037 seconds belongs to unallocated setup/output overhead. The original-run component sum is 180.303343335 seconds. Component sums are contained within the elapsed totals and must not be added again. Installation, feasibility work, independent dense verification, browser work and metadata postprocessing are outside these totals. UKS workflow time includes its fresh RHF initialization dependency; those two pieces were not separately timed.

Three small orthonormal-basis Hamiltonian exports support an independent dense diagonalization: equilibrium H₂, asymmetric H₄ and square H₄. The exported h1 and four-index two-electron integrals use chemist notation `(pq|rs)`; nuclear repulsion is separate and must be added exactly once. A separate verifier constructs the second-quantized matrix with independent fermionic signs and no PySCF solver call. This checks the FCI solution and integral conventions, not integral generation or complete-basis physics.

The numerical gates also check FCI ≤ RHF within the same basis, spin, explicit residuals, natural-occupation electron counts and coordinate provenance. No FCI ≤ DFT variational inequality is assumed.

## Files

- `results/electronic_structure_results.json`: original requested calculations and flags.
- `results_resolved/electronic_structure_results.json`: usable derived curves plus explicit numerical retry history.
- `results_resolved/electronic-structure.js`: browser bundle exposing `ERKIDU_ELECTRONIC_STRUCTURE`.
- `results_resolved/method_records.csv`: all 215 resolved primary records with original flags, resolution source, energies, errors, stability and timing columns.
- `results_resolved/execution_accounting.json`: complete cumulative cost and count ledger, including failed originals.
- `results_resolved/quality_report.json`: numerical, provenance, derivation and independent cross-check gates.
- `results/xyz/`: all 43 geometry–basis XYZ files.
- `results/logs/`: primary, grid-check and UKS text logs.
- `results/integral_exports/`: three small Hamiltonians for independent checking.
- `retry_results/`: every numerical retry and its costs.
- `geometry_verification.json`: independent distance, angle, torsion and unique-geometry checks.
- `independent_verification/`: separate fermion-algebra verifier and its three-fixture report.
- `metadata_history/`: exact pre-correction resolved bundle and descriptive correction history.
- `deliverable_manifest.json`: SHA-256 hashes and sizes of all included study files, excluding installed packages and caches.
- `feasibility_results.json`: development-only checks, excluded from primary statistics.

Official implementation references: [PySCF installation](https://pyscf.org/user/install.html), [configuration interaction](https://pyscf.org/user/ci.html), [FCI API](https://pyscf.org/pyscf_api_docs/pyscf.fci.html), and [DFT](https://pyscf.org/user/dft.html).

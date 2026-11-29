# Erkidu: relative-energy reliability

This release replaces the challenge interface with a research workbench and adds an executed electronic-structure study. The frozen materials benchmark is not modified.

- [Interactive research workbench](https://hasan1s7.github.io/adaptive-quantum-chemistry/blindspot/)
- [Methods paper, HTML](https://hasan1s7.github.io/adaptive-quantum-chemistry/blindspot/relative-energy-reliability.html)
- [Methods paper, PDF](https://hasan1s7.github.io/adaptive-quantum-chemistry/blindspot/download.html?asset=paper)
- [Complete reproduction package](https://hasan1s7.github.io/adaptive-quantum-chemistry/blindspot/download.html?asset=reproduction)
- [Calculation CSV](https://hasan1s7.github.io/adaptive-quantum-chemistry/blindspot/electronic-study.csv)

## Executed result

RHF, PBE, PBE0, B3LYP and singlet FCI were evaluated on 43 geometry-basis cases covering 33 distinct nuclear geometries: H2 stretching in STO-3G and cc-pVDZ, an H4 rectangle scan in STO-3G, and an unrelaxed H2O2 torsion in STO-3G. All methods use matched coordinates and basis. Relative-energy anchors were fixed before the primary scan.

For peroxide at 0 degrees relative to the fixed 90-degree anchor, the FCI relative energy is 7.79555654 kcal/mol. The three DFT predictions occupy 8.41310446-8.55566435 kcal/mol: a spread of 0.14255989 with a minimum reference discrepancy of 0.61754792 kcal/mol. All three DFT solutions are internally and externally stable at these two geometries. This is a finite-basis descriptive result, not an experimental barrier or calibrated uncertainty claim.

The reference is outside the three-DFT envelope at 33/39 non-anchor geometry-basis points. Large H2/H4 discrepancies are confounded by the restricted ansatz: 58/172 restricted records are externally unstable. Correlated geometry points are not independent chemical-family samples.

## Numerical history

The original run converged for 202/215 records. All 13 original peroxide FCI solves failed the requested convergence criterion. A documented numerical amendment tightened the Davidson linear-dependence cutoff without changing the physical Hamiltonians. All 13 retries converged; the maximum energy change was 5.68434e-14 Hartree and the final maximum FCI residual was 8.65823e-10 Hartree. Original failed records and flags remain in the resolved bundle.

Independent fermionic matrix assembly and dense diagonalization reproduced three exported H2/H4 Hamiltonian energies to within 4.44e-15 Hartree. This checks solver conventions on shared integrals, not independent integral generation or basis convergence.

Whole original and retry runs took 192.40127 wall seconds in total with two CPU threads. The cumulative ledger charges failed attempts, diagnostics, grid checks and UKS sensitivities; selected successful-record times have a separate scope. Installation, feasibility, independent verification, analysis and publication are outside the measured run total.

## Conditional screening engine

For a feasible directed graph with edges `E[v] - E[u] <= w`, candidate `i` can be delta-optimal for some admissible energy vector exactly when `d(i,j) >= -delta` for every physical candidate `j`. This standard difference-constraint result gives the smallest uniformly safe retained set under the supplied simultaneous bounds. The code returns rejection paths and possible-energy witnesses.

The implementation agrees with 832 independent linear-programming feasibility comparisons over 160 seeded graphs, plus 351 explicit witness checks. The graph does not calibrate chemical bounds. Raw method-spread bounds fail against FCI in all four scanned panels; successful conditional logic cannot repair invalid premises.

## Reproduction

Use a fresh copy of the complete ZIP to preserve the distributed evidence. It contains the original and resolved data, all logs, XYZ geometries, integral fixtures, frozen source and protocols, independent checks, manuscript generator, browser source and manifests. The GitHub source directories expose the core code and protocol; larger raw evidence is also preserved in the ZIP and compressed downloads.

Install the exact electronic-study requirements in a virtual environment. For the paper, also install Matplotlib, ReportLab, Pillow and pypdf. Re-run the primary calculation and numerical retry as documented in `research/electronic_structure/README.md`; timing values vary between runs. Do not regenerate a frozen protocol merely to bypass its source-hash check.

From the extracted package root, the existing distributed data support these checks without rerunning chemistry:

```bash
python research/certificates/test_relative_energy_certificate.py
python research/certificates/independent_dense_ed.py research/electronic_structure/results/integral_exports/*.json --output independent_check.json
PYTHONPATH=research/certificates python research/relative_energy_audit/audit_envelopes.py research/electronic_structure/results_resolved/electronic_structure_results.json research/relative_energy_audit/envelope_audit_results.json
node qa/review_workbench.mjs
python research/manuscript/build_paper.py
```

The browser is a static viewer for recorded results; no quantum backend runs inside it. Archived materials replay, constructed acquisition experiments, and the smooth-potential illustration remain separately labeled.

## Scientific status

This is a development research note. Shared model errors, all-near-optimal identification and shortest-path difference constraints have prior art; no new physical law or theoretical priority is claimed. The unresolved research target is chemically calibrated simultaneous relative-error bounds that improve complete-set retention versus total reference work on untouched chemical families. No adaptive compute saving, industrial validation, complete-basis accuracy or MLIP validation follows from this small molecular study.

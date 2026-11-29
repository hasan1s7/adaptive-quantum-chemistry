# Independent electronic-structure and anchor audit

**Date:** 29 November 2026. **Source:** `hasan1s7/adaptive-quantum-chemistry`, commit `c4d7ec90c22e04b5c090dbbc3cc5dd954e966cd8`. The recovered reproduction archive has SHA-256 `3b885c39e2c14e75f9af75d440c84d589e2d40dc84dd3cbc0420a8fa3db73beb`.

## Decision

**Diagnostic:** The reported peroxide disagreement failure survives two concrete attacks: changing the relative-energy anchor exhaustively and using the existing finer integration-grid calculations at the original pair of endpoints. It is defensible as a finite-basis development result. It does not establish a force detector, a chemical-accuracy result, an adaptive speedup, or a population-level failure probability.

The most useful new result is anchor-independent: **67 of 78 sampled peroxide pair-energy differences fall outside the three-functional envelope**, even though all three functionals have passing internal and external orbital-stability checks at both endpoints of every pair. These 78 pairs are strongly dependent contrasts of 13 geometries, not 78 independent experiments. A manuscript should use the denominator to describe this fixed grid only.

## 1. Executed replay: provenance and numerical consistency

The new `audit_quantum.py` uses only Python's standard library and reads absolute energies. It does not import the original derivation routine, call PySCF, generate integrals, or repeat a DFT calculation.

| Check | Recomputed outcome |
|---|---:|
| Files matched against the archived study manifest | 145/145 |
| Fixed geometry/basis cases | 43 |
| Distinct nuclear coordinate arrays | 33 |
| Primary method/geometry records | 215 |
| Selected RHF/DFT energies found in raw SCF logs | 172/172 |
| Derived relative-energy and error fields recomputed | 215/215, maximum discrepancy 0 |
| Original nonconverged FCI records retained | 13 |
| Resolved peroxide retries | 13/13, each accepted on its first amended numerical setting |
| Largest original-to-retry energy change | 5.6843418861e-14 Hartree |
| Largest resolved FCI Hamiltonian residual | 8.6582277305e-10 Hartree |
| Largest absolute resolved FCI spin-square | 2.3980817332e-14 |
| Largest natural-occupation electron-count discrepancy | 2.3092638912e-13 |
| FCI at or below same-basis RHF, within recovered tolerance | 43/43 |
| Largest independent coordinate-check deviation | 1.2718714970e-11 Angstrom or degree |

The original source, original raw results and the numerical retry code match the protocol hashes. All original failures retain their failed convergence flags in the resolved records. The primary protocol's general residual verification gate was 1e-7 Hartree, while its requested solver residual and the later retry acceptance criterion were 1e-9; the resolved records satisfy the stricter criterion. This is visible in the preserved protocols and should not be described as a retroactive change of molecular geometries or Hamiltonians.

The archived separate fermion-algebra verifier was executed on the three exported H2/H4 integral fixtures. Its three operator checks and all three fixtures pass; the maximum disagreement with archived FCI totals is 4.4408920985e-15 Hartree. This is an **executed replay** of an independent eigensolver implementation. It checks operator conventions, diagonalization and reference totals on supplied integrals. It does not independently validate integral generation, the peroxide FCI solver, or complete-basis molecular physics.

## 2. Diagnostic: exhaustive anchor sensitivity

For a pair of geometries a and b, the replay computes

`d_m = E_m(b) - E_m(a)` and `d_ref = E_FCI(b) - E_FCI(a)`.

Coverage means `min_m d_m - 1e-10 <= d_ref <= max_m d_m + 1e-10` in Hartree, using the recovered audit's numerical tolerance. No width is fitted to FCI outcomes. We enumerate all unordered pairs and all alternative anchors, preserving the original anchors as primary results.

| Fixed panel | Original-anchor inclusion | All unordered-pair inclusion | Inclusion range across alternative anchors | Anchors with at least one miss |
|---|---:|---:|---:|---:|
| H2 / STO-3G | 0/9 | 0/45 | 0/9 to 0/9 | 10/10 |
| H2 / cc-pVDZ | 3/9 | 11/45 | 0/9 to 5/9 | 10/10 |
| H4 / STO-3G | 0/9 | 0/45 | 0/9 to 0/9 | 10/10 |
| H2O2 / STO-3G | 3/12 | 11/78 | 0/12 to 4/12 | 13/13 |

The original-anchor totals are 6/39. The all-pairs total is 22/213. All 43 possible anchor choices produce at least one miss. The full enumeration contains 426 directed nonanchor contrasts; each unordered pair appears twice, which is explicitly checked by the new implementation. These numbers should not be pooled into an apparent sample of independent chemical systems.

**Theory:** Adding any method-specific constant to all its total energies leaves every pairwise difference unchanged. Reversing a pair changes its sign but preserves envelope width, coverage and nearest-envelope miss. The new unit tests verify both invariances, boundary inclusion, common bias at zero spread, unit conversion, the tautological zero at the anchor, and a deliberately altered coordinate.

## 3. Diagnostic: the original peroxide contrast survives grid refinement

For the original 0-degree versus 90-degree fixed-geometry contrast, all energies below are kcal/mol of molecules:

| Quantity | Primary grid level 4 | Archived grid level 5 |
|---|---:|---:|
| FCI contrast | 7.795556538 | same reference |
| PBE contrast | 8.555664350 | 8.555642373 |
| PBE0 contrast | 8.413104462 | 8.413089108 |
| B3LYP contrast | 8.460096396 | 8.460055903 |
| Three-method width | 0.142559889 | 0.142553266 |
| Nearest method/envelope error | 0.617547923 | 0.617532569 |

Both endpoints were included in the preexisting grid checks. The maximum shift of a contrast is 4.0493319572e-5 kcal/mol. Therefore this particular level-4/level-5 sensitivity cannot explain the reported 0.6175 kcal/mol gap. This does not prove convergence with respect to every possible quadrature choice.

The strongest pair found by the exhaustive development audit is 0 degrees versus 120 degrees: width 0.029650220 kcal/mol, minimum error 0.695277370 kcal/mol, ratio 23.4493. This is a **post hoc diagnostic**, not a replacement preregistered endpoint. It may be included in supplementary results with its selection mechanism stated. The original 0/90 contrast should remain the main reproduced example.

## 4. What the physics does and does not establish

**Executed replay:** The bundle has 18 level-5 records at six geometry/basis cases, plus nine UKS sensitivity records at three cases. There are 58 externally unstable restricted primary records and no remaining internally unstable primary records. Large restricted-H2/H4 failures therefore mix shared approximation errors with an explicitly imposed restricted ansatz, and cannot be sold as subtle failures of every standard electronic diagnostic.

**Diagnostic:** Peroxide is the cleaner illustration here: all 13 sampled points pass all three DFT orbital checks, and all 67 uncovered pairs have stable endpoints. Nevertheless, local orbital stability does not establish the global stationary state, complete-basis accuracy, the physical torsional barrier, or nuclear-force correctness.

**Critical force correction:** This study contains no computed nuclear forces or nuclear Hessians. The Hessian eigenvalues printed by the SCF stability routine concern electronic orbital rotations. They cannot be called nuclear force or curvature verification. The separately requested force-blindspot diagnostic remains a different research obligation. Finite sampled energy differences also cannot certify local derivatives between sample points.

**Strongest surviving alternative interpretation:** All peroxide calculations use STO-3G and a rigid unrelaxed scan. Same-basis FCI supplies an exact reference only for the specified finite-basis nonrelativistic clamped-nuclei Hamiltonian to the numerical tolerance. The comparison does not isolate complete-basis density-functional error, establish experimental chemical accuracy, or prove the failure mechanism persists in a larger basis. The grid experiment addresses a much narrower numerical explanation. No statistical error calibration is obtained from three selected functionals or the exposed scan.

## 5. Proposed next falsification and reporting rule

Keep this paper's conclusion narrow: method agreement does not by itself establish a simultaneous energy-difference bound on this recovered finite-grid benchmark. Future independent data should test whether an affordable observation changes a scientifically useful screening decision at lower total cost than the strongest simple policy. A physical force result requires matched-geometry force labels and its own recovered or separately declared protocol. A chemistry claim beyond this fixed basis requires a controlled basis/reference sensitivity study. Neither is executed here.

## Reproduce

From this directory, set `STUDY_ROOT` to the recovered `research/electronic_structure` directory and run:

```bash
python audit_quantum.py "$STUDY_ROOT" --out quantum_audit_results.json
python -m unittest -v test_quantum_audit
python "$STUDY_ROOT/independent_verification/independent_dense_ed.py" \
  "$STUDY_ROOT/results/integral_exports/H2_sto3g_R0p74.json" \
  "$STUDY_ROOT/results/integral_exports/H4_sto3g_a0p80.json" \
  "$STUDY_ROOT/results/integral_exports/H4_sto3g_a1p20.json" \
  --output dense_verification_replay.json
```

The audit and seven new tests use Python's standard library; the archived dense verifier requires NumPy. Exact executed commands and output hashes are in `JOURNAL.json`. `quantum_audit_results.json` contains every pair and anchor trace. No DFT, force computation, paid job, deployment, or external message was executed by this audit.

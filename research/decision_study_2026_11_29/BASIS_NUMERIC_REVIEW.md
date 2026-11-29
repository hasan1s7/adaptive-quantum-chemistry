# Supplemental review: peroxide numerical results

**Passed: 687 comparisons, with no remaining discrepancy.** This review independently reconstructed the reported endpoints from raw per-case energies and the frozen archived STO-3G data. It did not import analyzer functions, fit policies or run quantum calculations. Expected values were computed with 40-digit Decimal arithmetic before opening the analyzer's tables.

The check covers all **195 new primary method-energy entries**, **39 completed geometry-basis cases**, all four reference/comparator curves, and **36 union/unanimous policy configurations** across the three declared tolerances and same-/cross-basis comparisons. Every basis completed the same thirteen angles, 0° through 180° in 15° steps. The consolidated results match the original per-case records.

Machine-readable evidence and reproduction source:

- [BASIS_NUMERIC_REVIEW.json](BASIS_NUMERIC_REVIEW.json)
- [review_basis_numeric.py](review_basis_numeric.py)

## Minima and functional envelopes

All energies below are kcal/mol. The contrast is each method's own energy at 0° minus its energy at 90°. Envelope width and miss refer to the PBE/PBE0/B3LYP range for that contrast, with miss equal to the comparator's distance outside the range.

| Basis / comparator | Sampled minimum | Comparator 0−90 | DFT envelope width | Comparator outside envelope | Skew − trans |
|---|---:|---:|---:|---:|---:|
| STO-3G / FCI | 180° | 7.795557 | 0.142560 | 0.617548 | +0.060754 |
| STO-3G / CCSD(T) | 180° | 7.796384 | 0.142560 | 0.616720 | +0.063487 |
| cc-pVDZ / CCSD(T) | 120° | 8.142651 | 0.042381 | 0.022338 | −0.980737 |
| cc-pVTZ / CCSD(T) | 120° | 7.877837 | 0.076870 | 0.131904 | −1.214494 |

The independent STO-3G CCSD(T)–FCI bridge has maximum absolute 90°-anchored discrepancy **0.007379194 kcal/mol**. Both methods give a sampled STO-3G minimum at 180°, whereas both larger-basis CCSD(T) curves give 120°. This supports basis sensitivity in this fixed-geometry example; it does not establish complete-basis or experimental accuracy. The skew diagnostic uses the lowest sampled value among 90°, 105°, 120° and 135°, relative to 180°.

## Decisive competitive-set omissions

Against the cc-pVTZ CCSD(T) comparator, union-of-windows and unanimous dominance produce identical retained sets in these cases. Their independently recomputed omissions are:

| Source of screening energies | δ = 0.1 | δ = 0.5 | δ = 1.0 |
|---|---|---|---|
| STO-3G functionals | Omit 105° | Omit 90° | None |
| cc-pVDZ functionals | None | Omit 90° | None |
| cc-pVTZ functionals | None | None | None |

The complete cc-pVTZ competitive sets are `{105°, 120°}`, `{90°, 105°, 120°, 135°}`, and `{90°, 105°, 120°, 135°, 150°}` at the respective tolerances.

The 105° geometry lies only **0.008489187 kcal/mol** above the cc-pVTZ comparator minimum. At STO-3G, however, all three functionals place it more than 0.1 kcal/mol above 120°: their differences are 0.190480, 0.269046 and 0.259653 kcal/mol. Thus the unanimous rule excludes a comparator-competitive input using an explicit common witness.

The 90° geometry lies **0.459858608 kcal/mol** above the cc-pVTZ minimum. At δ = 0.5, both STO-3G and cc-pVDZ functionals unanimously place it more than the tolerance above 105°. The three STO-3G differences are 0.515494, 0.572976 and 0.565027; the cc-pVDZ differences are 0.527630, 0.563565 and 0.573830 kcal/mol.

These are omissions of members of the full competitive set. The 120° cc-pVTZ minimum remains retained in every checked cross-basis union/unanimous case. Within each basis, union and unanimous dominance retain the full competitive set at all three tolerances against its declared comparator, including the STO-3G FCI and CCSD(T) comparisons. The checked failure is transfer between energy models; this dataset does not demonstrate a same-basis union/unanimous failure.

## Cost reconciliation

Each correlated reference workflow is exactly the sum of its unique RHF, CCSD and perturbative-triples components. DFT times include the declared initializations, attempts and stability checks. They are not timings of an unadorned single SCF kernel.

| Basis | All 13 reference workflows, s | Three DFT methods on all 13 inputs, s | DFT / reference | Case time outside named components, s |
|---|---:|---:|---:|---:|
| STO-3G | 2.689767 | Archived; not combined | Unavailable | 0.046095 |
| cc-pVDZ | 12.749796 | 182.533352 | 14.316570 | 0.115022 |
| cc-pVTZ | 131.851886 | 902.894751 | 6.847795 | 0.198487 |

At δ = 0.5, the cc-pVDZ unanimous screen against cc-pVTZ costs **223.837753 s** in the recorded component replay, **1.697645×** the full cc-pVTZ reference baseline, while omitting the competitive 90° input. The same-basis cc-pVTZ unanimous screen costs **944.686833 s**, **7.164758×** the baseline, while preserving the competitive set. Neither is a demonstrated computational saving under the declared protocol.

All checked replay sums and ratios agree with the analyzer. Source-STO-3G policies correctly suppress cost comparisons rather than mix archived timings with the new host. Recorded policy-overhead measurements are reused for the arithmetic check; a wall-time measurement cannot be reconstructed from energies.

The whole study records **1,389.153045 s** elapsed, versus **1,388.606346 s** in named method components, leaving **0.546699 s** outside those components. Phase case times reconcile: primary 1,233.079157 s, feasibility 85.190470 s, and grid sensitivity 70.779374 s. Molecular setup, T1/D1 calculation, file writing and other bookkeeping outside the timed components are not silently treated as a measured adaptive execution. The paper's component-replay qualification is appropriate.

## Provenance and limitations

The frozen runner and archived parent hashes match the protocol. The checked final raw-results SHA-256 is `f9b9acd1b986b4e4705a29dc790c142d241c3902330744074a8d13c3ea95f3fc`; the checked analysis SHA-256 is `787f267377d06fa501b715546f3d274d6d0905768fe7ae6c135ea07557f3e052`.

An initial review used a nominal Hartree conversion of 627.5094740631. The run records 627.5094740628974 from its pinned SciPy constants. Their relative difference is approximately 3.23×10⁻¹³. This exact metadata discrepancy was reconciled to the recorded conversion; no decision or displayed scientific conclusion changed. Energy, envelope and cost comparisons use a 2×10⁻⁸ absolute numerical check tolerance; decision rosters match exactly, using the declared 10⁻⁹ kcal/mol boundary tolerance.

No scientific or accounting blocker was found in this targeted check. The evidence remains a deterministic development study on one exposed molecule and dependent fixed geometries. CCSD(T) is an approximate comparator, and successful retention on this scan does not supply a general risk guarantee.

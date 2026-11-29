# Manuscript and certificate release review

Reviewed on 29 November 2026. This is a cross-review of the manuscript by the certificate implementation author, not independent external peer review. The parent agent separately reviewed the certificate theorem and implementation. No new quantum calculations were performed for this review.

**Final-data update:** the peroxide results subsequently completed. The independent [supplemental numerical review](BASIS_NUMERIC_REVIEW.md) passed 687 comparisons over all 195 primary entries and 36 targeted policy configurations. It resolves the pending numerical review described in the original snapshot below; no additional scientific or accounting blocker was found.

**Disposition:** no mathematical or accounting blocker remains in the reviewed Hamiltonian claims. One proof-portability defect was found and repaired additively. The peroxide numerical claims remain pending final source-data review because `research/basis_stress_2026_11_29/analysis.json` was not present at the time of this review. The manuscript must be built and checked against that completed analysis before publication.

Reviewed manuscript-builder snapshot: `d631b71a1c8a161a5ea41deb4cc3de64d14bae4f80ad3977b44bcd92628911d8` (SHA-256). Later edits need their own final check. This review did not edit the builder.

## Scientific and mathematical claims

The exclusion proof is valid for the stated target: the minimum Rayleigh quotient on the singlet subspace of each explicitly recorded symmetric matrix. A nonzero singlet vector supplies a variational upper bound U on an incumbent. Strict positivity of `H_i - (U + delta) I` on the larger represented M_s = 0 space excludes candidate i from the inclusive competitive set. Failure to prove positivity retains the candidate. Exact commutation of a rounded matrix with spin operators is unnecessary for this subspace argument.

The integer amendment is also sound. Exact strict Gershgorin margins prove that `Q_int A_int Q_int^T` is positive definite. That forces Q_int to be nonsingular and proves A positive definite by congruence. Accuracy of the numerical Cholesky/inverse proposal is not assumed. All matrices are explicitly checked symmetric in the portable verifier.

The manuscript properly distinguishes the exact dyadic matrix from the physical molecular Hamiltonian. Integral-generation, orbital-transformation, assembly-rounding, basis, geometry and physical-model errors are not enclosed. Its warning against residual-only ground-state certification is correct. The additive error-transport inequality is a conditional statement and is not used as an unproved physical guarantee.

The section on the wrong initial incumbent was clarified after review: a correct exclusion proof can **retain** the true minimum despite an incorrect initial ranking. The retained shortlist alone does not identify its minimum. No new positive-definiteness theorem or independent chemical validation is claimed.

## Defect found and resolved: missing incumbent witness

The frozen records contained the exact paired-subspace Rayleigh quotient, but not the six-component vector that witnesses it. The recorded execution and theorem were sound; the quotient alone did not support an independent, portable check of the full exclusion claim.

The additive `incumbent_witnesses.json` now supplies the binary64 hexadecimal vectors, determinant supports, exact norms, exact upper bounds, delta = 1/1000 Hartree, thresholds and input digests. Reconstruction from the stored 6-by-6 matrix produced **exactly the same rational quotient** as the frozen result for both paired and RHF policies. No frozen source or result was rewritten.

`verify_release_certificate.py` uses only the Python standard library. It verifies all ten matrix definitions and determinant conventions; exact spin-raising annihilation and M_s = 0 support; the nonzero vector and Rayleigh quotient; each threshold's equality to U + delta; each integer congruence and strict margin; and the complete decision roster. All **eleven** exclusions across the two policies passed. Zero-vector, changed-coefficient, changed-threshold and changed-support witnesses were rejected. The additional portability audit is separate from the frozen operational timing records.

Recheck from the repository root:

```bash
python -S research/hamiltonian_certificates_2026_11_29/verify_release_certificate.py
```

## Cost accounting

The reported sums match the raw records. Both retained-reference and all-reference paths charge the corresponding FCI kernels **and** diagnostics. The screening path additionally charges matrix assembly, exact conversion, policy construction and independent proof verification.

| Primary paired policy | Original Fraction LDL | Integer amendment |
|---|---:|---:|
| Complete policy and verification, seconds | 18.747495 | 0.222478 |
| Composed workflow, seconds | 20.463196 | 1.938179 |
| Full-reference baseline, seconds | 1.328142 | 1.328142 |
| Workflow / baseline | 15.407384 | 1.459316 |

The amendment reuses the original setup, matrix-construction and retained-reference components. Its ratio is a composed single-execution comparison, not a new end-to-end timing or repeated benchmark. All ten references were actually evaluated for audit; six were unnecessary only in the proposed primary operational workflow. Neither implementation demonstrated a total cost saving.

One useful qualification to preserve in the final manuscript: exact matrix proof and ordinary converged FCI supply different numerical assurance. These operational timings do not establish a matched-assurance complexity or performance theorem. This qualification already appears in the certificate README.

## Direct dashboard-schema checks

The checked bundle has ten primary rows, six original policy blocks and two integer-amendment blocks. All **80 policy rows**, plus the ten copied primary rows, matched their source records. The review checked identifiers, dimensions, exact rational bounds and thresholds, reference values, decision flags, retained rosters, source paths and component sums. It independently reverified all eleven stored integer witnesses. No nonfinite numeric values were present.

Preserve these field meanings in the UI:

- `certificate_valid = false` means exclusion was not certified and the input was retained; it does not mean an accepted proof failed verification.
- A certified row's `lower_hartree` is the threshold that the energy was proved to exceed **strictly**. An unresolved row instead carries its unconditional exact Gershgorin bound.
- `upper_hartree` is that candidate's feasible upper bound, not necessarily the global incumbent U.
- Integer proofs use `positive_congruence_margins`; `positive_pivots` is null. A successful witness has 36 positive exact margins.
- Decimal display fields are rounded conveniences. Exact rational strings govern proofs and tie handling.

Across the original six settings, the source has 33 exact-LDL exclusions and 27 unresolved decisions, with zero direct Gershgorin exclusions. Those are repeated decisions on ten geometries. The integer amendment adds eleven successful proofs on the same matrices, not eleven new molecular observations.

## Frozen-source and release provenance

All **58** final certificate-manifest file hashes and both repository dependency hashes were checked. Both original protocol code hashes and all three integer-amendment code hashes still match their frozen protocols. The portable witness repair only added files and explanatory README text; the dashboard bundle and original study data stayed byte-identical.

| Artifact | SHA-256 |
|---|---|
| Original protocol | `73ba80ad36466c4f8810e8caf913b71a64281f4fbc232dd4870065c0d6e857fd` |
| Integer amendment protocol | `8411d22919b5b1d5d6725af8732f7bfa432f7e11163dccb344966ee655c50ca0` |
| Original complete results | `1d8d293b2fe76bd47fd6a407a537ed9949e3aef8812f171f356406a4f2e7f921` |
| Integer complete results | `fd85735eecebe085061a374a33f76ffdce877a2e2c1ef3d280a048759a1bb224` |
| Dashboard bundle | `2c355532d4cb08dbbdd1b5c3969b345e84981c748f9a8d0f2571748743aad4fb` |
| Additive incumbent witnesses | `10ac915edf0f168aa96e60c31a97b4ce56dfb5c29f7e2ddfdd5403372cdd3691` |
| Standalone full-claim verifier | `19a673b2791f2c708076059c1f290ca9d1bf8d00288b74adb3db548882a4f1f1` |

The primary certificates precede the new reference audit, while prior geometry outcomes were already exposed. The integer amendment follows the original unfavorable timing result. The manuscript labels both circumstances appropriately. No claim of external preregistration, unseen chemistry, physical exactness or production acceleration is justified by these records.

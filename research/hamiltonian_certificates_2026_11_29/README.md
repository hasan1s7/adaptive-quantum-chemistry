# Direct Hamiltonian decision certificates

## Scientific result

This development experiment executed a screening algorithm whose exclusion decisions have an exact finite-matrix proof. On ten H4 rectangle geometries in STO-3G, the primary policy certified six exclusions before opening new FCI references, while retaining the reference minimum and every reference candidate within 1 mHartree of that minimum. Its composed workflow cost was **20.4632 seconds**, compared with **1.32814 seconds** for the full PySCF reference workflow, a **15.407-fold cost increase** in this execution.

The result establishes a working decision certificate for explicitly recorded Hamiltonian matrices. A separately declared development amendment then preserved the same six exclusions using an exact integer-congruence witness. It reduced the observed policy-and-verification time to **0.22248 seconds** and the composed workflow estimate to **1.93818 seconds**, still **1.459 times** the full-reference cost. The implementation does not provide a computational advantage on this workload.

## Question and decision rule

Let E_i be the lowest singlet energy of candidate i in the explicitly specified finite matrix. A nonzero singlet trial vector produces a variational upper bound U on one candidate and therefore on the best candidate in the pool. For tolerance delta, if

`H_i - (U + delta) I` is positive definite,

then every state of candidate i has energy greater than U + delta. Since the pool minimum is at most U, candidate i cannot be delta-competitive. A positive-definiteness proof in the full M_s = 0 determinant space also applies to its singlet subspace.

The code first evaluates an exact Gershgorin lower bound. When that does not prove exclusion, it computes an exact rational LDL^T factorization of the shifted matrix. All diagonal pivots must be strictly positive. A separate verification routine reconstructs every entry of L D L^T exactly and checks it against the shifted matrix. Failure to prove exclusion retains the candidate. Strict comparison preserves inclusive tolerance boundaries.

### Why the incumbent is valid

The first incumbent is chosen solely by the lowest closed-shell RHF determinant energy, with geometry ID breaking ties. The primary policy refines only this incumbent in a six-determinant subspace containing doubly occupied spatial orbitals. Every determinant in this subspace is a singlet; the spin-raising operator annihilates each one exactly. An exact rational Rayleigh quotient of the numerical subspace vector gives the upper bound without requiring exact normalization or an exactly converged eigensolver.

The selected incumbent was width **0.8 Angstrom**, while the later FCI audit found the lowest energy at **2.0 Angstrom**. The algorithm retained both. The incumbent was therefore not selected using the audit answer.

## What is certified

The independent fermionic builder produces a binary64 matrix from the recorded molecular integrals. The run explicitly forms `(raw + raw.T) / 2`, adds nuclear repulsion to the diagonal, and stores every resulting binary64 entry as its hexadecimal representation. The certificate treats those entries as exact dyadic rational numbers. Rational arithmetic is exact; there is no rounded threshold comparison or residual-norm shortcut.

This precise matrix definition matters. We did not establish an enclosure for the integral-generation error, orbital transformation error, floating-point assembly error, basis-set error, geometry error, or experimental energy. The certificate does not turn STO-3G into an accurate description of physical H4. The reference comparison is a numerical cross-check against PySCF, separate from the exact finite-matrix proof.

A small residual alone is insufficient: an exact excited eigenvector has zero residual while its energy can be far above the ground state. The test suite includes this failure explicitly. Temple-type lower bounds require additional spectral information such as a justified excited-state bound; none is silently assumed here.

## Executed protocol

- Ten H4 rectangles: height 1.2 Angstrom and widths 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.6, 1.8, and 2.0 Angstrom.
- Neutral, four electrons, STO-3G, all four spatial orbitals, 36 determinants in the M_s = 0 space.
- PySCF 2.15.1, NumPy 2.3.5, Python 3.12.14, two computational threads.
- Restricted HF from two initial guesses, followed by integral transformation and independent determinant-Hamiltonian construction.
- Primary policy: paired-subspace incumbent and delta = 1 mHartree.
- Secondary policies: RHF-only or paired-subspace incumbent, each at delta = 0, 1, and 5 mHartree.
- Primary certificates were completed and saved before new reference energies were opened. Retained candidates were queried first, followed by excluded candidates for audit.

The protocol and source hashes were fixed before this run. These geometries and earlier outcomes were already exposed development evidence. This is not an unseen chemical test or external preregistration.

## Results

| Incumbent | Tolerance, mHa | Certified exclusions | Retained | Complete competitive set retained | Composed workflow, s | Ratio to full FCI workflow |
|---|---:|---:|---:|---|---:|---:|
| Paired subspace, primary | 1 | 6 | 4 | Yes | 20.4632 | 15.407 |
| RHF determinant | 0 | 5 | 5 | Yes | 6.6530 | 5.009 |
| RHF determinant | 1 | 5 | 5 | Yes | 6.1963 | 4.665 |
| RHF determinant | 5 | 5 | 5 | Yes | 6.4156 | 4.830 |
| Paired subspace | 0 | 7 | 3 | Yes | 20.9342 | 15.762 |
| Paired subspace | 5 | 5 | 5 | Yes | 18.6551 | 14.046 |

The primary retained widths were 0.8, 0.9, 1.8, and 2.0 Angstrom. The actual reference minimum was -2.096212929969094 Hartree at 2.0 Angstrom. The 0.8-Angstrom incumbent's paired-subspace upper bound was -2.0587375313381218 Hartree, giving an exclusion threshold of -2.057737531338122 Hartree at 1 mHartree tolerance. Exact numerators and denominators, rather than these rounded decimal summaries, were used in every proof.

All ten reference calculations converged. The maximum FCI residual was 4.30e-15 Hartree. Independent dense ground energies differed from PySCF by at most 6.66e-15 Hartree. The dense ground-state spin-square expectation was below 8.3e-29 in magnitude. All claimed positive-definiteness certificates passed exact factorization reconstruction. Across the six declared policy/tolerance settings there were 60 candidate decisions: **33 exact LDL exclusion certificates** and **27 retained candidates**. The inexpensive Gershgorin stage certified **zero** exclusions. These are repeated decisions on ten geometries, not 60 independent molecular observations.

## Cost accounting

The primary component accounting was:

| Component | Seconds |
|---|---:|
| Molecule setup, RHF, and integral transformations | 1.30598 |
| Independent dense assembly and exact matrix conversion | 0.39813 |
| Policy, certificates, independent proof verification, and proof-record construction | 18.74750 |
| FCI references on the four retained candidates | 0.01159 |
| **Composed certificate workflow** | **20.46320** |
| **Composed all-candidate FCI workflow** | **1.32814** |

The primary exact LDL work consumed 11.6250 seconds; independent reconstruction consumed 6.9455 seconds. Fraction numerator/denominator growth and large exact threshold denominators are material costs. The numerical dense eigensolves for all ten matrices took 0.00266 seconds in total after matrix construction.

The all-candidate reference increment is explicitly **0.01537315 seconds of FCI kernels plus 0.00679253 seconds of reference diagnostics**. The retained-candidate increment is **0.00844073 seconds of FCI kernels plus 0.00315181 seconds of diagnostics**. Both comparison paths charge the corresponding diagnostics; the full baseline is 1.30597648 + 0.01537315 + 0.00679253 = 1.32814216 seconds.

These are component sums from recorded single executions, not a randomized repeated speed benchmark. The two compared paths also offer different numerical assurance: the certificate path proves a statement about exact recorded matrices; the ordinary PySCF baseline supplies converged numerical energies. The cost difference is reported as implementation evidence, not a formal matched-assurance performance theorem.

All ten FCI references were ultimately executed to validate the study. “Six reference calls avoided” in the raw policy accounting means six calls were unnecessary in the proposed screened workflow; it does not mean those six audit calculations were never performed. No physical compute saving was demonstrated.

## Declared development amendment: exact integer congruence

After observing the Fraction-LDL cost, we fixed a separate implementation amendment in `integer_amendment_protocol.json`, preserving the original source and results. It uses the same stored matrices, variational rules, and 1-mHartree threshold. This is post-result engineering development on exposed inputs.

Let `A = H - threshold I`. A numerical Cholesky factor and inverse propose a square matrix Q. This numerical proposal is untrusted. We convert both A and Q to integer matrices with positive exact denominator scales, then calculate

`B_int = Q_int A_int Q_int^T`

using integer arithmetic. Positive strict Gershgorin margins prove that the symmetric B_int is positive definite. This forces Q_int to be nonsingular: a rank-deficient Q_int would make B_int singular. Congruence by the now-established nonsingular Q_int therefore proves A_int, and hence A, positive definite. No assumed accuracy of the numerical inverse enters this argument.

The independent verifier reconstructs the integer product using pure Python integers with the opposite multiplication association. It recomputes symmetry-implied matrix entries and strict row margins from the supplied matrix, threshold, and Q_int. Numerical Cholesky failure, a singular proposal, or nonpositive exact margins retain the candidate.

| Incumbent at 1 mHa | Exact exclusions | New policy and verification, s | Composed workflow, s | Ratio to full FCI |
|---|---:|---:|---:|---:|
| Paired subspace | 6 | 0.22248 | 1.93818 | 1.459 |
| RHF determinant | 5 | 0.18399 | 1.90129 | 1.432 |

All eleven emitted congruence certificates passed independent integer reconstruction. Both retained sets exactly match the corresponding Fraction-LDL policies. The new paired policy's observed execution was 84.27 times shorter than the original Fraction policy; this is a comparison of these recorded executions, not an isolated repeated performance benchmark. The whole two-policy amendment ran in 0.47968 seconds, including reading stored matrix inputs. Physical setup, matrix-construction, and reference components in the composed estimates are explicitly reused from the original execution; the amendment did not rerun molecular calculations.

The seven added tests cover exact rational denominator clearing, full congruence reconstruction, indefinite and singular matrices, inclusive energy ties, corrupted proofs, and deliberately false or singular numerical witness proposals. Floating-point witness failures cannot create an exclusion because every exclusion requires the subsequent integer proof.

## Portable proof of the complete decision

Manuscript review found that the frozen runs recorded the exact incumbent Rayleigh quotient but omitted the six-component vector that witnesses it. The arithmetic was executed correctly, but the saved quotient alone was insufficient for a portable check of the full exclusion claim. An additive repair now supplies `incumbent_witnesses.json`, without editing any frozen source, matrix, proof, outcome or timing.

The paired vector was reconstructed from the stored six-by-six matrix. Its exact rational Rayleigh quotient is **identical** to the frozen upper bound. The RHF witness is included as well. The sidecar records both vectors as binary64 hexadecimal strings, their determinant supports, exact norms, exact upper bounds, exact 1/1000-Hartree tolerance, exact thresholds, and matrix/proof file digests. Reconstruction is post-result artifact repair, not a new molecular experiment.

`verify_release_certificate.py` uses only the Python standard library. From the sidecar, stored matrices and integer proofs, it independently checks every matrix's exact symmetry and determinant convention, nonzero incumbent support, exact spin-raising annihilation, the rational Rayleigh quotient, and equality of every decision threshold to U + delta. It then reconstructs the integer congruences and strict positive margins, and checks the entire recorded exclusion/retention roster. It verifies all **eleven** exclusions across the paired and RHF policies without an eigensolver, numerical spin approximation, reference energies, NumPy or PySCF. The retained inputs remain unresolved. This additional portability audit is reported separately; it does not rewrite the original measured workflow costs.

## Reproduction

From the repository root:

```bash
python -m venv quantum-runtime
quantum-runtime/bin/pip install -r research/hamiltonian_certificates_2026_11_29/requirements.txt
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 quantum-runtime/bin/python research/hamiltonian_certificates_2026_11_29/run_study.py --output /tmp/erkidu-certificate-reproduction
python research/hamiltonian_certificates_2026_11_29/test_exact_spectral_screen.py
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python research/hamiltonian_certificates_2026_11_29/run_integer_amendment.py
python research/hamiltonian_certificates_2026_11_29/test_integer_congruence.py
python -S research/hamiltonian_certificates_2026_11_29/verify_release_certificate.py
```

Timings and SCF orbital coefficients can vary across environments; the molecular energy checks use recorded numerical tolerances. Exact decision certificates can be reconstructed directly from the stored binary64 matrices and exact thresholds without running PySCF. The experiment imports the existing independent matrix builder in `research/certificates/independent_dense_ed.py`; its hash is recorded in `deliverable_manifest.json`.

The seven focused correctness tests include 48 comparisons against an independent symmetric eigensolver, exact inclusive boundaries, energy-origin invariance, variational scaling, deliberately altered proof rejection, invalid-input handling, and the false residual-only ground-state claim.

## Prior work and interpretation

Positive-definiteness verification and rigorous molecular lower bounds have substantial prior art. The scientific contribution of this implementation is the explicit end-to-end decision demonstration and measured failure to obtain a cost advantage in the stated workload. No new theorem or scalable molecular method is claimed.

1. S. M. Rump, **Verification of Positive Definiteness**, BIT Numerical Mathematics 46, 433-452 (2006), DOI: [10.1007/s10543-006-0056-1](https://doi.org/10.1007/s10543-006-0056-1). [Author-hosted paper](https://www.tuhh.de/ti3/paper/rump/Ru06c.pdf). Establishes rigorous verification methods that account for floating-point error; our small prototype uses exact rational LDL arithmetic.
2. D. Chaykin et al., **Rigorous Lower Bounds for the Ground State Energy of Molecules by Employing Necessary N-Representability Conditions**, Journal of Chemical Theory and Computation 16, 7342-7356 (2020), DOI: [10.1021/acs.jctc.0c00497](https://doi.org/10.1021/acs.jctc.0c00497). [Publication record and abstract](https://pubmed.ncbi.nlm.nih.gov/33185448/). Demonstrates rigorous molecular lower bounds and shows why unverified numerical optimization can produce invalid bounds.
3. R. Martinazzo and E. Pollak, **Lower bounds to eigenvalues of the Schrödinger equation by solution of a 90-y challenge**, PNAS 117, 16181-16186 (2020), DOI: [10.1073/pnas.2007093117](https://doi.org/10.1073/pnas.2007093117). [Author manuscript](https://air.unimi.it/retrieve/handle/2434/802581/1666565/Lower_Bound_PNAS___Revised.pdf). Provides context for the additional spectral conditions required by residual-based lower-bound approaches.

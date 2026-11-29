# Referee recommendation: falsify the peroxide screening interpretation

**Prepared:** 29 November 2026. **Status:** protocol and literature review; this document contains no new electronic energies. The execution owner must freeze the implemented protocol before obtaining new labels. Any differences between this recommendation and the executed protocol belong in the latter's amendment ledger.

## Decision

The next experiment should ask whether the existing peroxide result and its screening consequences survive a controlled change of basis and reference method. The previous STO-3G FCI scan is internally meaningful, but its sampled minimum is trans at 180 degrees. Larger, polarized bases may change the shape enough to move the competitive set. Testing that issue is more decisive than creating another visualization or another small-basis shared-error example.

This is a falsification and reproduction study. It is not a claim to discover peroxide's torsional potential, correlated functional errors, or a new constraint-graph theorem. The recovered adversarial audit already shows that the complete ensemble-difference graph reduces to unanimous dominance, that terminal verification can erase acquisition gains, and that the existing tiny problem has an unfavorable measured cost hierarchy. Those conclusions must remain visible.

## Why this experiment, rather than a residual certificate or a larger synthetic benchmark?

A small Hamiltonian residual establishes proximity to an eigenvalue under appropriate assumptions; identifying the ground state and obtaining a useful lower bound require additional spectral information. Reusing exact FCI to supply that information would not establish a scalable chemical certificate. Another synthetic acquisition experiment would also leave the central physical extrapolation unresolved.

The basis experiment attacks an explicit alternative explanation using available tools. It can change the scientific conclusion even when all new calculations converge. Its useful output is a resolved method-by-basis comparison, a map of which candidate decisions change, and an honest account of reference uncertainty and cost.

## Prior art that must appear in the paper

### Basis and torsional shape

Cremer's 1978 study explicitly treats basis-set and correlation effects in peroxide. It discusses polarization functions and structural relaxation as essential to an adequate molecular account. Its Table IV shows a trans minimum and no skew minimum for MP2/STO-3G, while polarized bases recover a skew minimum. The RHF/STO-3G result is different: Table I has a shallow skew minimum, so do not write that every minimal-basis method predicts trans. This historical comparison motivates the new audit; it does not predict its numerical outcome. [1]

The 2013 Małyszek–Koput study determined a peroxide potential using correlation-consistent bases through septuple-zeta quality and examined conventional versus explicitly correlated coupled-cluster calculations, core correlation, relativistic and higher-order correlation effects. Therefore a cc-pVDZ/cc-pVTZ rigid scan cannot be positioned as a new or state-of-the-art peroxide potential. [2]

### Shared committee error

Wellendorff and colleagues' BEEF-vdW paper already discusses underestimation of error when many tested lower-rung functionals give nearly identical reaction energies. Its water-gas-shift example is a direct antecedent to the present reasoning; the authors also discuss hybrids departing from that shared trend. This matters more directly than citing only recent MLIP ensemble failures. Their trained ensemble is not equivalent to our selected three-functional min–max range. [3]

### Reference quality

PySCF supports restricted CCSD and perturbative triples, with all electrons correlated by default unless orbitals are explicitly frozen. Coupled-cluster energies are not variational. Its implementation provides T1 and D1 diagnostics, which should be recorded along with convergence and amplitude information. [4,5] The diagnostic literature concerns indicators of reference quality, not rigorous error bars on every relative energy. [6,7]

## Exact recommended physical roster

Reuse the previous Cartesian coordinates byte for byte and validate their internal coordinates independently. The old geometric specification is O–O = 1.45 angstrom, O–H = 0.97 angstrom, both H–O–O angles = 100 degrees, and H–O–O–H torsions

`0, 15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165, 180` degrees.

Keep charge zero, the closed-shell singlet target, the nonrelativistic clamped-nuclei Hamiltonian, all-electron correlation, no ECP, and no geometry relaxation. Use exactly STO-3G, cc-pVDZ and cc-pVTZ. No complete-basis extrapolation is justified by this roster. The cc-pVXZ family is not a dedicated core-correlation basis sequence; all-electron results remain finite-basis comparators.

At STO-3G, add RHF-based CCSD and CCSD(T) to the existing resolved FCI, RHF and DFT records. At cc-pVDZ and cc-pVTZ, compute RHF, PBE, PBE0 and the same recorded B3LYP variant, together with RHF-based CCSD and CCSD(T). Preserve each functional's explicit LibXC identification. Do not substitute a different B3LYP variant without a separate amendment.

The same-basis FCI comparison checks CCSD(T) on this small basis. It cannot certify CCSD(T) at a larger basis. Avoid density fitting in the main comparison if conventional calculations fit the resource budget. If density fitting becomes necessary, identify it as a separate numerical approximation and verify its relative-energy effect on a preselected pair before combining records.

## Numerical and reference-quality record

Recommended SCF thresholds are an energy change of 1e-10 Hartree and orbital-gradient norm of 1e-7, with the original two-guess/stability procedure retained. Recommended CCSD thresholds are 1e-9 Hartree and amplitude-update norm 1e-7, with at most 200 iterations. The exact configuration must be archived rather than inferred from software defaults.

For every attempted calculation, record the geometry digest, basis, software versions, electron and orbital counts, convergence flag, iteration count, total and correlation energies, RHF internal/external stability, T1, D1, maximum absolute singles/doubles amplitude, perturbative triples correction, elapsed wall time, and any exception or retry. Record the quadrature settings for DFT and the time and memory configuration.

T1 greater than 0.02 and D1 greater than 0.05 can be prespecified as operational warning flags. These are diagnostic cutoffs, not sufficient or necessary conditions for a specified energy accuracy. Never delete such rows to improve the headline. A passing flag does not turn CCSD(T) into FCI or establish that the desired stationary state is globally lowest.

For the original 0/90-degree contrast, compare STO-3G CCSD(T) against the already executed FCI. Also report CCSD versus CCSD(T) relative-energy differences and cc-pVDZ versus cc-pVTZ relative-energy differences. Numerical convergence, excitation-rank sensitivity and basis sensitivity are distinct quantities. Neither a basis difference nor a triples correction is a calibrated confidence interval.

## Prespecified observables and interpretation

### 1. Sampled energy ordering

For every method and basis, report the sampled minimum and all ties within the stated numerical tolerance. Separately report

`min(E(phi) for phi in {90,105,120,135}) - E(180)`.

A negative value means that at least one sampled skew geometry is lower than trans. This is an energy-ordering statement on the sampled, rigid scan. It is not a proof of a continuous stationary point, a torsional barrier or a nuclear Hessian. Use the same available angular subset for every cross-basis comparison.

### 2. Survival of the original contrast

Preserve 0 degrees minus 90 degrees as the primary contrast. At each basis, publish all three DFT differences, their minimum and maximum, the range width, and the nearest-envelope discrepancy of the CCSD(T) comparator. At STO-3G show FCI as well. The original empirical discrepancy survives within a new basis if the same-basis reference lies outside the range by more than the explicitly stated numerical tolerance. Report the discrepancy continuously, rather than introducing a convenient post hoc cutoff for a "strong" effect.

If the larger-basis comparator enters the range, the original numerical counterexample remains valid within STO-3G but its transfer to that larger basis has failed. If it remains outside, quantify the remaining difference; it still does not establish a population error rate.

### 3. Complete competitive sets

Define the candidate set as the fixed sampled geometries, not all continuous torsions. For delta in `0.1, 0.5, 1.0` kcal/mol, compute

`S_delta = {i: E_ref(i) <= min_j E_ref(j) + delta}`.

Report every member, every false exclusion, the exact minimum retained or missed, the number retained, and the largest reference gap among excluded competitive candidates. At each basis first compare against same-basis CCSD(T). Then evaluate each lower-basis screen against the cc-pVTZ CCSD(T) candidate set on the common geometry roster.

Freeze the following simple screens before new energies:

- Each functional's top one and top two, with explicit deterministic tie handling.
- The union of the three per-functional delta windows.
- Unanimous dominance: retain candidate i unless one candidate j is lower by more than delta under every functional.
- Retain all candidates.

The full maximum-difference graph and its closure are not an additional scientific method in this setting; the recovered audit proves their equivalence to direct unanimous dominance. Do not tune a widened envelope to the new comparator and then report that same scan as validation.

Reference-state and basis-sensitivity flags must accompany any apparent decision failure. At a tolerance boundary, publish the numerical margin and identify membership changes under CCSD versus CCSD(T) and cc-pVDZ versus cc-pVTZ. Do not conceal unstable boundary membership with a single accuracy percentage.

### 4. Full workflow cost

Time approximation and comparator jobs in the same environment. Charge shared prerequisite RHF work once per executed workflow, and include failures, retries and preparation that actually belong to a candidate calculation. Report diagnostic-only overhead separately but visibly. A retrospective sum of recorded job times is a replay estimate, not a demonstrated online adaptive speedup. A small retained set is not itself cost savings.

## One-hour feasibility rule

The execution owner may use the following rule, frozen before the first new label:

1. Complete the STO-3G reference check and cc-pVDZ roster. If either cannot complete, retain all failures and do not claim a finished three-basis test.
2. Execute the complete cc-pVTZ method bundle at the preselected 90-degree anchor and measure `t_case`.
3. If current elapsed time plus `12 * t_case` is at most 3000 seconds, schedule the full remaining twelve points.
4. Otherwise, if current elapsed time plus `6 * t_case` is at most 3600 seconds, use the predetermined seven-point cc-pVTZ roster `0,30,60,90,120,150,180`.
5. Otherwise, use only the predetermined `0,90,120,180` diagnostic roster if it fits; mark full cc-pVTZ screening unavailable.
6. Stop at the declared resource limit and retain the complete attempt ledger. The prediction is an estimate, not a promise of runtime. A deadline can produce a partial roster.

For any reduced cc-pVTZ roster, primary cross-basis minima, competitive sets and policies must be recalculated on that identical common roster. Keep the full cc-pVDZ scan as a separately labeled sensitivity result. Do not compare a thirteen-point minimum with a seven-point minimum as though they came from identical candidate pools. A feasible extension to the full roster should be a separate, timestamped amendment before it runs.

## Reporting decisions

There are several scientifically useful outcomes:

- A larger basis changes the sampled reference ordering or competitive set: minimal-basis screening decisions are not transferable on this rigid scan.
- The same-basis committee miss persists while the screen retains all competitors: agreement underrepresents a relative-energy discrepancy, but this discrepancy does not harm the chosen screening endpoint here.
- A screen omits a competitor under the stronger comparator: publish the exact geometry, gap, tolerance, and approximation/reference settings that cause the omission.
- Basis or reference diagnostics leave the crucial ordering unresolved: report an inconclusive physical result and the measurements needed to resolve it.
- Approximation cost consumes any reduction in comparator work: retain the unfavorable economic conclusion.

This one molecule supplies a controlled follow-up, not independent chemical-family calibration. All three selected functionals and the existing peroxide example were chosen before this follow-up but after earlier observations. No p-value or generalization confidence interval should be manufactured from dependent torsion points or their pairwise contrasts.

Nuclear gradients, force integration, density-corrected DFT and optimized stationary geometries are scientifically distinct extensions. Keep them outside this main protocol unless separately frozen and executed. Orbital stability is not a force diagnostic.

## Primary sources

1. D. Cremer, *Theoretical determination of molecular structure and conformation. I. The role of basis set and correlation effects in calculations on hydrogen peroxide*, J. Chem. Phys. **69**, 4440 (1978). DOI: https://doi.org/10.1063/1.436434. Author-hosted full text: https://s3.smu.edu/dedman/catco/publications/pdf/JACS_69_4440_1978.pdf. Consult Table I and Table IV separately; the filename's journal abbreviation is misleading, while the paper is in J. Chem. Phys.
2. P. Małyszek and J. Koput, *Accurate ab initio potential energy surface and vibration-rotation energy levels of hydrogen peroxide*, J. Comput. Chem. **34**, 337–345 (2013); published online 10 October 2012. DOI: https://doi.org/10.1002/jcc.23137. Primary page: https://onlinelibrary.wiley.com/doi/10.1002/jcc.23137.
3. J. Wellendorff et al., *Density functionals for surface science: Exchange-correlation model development with Bayesian error estimation*, Phys. Rev. B **85**, 235149 (2012). DOI: https://doi.org/10.1103/PhysRevB.85.235149. Publisher: https://journals.aps.org/prb/abstract/10.1103/PhysRevB.85.235149. The published article is reproduced in the author's thesis PDF, https://backend.orbit.dtu.dk/ws/files/51454880/Jess_Wellendorff.pdf; relevant discussion is on PDF page 178 (zero-based page 177), in the embedded article, and also on PDF page 98 in the thesis discussion.
4. PySCF, *Coupled-cluster theory*: https://pyscf.org/user/cc.html. Accessed 29 November 2026.
5. PySCF CCSD implementation, including `get_t1_diagnostic` and `get_d1_diagnostic`: https://pyscf.org/_modules/pyscf/cc/ccsd.html. Accessed 29 November 2026.
6. T. J. Lee and P. R. Taylor, *A diagnostic for determining the quality of single-reference electron correlation methods*, Int. J. Quantum Chem. **36**, S23, 199–207 (1989). DOI: https://doi.org/10.1002/qua.560360824. Primary page: https://onlinelibrary.wiley.com/doi/10.1002/qua.560360824.
7. C. L. Janssen and I. M. B. Nielsen, *New diagnostics for coupled-cluster and Møller–Plesset perturbation theory*, Chem. Phys. Lett. **290**, 423–430 (1998). DOI: https://doi.org/10.1016/S0009-2614(98)00504-1. Primary page: https://www.sciencedirect.com/science/article/pii/S0009261498005041.

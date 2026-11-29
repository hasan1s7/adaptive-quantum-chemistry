# Executed results: peroxide basis and reference sensitivity

The original minimal-basis preference does not survive this basis stress test. On the same 13 fixed geometries, the sampled reference minimum moves from 180° in STO-3G to 120° in cc-pVDZ and cc-pVTZ. The declared screening rules also make different decisions when their source basis and comparator basis differ. These are deterministic results on one exposed molecule, not evidence of a new molecular mechanism or a generally calibrated screening method.

Every number below is derived from [analysis.json](analysis.json), with the complete executed records in [raw_results.json](results/raw_results.json). The [frozen protocol](protocol.json), [freeze seal](freeze.json), [execution ledger](results/run_completion.json), [energies export](energies.csv), and [verification report](verification.json) accompany the results.

## Execution and provenance

The run completed on 2026-11-29 at 18:27:54 UTC. All 39 primary geometry–basis cases completed: 13 each in STO-3G, cc-pVDZ and cc-pVTZ, yielding 195 new primary method records. One separately retained feasibility case and six grid-sensitivity cases add 24 new checking records. The 219 new records arise from 13 unique fixed geometries of one molecule; they are not independent chemical observations. The analysis adds 52 archived STO-3G FCI/DFT records for a total of 247 rows.

The timing-only roster rule selected the full 13-point cc-pVTZ roster. No numerical attempt failed, no continuation retry was needed, and no frozen protocol or runner amendment occurred. The analysis code also matches its recorded seal. The scientific protocol was frozen before execution; the analysis implementation was sealed after execution began and before the analyst inspected new numerical energies. This is a local freeze, not external preregistration.

## Reference shape and minimum

All energies in this table are kcal/mol. “Skew minus trans” means the lowest sampled energy among 90°, 105°, 120° and 135°, minus the energy at 180°. A negative value favors that sampled skew region. The common 90° anchor is used only for relative curve comparisons.

| Basis and comparator | Sampled minimum | Skew minus trans | 0° minus 90° |
|---|---:|---:|---:|
| STO-3G FCI, archived | 180° | +0.060754 | 7.795557 |
| STO-3G CCSD(T), new bridge | 180° | +0.063487 | 7.796384 |
| cc-pVDZ CCSD(T) | 120° | −0.980737 | 8.142651 |
| cc-pVTZ CCSD(T) | 120° | −1.214494 | 7.877837 |

The new STO-3G CCSD(T) bridge differs from the archived STO-3G FCI curve by at most 0.007379 kcal/mol after both are anchored at 90°. Both prefer 180°. The larger-basis shift therefore cannot be explained simply by substituting CCSD(T) for FCI in the minimal basis. This bridge does not bound the error of CCSD(T) in the larger bases.

All six new cc-pVDZ methods prefer the sampled 120° geometry. At cc-pVTZ, PBE prefers 105°; RHF, PBE0, B3LYP, CCSD and CCSD(T) prefer 120°. The cc-pVTZ CCSD(T) gap between 105° and 120° is only 0.008489 kcal/mol. Neither point identifies an optimized torsional minimum: the geometry roster is rigid and sampled every 15°.

## Functional spread does not supply a coverage guarantee

The functional envelope is the range of the PBE, PBE0 and B3LYP energies after each curve is anchored at its own 90° value. It has no nominal confidence or coverage level. The following discrepancies concern the high-energy 0° point, which is outside every declared near-minimum competitive set.

| Basis / comparator | Envelope width at 0° | Comparator distance outside envelope at 0° | Non-anchor points outside envelope |
|---|---:|---:|---:|
| STO-3G / FCI | 0.142560 | 0.617548 | 9 of 12 |
| STO-3G / CCSD(T) | 0.142560 | 0.616720 | 9 of 12 |
| cc-pVDZ / CCSD(T) | 0.042381 | 0.022338 | 6 of 12 |
| cc-pVTZ / CCSD(T) | 0.076870 | 0.131904 | 7 of 12 |

The discrepancy becomes smaller than the original minimal-basis example but changes nonmonotonically with basis. The cc-pVDZ-to-cc-pVTZ change in the CCSD(T) 0°–90° contrast is −0.264814 kcal/mol. This is neither evidence of complete-basis convergence nor proof that the original discrepancy vanishes. An error at the high-energy cis geometry is also distinct from omitting a near-minimum candidate; that decision endpoint is reported separately below.

## Complete competitive-set retention

The cc-pVTZ CCSD(T) competitive sets are:

| Tolerance δ, kcal/mol | All sampled candidates within δ of its minimum |
|---:|---|
| 0.1 | 105°, 120° |
| 0.5 | 90°, 105°, 120°, 135° |
| 1.0 | 90°, 105°, 120°, 135°, 150° |

All three tolerances were specified before calculation. A screen passes complete-set retention only if it retains every member of the relevant set. Retaining the exact minimum or any acceptable candidate is a different, weaker endpoint; all three are provided in the 216-row policy table in the analysis bundle.

The union of three functional windows and unanimous-dominance rule produce the same retained sets in these executed comparisons. That coincidence does not establish a new algorithmic property; the two rules are retained because both were specified in the protocol.

| Source basis | δ | Retained by union / unanimous rule | Omitted cc-pVTZ competitive angles | Component cost / full TZ reference |
|---|---:|---|---|---:|
| STO-3G | 0.1 | 120°, 135°, 150°, 165°, 180° | 105° | Unavailable |
| STO-3G | 0.5 | 105°, 120°, 135°, 150°, 165°, 180° | 90° | Unavailable |
| STO-3G | 1.0 | 90°, 105°, 120°, 135°, 150°, 165°, 180° | None | Unavailable |
| cc-pVDZ | 0.1 | 105°, 120° | None | 1.5396 |
| cc-pVDZ | 0.5 | 105°, 120°, 135°, 150° | 90° | 1.6976 |
| cc-pVDZ | 1.0 | 90°, 105°, 120°, 135°, 150°, 165°, 180° | None | 1.9201 |
| cc-pVTZ | 0.1 | 105°, 120° | None | 7.0030 |
| cc-pVTZ | 0.5 | 90°, 105°, 120°, 135° | None | 7.1648 |
| cc-pVTZ | 1.0 | 90°, 105°, 120°, 135°, 150°, 165° | None | 7.3236 |

At δ=0.5, the 90° geometry lies 0.596974 kcal/mol above the cc-pVDZ CCSD(T) minimum and 0.459859 kcal/mol above the cc-pVTZ minimum. Its membership changes as the comparator basis changes. The union screen formed from cc-pVDZ functionals omits it when evaluated against the cc-pVTZ set. This is a concrete basis-transfer failure on the specified threshold and roster, not an estimate of a failure probability on other molecules.

A simpler declared policy can do better in a particular operating point: cc-pVDZ PBE0 top-2 retains both cc-pVTZ competitive candidates at δ=0.1 with a component-cost ratio of 0.607941. At δ=0.5 it omits 90° and 135°. No policy was selected or tuned using these results, and the full tables include every declared policy at every tolerance.

## Numerical diagnostics and timing

All 195 primary method records converged. All 117 primary SCF method records report internal and external orbital stability. The maximum T1 diagnostic is 0.008914 and the maximum D1 diagnostic is 0.026569 across the new correlated records; none crosses the prespecified warning thresholds. These diagnostics do not certify energy accuracy. CCSD(T) remains an approximate, nonvariational comparator.

The 18 grid-level-5 DFT probes cover 0°, 90° and 120° in cc-pVDZ and cc-pVTZ. Their largest absolute grid-5-minus-grid-4 energy change is 0.000038407 kcal/mol; the largest change in the probed 0°–90° contrasts is 0.000033386 kcal/mol. These checks support numerical grid stability at the probed points, not a full-roster grid-5 result or an error bound.

| Instrumented work | Wall seconds |
|---|---:|
| Primary cases | 1233.079 |
| Separate feasibility case | 85.190 |
| Grid sensitivity cases | 70.779 |
| Whole run, including bookkeeping | 1389.153 |

The run used four computational threads. Installation, Python import startup and postprocessing are excluded. All failures and retries would have remained in the raw ledger; none occurred.

The cost replay charges measured SCF attempts and orbital stability, required RHF/CCSD/triples dependencies, and policy overhead. Whole-case construction, file output and small diagnostic overhead are retained in the run ledger and not separately assigned to a policy. Three-functional workflow costs are 182.533 seconds in cc-pVDZ and 902.895 seconds in cc-pVTZ; the corresponding complete correlated reference workflows cost 12.750 and 131.852 seconds. Orbital stability work dominates much of the DFT time here. These ratios are not a general comparison of bare DFT and CCSD(T) evaluation costs, and the replay is not an executed adaptive production schedule. Archived STO-3G timings are not mixed with this run's cost measurements.

## What the study establishes

The minimal-basis surface is not a stable target for this particular molecular decision. Changing the basis changes both the preferred sampled region and the set that a conservative screen must retain. Functional agreement alone does not certify that the target set is preserved, and the cost of obtaining a more elaborate committee must be charged explicitly.

The results do not establish chemical generalization, a complete-basis or experimental energy surface, optimized conformers, forces, dynamics, independent validation, calibrated uncertainty, or certified CCSD(T) accuracy. The accompanying ten verification checks establish source and record consistency and reproduce the reported endpoints; they do not replace those missing scientific validations.

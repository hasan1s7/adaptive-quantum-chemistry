# Independent review of competitive-set replay

**Outcome: no material numerical or leakage defect found.** Reviewed `audit_competitive_sets.py`, its protocol and `outputs/competitive_audit.json`. No quantum calculations were rerun.

## Executed diagnostic checks

The reviewer script `review_competitive_code.py` passes 360 deterministic quarter-integer prediction cases covering one through eight candidates, three operating tolerances, per-model additive offsets and exact triangle inequalities. It also checks a strict graph/union counterexample, perturbation of evaluation reference labels, all 1,725 detailed row accounts, and every reported historical-partition/tolerance aggregate. Results are in `competitive_code_review.json`.

## Mathematics and leakage

For complete edges `w(u,v)=max_m[p_m(v)-p_m(u)]`, each model's difference telescopes, so `w(u,v)<=w(u,k)+w(k,v)`. Every longer path is consequently no tighter than the direct edge. Closing this graph adds no information. Exclusion of i is equivalent to existence of j with `p_m(i)-p_m(j)>delta` for every method m, with the implementation's common numerical tolerance added consistently. The code's graph/unanimous-dominance equivalence is correct.

This statement is limited to the complete ensemble-max graph **before additional observations or other constraints**. It must not be generalized to sparse graphs, new justified bounds, or graphs augmented by reference observations. Nor should this elementary equivalence be promoted as a novel shortest-path result.

The graph is a superset of the union screen, not necessarily identical to it: predictions A=(0,5), B=(5,0), C=(3,3) at delta=0 retain A,B under the union and A,B,C under unanimous dominance. In the actual oxide replay, the graph's only additional retained input is `wbm-1-37037` in `Ge1O2`; it is noncompetitive under the recorded reference. Thus the graph retains 224 instead of 223 inputs without improving any reported retention outcome.

All screens receive only candidate IDs and prediction values. FCI/reference labels enter the evaluation after selections are fixed. The quantum loader removes a fixed per-method constant for conditioning; every implemented policy is invariant to such offsets. Fixed original deltas are respected: 0.020 eV/atom for oxides, and 0, 0.001, 0.005 Hartree for molecular scan panels. No unit conversion mixes these endpoints.

## Median baseline definition and comparison fairness

The median baseline computes each model's gap to its own predicted minimum, then the candidate-wise median of those gaps, then retains a window **above the smallest candidate median**. It is valid and leakage-free, but is not simply a majority vote over the original per-model windows. State that exact formula in the manuscript.

Fixed delta does not make policies risk matched. The output supports descriptive finite-cohort Pareto comparisons, not an independently calibrated equal-risk performance claim. A strongest comparator chosen after inspecting this exposed cohort must remain labeled as hindsight development evidence. The median adds no observed aggregate advantage over the MACE window here: MACE retains 202 with 190 competitive inputs in 91 complete pools; median retains 205 with the same aggregate retention outcomes. Their actual sets differ, so this is aggregate, not pointwise dominance.

The complete ensemble window has 95/103 complete-pool successes at 223 inputs; CHGNet's single-model window has 92/103 at 200. Neither number alone is proof of the globally best policy because the costs and failure counts differ. At zero observed pool failure, retain-all is still the tested safe fallback on these labels.

The archived cost comparison is internally consistent: three primary DFT workflows took 122.15870614 recorded seconds; complete original-plus-retry RHF/FCI workflows including diagnostics took 21.340448912 seconds. The 5.72428 ratio is valid for these archived tiny-system workflow components. It is not a general computational scaling result, a new timing measurement, or an acquisition-policy speedup.

## Denominators and inference

There are 15 policy rows per condition, 1,545 oxide rows and 180 molecular rows. The 115 conditions mean 103 oxide pools plus four molecular panels at three tolerances; they are not 115 independent systems. The two H2 basis panels share a physical molecular system. Similarly, the separate 213-pair diagnostic comprises dependent contrasts of the same 43 case records; neither that code nor this review treats the pairs as independent. Any manuscript should retain this explicit warning.

## Suggested correction in prose, not code

Use “no added screening information from closure of the initial complete ensemble-max graph” rather than “graph certificates have no value.” Use “median of model-minimum-centered scores” rather than “median energy” or “majority vote.” Keep equality of an observed outcome separate from calibrated equal-risk comparison. The implementation requires no numerical correction on the pinned inputs reviewed here.

# Referee audit: certificates, adaptive cost and terminal verification

## Verdict

**The conditional mathematics is sound, but neither graph closure nor a boundary-oriented acquisition score has established an advantage over the appropriate cheap comparator.** The original graph construction is algebraically equivalent to a simple unanimity screen. A query guard removes an avoidable cost penalty, but after that repair the simple predicted-energy order beats boundary acquisition in both valid-bound synthetic scenarios. A complete terminal-verification audit also removes a misleading apparent acquisition benefit under misspecified bounds.

This report contains **theory**, **diagnostic** results executed on frozen synthetic inputs, and a small **verified implementation** repair classified as a diagnostic. No DFT, MLIP inference, physical force calculation, paid computation, publication or outside communication was performed. All toy pools and existing physical pools are exposed development evidence. The original protocols and outputs were not modified.

## 1. Theory: what the graph construction really computes

Let the complete directed graph have weights

\[
w_{ij}=\max_m\{f_m(j)-f_m(i)\}.
\]

For any intermediate node k,

\[
w_{ij}\leq w_{ik}+w_{kj}
\]

by subadditivity of the maximum. Repeating this argument along every path shows that no multiedge path is shorter than the direct edge. Therefore its shortest-path closure is the original weight matrix. The robust difference-bound test retains i exactly when there is no j for which every model predicts

\[
f_m(i)>f_m(j)+\delta.
\]

Thus this **complete ensemble-maximum graph is exactly a unanimous-dominance screen**. Calling its Floyd–Warshall evaluation a more informative uncertainty method is unjustified. A direct O(M n²) comparison gives the same retained set, with no cubic graph overhead. This equivalence applies to this specific edge construction; graph closure can become useful for genuinely heterogeneous or sparse constraints and additional relative-reference information.

The union of individual model δ-windows is contained in this graph set. The inclusion can be strict: with two methods predicting (0,2,1) and (2,0,1), δ=0, the union retains candidates 1 and 2, while the graph also retains candidate 3. Candidate 3 is never either method's minimum, but neither of the first two candidates unanimously dominates it. More retained candidates can reduce misses, but that is a cost–retention tradeoff rather than a free advantage.

The already-written general difference-constraint certificate theorem is correct: for a nonempty feasible graph, i can be δ-optimal iff every d(i,j)≥−δ over candidate j. Its proof by adding j→i edges is sound, including the exclusion of the auxiliary energy-zero node from competition. With only relative constraints, the first absolute observation fixes a gauge and cannot change the retained set. An empty feasible set must be reported as a conflict, not as successful exclusion.

The earlier rectangular theorem is also correct: retain i iff L_i≤min_j U_j+δ. The strict rejection inequality is essential to preserve boundary ties. Its minimality is relative to the stated rectangle and simultaneous coverage, not to every chemically possible potential.

**Executed diagnostic checks:** 120 independently generated model-score arrays, three fixed δ values, direct graph versus unanimous comparisons, closure identities, and union inclusion passed. These are implementation checks of algebra, not scientific novelty or physical calibration.

## 2. Theory: a guard against needless reference work

Let C_t be nested, nonempty feasible sets, R_t their exact robust retained sets, Q_t the acquired references, and R_0 the initial robust set. Nestedness gives R_t⊆R_0. If acquisitions are restricted to the current unqueried retained set, Q_t⊆R_0 as well. Hence

\[
|Q_t\cup R_t|\leq |R_0|.
\]

The right side is the unit-cost work needed to verify the initial shortlist directly. This is a simple nonworsening guard, conditional on nested updates. It is not a statement about wall time, failed jobs, nonuniform reference costs, or improved physical coverage. A known fixed positive cost per candidate gives the corresponding weighted inequality; unknown runtimes require actual accounting.

For independent rectangular intervals, querying an already excluded candidate cannot tighten the minimum upper bound: its lower bound already exceeds that threshold by more than δ. Such a query supplies no screening information within that model. For correlated uncertainty sets, an excluded candidate may still inform another candidate, so the claim about zero information does not generalize; the set-inclusion guard still gives its stated cost bound.

Under invalid bounds, a conservative fallback can enlarge R_t. The nonworsening bound then no longer applies. Restricting queries to current retained candidates can also hide the very omissions needed to reveal misspecification. Efficiency and error detection are distinct objectives.

## 3. Executed diagnostic: frozen synthetic inputs and fair stopping

The source `run_research.py` was recovered from the earlier public branch and exactly matches the frozen code hash `2ce1542250a0766e64e832b7874dde916fec5f015425d7add0d379c8a503ca3d`. The source and test hashes match the original v3 protocol. The fixed generator, seed 20261128, 256 pools per mechanism, 16 candidates, and δ=0.020 were preserved. There are 512 distinct generated pools, with offset pools reused under deliberately misspecified bounds. All 12 archived full-cohort mechanism aggregates match exactly, as do the saved first-pool scores and labels. The canonical generated-input hash is `ce1c20c706050fc31ef4b8246d814dc55aa439314aae6bc906711004ae2d9d06`.

A separate diagnostic protocol was written before executing the revised policies. It preserves the original fixed-budget experiment, and instead treats the same budgets 0,1,2,4,8 as **maximum acquisitions**, stopping when no unqueried retained candidate remains or a breach triggers full fallback. The original boundary, widest, predicted-energy and seeded-random scores are unchanged; only the permissible query domain and stopping are changed. A fifth diagnostic score estimates the correct one-step unique verification cost under the same hypothetical uniform-in-interval scoring assumption. It stops when no candidate has positive predicted cost reduction. That uniform assumption is not a calibrated chemical posterior.

At maximum acquisition budget four:

| Rule | Valid shared offsets: mean total lookups | Valid shared curvature: mean total lookups |
|---|---:|---:|
| Verify initial robust shortlist, no acquisitions | 6.94140625 | 3.49218750 |
| Archived fixed-budget boundary | 5.63281250 | 4.17187500 |
| Archived fixed-budget predicted-energy order | 5.76953125 | 4.21484375 |
| Guarded boundary | 5.57421875 | 3.19921875 |
| Guarded predicted-energy order | **5.51171875** | **3.10546875** |
| Guarded one-step unique-cost score | 5.50390625 | 3.10546875 |

Each valid-bound row preserves all competitive inputs in 256/256 pools. Costs count successful synthetic reference lookups, including all final retained inputs that still need verification. They are not measured quantum costs.

The boundary score loses to the simple predicted-energy order by 16 total lookups over the offset cohort and 24 over the curvature cohort. On curvature, boundary uses more work in 23 pools, ties in 233 and wins in none. On offsets, it wins in four, ties in 235 and loses in 17. The revised one-step cost score saves only two lookups over 256 offset pools at budget four and ties predicted-energy ordering on curvature. At budget eight it saves four offset lookups. These small exposed-toy differences do not establish a robust acquisition advantage.

This is also a method-ranking reversal: the archived mandatory four-query comparison favors boundary over predicted-energy order, whereas sensible stopping and eligibility favor the cheap ordering. Mandatory acquisition of already excluded or fully resolved candidates creates an artificial disadvantage for the baseline.

The guard itself is useful: for all 23,040 valid-scenario, policy and intermediate-step checks in the replay, the acquired-plus-retained set stayed within the original retained set and the competitive set survived. The full replay comprised 3,840 guarded policy paths, 19,200 budget checkpoints and 11,327 acquisition lookups. These are counts of a simulation, not independent chemical samples.

## 4. Terminal verification reverses an incomplete misspecification comparison

The first diagnostic measured screening retention before inspecting unqueried members of the final shortlist. That stage distinction matters. Under misspecified bounds, the one-step cost score had only 91/256 complete shortlists and a nominal work count of 5.5703125. Presenting this as the final outcome of a verified workflow would be incomplete.

A second, separately versioned protocol completes the workflow: commit the shortlist, query its unqueried members in fixed index order, test each new label against its original interval, and fall back to all 16 candidates on any observed breach. Omitted candidates are queried only after a detected breach. Pre-acquired labels are counted once. The original diagnostic is retained unchanged.

| Rule, misspecified scenario | Complete pools before terminal stage | Complete pools after terminal stage | Mean final unique work |
|---|---:|---:|---:|
| No acquisition, verify initial shortlist | 46/256 | 253/256 | 15.828125 |
| Guarded boundary, max budget four | 253/256 | 253/256 | 15.828125 |
| Guarded predicted-energy order, max budget four | 253/256 | 253/256 | 15.828125 |
| Guarded one-step unique-cost score, max budget four | 91/256 | 253/256 | 15.828125 |

All five policy rules at all five maximum budgets produce exactly the same final per-pool retained set, total work and complete-retention outcome as the no-acquisition terminal comparator: 6,400 per-pool comparisons, zero differences. Therefore acquisition has **no demonstrated final benefit on this misspecified toy scenario**. The apparent preterminal cost saving disappears when verification and fallback are included.

In 253 pools, the terminal procedure detects a breach and eventually purchases all 16 references. Three pools remain silent failures despite every purchased label passing its original interval: pool 104 retains candidates [0,8] and misses competitive candidate [14]; pool 203 retains [5] and misses [3,13]; pool 212 retains [0] and misses [7,15]. Their detailed action traces are saved. Full retention would achieve 256/256 with mean work 16; the observed three failures buy only 0.171875 fewer calls on average. This does not justify a zero-miss claim.

The terminal audit comprises 19,200 counterfactual terminal branches, covering the predeclared policy/budget comparisons, and 161,338 synthetic lookup calls across those branches. It does not create additional physical data or independent generated pools.

## 5. Theory: why a hidden omitted input can always remain unsafe

With no valid restrictions on unobserved reference labels, suppose an input i belongs to neither the queried set nor the returned retained set. Change only its unobserved energy to be lower than every other energy. The complete observation transcript and policy decision remain unchanged, but i becomes competitive and is missed. Therefore a worst-case zero-miss guarantee over unrestricted energy vectors requires Q∪R to contain every input. If final verification is mandatory, that means n unique reference lookups. Useful savings require defensible constraints, a specified nonzero failure risk, or a scientifically weaker endpoint. This is a transparent no-go argument, not a claimed new theorem.

The smooth force/energy counterexample in the recovered manuscript is appropriately limited: positive-order derivatives in separated local regions do not identify relative additive constants. Global force information on a connected path would identify energy differences by integration. The counterexample is a statement about the stipulated function class, not a claim that arbitrary smooth perturbations are Coulombic Born–Oppenheimer surfaces. A finite-basis FCI comparison is not a complete-basis or experimental truth certificate.

## 6. Implementation repair and tests

The graph API accepted `numerical_tolerance=NaN`. Because IEEE comparisons with NaN are false, a feasible graph containing a single candidate returned an empty retained set and a false self-exclusion witness. This is a real unsafe failure mode of the public API, although the saved research used finite default tolerances and is unaffected. The repaired `closure` method rejects nonfinite or negative numerical tolerances. The source before/after hashes are in `THEORY_JOURNAL.json`.

Seven referee tests passed: nonfinite tolerance rejection, complete-ensemble graph equivalence, strict union/graph inclusion example, independent quadrature of the unique-cost score, guarded validity/cost invariants, stopping before an excluded candidate, and a silent hidden-bound counterexample. Three additional terminal tests passed: omitted labels stay unqueried without a breach, a detected terminal breach forces and charges full fallback, and pre-acquired labels are counted once.

## 7. Manuscript corrections and proposed next gate

The revised paper should state the graph equivalence and the acquisition loss plainly. The contribution currently supported is a reproducible referee audit that distinguishes sound conditional inference from invalid uncertainty premises and incomplete cost accounting. It has not established a novel universal potential, a physically validated force detector, general calibration, or a better acquisition policy.

Retain the previous group-level conformal result only with its exact conditions: training separate from calibration, identical score construction, exchangeable whole groups, and group membership/candidate sampling defined consistently. Marginal per-candidate coverage cannot justify simultaneous candidate-set safety, and arbitrary chemical shift breaks the exchangeability premise. Adaptive observations can safely intersect an initially valid simultaneous set, but recalibration on adaptively selected observations requires a separate argument.

**Proposed:** recover the actual separately registered matched-geometry force protocol before that study proceeds. The next empirical gate is a defensible simultaneous uncertainty construction on untouched molecular or chemical-system groups that beats predicted-energy ordering and verify-all after terminal checks, failed jobs and actual costs are included. The present synthetic fixes are implementation hygiene and diagnostic evidence; they do not satisfy that gate.

## Reproduction

The commands use the hash-verified historical source without changing it:

```sh
python guarded_replay.py --frozen-source /path/to/run_research.py \
  --archived-results /path/to/research-results.json.gz \
  --output reproduced_guarded.json
python terminal_audit.py --frozen-source /path/to/run_research.py \
  --inputs frozen_synthetic_inputs.json.gz --v1 reproduced_guarded.json \
  --output reproduced_terminal.json.gz
ERKIDU_REPO=/path/to/erkidu ERKIDU_FROZEN_SOURCE=/path/to/run_research.py \
  python -m unittest -v test_referee_theory test_terminal
```

`guarded_summary.json` and `terminal_summary.json` contain all fixed-budget aggregate comparisons. Their full compressed result companions preserve per-pool outcomes, terminal action traces and missed candidates. `cost_protocol.json` and `terminal_protocol.json` record the staged analysis decisions. No original scientific operating point was altered.

# Relative-energy observability and conservative candidate retention

## Referee assessment

The existing oxide work is a reproducible retrospective audit; the constructed acquisition work is an assumption-controlled numerical experiment. Neither establishes a new physical mechanism, a chemically calibrated uncertainty estimator, or a general compute-saving method. The forthcoming matched-geometry HF/DFT/FCI calculations can add real electronic-structure evidence. They will remain a small finite-basis method-comparison study unless a stronger result survives independent evaluation.

One precise contribution worth testing is **an observability-aware certificate for retaining every near-optimal candidate, with explicit relative-energy constraints, rejection witnesses, and complete reference accounting**. Its substantive empirical question is whether informative, defensible relative-error bounds and a modest number of references can remove more downstream work than the strongest simple comparator while preserving the specified candidate set. Mathematical priority is not established. The graph machinery and the all-near-optimal objective are already known; the possible contribution is their chemically valid formulation, implementation, and demonstrated usefulness.

## What the primary literature already establishes

| Prior work | Consequence for an Erkidu claim |
|---|---|
| Mason, Jain, Tripathy and Nowak, *Finding All ε-Good Arms in Stochastic Bandits*, NeurIPS 2020 [1] | Identifying all near-optimal options is an established objective. Their stochastic repeated-sampling setting is different from deterministic reference-energy lookups, so its guarantees cannot simply be relabeled as chemical guarantees. |
| Dechter, Meiri and Pearl, *Temporal constraint networks*, 1991 [2] | Difference inequalities, negative-cycle feasibility, and shortest-path closure are classical. The characterization below is a self-contained application, not a new graph algorithm. |
| Deng and colleagues, *Systematic softening in universal machine learning interatomic potentials*, 2025 [3] | Shared physical deficiencies across M3GNet, CHGNet and MACE-MP-0 have already been studied. Showing another shared discrepancy alone does not establish novelty. |
| Kurban and Kurban, *Materials foundation models fail together: Correlated errors and collective blind spots*, DOI 10.1016/j.commatsci.2026.115153 [4] | This directly overlaps the shared-error thesis and evaluates agreement, disagreement and threshold-aware alternatives. The currently accessible institutional record assigns a January 2027 issue; an earlier online-publication date was not independently established in this review. |
| Perez and colleagues, *Uncertainty quantification for misspecified machine learned interatomic potentials*, 2025 [5] | Model misspecification is already an explicit UQ research target. A committee need not span errors caused by its shared model class. |
| Ho, Ortner and Wang, *Flexible uncertainty calibration for machine-learned interatomic potentials*, 2026 [6] | Environment-dependent calibration is active prior work. A raw ensemble envelope is not automatically a calibrated interval. |
| Vandermause and colleagues, *On-the-fly active learning of interpretable Bayesian force fields for atomistic rare events*, 2020 [7] | Selecting first-principles calculations using predictive uncertainty is established. Erkidu must identify a narrower decision or demonstrate a better comparison. |

## 1. Define the decision and remove the irrelevant gauge

Let a finite, fixed-composition candidate pool have reference energies E=(E₁,…,Eₙ), computed under one declared geometry/reference protocol. For a prescribed δ≥0, define

\[
S_\delta(E)=\{i:E_i\leq\min_j E_j+\delta\}.
\]

A retained set R is safe for this target if Sδ(E)⊆R. This is an input-retention target. It does not by itself identify distinct relaxed phases, thermodynamic populations, or experimental accessibility.

For any scalar a, Sδ(E+a1)=Sδ(E). A constant offset shared by every candidate is therefore harmless to this decision. The relevant failure is a **candidate-dependent or basin-dependent offset shared across models**. Describing every common offset as a ranking failure confuses a nuisance energy zero with a physical error.

For methods fₘ, report pairwise differences fₘ(i)−fₘ(j), or differences from a fixed, predeclared anchor. Each method may have its own additive energy zero. Do not compare a model-relative prediction directly with an absolute reference energy.

## 2. Smooth, confining counterexample to local-derivative identification

Define η(t)=0 for t≤0 and η(t)=exp(−1/t) for t>0. Set

\[
s(x)=2\frac{\eta(x+1/2)}{\eta(x+1/2)+\eta(1/2-x)}-1.
\]

The denominator is positive everywhere. This function is C∞, equals −1 for x≤−1/2, equals +1 for x≥1/2, and lies in [−1,1]. Let

\[
V_0(x,y)=(x^2-1)^2+\kappa y^2,\qquad
V_b(x,y)=V_0(x,y)+b\,s(x),\quad\kappa>0.
\]

**Proposition 1.** Every Vb is smooth and confining. At both wells (−1,0) and (1,0), all derivatives of positive order agree with V₀ throughout a neighborhood. Nevertheless,

\[
V_b(1,0)-V_b(-1,0)=2b.
\]

**Proof.** The added term is constant on neighborhoods of the two wells, so every positive-order derivative there vanishes. The well energies are respectively −b and +b. Since V₀≥0 and |s|≤1, Vb≥−|b|; because a bounded perturbation cannot remove V₀'s growth at infinity, Vb remains confining. The lower-energy well attains −|b|. ∎

If all committee models equal V₀, their predictions and disagreement are identical for every possible reference surface Vb. Even observing the exact reference forces and Hessians around the two wells does not identify b. An absolute energy observation at the left well still leaves the right–left difference unconstrained if an additional global energy constant is unknown: choose the global constant to keep the left energy fixed while varying b.

**Limits.** This is an observability statement for a stated smooth-function class. It is not a claim that every Vb is the Born–Oppenheimer surface of a Coulombic molecule. Exact analyticity plus exact function information on an appropriate connected domain supplies extra structure; practical finite force/Hessian samples do not supply that information. For a globally confining real-analytic finite-jet example, use V₀=(x²−1)²+κ(x²−1)⁴ and add b(15x/8−5x³/4+3x⁵/8). The first two derivatives still agree at x=±1 while their relative energies change. Higher derivatives and neighborhood forces then differ, and no claim about all local derivative orders is made.

## 3. What connects otherwise unobserved basin offsets?

Suppose local observations identify a potential separately in K disjoint observed regions only up to constants b₁,…,bK. A measured pairwise energy difference imposes one linear constraint on their constants. For an exact pairwise-observation graph with c connected components, its incidence matrix has rank K−c; offsets remain free by one additive constant per component. Connectedness identifies all relative constants, and a spanning tree uses K−1 pairwise differences.

An absolute point-energy query is a different action. With no known reference anchor or cross-basin constraints, one query fixes one basin constant. K basins require K such queries to identify all relative constants in the worst case: after K−1 absolute observations, the remaining basin may move independently of the others. With one already measured and charged anchor, K−1 **additional** queries suffice. This is an identifiability statement, not a requirement for safe retention: retaining every candidate always avoids false exclusions without any query.

## 4. Smallest safe retained set under difference bounds

Represent simultaneous relative-energy constraints by a directed graph. An edge u→v with weight w asserts

\[
E_v-E_u\leq w.
\]

Assume the constraint set C is nonempty. Let d(u,v) be the shortest-path distance, allowing +∞ when no path exists. Feasibility is equivalent to the absence of a negative cycle [2]. Let I denote the physical candidate nodes; any auxiliary energy-zero node is excluded from I.

**Proposition 2.** Candidate i∈I can be δ-optimal for at least one energy vector in C if and only if

\[
d(i,j)\geq-\delta\quad\text{for every }j\in I.
\]

Consequently,

\[
R_\delta(C)=\{i\in I:\min_{j\in I}d(i,j)\geq-\delta\}
\]

is the smallest retained set that is safe for **every** admissible energy vector.

**Proof.** Any feasible vector satisfies Ej−Ei≤d(i,j). If i is δ-optimal, it also satisfies Ej−Ei≥−δ, proving necessity. For sufficiency, add edges j→i of weight δ for every candidate j. These encode Ei−Ej≤δ. Every newly introduced simple cycle contains at most one new edge, because all new edges end at i. Its weight is at least δ+d(i,j)≥0. Original cycles are nonnegative by feasibility. The augmented graph therefore has no negative cycle and admits an energy vector making i δ-optimal. Every retained i has such a witness, so any set safe for all admissible vectors must include it. ∎

Each exclusion has an inspectable witness: a path i→j with weight less than −δ proves Ei−Ej>δ. The graph supplies a reason for rejecting a candidate, not a calibrated probability that the premise is correct.

For independent absolute intervals Li≤Ei≤Ui, the corresponding familiar condition reduces to retaining i when Li≤minj Uj+δ. Relative constraints can retain correlation information that such a rectangular interval representation discards.

**Gauge corollary.** If C contains only relative constraints, then C is translation-invariant. Intersecting it with a single absolute observation Ea=y cannot change Rδ: any admissible vector can be translated to meet Ea=y without changing any candidate's competitiveness. A claimed improvement after that first observation must come from additional absolute-energy assumptions, not from relative constraints alone.

## 5. Adaptive references preserve a conditional guarantee

Suppose P(E∈C₀)≥1−α is justified by an appropriate simultaneous bound construction. Add only valid constraints from each acquired reference, obtaining Cₜ. On the single event E∈C₀, the true vector remains in every Cₜ, regardless of how queries are selected. Proposition 2 then gives Sδ(E)⊆Rδ(Cₜ) simultaneously at every query time. No independence between candidate errors or between committee models is needed for that implication.

The difficult premise is the probability statement for C₀. Marginal calibration, ensemble agreement, or a lack of observed violations does not prove it. Adaptive reuse of an ordinary calibration sample also needs justification. When a new observation makes the graph inconsistent, report the negative-cycle conflict; do not turn an empty uncertainty set into a vacuous success claim.

For yᵢ±ηᵢ reference uncertainty, introduce an auxiliary zero node 0 with edges 0→i of weight yᵢ+ηᵢ and i→0 of weight −yᵢ+ηᵢ. Paths may traverse node 0, but it is never an energy competitor. Exact observations are the ηᵢ=0 special case. Numerical tolerances and electronic-state uncertainty must remain explicit.

## 6. Reference accounting and the decisive comparison

Under successful unit-cost reference lookups, let Q be the queried set and R the final retained set. If every retained candidate must eventually be reference-verified, total unique calls are

\[
|Q\cup R|=|Q|+|R\setminus Q|.
\]

Counting only |R| ignores discarded acquired references; adding |Q|+|R| double-counts queried retained inputs. Failed jobs, retries, unequal runtimes, diagnostic calculations, and selection overhead require their own measured ledger. Tiny finite-basis FCI calculations may be faster than DFT grid calculations; the reference method is not assumed to be the costliest method.

The cheapest decisive falsification of the proposed acquisition benefit is a frozen, matched-geometry evaluation where the policy is compared with the strongest eligible simple screen at the same retention requirement and with this complete ledger. If the policy cannot improve that tradeoff, its acquisition claim fails even if the resulting shortlist is shorter.

## 7. Proposed empirical analysis of the actual HF/DFT/FCI study

The method-comparison endpoint should remain primary. Do not retrofit an acquisition success claim after viewing the reference curve.

1. Fix geometry, basis, electron number, spin sector, reference state, numerical settings and anchor geometry before the primary scan. Restricted and unrestricted solutions are different methods. Log convergence, stability, spin expectation, and natural occupations where available [8–10].
2. For each declared method m and geometry pair (i,j), compute Δm,ij=fm(i)−fm(j) and ΔFCI,ij=EFCI(i)−EFCI(j). Define the descriptive committee envelope [minm Δm,ij,maxm Δm,ij]. Report signed errors, envelope misses and the largest miss. It is an empirical envelope, with no nominal confidence level.
3. Report failures of unanimous ordering and, for a predeclared δ, candidates excluded by every method's own δ-window that nevertheless lie within the FCI δ-window. Preserve near-boundary numerical ambiguity instead of counting it as a mechanistic discovery.
4. Compare absolute-energy errors with relative-energy errors; a common global offset can inflate the former while leaving the decision unchanged. Conversely, a shared shape error can remain after all offsets are removed.
5. Evaluate a fixed single-method comparator, committee mean/median, model-window union, and retain-all. A retrospectively chosen best method or threshold is an oracle/development comparator, not a deployable selection rule.
6. Treat each molecular curve or declared geometry family as the scientific unit. The many pairs from one curve are dependent; pair count is not an independent sample size. Three molecule families cannot establish broad 95% chemical calibration from their geometry points.
7. Recompute selected Hamiltonians independently from exported orthonormal one- and two-electron integrals using explicit fermion algebra and dense diagonalization. This checks eigensolver/convention agreement; it does not independently validate the integral engine or establish complete-basis accuracy.

H₂ stretching is a numerical and electronic-structure sanity check. H₄ distortions are a stringent small-system correlation stress test. H₂O₂ torsion adds a molecular geometry decision, if completed. These are established kinds of test problems, not discoveries in themselves. FCI is exact only within the declared finite orbital basis and state sector; approximate density-functional energies are not required to obey the same variational ordering against finite-basis FCI.

## Executed mathematical verification

`relative_energy_certificate.py` implements the conditional graph certificate and possible-energy witnesses. `test_relative_energy_certificate.py` compared it with an independent linear-programming feasibility formulation on 160 seeded feasible graphs: 832 candidate-feasibility comparisons and 351 explicitly checked witness vectors passed. Additional checks cover the first-query gauge corollary, shifted energy zeros, adaptive exact observations, inclusive δ boundaries, inconsistent cycles, auxiliary anchors and unique-call accounting. These validate the implementation, not the empirical coverage of chemical uncertainty bounds.

## Executed independent quantum verification

`independent_dense_ed.py` constructs the complete fixed-Nα,Nβ Hamiltonian directly from the exported orthonormal one-electron integrals and chemist-notation two-electron integrals. Creation and annihilation signs are implemented from determinant bit parity. The calculation uses NumPy dense diagonalization and does not import or call a PySCF solver. Nuclear repulsion is added once. Operator self-checks passed for a one-orbital two-electron problem, a one-electron hopping problem, and the analytic two-site Hubbard singlet.

| Exported fixture | Determinants | Independent total energy (Ha) | Absolute difference from PySCF FCI (Ha) |
|---|---:|---:|---:|
| H₂/STO-3G, R=0.74 Å | 4 | −1.1372838344885020 | 8.88 × 10⁻¹⁶ |
| H₄/STO-3G, a=0.80 Å | 36 | −2.0922392552128217 | 0 |
| H₄/STO-3G, a=1.20 Å | 36 | −1.9675498802916613 | 4.44 × 10⁻¹⁵ |

All three fixtures passed the predeclared 10⁻⁹ Ha comparison threshold. The largest independently calculated eigenvector residual norm was 2.77 × 10⁻¹⁵ Ha, and the largest MO orthonormality error was 3.50 × 10⁻¹⁵. The lowest eigenstates in the fixed-Ms=0 spaces had independently calculated ⟨S²⟩ approximately zero. Exact fixture hashes and individual diagnostics are recorded in `independent_quantum_verification.json`.

This is an independent check of second-quantized algebra, spin diagnostics, and diagonalization on the same exported integrals. It does not independently check the integral engine, nuclear coordinates, basis-set convergence, or applicability of the finite-basis Hamiltonian to an experiment.

## Primary references and exact URLs

1. Mason, B.; Jain, L.; Tripathy, A.; Nowak, R. *Finding All ε-Good Arms in Stochastic Bandits.* NeurIPS 33 (2020). https://proceedings.neurips.cc/paper/2020/hash/edf0320adc8658b25ca26be5351b6c4a-Abstract.html
2. Dechter, R.; Meiri, I.; Pearl, J. *Temporal constraint networks.* Artificial Intelligence 49, 61–95 (1991). DOI: 10.1016/0004-3702(91)90006-6. Primary paper: https://www.sciencedirect.com/science/article/pii/0004370291900066 ; author-hosted bibliography: https://ics.uci.edu/~dechter/publications.html ; paper PDF: https://cse.unl.edu/~choueiry/Documents/DechterMeiri-AIJ.pdf
3. *Systematic softening in universal machine learning interatomic potentials.* npj Computational Materials 11, 9 (2025). DOI: 10.1038/s41524-024-01500-6. https://www.nature.com/articles/s41524-024-01500-6 ; author-group PDF: https://perssongroup.lbl.gov/papers/deng-2025_systematic_softening.pdf
4. Kurban, H.; Kurban, M. *Materials foundation models fail together: Correlated errors and collective blind spots.* Computational Materials Science 276, 115153; institutional issue date January 2027. DOI: 10.1016/j.commatsci.2026.115153. Publisher: https://www.sciencedirect.com/science/article/pii/S0927025626006725 ; primary institutional record: https://elmi.hbku.edu.qa/en/publications/materials-foundation-models-fail-together-correlated-errors-and-c/
5. *Uncertainty quantification for misspecified machine learned interatomic potentials.* npj Computational Materials (2025). DOI: 10.1038/s41524-025-01758-4. https://www.nature.com/articles/s41524-025-01758-4 ; author preprint: https://arxiv.org/abs/2502.07104
6. Ho, C. H.; Ortner, C.; Wang, Y. *Flexible uncertainty calibration for machine-learned interatomic potentials.* npj Computational Materials 12, 225 (2026). DOI: 10.1038/s41524-026-02080-3. https://pmc.ncbi.nlm.nih.gov/articles/PMC13322957/
7. *On-the-fly active learning of interpretable Bayesian force fields for atomistic rare events.* npj Computational Materials (2020). DOI: 10.1038/s41524-020-0283-z. https://www.nature.com/articles/s41524-020-0283-z ; author-hosted paper: https://ciqm.harvard.edu/uploads/2/3/3/4/23349210/vandermause2020.pdf
8. PySCF official configuration-interaction documentation: https://pyscf.org/user/ci.html
9. PySCF official self-consistent-field documentation, including stability analysis: https://pyscf.org/user/scf
10. PySCF official FCI API and spin diagnostics: https://pyscf.org/pyscf_api_docs/pyscf.fci.html

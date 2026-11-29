# Erkidu: adversarial research checkpoint

**Working paper:** [When agreement cannot certify an energy decision](paper/Erkidu_Adversarial_Research_Paper.pdf). Hasan Laith and Ahmad Alsheikh; version 0.3, 29 November 2026. This is an author-review draft, not a submitted or peer-reviewed article.

This checkpoint audits recovered research at unchanged operating points. It contains an actual completed adversarial analysis, rather than a reconstruction of the unavailable overnight protocol. Every exposed evaluation pool is development evidence for subsequent changes.

## What changed the conclusion

| Evidence class | Result | Consequence |
|---|---|---|
| Theory | The initial complete graph of maximum model-wise differences already satisfies the triangle inequality. Its retained set equals direct unanimous dominance. | The cubic closure adds no information for this particular construction. Sparse graphs and additional constraints require separate analysis. |
| Diagnostic | On 103 oxide pools, the graph retains 224 inputs; the model-window union retains 223. Both preserve 196/204 competitive inputs, every competitor in 95/103 pools, and an exact recorded minimum in 100/103. | The extra graph input is noncompetitive and rescues no miss. A smaller set alone is not success at complete retention. |
| Executed replay and diagnostic | For the original peroxide 0°–90° contrast, the DFT span is 0.14255989 kcal/mol and the nearest FCI discrepancy is 0.61754792 kcal/mol. Every peroxide anchor leaves some envelope failure; the original contrast survives the archived finer grid. | A shared-error example survives these attacks, within a rigid STO-3G scan. Electronic orbital stability is not nuclear-force validation. |
| Diagnostic | At maximum budget four under valid bounds, guarded boundary acquisition costs 5.57421875 versus 5.51171875 lookups for predicted-energy ordering on offset pools, and 3.19921875 versus 3.10546875 on curvature pools. All retain every competitor. | The adaptive boundary rule loses to the cheap comparator at the same scientific endpoint. |
| Diagnostic | After terminal verification and fallback under misspecified bounds, every tested policy and budget has exactly the same per-pool retained set, cost and success as zero acquisition. Mean cost is 15.828125; complete retention is 253/256. | An apparently favorable intermediate acquisition result disappears when the full workflow is charged. The three remaining failures are silent omitted competitors. Full verification costs 16 and succeeds in 256/256. |
| Executed replay | Archived three-DFT workflows take 122.158706 seconds; complete RHF–FCI workflows including failed attempts, retries and diagnostics take 21.340449 seconds. | There is no favorable acquisition cost hierarchy on this tiny benchmark. These timings are not general FCI-versus-DFT scaling claims. |

The one-step total-cost score produces only a small development improvement over energy ordering: two total offset lookups across 256 pools at budget four and four at budget eight. It ties on the curvature cohort. This does not establish a general acquisition advantage.

## Preserved inputs and scope

- Oxides: 367 candidate inputs, 103 composition pools, 93 chemical-system groups; scientific tolerance 0.020 eV/atom; historical splits unchanged.
- Quantum: 215 primary records, 43 geometry–basis cases and 33 distinct coordinate arrays; original anchors; tolerances 0, 0.001 and 0.005 Hartree. All 145 study file hashes and 172 selected SCF log energies pass. The 213 pair comparisons are dependent transformations, not 213 independent physical experiments.
- Synthetic: the original generator, seed, 512 distinct pools, labels and budgets 0/1/2/4/8 are unchanged. The misspecified scenario reuses the offset pools. Synthetic lookups are not physical calculations.
- No fresh DFT, force evaluation, model inference, basis extension, paid compute or deployment was performed.

The original branch `erkidu/overnight-competitive-sets` and `docs/overnight_2026_11_28/WORK_ORDER.md`, `JOURNAL.json`, `COMPETITIVE_PROTOCOL.json` and `PROTOCOL_SEAL.json` could not be recovered. The separately registered physical force diagnostic therefore remains **proposed/blocked**. This checkpoint has a distinct analysis identity; it does not invent that protocol or claim its next stage was completed. Nabu remains separate.

## Reproduce

Python 3.12 was used. Install the pinned packages in `requirements-audit.txt` into an isolated environment. No quantum backend is required.

From a repository checkout, obtain the pinned public evidence once:

```sh
python research/referee_audit_2026_11_29/prepare_inputs.py --out inputs
```

The companion archive already supplies those ten input files. It does not need network access for verification or replay. From either layout:

```sh
python research/referee_audit_2026_11_29/reproduce_audit.py --verify-only
python research/referee_audit_2026_11_29/reproduce_audit.py --out reproduced
python research/referee_audit_2026_11_29/build_paper.py
```

Use a new output directory for a replay; the runner refuses to overwrite an existing result. `--verify-only` checks hashes, the saved terminal equalities, 24 new unit tests, and the existing independent graph/LP suite. The full replay additionally reproduces and compares all four scientific outputs and independently diagonalizes three exported Hamiltonians. It ignores only top-level code/protocol digest fields when comparing scientific JSON; input hashes and scientific fields are still checked.

The canonical PDF is built with ReportLab and was rendered for page-by-page inspection. Editable TeX is included as an alternative source; it requires a complete XeLaTeX installation with fontspec and DejaVu Serif. The installed TeX executable lacked its format/packages, so that alternative build was not validated. The Python PDF build is validated.

## Files to review

- `analysis_protocol.json`, `quantum/analysis_protocol.json`, `synthetic/cost_protocol.json`, `synthetic/terminal_protocol.json`: the distinct development analyses and observation rules.
- `audit_competitive_sets.py`, `outputs/competitive_audit.json`: reference-free screens and all per-pool outcomes.
- `quantum/`: independent raw-data, anchor, grid and cost audit, with tests and reviewer reports.
- `synthetic/`: guarded and terminal replay code, complete compressed traces, input fixture and exact silent-failure checks.
- `literature/`: primary-source review, bibliography and manuscript blocks.
- `JOURNAL.json`, `outputs/REPRODUCTION_JOURNAL.json`, `METADATA_PRIVACY_AUDIT.json`: provenance, executed validation, release review and limits.

The certificate module additionally rejects NaN, infinity and negative numerical tolerances. A NaN previously permitted false self-exclusion in a one-candidate case. The finite-default archived outcomes are unaffected.

No generic novelty is claimed for shared errors, force integration, uncertainty-driven acquisition, all-near-optimal identification or difference-constraint graphs. The paper positions the narrower contribution against the primary sources, including the close work on correlated failures of materials foundation models.

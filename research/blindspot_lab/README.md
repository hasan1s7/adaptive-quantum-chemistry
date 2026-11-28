# Erkidu Blindspot Lab — executed research extension

This folder contains an **exposed-cohort retrospective screening audit** and a **constructed synthetic acquisition experiment**. It contains no new DFT execution, independent chemical validation, demonstrated commercial saving, or claim of scientific novelty.

## Reproduce

Python 3.10+; standard library only. Run these commands from the repository root. The source automatically locates its adjacent `protocol.json`.

```bash
python research/blindspot_lab/run_research.py --evidence results/decision_engine/oxide_prepared --out /tmp/erkidu-blindspot-reproduction
python -m unittest discover -s research/blindspot_lab -p test_research.py -v
```

The evidence directory must contain `pools.json`, `references_private.json`, `cohort_summary.json`, and `preparation_seal.json`. The script checks the three input-content hashes against the recovered seal before evaluation. The default seed, pool count, endpoint and current source hash must match the protocol. A deliberate new experiment requires an explicitly amended protocol; do not edit a result and call it a rerun.

## Exact result archives

The complete final dataset is stored as `results/dashboard_results.json.gz`. The initial 25-meV sensitivity output is stored separately as `results_25meV_superseded/dashboard_results.json.gz`. Gzip is lossless: `archive_manifest.json` records both compressed and uncompressed hashes and sizes. These archives preserve the exact original JSON bytes; no scientific output changed for publication. The CLI continues to write ordinary `dashboard_results.json` with the same uncompressed hash.

To inspect the saved final result from the repository root without changing the archive:

```bash
python -c "import gzip,pathlib; pathlib.Path('/tmp/erkidu-dashboard-results.json').write_bytes(gzip.decompress(pathlib.Path('research/blindspot_lab/results/dashboard_results.json.gz').read_bytes()))"
```

Then open `/tmp/erkidu-dashboard-results.json`, or load it with a JSON reader. Use the uncompressed SHA-256 in the manifest when comparing a reproduced result.

## 1. What was executed on archived chemical data

The audit uses 103 exposed oxide pools, 367 candidates and 93 chemical-system groups. It preserves the historical pool labels: train 35, calibration 28, test 30, and lithium shift 10. Those labels describe provenance. They do not make this new analysis an untouched evaluation.

The reference competitive set contains every candidate within **20 meV/atom** of its pool's lowest archived reference energy. Across the cohort there are 204 such candidates.

The audit enumerates every attainable common model-energy-window event for each of MACE-MP-0, CHGNet and M3GNet; every attainable event for the union of those windows; top-k for each model through the largest pool size (22); and retain-all. This is 921 policy settings and 94,863 pool-policy evaluations. Threshold events come from predictions, not reference labels. Choosing a threshold from its subsequent performance is nevertheless retrospective selection, not validation.

Model arrays are already anchored within each model's energy frame. The audit compares gaps relative to each model's own minimum. Archived reference energies are scored relative to their own pool minimum. It never inserts an absolute reference energy into a model-anchored interval.

Three endpoints are deliberately separate:

- **Acceptable-candidate presence:** at least one retained candidate lies within the 20-meV reference window.
- **Exact-minimum presence:** at least one reference-energy minimum is retained.
- **Complete retention:** every candidate in the reference window is retained.

M3GNet top-1 scores 103/103, 80/103 and 45/103, respectively. On the historical test subset these are 30/30, 23/30 and 11/30. Top-1 cannot preserve multiple competitive candidates; this is why a customer must justify the complete-set objective before it becomes an adoption endpoint.

Among the enumerated settings, the smallest shortlist that happens to preserve every competitive candidate in all exposed pools retains **330/367 candidates**, with a MACE window of 0.152 eV/atom. That observation excludes only 37 candidates. The threshold was identified with evaluation labels and is not an approved policy. Counts are shortlist workload, not actual reference calls or measured compute savings.

## 2. Synthetic study

Two independently generated collections each contain 256 pools with 16 candidates. A third scenario reuses the first collection with deliberately invalid intervals. These yield 768 scenario-pools, 3,072 executed policy paths, 15,360 budget checkpoints, and 24,576 exact **synthetic** oracle calls across replays.

Each pool has three models with candidate-specific shared error plus small model-specific noise. In the basin-offset scenario, the shared energy error is locally constant in coordinates: local force and curvature errors are exactly zero despite incorrect relative energies. In the curvature scenario, the shared error comes from a multiplicative error in harmonic curvature. The evaluator reports those mechanisms; policy functions do not receive true energies, forces or curvatures.

The valid intervals contain every reference energy by construction, using the generator's known bounded-error support. This is a mathematical simulation assumption, not a calibrated chemical uncertainty estimator. The misspecified scenario uses twice the ensemble spread plus 0.002 energy units as the radius, omitting shared error.

All four acquisition policies receive the same visible state and budgets 0, 1, 2, 4 and 8:

- `boundary`: choose the query with the smallest hypothetical expected surviving set, integrating a uniform candidate value over its current interval.
- `widest`: query the widest remaining interval.
- `cheap_top`: query in predicted-energy order.
- `random`: query using the fixed random stream.

The boundary scoring distribution is an assumption, not a calibrated posterior or empirically measured value of information. No policy parameters are fitted. Retain-all with zero queries is a mandatory baseline.

After a query, its exact synthetic energy collapses that interval in the **same energy frame**. If a purchased energy falls outside its prior bounds, the policy flags invalid calibration and retains all candidates. It continues the scheduled fixed-budget comparison; a real workflow should reassess rather than necessarily spend the remaining budget.

The output separately records charged queries, retained candidates, unqueried retained candidates, and total unique queries if the retained shortlist were subsequently reference-verified. Adding charged queries directly to total shortlist size would double-count queried candidates.

## 3. Conditional retention statement

Let `C = {i: E_i <= min(E) + delta}`. If **all** intervals simultaneously cover their energies, `K = {i: L_i <= min(U) + delta}` contains C. For each i in C, `L_i <= E_i <= min(E) + delta <= min(U) + delta`.

No independence between candidates or models is needed for this deterministic implication. The difficult empirical assumption is simultaneous coverage. Marginal intervals, ensemble agreement, or an absence of observed violations do not establish it. Under invalid bounds, unqueried false exclusions can remain silent. Retain-all achieves complete retention without any interval assumption and without query cost, while leaving the largest downstream shortlist.

## 4. Tests and protocol history

Seven substantive tests cover conditional complete retention under random valid bounds, no influence from unqueried labels on actions, invariance to a common energy shift, query-budget and duplicate enforcement, the analytic hypothetical score against numerical quadrature, fallback after a detected interval violation, and force/curvature blindness to locally constant basin offsets.

The translation test caught floating-point instability when theoretically equal interval widths differed by subtraction roundoff. The final policy uses deterministic 12-decimal comparison keys for widths and hypothetical scores. This fixes a numerical tie rule; it does not tune an acquisition parameter against the benchmark.

The first run used 25 meV from an earlier illustrative example. Root review restored the inherited 20-meV oxide endpoint. The 25-meV output is retained in `results_25meV_superseded` as superseded sensitivity material, never the headline. Protocol v2 records those amendments. Protocol v3 adds explicit cost accounting after observing v2 outputs, with no change to policies, seeds, candidates or endpoints. Protocol files and their hashes make the sequence inspectable.

## 5. Prior art and limits

The experiment does not claim to invent common-mode error, uncertainty calibration or all-near-optimal-option retention. Relevant primary work includes [systematic softening in universal MLIPs](https://doi.org/10.1038/s41524-024-01500-6), [conformal uncertainty for MLIPs](https://arxiv.org/abs/2208.08337), and [finding all epsilon-good arms](https://proceedings.neurips.cc/paper_files/paper/2020/hash/edf0320adc8658b25ca26be5351b6c4a-Abstract.html). The accessible [Kurban and Kurban record](https://doi.org/10.1016/j.commatsci.2026.115153) directly concerns correlated model failures; its institutional record lists a January 2027 issue.

The useful next scientific step remains a matched-geometry reference experiment with a chemistry-reviewed protocol and subsequently frozen independent evaluation. Synthetic performance does not establish a working physical detector.

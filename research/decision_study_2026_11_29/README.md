# Exact exclusion and basis sensitivity

This release brings the controlled peroxide basis experiment and direct Hamiltonian exclusion experiment into one paper and research workbench. The earlier adversarial audit is preserved as a separate source record.

## Scientific questions

1. Does the candidate ordering and the retained competitive set change when the orbital basis changes on identical coordinates?
2. Can an exclusion follow from an independently verified finite-matrix statement?
3. Does the complete operational workflow cost less than evaluating all references?

The three questions have separate endpoints. A narrow functional range is not a calibrated uncertainty interval. A correct exclusion certificate applies to its recorded Hamiltonian. A smaller retained set does not itself establish a computation saving.

## Evidence and its scope

- `../basis_stress_2026_11_29/` contains the frozen calculation protocol, matched-coordinate STO-3G/cc-pVDZ/cc-pVTZ calculations, logs, numerical diagnostics and declared screening analyses. CCSD(T) is an approximate, nonvariational comparator. The scientific protocol and calculation runner were fixed before execution; analysis implementation was sealed later, with endpoints already declared.
- `../hamiltonian_certificates_2026_11_29/` contains ten exact finite-matrix records, rational and integer-congruence proof engines, all reference audits, and an additive incumbent-vector sidecar. The stronger portable checker verifies the entire exclusion claim using the Python standard library.
- `../referee_audit_2026_11_29/` contains the earlier 20-page adversarial audit and its synthetic terminal-work analysis. It is replay/development evidence, not new chemical validation.

The canonical scientific findings and cost values are generated from these records in `Erkidu-Decision-Evidence.pdf` and `decision-evidence.html`. No protocol, failed attempt or adverse result is replaced by the presentation layer. A declared cc-pVDZ PBE0 top-two rule has a favorable component-cost replay at 0.1 kcal/mol, retaining both competitive inputs for 60.79% of the full reference components; the same two inputs omit competitors at wider tolerances. No end-to-end adaptive acceleration or independent chemical-family generalization is established.

## Source archive status and local restoration

The complete source archive is awaiting public release. The paper, page data, individual analysis and proof records, and published source files remain available through the research page. The current archive download is explicitly marked unavailable; it does not fetch archive parts.

If you have this release’s source ZIP, restore only missing research files from that local file:

```bash
python research/decision_study_2026_11_29/restore_records.py --zip /path/to/Erkidu-Decision-Evidence-Source.zip
```

The file is `Erkidu-Decision-Evidence-Source.zip` (9,706,881 bytes), with SHA-256 `f7ce25f894233aa5060a9518c9b648c31404a75191635533fa31f8f8e52eaef3`. Without `--zip`, the helper reads the public manifest and stops with a clear pending-release message. It does not try another transport.

The helper checks the whole archive digest, checks every extracted file against its source manifest, and never overwrites existing files. A supplied ZIP can also be extracted into a new directory and inspected directly. `SOURCE_MANIFEST.json` lists each included file and its SHA-256 digest.

## Verify the strongest algebraic claim without chemistry software

```bash
python -S research/hamiltonian_certificates_2026_11_29/verify_release_certificate.py
```

The checker verifies the saved incumbent vector, exact Rayleigh quotient, singlet support, threshold equality, matrix identities, integer products and positive strict row margins. It does not trust a stored numerical eigensolver answer. A passing report establishes exclusions for the explicitly recorded symmetric matrices, not for complete-basis or experimental chemistry.

## Rebuild analyses and presentation

The electronic-structure runners and their pinned requirements are documented in their study folders. Rerunning the chemistry incurs real compute and produces new timings; it is not necessary to inspect the recorded proofs.

From a complete source package with the report dependencies installed:

```bash
python research/basis_stress_2026_11_29/analyze_basis_stress.py
python research/decision_study_2026_11_29/build_release.py --bundle-only
python research/decision_study_2026_11_29/build_manuscript.py
node scripts/build-assets.mjs
python research/decision_study_2026_11_29/build_release.py
node scripts/build-assets.mjs
```

The manuscript uses the DejaVu Serif and Sans fonts. The report dependencies are pinned in `requirements-report.txt`. On a Sites source checkout the public directory is `dist/`; on the GitHub project it is `blindspot/`. The scripts detect that distinction. `build-assets.mjs` emits immutable script, stylesheet and data-part identities so cached releases cannot mix their numerical evidence.

The source package is an execution/source snapshot. Its embedded download-navigation manifests refer to hosted download parts; serve the page through HTTP for interactive data loading and use the included research records for offline reproduction.

## Public validation scope

`../../qa/PUBLIC_RELEASE_SCOPE.md` distinguishes this public variant’s seven available downloads and pending source archive from the recorded QA of the complete Site/source snapshot. Neither set of checks is external peer review.

## Interpretation

The larger-basis peroxide scans are fixed-coordinate development experiments, not optimized molecular geometries. The exact certificate is a finite-matrix result, not a new positive-definiteness theorem. The faster integer implementation is a declared post-result amendment on the same exposed matrices. Its complete cost estimate reuses the original setup and reference components and must not be described as a new timed end-to-end molecular run.

The next scientific gate is complete competitive-set retention on an untouched chemical workload at a measured total cost below direct evaluation. That gate remains open.

# Frontend asset cache and download navigation fix

## Change

The HTML entry points now reference content-hashed CSS and JavaScript. The generated research loader pins the matching app filename, and the generated download script pins its download manifest. Unversioned authored files remain available for editing and compatibility checks; application logic and scientific records are unchanged.

In the Site checkout, `npm run build` runs `scripts/build-assets.mjs` without dependencies. In the GitHub repository, run `node scripts/build-assets.mjs` directly. The script resolves `dist/`, or `blindspot/` in the GitHub layout, writes deterministic filenames and `asset-manifest.json`, and updates HTML references. It contains no timestamps and retains earlier generated asset versions for cached HTML. No hosting-hook change was needed; the existing static output directory remains `dist`.

Gzip-data and download-part requests include their recorded SHA-256 in the URL query. Stable data/part fetches also revalidate with `cache: 'no-cache'`. This does not duplicate scientific data or binary parts. File reconstruction retains its existing integrity checks.

The reproduction-package link opens `download.html?asset=reproduction` normally. Its `download` attribute was removed; the reconstruction page supplies the verified ZIP download after preparation.

## Verification

- `node qa/verify_asset_references.mjs` passed: all five asset hashes, authored-source identity, HTML references, loader/app and download/manifest linkage, reconstruction navigation, SHA-pinned archive/part requests, and byte-identical repeat build.
- `node qa/review_workbench.mjs` passed all seven existing functional/scientific groups, including the actual electronic-structure records.
- `app.js` remains SHA-256 `2bccb9ee18c26048b2f4debd986f40ed3bfece8dc081175799670bf6b9a86d2e`; `styles.css` remains `c39289580c3ec041a9ad888f74cd20dcc92f0fa13c14ebac6237d05f41734a80`.

These are local Node checks. Publication and live browser validation are separate steps. No commit, push, or deployment was performed as part of this fix.

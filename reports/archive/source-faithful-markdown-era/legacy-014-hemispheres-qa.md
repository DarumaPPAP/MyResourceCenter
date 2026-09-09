# Legacy #014 QA — Hemispherical Lighting Insights

## Source identity

- Primary Source: `SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.pdf`
- Google Drive ID: `1sy6vys_8cikTUBdBwZe-q5hQtHdL_suw`
- MIME: `application/pdf`
- Size: **49,258,808 bytes**
- PDF pages: **66**
- Creator: **Keynote**
- Page geometry: **1024×768 pt**
- Encrypted: **false**
- Document ID: `DOC-4C1CB072B916`

## Gate checks

- `SRC`: Primary Source Drive ID, exact filename, MIME, size and page count verified.
- `MAP`: 66/66 PDF pages have exactly one preservation state.
- `TXT`: slide text and presenter-note text extracted from the PDF; source order preserved.
- `VIS`: 66/66 pages rendered and visually reviewed; comparison plates/equation diagrams accounted.
- `NOTE`: presenter narration is embedded in the PDF page layout; no separate note stream exists.
- `REP`: four source-derived explanatory SVGs reconstructed; source images are not represented as pixel-identical copies.
- `QA`: high-risk equations, numeric values, error tables and production boundaries rechecked.
- `CAT`: three-surface catalog duplicate check, sync and read-back completed.

## High-risk fact rechecks

- IrradZ runtime storage is stated as **2.5 bytes per texel** with block encoding.
- Constant ambient radiance yields the hemisphere-light form `C_a=1/2`, `C_d=1/2`, `d=n_v`.
- AHD example with ambient 1 + +X directional has `C_a=0.1191`, `d=[0.3346,0,0.9424]` and source explicitly states **No exact solution!**.
- HHD replaces the ambient term with `(1+n_v·n)/2 C_a` while retaining the highlight directional term.
- Hemispherical least-squares example: spherical Gram **RMSE 0.0473464** vs hemispherical Gram **0.0165971**.
- IrradZ direction/error comparison: **RGB 3.795/4.874/5.159 → 1.514/1.805/1.597**.
- AHD vs HHD five-probe table is mixed; HHD is not promoted as universally lower-error.
- Full quadratic SH rotation cost in source: **57 multiplications/FMAs [Hable14]**.
- Low-end route is vertex SH sample → hemisphere multiply → HHD; higher-end route is pixel HLSH.
- AO visibility is converted to cone angle using `cos(alpha)=(1-visibility)/cos(theta)` as shown by the source.
- HLSH cone multiply is source-described as an approximation that becomes less accurate when cone centre diverges from hemisphere normal.

## Source-boundary checks

- 2024 Call of Duty production observations are not rewritten as current universal engine guidance.
- AHD/HHD error numbers remain tied to the source examples.
- AO cone/HLSH is not described as exact quadratic SH multiplication.
- Q&A divider p.65 is the only omitted-with-reason unit; references p.66 remain accounted.

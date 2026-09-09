# Legacy #001–#014 Knowledge Figure Quality Audit

## Scope

Source-faithful rebuildで作成済みのLegacy #001–#014について、`sources/markdown/images/*_ja.svg` のうち各DocumentのEvidence / Representationが指す**再構築SVG 56枚**を監査した。

Primary Source由来のWebPや原図素材は変更・削除しない。今回の対象は説明用に再構築したSVGのみ。

## Governing Skill

監査・再設計は `.ai/skills/knowledge-figure-design/SKILL.md` と関連referenceを正本にした。

- baseline canvas: `1600×900`
- contract: `knowledge-figure-design generation: full-redesign-v2`
- MyResourceCenter black-theme token
- 1 figure = 1 dominant Diagram Type
- framed text = `data-fit="text"` / `data-box`
- strict geometry = `data-bounds="strict"`
- body visual font >= 13.5px
- Chartは同一unit / measurement conditionを維持
- overflow/readability audit = 0 issues
- Source Fact → Diagram Model → SVGの順で作り直し、旧図のskin swapは行わない

## Findings before repair

旧図は品質が混在していた。

1. AVBOIT / NanoMeshの一部にはSkill contractが入っていたが、#003以降にはcontract / fit metadataを持たない図が多かった。
2. ORCA / Hemispherical Lighting等には`1200×520`級の簡易box図が残っており、現行Skill baselineに未適合だった。
3. NanoMeshにはcontractがあってもChart typeの誤りがあった。
   - `160 MB+`と`512×512 m`を同じBar Chart軸で比較。
   - pass timingとdevice totalを意味の違う系列として同列に見せる。
4. 初回のbrowser-based overflow/readability auditでは**21 files / 31 issues**を検出した。
5. emergency fitだけではbody textが13.5pxを下回るケースが残ったため、card height / wrap / information densityを再設計した。

## Repair policy

全56枚を再生成した。旧SVGの座標修正だけではなく、Evidence / Representationの`purpose`とSource-backed factsからDiagram Typeを再選択した。

- Architecture: runtime topology / responsibility
- Process: ordered rendering / algorithm flow
- Data flow: payload / state transition
- Nested: spatial hierarchy / containment
- Timeline: historical production progression
- High-Level: mixed-unit metric overview
- Bar chart: same-unit quantitative comparison only

特にmixed-unit情報はBar ChartからHigh-Level / Compareへ変更し、Sourceにない数値軸を作っていない。

## Final mechanical result

- reconstructed SVGs: **56 / 56**
- `1600×900` + `viewBox="0 0 1600 900"`: **56 / 56**
- `full-redesign-v2` contract: **56 / 56**
- `data-bounds="strict"` present: **56 / 56**
- XML parse / Chromium render: **56 / 56**
- external image / `foreignObject` dependency: **0**
- browser overflow/readability issues: **0**
- minimum measured body visual font after fitting: **14.4px**
- final contact-sheet visual review: **56 / 56**

## Per-document scope

- Legacy #001 — AVBOIT: **3 SVGs**
- Legacy #002 — Adaptive NanoMesh: **7 SVGs**
- Legacy #003 — AC Shadows: **3 SVGs**
- Legacy #004 — Caldera: **3 SVGs**
- Legacy #005 — Neural Light Grid: **3 SVGs**
- Legacy #006 — Visibility VRS: **5 SVGs**
- Legacy #007 — Smolder: **7 SVGs**
- Legacy #008 — Frostbite GIBS: **3 SVGs**
- Legacy #009 — 学園アイドルマスター: **3 SVGs**
- Legacy #010 — Serac: **3 SVGs**
- Legacy #011 — Frostbite Volumetrics PDF: **4 SVGs**
- Legacy #012 — Frostbite Volumetrics PPTX: **4 SVGs**
- Legacy #013 — ORCA: **4 SVGs**
- Legacy #014 — Hemispherical Lighting: **4 SVGs**

## Visual review notes

- chart axis / value labels / conditions are separated so performance conditions do not visually masquerade as data.
- title / subtitle / body hierarchy is consistent.
- connector flow is orthogonal and primary direction is unambiguous.
- warning / rejected / WIP boundaries use secondary semantic styling and are not presented as shipping facts.
- Source-specific caveats remain in figure footnotes where they materially change interpretation.
- all repaired SVG filenames are unchanged, so existing Markdown / Evidence references remain valid.

## Result

Legacy #001–#014の再構築図は、現行`knowledge-figure-design` Skillのcontract・overflow・readability・type correctness基準へ揃えた。

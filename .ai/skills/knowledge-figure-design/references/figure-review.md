# Figure Review / Taste Gate

生成したSVGはMarkdownへ採用する前にこの順で確認する。

## Gate A — Source integrity
1つでもFailなら不採用。

- [ ] 図のnode / edge / label / valueがSourceまたは明示済み外部補完から追跡できる。
- [ ] Sourceにない因果関係を矢印で追加していない。
- [ ] Sourceにない性能差・順位・優劣を色や位置で表現していない。
- [ ] 数値にunit / hardware / resolution / quality / scene等、必要な条件が付いている。
- [ ] Chartの値を見栄え目的で変更していない。
- [ ] Timeline / Ganttの日付・期間を推測していない。
- [ ] technical identifierを誤訳・改名していない。
- [ ] 再構成 / 外部補完の境界がcaptionまたは本文で分かる。

## Gate B — Type correctness
- [ ] 27種類のうち主題に合うTypeを選んでいる。
- [ ] **Type名だけ変更した旧layoutではなく、選んだType固有の構造へ再設計している。**
- [ ] 文章や表の方が分かりやすい内容を無理に図にしていない。
- [ ] 2つのDiagram grammarを無理にhybridしていない。
- [ ] 複雑な場合はOverview + Detail分割を検討した。

## Gate C — Information hierarchy
- [ ] この図で伝える1文を言える。
- [ ] focal elementは1〜2個。
- [ ] 不要nodeを削除した。
- [ ] duplicate conceptを別nodeとして重複表示していない。
- [ ] node内がparagraph化していない。
- [ ] 9 node超の場合、分割しない理由がある。

## Gate D — Layout
- [ ] 主flow axisが一貫している。
- [ ] off-axis connectorはorthogonal routing。
- [ ] connectorがnodeを貫通していない。
- [ ] 2本のconnectorが同一路線へ重なっていない。
- [ ] attach pointが集中しすぎていない。
- [ ] unavoidable crossingはsecondary edgeをbridgeしている。
- [ ] arrow labelが線へ接触していない。
- [ ] group / zone labelとnodeに十分なmarginがある。
- [ ] text / frameがcanvas外へはみ出していない。
- [ ] textが所属frameの可読領域からはみ出していない。

## Gate E — Visual quality
- [ ] GitHub Markdownの縮小表示でもtitle / focal / main flowが読める。
- [ ] tiny textへ依存していない。
- [ ] 通常本文は17px基準で、fit後も実表示13.5px未満になっていない。
- [ ] accentを乱用していない。
- [ ] rainbow palette / glow / shadowへ頼っていない。
- [ ] box radius / spacing / strokeが一貫している。
- [ ] 日本語Labelと英語identifierの役割が整理されている。
- [ ] 余白過多でも情報過密でもない。

## Gate F — Mechanical layout audit
- [ ] SVGに `knowledge-figure-design generation: full-redesign-v2` がある。
- [ ] 枠内text groupへ `data-fit="text"` / `data-box` がある。
- [ ] 主要frame / canvas textへ `data-bounds="strict"` がある。
- [ ] `python tools/check_knowledge_figure_overflow.py --fix` を実行した。
- [ ] 続けて `python tools/check_knowledge_figure_overflow.py` を実行し、**overflow/readability issues = 0** を確認した。

## Gate G — Repository integration
- [ ] SVGが `sources/markdown/images/` に存在する。
- [ ] Markdown相対Pathが正しい。
- [ ] `catalog/documents.json.images` とMarkdown表示画像が一致する。
- [ ] 元図は `sourceImages` / provenanceとして保持されている。
- [ ] captionに再構成境界が記載されている。
- [ ] `tools/validate_library.py` が成功する。

## Repair order
Failした場合はこの順で直す。

1. Source integrity
2. Wrong Diagram Type
3. Information reduction
4. Layout / connector routing
5. Text / frame overflow
6. Typography / spacing
7. Color / decoration

色を変える前に構造を直す。構造が悪い図はskinを良くしても直らない。
overflowを消すために本文をtiny textへ潰すのではなく、wrap / card size / layout / information densityを先に修正する。

# SVG Grammar

## Rendering order
基本z-order:

```text
background
→ zones / lanes / guides
→ connectors
→ connector labels / masks
→ nodes
→ node text / chips
→ callouts
→ title / footnote
```

Connectorをnodeより先に描画し、node fillで接続端を自然にmaskする。

## Connector routing
### Default
- 同じxまたはy上にある場合だけstraight lineを許可する。
- off-axis connectionはorthogonal routingを使う。
- 斜め直線connectorは禁止。
- cornerは8〜16px程度のrounded elbowを使う。

Example:

```svg
<path d="M 300 240 H 520 Q 532 240 532 252 V 410 Q 532 422 544 422 H 720"
      fill="none" stroke="#a8b0bd" stroke-width="3" marker-end="url(#arrow)"/>
```

## Port selection
- 主に横へ移動するedge: source right → destination left。
- 主に縦へ移動するedge: source bottom/top → destination top/bottom。
- vertical flowを無理にside portへ刺さない。
- 同一edgeへ複数connectorが集まる場合、attach pointを最低16px程度fan-outする。

## Crossing
- まずlayout変更でcrossing自体を減らす。
- unavoidable crossingは、意味が弱いedgeだけbridge / hopさせる。
- primary edgeとsecondary edgeが交差する場合、primaryを連続線として残す。
- 2本を同じpathへ重ねない。

## Labels
- connector labelは線の上へ直接重ねない。
- labelとlineの間に8〜12pxのgapを確保する。
- 必要ならcanvas色のmask rectをlabel背面に置く。
- edge labelは動詞・payload・conditionなど関係そのものを説明するときだけ付ける。

## Arrow semantics
| Kind | Style |
|---|---|
| primary | accent / stronger stroke |
| normal | muted solid |
| external / API | link solid |
| optional / async / return | muted dashed |
| rejected / failure | danger only when Source supports it |

矢印の色をnode category分けに使わない。edgeの意味に使う。

## Boundaries / zones
- zoneは2+ nodeを意味あるboundaryとして束ねる場合だけ使用する。
- max 3〜4 zonesを目安にする。zoneが主役ならSwimlane / Layers / Nestedへtype変更を検討する。
- zone labelと最初のnodeの間を24px以上空ける。
- zone fillはnodeより弱いcontrastにする。

## Node sizing
- 同じ役割のnodeは同じwidth/heightを基本とする。
- label長に合わせて各nodeがバラバラに伸びないようにする。
- title + 1〜2 detail lineを基本とし、本文paragraphをnodeへ入れない。

## Alignment
- 主flow axisを1つ選ぶ: left→right または top→bottom。
- secondary relationだけが逆方向へ回り込むことを許す。
- node center / edges / group boundariesを8px gridへsnapする。

## SVG safety
- 外部JavaScriptを入れない。
- 外部画像へ依存しない。必要なiconはsimple path / primitiveとしてSVG内に含める。
- `<foreignObject>`はGitHub/browser差が出やすいため原則使わない。
- text wrappingは`<text>` + `<tspan>`で制御する。
- marker idは図内でuniqueにする。

## Visual anti-patterns
- dark + cyan/purple glowを「技術っぽさ」の代用にしない。
- すべて同一boxでhierarchyを潰さない。
- legendをdiagram body中央へ浮かせない。
- arrowがbox裏を意味なく通過しない。
- labelのためだけにconnectorを複雑化しない。
- decorative iconを大量投入しない。

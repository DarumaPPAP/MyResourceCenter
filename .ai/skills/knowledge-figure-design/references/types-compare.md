# Compare / Hierarchy Diagram Types

## 21. Quadrant
**Use when:** 2軸でitemをpositioning / prioritizationする。

**Model:** `x_axis / y_axis / items[] / coordinates_or_category / focal`。

**Layout:**
- axis directionとmeaningを明記。
- Sourceが定量値を持たない場合はexact coordinateを捏造せず、cell/category配置として扱う。
- item label collisionを避ける。

**Avoid:** 根拠のないimpact/effort座標、4象限の意味が曖昧。

## 22. Radar / Spider
**Use when:** 3〜5程度のquantitative criteriaで複数seriesを比較する。

**Model:** `axes[] / series[] / values[] / scale / unit / conditions`。

**Layout:**
- axis scaleを統一。
- focal seriesはaccent、他はdesaturated series color。
- 5 series超は別Chartを検討。
- 値の測定条件をfootnoteへ。

**Avoid:** qualitative adjectiveを勝手に数値化、axis scale不一致、塗りつぶし過多。

## 23. Venn
**Use when:** set overlapそのものが主題。

**Model:** `sets[] / intersections[] / exclusive_items[]`。

**Layout:**
- 2〜3 setを基本。
- overlap labelを中心に短く。
- 面積を数量として見せる場合はSourceに比例情報がある場合だけ。

**Avoid:** 4 set以上の読めないVenn、円面積を数量と誤認させる。

## 24. Pyramid / funnel
**Use when:** ranked hierarchy、priority tier、conversion/drop-off、上位→下位の段階差。

**Model:** `levels[] / values_optional / direction / meaning`。

**Layout:**
- Pyramid: hierarchy / importance。
- Funnel: throughput / drop-off。
- valueがある場合のみ幅をquantityとして比例させる。
- level labelは外側へ逃がしてもよい。

**Avoid:** hierarchyとconversionを混同、数値なしで幅差に定量意味を持たせる。

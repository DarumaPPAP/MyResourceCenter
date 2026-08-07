# Quantitative Chart Diagram Types

共通: Chartは装飾図ではなく数値を伝えるもの。値・単位・測定条件・Sourceを保持する。

## 25. Bar chart
**Use when:** categoryごとのquantitative comparison。

**Model:** `categories[] / series[] / values[] / unit / baseline / conditions`。

**Layout:**
- zero baselineを原則とする。
- category数は3〜10程度。
- focal barだけaccent可。
- exact valueが重要ならbar端へlabel。

**Avoid:** truncated baselineで差を誇張、Sourceにない値を補間、3D bar。

## 26. Line chart
**Use when:** time / continuous axis上のtrend、performance curve、quality変化。

**Model:** `x[] / series[] / y[] / units / conditions / events_optional`。

**Layout:**
- x/y unitを明示。
- seriesが多い場合はfocal + mutedへ階層化。
- sample pointの間を補間した意味を誤解させない。
- major event annotationはSourceにある場合だけ。

**Avoid:** categorical dataを無理にline化、axis rangeで変化を過剰演出。

## 27. Scatter plot
**Use when:** 2変数間のdistribution / correlation、instanceごとのばらつき。

**Model:** `points[] / x_metric / y_metric / units / groups_optional / trend_optional`。

**Layout:**
- axis scale / unitを明記。
- group色は必要最小限。
- trend lineはSourceにあるか、再計算根拠を明記できる場合だけ。
- outlierをaccentする場合は理由をSourceへ結びつける。

**Avoid:** correlationをcausationとしてlabel、点位置を見栄えで調整、Sourceにないtrendを描く。

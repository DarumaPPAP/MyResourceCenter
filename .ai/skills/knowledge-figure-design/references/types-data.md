# Data / Policy Diagram Types

## 15. ER / data model
**Use when:** entities + fields + relationshipsが主題。

**Model:** `entities[] / fields[] / keys[] / relations[] / cardinality[]`。

**Layout:**
- entity名をnode title、fieldは必要なものだけ。
- PK / FK / type等technical identifierはmonospace可。
- cardinalityはSourceで確認できる場合だけ表示。
- relation edgeはcrossingを減らす配置を優先。

**Avoid:** 全fieldを転記して読めなくする、未確認cardinalityを補完。

## 16. Medallion
**Use when:** raw → refined → curated等、data quality / storage tierが段階的に上がる構造。

**Model:** `tiers[] / inputs[] / transformations[] / consumers[] / policies[]`。

**Layout:**
- tier順を一方向に固定。
- 各tierはresponsibility / quality / representative artifactを短く記載。
- access policyはsmall label / boundaryで補助。

**Avoid:** 単なる3層ArchitectureをMedallionと呼ぶ、品質向上がSourceにないのに推測する。

## 17. DP security matrix
**Use when:** role/componentごとのread/write/admin/execute等permission差を比較する。

**Model:** `roles[] / resources[] / permissions[][] / notes[]`。

**Layout:**
- row = role、column = resource/actionを基本。
- permissionはtext/symbol併用。色だけに依存しない。
- deny / conditionalはSourceに根拠がある場合のみ。
- 行列が大きい場合はscope別に分割。

**Avoid:** security architecture全体をmatrixだけで説明、色だけで許可/拒否を区別。

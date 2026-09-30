# Collection Candidate Final Quality Pass

## 成立条件

`tools/collection_assignment.py` は保存済みの metadata のみを読み取り、Original の取得・再読を行わない。候補は引き続き private review queue に保存し、Canonical Collection / Relation / Role へ自動昇格しない。

新候補には以下をすべて要求する。

- 3 件以上の未所属 Resource が明示的な Canonical Topic を共有する。
- Unity / Graphics / AI / Tools 等の汎用語、および Algorithm / Overview / Research 等の Role 自体を Domain として使わない。
- 提案する全 Member に、共通 Topic と独立した Reading Role の根拠がある。
- 2 種類以上の Role と、その順序による学習上の意味を説明できる。

根拠は Canonical Tags / Topics、Title、既存の source-grounded-derived Summary を優先する。Summary は AI Compact Index と同じ `safe_summary` を通し、classification、非空の text、Source URL / DOC ID に一致する basis を検証する。通常の `summary`、未検証 Summary、`level` だけからは Role を推定しない。ゲーム世界の rendering talk は Title とゲーム名を含む Engine metadata の両方を要求する。

根拠を持たない Resource は候補 Member から除外する。残った Member が 3 件未満なら候補を生成しない。全件 Overview も生成しない。既存 Canonical Membership / Role は変更しない。

## Private evidence schema

`roleEvidence` は Reading Path と同じ順序の配列で、各要素は `resourceId`, `role`, `evidence` を持つ。各 evidence は `field`, 元 metadata の `value`, 対応した `matched` を保存し、Summary の場合は検証済み `basis` も保存する。

`progressionReason` は `roleOrder` と `reason` を持つ。`roleOrder` は Path の Role を順番どおり重複排除したもので、foundation → overview → implementation → production-case → optimization → failure-case → research → advanced のうち実際に根拠がある Role だけを使用する。`reason` はそれぞれの学習目的を説明する。これら内部推論は Public Portal へ公開しない。

候補 ID は引き続き Topic とソート済み Member RES ID から決定する。同じ Topic / Member 集合なら ID は維持し、Member 集合が変われば ID も変わる。再生成で同じ ID の approved / rejected status と review metadata を保持し、成立しなくなった closed candidate は記録全体を history として保持する。

## 2026-09-30 の実 metadata による再評価

TAA は現行の未所属 4 件のうち、流体レンダリング記事の Title `実装` だけが Role を明示する。他の 3 件は Reading Role を十分に示さないため、既定 Overview を付けず候補から外す。

RayTracing は以下 4 件で成立する。

| Resource | Role suggestion | 保存する根拠 |
| --- | --- | --- |
| RES-20260722-001 | foundation | Title の `Getting Started` |
| RES-20260815-003 | production-case | ゲーム世界の Ray tracing Title と、ゲーム名を含む Anvil Engine metadata |
| RES-DOC-23F8ED177BB3 | research | Title の `SIGGRAPH` |
| RES-DOC-FED96F58F884 | research | Title の `siggraph` |

水面コースティクス Resource は共通 Topic を持つが、Title / Tags / Topics / 検証済み Summary に Role を示す語がないため除外する。読み順は foundation → production-case → research。新 Member 集合に対応する ID は `CAN-COL-94D65A5D33C4DBD3`。旧 pending candidate は置き換えるが、旧 ID が approved / rejected の場合は history に残る。

新規生成候補総数は **1**。Canonical Collections / Relations は変更しない。

## 検証

`tools/test_knowledge_brain.py` に全 Overview、複数 Role の順序・Evidence、Generic / Role-only Cluster、未分類 Resource、不正 Summary、Source basis、Role Tag、ゲーム制作文脈、Review history の試験を追加した。旧 Cluster 試験は 3 件の Title を実際に foundation / implementation / production-case を表すものへ強化し、Relation isolation の既存検証は保持した。

実装前に 31 tests / 18 expected assertion failures を確認し、実装後に同じ 31 tests が PASS。Review で検出したゲーム名と Engine 名の部分一致も追加の RED → GREEN test で修正し、最終的に 32 tests が PASS。ゲーム名は slash 区切りの Engine metadata の要素全体と一致させ、`Control` と `controller` 等の誤一致を防ぐ。新しい規則を既存 Validator の deterministic regeneration と組み合わせ、pending queue の Member / Path / Role Evidence coverage、Role diversity、progression の整合を確認する。

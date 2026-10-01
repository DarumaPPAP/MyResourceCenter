# Card Logic & Code Generation

> 大量に増える小さな個別仕様を、裁定上意味が一意な「フレーズ」、型付きBuilder、生成コード、静的検査へ変換し、知識がなくても一貫して実装できる基盤を作る。

- Knowledge ID: `architecture.card_logic_codegen`
- Evidence maturity: **High**
- Context: Long-running live service architecture
- Primary resources: `RES-20260724-006`

---
## Source-derived facts

- カード固有Logicは規格化された小仕様が大量に存在し、毎月追加され、既存全件を把握して実装するのは非現実的である。
- 基盤には効率性、一貫性、保守性、可読性が必要で、一般的な原則や人間/LLM Reviewだけでは細部の誤りを防ぎきれない。
- 裁定上の解釈が一意な文を「フレーズ」として分割・Parameter化し、Fluent APIの組合せでLogicを表現する。
- 資料は3種のCode generationを使い、反復Boilerplate、API制約、実装規約を機械化する方向を示す。

## Domain model

1. **Specification phrase**人間の裁定単位。
2. **Typed operation**対象、条件、行動、結果。
3. **Generated glue**登録、ID、Factory、Validation。
4. **Runtime**Server authoritativeな裁定。
5. **Evidence**Golden test、Replay、差分。

## Generation contract

| 対象 | 生成に向く | 人間が持つ |
| --- | --- | --- |
| Boilerplate | ID、Registration、Serializer、Visitor。 | Rule meaning。 |
| Phrase API | 型、Parameter、合法なChain。 | 裁定と例外。 |
| Tests | Template、入力組合せ、Snapshot。 | 期待結果と境界。 |
| Migration | Schema version、変換器。 | Compatibility policy。 |

## Failure signatures

### 同じ文言で挙動が違う

Phraseの重複実装、Parameter semantics、Versionを確認。

### 生成コードが読めない

生成範囲がDomain logicまで侵食していないか確認。

### 既存カードが壊れる

Shared primitive変更の影響範囲、Replay、Golden testを確認。

## Validation

Phrase単体Test、組合せTest、過去Battle Replay、Server/Client表示整合、Schema migration、Generated diff reviewを行う。生成器自体にもSnapshot Testを持つ。

## Primary resource

RES-20260724-006

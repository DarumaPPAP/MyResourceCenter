# Source-Faithful Rebuild Protocol

> Effective: 2026-08-16  
> Scope: **English Original → Japanese Source-faithful Knowledge Note**  
> Japanese OriginalはこのProtocolのDefault対象外。

## 1. Purpose

MyResourceCenterのDocument運用は、Source languageで2経路へ分かれる。

```text
Document Source
  ↓
document-language-routing
  ├─ Japanese → Original-first / direct viewing
  └─ English  → Japanese Source-faithful Rebuild
```

このProtocolは後者、**English Sourceを日本語へ高忠実度で再構築する場合**だけに適用する。

日本語で完成しているOriginal Sourceを、同じ内容のMarkdownへ再生成するためには使わない。

## 2. Canonical locations

- Japanese Original: `sources/Japanese/`
- English Original: `sources/English/`
- Japanese Rebuild Output: `sources/markdown/`
- Figures: `sources/markdown/images/`
- Evidence: `sources/evidence/<DOC-ID>/`

既存Legacy資料はユーザーのMigration指示があるまで一括移動しない。

## 3. Japanese Original-first route

Japanese Sourceは原資料自体がHuman-readable完成物であるため、通常は次だけ行う。

```text
SRC → CAT → DONE_ORIGINAL
```

### SRC

- Source identity
- language
- file integrity
- duplicate
- direct viewing path / URL

### CAT

- title / author / publisher / date
- Source path / URL
- language = Japanese
- tags / short description / search keywords
- Original-first lifecycle

Japanese Sourceへ以下を通常要求しない。

- Preservation Map
- 全文抽出
- Figure再構築
- Source-faithful Markdown
- Source-to-Markdown QA

ユーザーが明示的に派生Markdownを要求した場合だけ例外とする。

## 4. English Source-faithful route

英語Originalは保持したまま、日本語Derived Noteを作る。

Primary goalは要約ではなく:

**English Original → Source-faithful Japanese Markdown → Additive Explanation / Visuals**

である。

原資料の説明順、具体例、数値、比較、失敗例、Code、Equation、Speaker Notes、Figure固有情報、補助説明を可能な限り保持する。

## 5. Retention contract

英語Rebuildでは原則として次を削らない。

- title / speaker / project / session context
- section progression
- body text / bullet / sub-bullet
- definitions and beginner-oriented explanations
- examples / analogies / anecdotes
- code / pseudo-code / equations
- numeric values and measurement conditions
- before / after comparisons
- rejected alternatives / failed experiments
- trade-offs / limitations / caveats
- feature lists / option lists
- speaker notes when present
- visual-only facts
- conclusion / production lessons

Importance classificationは削除権限にならない。

## 6. Allowed normalization

固有情報を失わない範囲で許可:

- consecutive title slides → one Markdown heading
- repeated sentence fragments → one complete statement
- layout-only repetition → readable list / table
- multi-slide progressive reveal → one section preserving all revealed facts
- source figure + text duplication → text preserved once, figure retained / reconstructed when useful

実際の省略は `omitted-with-reason` が必要。

## 7. Preservation Map

English Sourceの全page / slideは必ず以下のどれかへ割り当てる。

- `normalized`
- `merged-with-adjacent`
- `visual-preserved`
- `omitted-with-reason`
- `unreadable`

全Source Unitがaccountedでない状態でCompleteにしない。

## 8. Representation Decision

Representationは**保持するかではなく、どう見せるか**を決める。

Valid roles:

- `source-original`
- `source-reconstructed`
- `supplemental`

Original FigureがEvidenceとして優れている場合はOriginalを優先する。

Supplemental DiagramはSource prose / code / numeric evidenceの代替にしない。

## 9. Conversion gates

English documentは全Gateが閉じた場合のみ `DONE_JAPANESE_REBUILD`。

| Gate | Requirement |
|---|---|
| SRC | English Primary Source acquired; full structure reviewed |
| MAP | Every source unit assigned a Preservation state |
| TXT | Text / lists / code / equations / numbers retained in Japanese Note |
| VIS | Visual-only facts reviewed and preserved / accounted |
| NOTE | Japanese Source-faithful Markdown completed in source teaching order |
| REP | Representation chosen without replacing Source content |
| QA | Source-vs-Japanese Note review + omission / number / code / visual checks |
| CAT | Original / Derived relation, language, paths, Catalog synchronized |

## 10. Figure generation

Reconstructed Diagram / Chart / Supplemental Visualを作る場合:

```text
Source Fact / Evidence
→ representation-decision
→ Diagram Model
→ knowledge-figure-design
→ Figure Review
→ Overflow / Readability Audit
→ Markdown integration
```

Original Figureをわざわざ低忠実度な図へ置換しない。

## 11. Original / Derived hierarchy

```text
Original Source
  ↓ derivedFrom
Japanese Source-faithful Note
  ↓
Generated Figure / Generated Skill
```

Original Sourceが最上位Evidence。

Derived ArtifactからOriginalを上書きしない。

## 12. Migration rule

- 既存 `sources/originals/` やLegacy Markdownを自動移動・削除しない。
- 新規Originalから `sources/Japanese/` / `sources/English/` を使用する。
- Legacy日本語資料は再生成Backlogから外す方向をDefaultとするが、実際のBacklog migrationは別作業として実施する。
- Legacy英語資料は日本語Rebuild対象として継続できる。

## 13. Git operation

- permanent `work` branchを使用。
- 1 execution window = 1 PR `work → main`。
- `main`へ直接開発しない。
- ユーザーがGitへ追加したOriginal SourceをAIが勝手に移動・加工しない。
- GitHub単一ファイル上限を超えるOriginalは外部保管先をCatalogへ記録する。

## 14. Acceptance

### Japanese

- Originalを直接閲覧できる
- 不要な再生成をしていない
- CatalogからSourceへ辿れる
- `DONE_ORIGINAL`

### English

- Originalを保持
- 日本語NoteがSourceの代替閲覧物として十分な情報量を持つ
- 具体例 / failure / code / numbers / notes / visual factsが落ちていない
- all 8 gates closed
- `DONE_JAPANESE_REBUILD`

## Canonical routing

資料処理を開始するときは必ず先に:

`.ai/skills/document-language-routing/SKILL.md`

を読む。

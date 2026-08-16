# English Source → Japanese Portal Presentation Protocol

> Effective: 2026-08-16  
> Scope: **English Original → Japanese Source-faithful HTML Presentation**  
> Japanese OriginalはDefault対象外。

## 1. Purpose

MyResourceCenterの元資料は言語に関係なく `sources/Original/` に集約する。

Language routingは保管先ではなくHuman Presentationだけを分ける。

```text
sources/Original/<original>
        ↓
        ├─ Japanese → Pointer / direct Original viewing
        └─ English  → Japanese Source-faithful HTML / Portal deploy
```

このProtocolはEnglish routeだけに適用する。

## 2. Canonical locations

- Original Source: `sources/Original/`
- Japanese Presentation Registry: `sources/Japanese/`
- English Presentation Registry: `sources/English/`
- Evidence: `sources/evidence/<DOC-ID>/`
- Legacy / optional intermediate: `sources/markdown/`
- Human HTML: `DarumaPPAP/MyResourceCenter-Portal/documents/English/<slug>/`

## 3. Japanese route

日本語Originalは再生成しない。

```text
SRC → CAT → PTR → DONE_ORIGINAL
```

- `SRC`: Original identity / language / integrity / hash確認
- `CAT`: Catalog登録
- `PTR`: PortalからOriginalを直接開くPointer確認

Japanese routeでは通常、Preservation Map / Translation / Figure rebuild / HTML本文生成を要求しない。

## 4. English route

English OriginalはHumanが日本語で読めるStatic HTMLへ高忠実度で再構築する。

Primary goal:

**English Original → Source-faithful Japanese Content → Visual Reconstruction → Portal HTML**

単なる講演要約へ圧縮しない。

## 5. Retention contract

原則保持:

- title / speaker / project / session context
- section progression
- body / bullet / sub-bullet
- definitions / beginner explanations
- examples / analogies / anecdotes
- code / pseudo-code / equations
- numeric values and measurement conditions
- before / after comparisons
- rejected alternatives / failed experiments
- trade-offs / limitations / caveats
- feature / option / device / tool lists
- speaker notes when present
- visual-only facts
- conclusion / production lessons

Importance classificationは削除権限にならない。

## 6. Allowed normalization

固有情報を失わない範囲で許可:

- repeated footer / page number除去
- progressive reveal統合
- layout-only repetitionのTable / List化
- OCR / text-layer改行修正
- same-heading adjacent slide統合

実際の省略は `omitted-with-reason` が必要。

## 7. Preservation Map

English Sourceの全page / slideを必ず次のどれかへ割り当てる。

- `normalized`
- `merged-with-adjacent`
- `visual-preserved`
- `omitted-with-reason`
- `unreadable`

全Source Unit accountedでない状態をCompleteにしない。

## 8. Representation

保持済みFactを次でPresentationする。

- prose
- table
- code
- original-figure
- reconstructed-diagram
- chart
- mixed

RepresentationはRetention Decisionではない。

## 9. Visual generation

Reconstructed Diagram / Chart / Supplemental Visualを生成する場合は `.ai/skills/knowledge-figure-design/SKILL.md` を必須適用する。

```text
Original Fact
→ representation-decision
→ Diagram Model
→ knowledge-figure-design
→ figure-review
→ overflow / readability audit
→ HTML asset
```

Original FigureがEvidenceとして優れる場合はOriginalを優先する。

## 10. Completion gates

English documentは全Gateが閉じた場合のみ `DONE_JAPANESE_PRESENTATION`。

| Gate | Requirement |
|---|---|
| SRC | `sources/Original/` のEnglish Originalを取得し全体Structure確認 |
| MAP | 全Source UnitをPreservation stateへ割当 |
| TXT | Text / lists / code / equations / numbersを日本語Contentへ保持 |
| VIS | Visual-only facts / Figure / Tableを確認・保持 |
| NOTE | Source teaching orderに沿う日本語Contentを完成 |
| REP | HTML Presentation形式を決定 |
| HTML | Static HTML + assetsを生成 |
| QA | Source-vs-HTML / omission / number / code / visual / link review |
| DEPLOY | PortalへDeployし実URLを確認 |
| CAT | Original / deployment record / language / pathsを同期 |

## 11. Portal HTML requirements

- 日本語で読める
- responsive
- Original link常設
- Source / 補足 / 解釈を混同しない
- Figure / Code / Tableが縮小で読める
- private metadataを公開しない
- GitHub PagesでStaticに閲覧できる

Canonical path:

```text
MyResourceCenter-Portal/
└─ documents/
   └─ English/
      └─ <slug>/
         ├─ index.html
         └─ assets/
```

## 12. Original / Presentation hierarchy

```text
sources/Original/              ← AI / factual Source of Truth
├─ sources/evidence/           ← QA
├─ sources/Japanese/           ← Human direct-open pointer
├─ sources/English/            ← Human HTML deployment record
└─ Portal HTML                 ← Human Presentation
```

Markdown / HTML / Generated SkillでOriginalを上書きしない。

## 13. Runtime grounding

ユーザーが登録資料を元に回答・分析・設計・実装・問題作成等を依頼した場合は `.ai/skills/registered-source-grounding/SKILL.md` を適用する。

Portal HTMLではなく `sources/Original/` を直接参照する。

## 14. Migration

- 既存Legacy資料をこの変更だけで自動移動しない。
- ユーザーが新たにcommitするOriginalから `sources/Original/` をCanonicalとする。
- `sources/originals/` はLegacy inventoryとして残し、別Migrationで整理する。
- Legacy Markdownは削除せずLegacy / build intermediateとして扱う。

## 15. Git operation

- MyResourceCenterはpermanent `work` branch。
- 1 execution window = 1 PR `work → main`。
- Original fileをユーザー指示なしに移動・加工しない。
- Portal deployはPortal repository側の履歴として残す。

## 16. Acceptance

### Japanese

- OriginalがCanonical locationにある
- PortalからOriginalを直接開ける
- 不要な再生成をしていない
- `DONE_ORIGINAL`

### English

- Originalを直接解析済み
- Source-specific detailが日本語HTMLへ保持されている
- generated visualがknowledge-figure-designを通過
- Portalで実際に閲覧可能
- Originalへのlinkがある
- Registry / Catalog / Deploy先が一致
- `DONE_JAPANESE_PRESENTATION`

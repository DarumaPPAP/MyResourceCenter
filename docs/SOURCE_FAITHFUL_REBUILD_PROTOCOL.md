# English Source → Japanese Portal Presentation Protocol

> Effective: 2026-09-09  
> Scope: **English Canonical Google Drive Original → Japanese Source-faithful HTML Presentation**  
> Japanese OriginalはDefault対象外。

## 1. Purpose

MyResourceCenterの元資料は言語・サイズに関係なくGoogle Drive `/Sources` に集約する。

Language routingは保管先ではなくHuman Presentationだけを分ける。

```text
Google Drive Original
        ↓
        ├─ Japanese → direct Original viewing
        └─ English  → Japanese Source-faithful HTML / Portal deploy
```

## 2. Canonical locations

- Original Source: Google Drive `/Sources`
- PDF: Google Drive `/Sources/pdf`
- PPTX: Google Drive `/Sources/pptx`
- Intake: Google Drive `/Sources/未登録`
- Storage contract: `catalog/original-storage.json`
- Japanese Presentation Registry: `sources/Japanese/`
- English Presentation Registry: `sources/English/`
- Evidence: `sources/evidence/<DOC-ID>/`
- Legacy / optional intermediate: `sources/markdown/`
- Legacy Git binary mirror: `sources/Original/`
- Human HTML: `DarumaPPAP/MyResourceCenter-Portal/documents/English/<slug>/`

## 3. Japanese route

日本語Originalは再生成しない。

```text
SRC → LANG → CAT → PTR → DONE_ORIGINAL
```

- `SRC`: Canonical Drive Original identity / integrity確認
- `LANG`: Original本文からJapaneseを確認
- `CAT`: Drive file ID / Canonical URLをCatalog登録
- `PTR`: PortalからCanonical Drive Originalを直接開くPointer確認

## 4. English route

English OriginalはHumanが日本語で読めるStatic HTMLへ高忠実度で再構築する。

**Canonical Drive Original → Source-faithful Japanese Content → Visual Reconstruction → Portal HTML**

単なる講演要約へ圧縮しない。

## 5. Retention contract

原則保持:

- title / speaker / project / session context
- section progression
- body / bullet / sub-bullet
- definitions / examples / analogies / anecdotes
- code / pseudo-code / equations
- numeric values and measurement conditions
- before / after comparisons
- rejected alternatives / failed experiments
- trade-offs / limitations / caveats
- feature / option / device / tool lists
- relevant speaker notes
- visual-only facts
- conclusion / production lessons

Importance classificationは削除権限にならない。

## 6. Preservation Map

English Sourceの全page / slideを必ず次のどれかへ割り当てる。

- `normalized`
- `merged-with-adjacent`
- `visual-preserved`
- `omitted-with-reason`
- `unreadable`

全Source Unit accountedでない状態をCompleteにしない。

## 7. Representation / Visual

Presentation形式:

- prose
- table
- code
- original-figure
- reconstructed-diagram
- chart
- mixed

Reconstructed Diagram / Chart / Supplemental Visualを生成する場合は `.ai/skills/knowledge-figure-design/SKILL.md` を必須適用する。

## 8. Completion gates

English documentは全Gateが閉じた場合のみ `DONE_JAPANESE_PRESENTATION`。

| Gate | Requirement |
|---|---|
| SRC | Canonical Drive English Originalを取得し全体Structure確認 |
| LANG | Original本文からEnglishを確認 |
| MAP | 全Source UnitをPreservation stateへ割当 |
| TXT | Text / lists / code / equations / numbersを日本語Contentへ保持 |
| VIS | Visual-only facts / Figure / Tableを確認・保持 |
| NOTE | Source teaching orderに沿う日本語Contentを完成 |
| REP | HTML Presentation形式を決定 |
| HTML | Static HTML + assetsを生成 |
| QA | Source-vs-HTML / omission / number / code / visual / link review |
| DEPLOY | PortalへDeployし実URLを確認 |
| CAT | Drive Original / deployment record / language / pathsを同期 |

## 9. Portal HTML requirements

- 日本語で読める
- responsive
- Canonical Drive Original link常設
- Source / 補足 / 解釈を混同しない
- Figure / Code / Tableが読める
- private metadataを公開しない
- GitHub PagesでStaticに閲覧できる

## 10. Original / Presentation hierarchy

```text
Google Drive Original           ← AI / factual Source of Truth
├─ GitHub Catalog / Registry    ← identity / routing
├─ sources/evidence/            ← QA
├─ Portal HTML                  ← Human Presentation
├─ Markdown                     ← build intermediate / legacy derived
└─ sources/Original/            ← Legacy Git mirror only
```

Markdown / HTML / Generated Skill / GitHub mirrorでOriginalを上書きしない。

## 11. Runtime grounding

ユーザーが登録資料を元に回答・分析・設計・実装・問題作成等を依頼した場合は `.ai/skills/registered-source-grounding/SKILL.md` を適用し、Canonical Google Drive Originalを直接参照する。

## 12. Migration

- 既存GitHub Original binaryはこのPolicy変更だけで削除しない。
- Drive側の存在、Drive file ID、Catalog対応を検証した別MigrationでLegacy mirrorを整理する。
- Legacy MarkdownはBuild Intermediate / Derivedとして必要性を別途判断する。

## 13. Acceptance

### Japanese

- Canonical Drive Originalが登録済み
- PortalからDrive Originalを直接開ける
- 不要な再生成をしていない
- `DONE_ORIGINAL`

### English

- Canonical Drive Originalを直接解析済み
- Source-specific detailが日本語HTMLへ保持されている
- generated visualがknowledge-figure-designを通過
- Portalで実際に閲覧可能
- Canonical Drive Originalへのlinkがある
- Registry / Catalog / Deploy先が一致
- `DONE_JAPANESE_PRESENTATION`

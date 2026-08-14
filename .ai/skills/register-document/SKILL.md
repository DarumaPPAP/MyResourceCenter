# register-document

## Purpose

PDF / PPTX等の資料を、原本を保持しながら検索可能な日本語Knowledge Noteへ変換してMyResourceCenterへpublishする。

成果物は講演要約でもSource transcriptionでもない。

**Lossless Source Preservation + Progressive Synthesis + Representation Decision** により、Source Factを失わず、人間が重要事項を理解しやすいDocumentへ再構成する。

新規登録は原則 `KNOWLEDGE_ENHANCED_V2`。

## Intake

最初にGoogle Drive `KnowledgeLibrary/Sources/未登録` を検索する。対象資料が無ければ処理を開始しない。

## Three layers

1. **Source Layer** — Source Unit / Evidence / 数値 / Code / Figure / Decision / Failure
2. **Knowledge Layer** — Concept / Relation / Cause / Trade-off / Decision trail
3. **Presentation Layer** — Prose / Table / Code / Original Figure / Diagram / Chart

Source Layerの情報をPresentation Layerへ同じ密度で転記しない。
一方で、Critical / 主要Importantは十分な説明を残し、Figureを増やす代わりに本文を薄くしない。

## Anti-premature-summary

禁止:

- 冒頭だけで資料全体の結論を固定する。
- Sourceを3〜5個の要点へ先に圧縮し、その要点だけから本文を書く。
- 中間SummaryをEvidenceの代替にする。
- Performance値からPlatform / Resolution / Scene等の条件を落とす。
- Rejected alternative / Failure / Constraintを消す。
- Source未確認領域を一般論で補完する。
- Batch処理量を増やすためにSource review / Evidence / Figure / QAを省略する。

許可:

- Provisional hypothesis
- Mutable outline
- Partial draft
- Iterative synthesis
- Importance-based compression

## Structure Scan

詳細執筆前にSource全体の地形を確認する。

- TOC / Agenda
- Chapter / Heading
- Page / Slide boundary
- Speaker Notes
- Table / Figure / Caption
- Code / Equation
- Appendix / Index

TOC / Indexは通常本文KnowledgeにはしないがCoverage計画に使う。

## Source Unit

- PDF: page
- PPTX: slide
- DOCX / HTML / Markdown: semantic section

新規Documentでは可能な限りProcessing Workspaceを作る。

```text
sources/evidence/<DOC-ID>/
├─ state.json
├─ units.json
├─ evidence.jsonl
├─ synthesis.json
└─ representation.json
```

## Evidence Ledger

Canonical type:

`concept / requirement / constraint / architecture / pipeline / data / resource / algorithm / equation / code / decision / alternative / rejected-alternative / performance / quality / failure / artifact / edge-case / production-rule / workflow / validation / example / definition / reference`

Importance:

- `critical`
- `important`
- `supporting`
- `reference`

CriticalはFinal Human Noteで意味が失われないこと。ReferenceはEvidence側だけに保持してよい。

## Progressive synthesis

Sourceを読み進めながら以下を更新する。

- document thesis
- major topics
- relationships
- open questions
- contradictions
- mutable outline

Coverage完了前でも十分なEvidenceがあるSectionからProvisional Draftを開始してよい。

ただしCoverage未完了をCompleteとしてpublishしない。

## Representation Decision — 必須

Knowledge Clusterが形成されたら `.ai/skills/representation-decision/SKILL.md` を適用する。

**図数を先に決めてはいけない。**

Critical ClusterとPresentation上重要なImportant Clusterごとに、次を比較する。

- prose
- table
- code
- original-figure
- reconstructed-diagram
- chart
- mixed

結果を `representation.json` へ保存する。

Relationship / Timeline / Handoff / Pipeline / Dependency / Quantitative Patternだけでなく、Buffer / Memory / Layer構造、Before / After、Decision trail、Failure→Mitigation、Multi-stage AlgorithmでもVisualを積極的に検討する。

**Visual採用基準は従来より緩める。**
文章だけでも説明可能でも、図があることで理解速度が明確に上がり、Source Factだけで安全に構成できるなら`mixed` / Visualを選んでよい。

`visualRequired: true` のClusterはFinalization前にArtifactを用意する。

再構成図 / Chartを選んだ場合だけ `knowledge-figure-design` を適用する。

## Human Knowledge Note

Human Noteへ内部QAを露出しすぎない。

原則本文へ置く:

- この資料で分かること
- Sourceに基づく本論
- 必要なTable / Code / Figure
- 明示した解釈
- 短い情報境界

Critical / 主要Importantは、Sourceが支える範囲で「何を・なぜ・どうやって・Trade-off / Failure / Constraint」を少し丁寧に書く。
Figureがあるからという理由で本文をCaption数行へ縮めない。

原則Evidence Workspaceへ退避:

- 全Source Coverage表
- Unit処理一覧
- Critical Evidence検品表
- Representation Decision一覧
- Finalization checklist

必要なSource page / slide rangeは本文中の重要Factへ直接付ける。

## Adaptive execution window

Tracking上のBacklog Batchと、**1回の実作業量（Execution Window）を分離する。**

Backlogが3資料単位で区切られていても、1回の作業を必ず3資料へ固定しない。
質を落とさない範囲で、今後のExecution Windowは次を基本とする。

- **標準目標: 4資料**
- **拡張: 5資料** — 全対象がLight〜Standardで、Source取得・Visual review・Figure生成・QAが十分に回せる場合のみ
- **縮小: 1〜3資料** — Heavy / Extreme Source、画像主体、巨大PPTX/PDF、Speaker Notes密度が高い、Code / Equationが多い、Source accessが不安定、Figure生成量が多い場合

### Complexity triage

資料数だけではなく、開始前に以下を見る。

- raw file size
- page / slide量
- text layerの読みやすさ
- Speaker Notes量
- 画像主体か
- Code / Equation / Table密度
- Source FigureのVisual review量
- Representation Decisionで想定されるFigure生成量
- Source access / extraction制約

目安として:

- `>100 MB` はHeavy候補
- `>300 MB` はExtreme候補

ただしsizeだけで決めない。小さくても画像主体・高密度なら縮小する。

### Quality floor — 絶対に削らない

Execution Windowを増やしても、**各資料は独立して7 Gateを全て閉じる。**

- Source全体Reviewを共有Summaryで代用しない。
- Evidenceを資料間で混ぜない。
- Representation Decisionをまとめて済ませない。
- Figure QAを省略しない。
- 本文量を減らさない。
- Catalog / Source boundary / Validationを後回しにしてDONEへしない。
- 5資料を無理に完了させるより、4資料で質を維持する方を優先する。
- 作業途中で想定より重いと判明したら、その時点でExecution Windowを縮小してよい。

### Tracking Batchとの関係

`B01`, `B02` ... の3資料単位は**進捗管理用の固定区分**として維持する。
Execution WindowはBatch境界を跨いでよい。

例:

```text
Tracking:
  B06 = Legacy 16-18
  B07 = Legacy 19-21

Execution Window:
  Legacy 17-20 の4資料を処理
```

ただし4資料すべてが7 Gateを閉じられるComplexityである場合だけ実行する。

## Procedure

1. 未登録Sourceを取得。
2. MIME / 原本保管先 / duplicateを確認。
3. 次候補SourceをComplexity triageし、Execution Windowを1〜5資料で決める。
4. Target Markdown pathとWorkspaceを決定。
5. Structure Scan。
6. Source Unit一覧作成。
7. Unitを逐次処理。
8. Evidenceを保存。
9. UnitごとにCheckpoint。
10. Provisional Knowledge Model / Mutable Outlineを更新。
11. 十分なEvidenceからPartial Draft開始。
12. Decision / Implementation / Performance / Failure / Contradictionを深掘り。
13. Knowledge Clusterを作る。
14. **Representation Decision Passを全主要Clusterへ実行。**
15. Visual Clusterへ`knowledge-figure-design`を適用。
16. Prose / Table / Code / Original FigureもDecision通りに統合。
17. Figure追加後も本文説明量が落ちていないか確認。
18. 全Unit処理状態を確認。
19. Coverage Review。
20. Presentation Review。
21. Representation Review — 未判定Critical Cluster / 未生成Visual Requiredを確認。
22. `source_scope` / `coverage_status`確定。
23. FullならWorkspace Finalization Gateを通す。
24. Markdown / images / Catalog更新。
25. 必要ならAgent Knowledge Skill生成。
26. Validation後Branch + PRでpublish。
27. GitHub側Validation / Merge後にDrive `未登録`を整理。

## Figure policy

- Figure枚数の固定ノルマ禁止。
- **Visual採用判断は従来より積極的にする。** 「無いと理解不能」だけでなく「あるとかなり分かりやすい」を採用理由にできる。
- Figureは本文の代替にしない。文章量を削らず補助表現として追加する。
- Sourceにないnode / edge / value / causalityを追加しない。
- Screenshot / Visual comparison自体がEvidenceならOriginal Figureを優先。
- 再構成Diagramは`knowledge-figure-design`のSource / Type / Layout / Visual QAを通す。
- Figure Candidateを選ぶ責務は`representation-decision`、描画設計の責務は`knowledge-figure-design`。

## Finalization

`coverage_status: complete` はWriting permissionではなくFinalization permission。

Completeとしてpublishするには:

- 全Source Unitの状態が確認済み。
- Failed / unread範囲を隠していない。
- Critical EvidenceがKnowledge Noteへ統合済み。
- Critical EvidenceにRepresentation Decisionがある。
- `visualRequired: true`のCritical ClusterにArtifactがある。
- Figure追加によって本文が薄くなっていない。
- Source hashが一致。
- Presentation Review済み。

partial Sourceは`source_scope: partial / coverage_status: partial`として明示する。

## Acceptance

- Source Factと解釈 / 推測 / 再構成 / 外部補完が区別される。
- Source順の機械コピーではなく理解しやすい構造。
- Decision / Implementation / Performance / Failureが追える。
- Figure数を先に決めていない。
- Visual判断が過度に厳しくない。
- Figureを増やしても本文量・Source review・QAが減っていない。
- 主要Knowledgeごとに表現形式の理由がある。
- Human Noteに内部QA情報を過剰露出しない。
- Execution Windowを増やしても、各資料の7 Gateを個別に完了している。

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

## Anti-premature-summary

禁止:

- 冒頭だけで資料全体の結論を固定する。
- Sourceを3〜5個の要点へ先に圧縮し、その要点だけから本文を書く。
- 中間SummaryをEvidenceの代替にする。
- Performance値からPlatform / Resolution / Scene等の条件を落とす。
- Rejected alternative / Failure / Constraintを消す。
- Source未確認領域を一般論で補完する。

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

Relationship / Timeline / Handoff / Pipeline / Dependency / Quantitative Pattern等でVisualの方が理解が速く正確なら`visualRequired: true`とする。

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

原則Evidence Workspaceへ退避:

- 全Source Coverage表
- Unit処理一覧
- Critical Evidence検品表
- Representation Decision一覧
- Finalization checklist

必要なSource page / slide rangeは本文中の重要Factへ直接付ける。

## Procedure

1. 未登録Sourceを取得。
2. MIME / 原本保管先 / duplicateを確認。
3. Target Markdown pathとWorkspaceを決定。
4. Structure Scan。
5. Source Unit一覧作成。
6. Unitを逐次処理。
7. Evidenceを保存。
8. UnitごとにCheckpoint。
9. Provisional Knowledge Model / Mutable Outlineを更新。
10. 十分なEvidenceからPartial Draft開始。
11. Decision / Implementation / Performance / Failure / Contradictionを深掘り。
12. Knowledge Clusterを作る。
13. **Representation Decision Passを全主要Clusterへ実行。**
14. Visual Required Clusterへ`knowledge-figure-design`を適用。
15. Prose / Table / Code / Original FigureもDecision通りに統合。
16. 全Unit処理状態を確認。
17. Coverage Review。
18. Presentation Review。
19. Representation Review — 未判定Critical Cluster / 未生成Visual Requiredを確認。
20. `source_scope` / `coverage_status`確定。
21. FullならWorkspace Finalization Gateを通す。
22. Markdown / images / Catalog更新。
23. 必要ならAgent Knowledge Skill生成。
24. Validation後Branch + PRでpublish。
25. GitHub側Validation / Merge後にDrive `未登録`を整理。

## Figure policy

- Figure枚数の固定ノルマ禁止。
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
- Source hashが一致。
- Presentation Review済み。

partial Sourceは`source_scope: partial / coverage_status: partial`として明示する。

## Acceptance

- Source Factと解釈 / 推測 / 再構成 / 外部補完が区別される。
- Source順の機械コピーではなく理解しやすい構造。
- Decision / Implementation / Performance / Failureが追える。
- Figure数を先に決めていない。
- 主要Knowledgeごとに表現形式の理由がある。
- Human Noteに内部QA情報を過剰露出しない。

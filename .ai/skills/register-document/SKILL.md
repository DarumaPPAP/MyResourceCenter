# register-document

## Purpose
PDF / PPTX等の資料を、原本を保持しながら検索可能な日本語Knowledge Noteへ変換してMyResourceCenterへpublishする。

成果物は単なる講演要約ではない。一方で、Sourceを漏らさないことを理由に原資料の順番・粒度をそのまま人間向け本文へコピーしてはいけない。

新規登録は原則 `KNOWLEDGE_ENHANCED_V2` を使用し、詳細規格は `.ai/skills/strengthen-markdown/references/knowledge-note-v2.md` を正本とする。

## Intake
最初にGoogle Drive `KnowledgeLibrary/Sources/未登録` を検索する。対象資料が無ければ処理を開始しない。

## Core model — Lossless Source + Progressive Synthesis

Knowledge生成は次の3 Layerを分離する。

1. **Source Layer** — Source Fact / 数値 / Code / Figure / Decision / FailureをEvidenceとして失わず保持する。
2. **Knowledge Layer** — Topic間の因果、比較、Trade-off、Decision trailを理解・統合する。
3. **Presentation Layer** — 人間が最も理解しやすい順番・粒度へ再編集する。

`Source Coverage Map` はWriting Gateではなく **Evidence Ledger / Coverage QA** として扱う。

- Coverage完了前でも、十分なEvidenceがあるSectionから `Provisional Draft` を開始してよい。
- 新Evidenceで理解が変わったらOutline / Draftを積極的に書き直す。
- `coverage_status: complete` になる前にFinalとしてpublishしてはいけない。
- Sourceの順番とHuman Documentの順番は一致しなくてよい。

## Anti-premature-summary

禁止:

- 最初の数ページだけで資料全体の結論を固定する。
- 全Sourceを先に3〜5個の要点へ圧縮し、その要点だけから本文を膨らませる。
- 中間SummaryをSource Factの代替にする。
- Problem / Solution / Resultだけ残し、中間の設計判断を消す。
- 性能値からPlatform / GPU / Resolution / Scene条件を落とす。
- 採用案だけ残し、比較・Rejected alternative・Failureを消す。
- Source未確認領域を一般論で補完する。

許可:

- Provisional hypothesis
- Mutable outline
- Partial draft
- Iterative synthesis
- Importance based compression

## Structure Scan

全文を詳細に書き始める前にSource全体の地形だけを確認する。

- Table of Contents / Agenda
- Chapter / Heading
- Page / Slide boundaries
- Speaker Notes
- Table / Figure / Caption
- Code / Equation
- Appendix / Index

TOC / Indexは通常本文のKnowledgeにはしないが、Structure ScanとCoverage計画には利用する。

## Source Unit

Sourceごとの処理単位:

- PDF: page
- PPTX: slide
- DOCX / HTML / Markdown: semantic heading section

新規Documentでは可能な場合、次を初期化する。

```bash
python tools/knowledge_processing_state.py init \
  --markdown-path sources/markdown/<file>.md \
  --source-path '<original source ref>' \
  --source-hash sha256:<hash> \
  --unit-kind page \
  --unit-count <N>
```

Workspace:

```text
sources/evidence/<DOC-ID>/
├─ state.json
├─ units.json
├─ evidence.jsonl
└─ synthesis.json
```

Source Unitを処理したらCheckpointを更新する。長いSourceで中断しても未処理Unitから再開する。

## Evidence Ledger

重要Factは可能な範囲でEvidenceとして保持する。

Canonical type:

`concept / requirement / constraint / architecture / pipeline / data / resource / algorithm / equation / code / decision / alternative / rejected-alternative / performance / quality / failure / artifact / edge-case / production-rule / workflow / validation / example / definition / reference`

Importance:

- `critical` — 技術理解・Decision・Failure・主要Performanceに必須
- `important` — 実装詳細・重要な例
- `supporting` — 理解補助
- `reference` — Sourceとして保持すればよい詳細

Human Documentでは全Evidenceを同じ密度で書かない。Criticalは詳しく、Referenceは必要ならEvidence側だけに保持してよい。

## Progressive synthesis

一定量のEvidenceを得た時点で以下を作ってよい。

- provisional thesis
- major topics
- relationships
- open questions
- contradictions
- mutable outline

ただし、これらはFinalではなくSourceを読み進めるたび更新可能とする。

一定ページごとの処理では「累積Summary」を繰り返さない。Intervalでは次だけを記録する。

- new topics
- changed assumptions
- new decisions
- new failures
- contradictions
- outline changes
- open questions

Source Evidenceそのものは上書き・再要約しない。

## Procedure

1. `未登録` から対象Sourceを取得する。
2. 拡張子/MIME、原本保管先、重複を確認する。
3. Target Markdown pathを決め、必要ならProcessing Workspaceを初期化する。
4. Structure Scanを行う。
5. Source Unit一覧を作る。
6. Unitを逐次処理し、Fact / Decision / Failure / 数値 / Code / FigureをEvidenceへ追加する。
7. Unit処理ごとにCheckpointを保存する。
8. 十分なEvidenceが得られたSectionからProvisional Draftを開始してよい。
9. `strengthen-markdown` を適用し、Mutable Outlineを更新しながらKnowledge Noteへ再構成する。
10. Sourceに応じArchitecture / Pipeline / Data / Algorithm / Implementation / Alternatives / Performance / Failure / Constraints / Reproductionを深掘りする。
11. 図が文章・表より速く正確に理解できる場合だけ `knowledge-figure-design` を適用する。
12. 全Unitの処理状態を確認する。
13. Coverage Review: Critical Evidenceの欠落、Unread Unit、読めなかった範囲を確認する。
14. Decision / Implementation / Performance / Failure / Contradiction Reviewを行う。
15. Presentation Review: 重要度、章順、重複、説明品質を確認する。
16. `coverage_status` と `source_scope` を確定する。
17. Full coverageの場合はProcessing Workspaceのfinalize checkを通す。
18. Markdown / Catalog / imagesを更新する。
19. 必要なら `.ai/skills/compile-knowledge-skill/SKILL.md` でAgent向け派生Skillを生成する。
20. Validation後にBranch + PRでpublishする。

## Coverage / Finalization

`coverage_status: complete` はWriting permissionではなく **Finalization permission**。

Fullとしてpublishする場合:

- 全Source Unitの状態が確認できる。
- unread / failed範囲を隠していない。
- Critical Evidenceが本文または明示的なTarget Sectionへ統合されている。
- Source hashが処理開始時と矛盾していない。

取得不能範囲がある場合は `source_scope: partial` / `coverage_status: partial` とし、完全版を装わない。

## Source change / Resume

Source hashが変わった場合、古いCheckpointを無条件にResumeしない。変更Unitと関連Evidence / Sectionをinvalidateして再評価する。

## Translation / identifiers

英語資料は日本語へ翻訳する。ただしAPI、class、function、variable、Shader keyword、algorithm名など検索性が下がるidentifierは英語を維持する。

## Figure policy

- 図数を固定ノルマにしない。
- Sourceにないnode / edge / 数値 / causalityを追加しない。
- Screenshot / 写真 / Visual comparison等、原像保持が重要なものは無理にSVG化しない。
- 再構成SVGは原資料の技術内容を基に日本語で再構成したことを明記する。

## Public boundary

- `MyResourceCenter` がMarkdown本文・Evidence・図版・原資料追跡情報の正本。
- `MyResourceCenter-Portal` はHuman向けUIとpublic-safe metadataのみ。
- Evidence Ledger / private source trackingをPortalへ投影しない。

## Acceptance

- Markdownが日本語で読める。
- Source Factと解釈 / 推測 / 再構成 / 外部補完が区別される。
- Source coverageのためだけに本文を肥大化していない。
- Source順を機械的にコピーせず、人間が理解しやすい構造になっている。
- 重要なDecision / Implementation / Performance / Failureが追える。
- Coverage未完了のDraftをCompleteとしてpublishしていない。
- 固定文字数・固定Heading数を品質そのものとして扱わない。
- Genericな一般論・Checklist・言い換えで水増ししていない。
- Agent向けSkillを生成した場合もKnowledge Note / EvidenceがSource of Truthのままである。

# ゲームシナリオライターを支援するAIツール開発の実践 — Dify・Prompt・Human-in-the-Loop

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_review_81_pages
coverage_status: complete
language: ja
source_id: 1g-VSA86GwGztXt8If9EQqstzJuNpEoia
document_id: DOC-E51533733F48
-->

## この資料で分かること

- シナリオ制作支援を「巨大な1 Prompt」にせず、Character consistency / Dialogue / Dialect / Typoの個別Toolへ分ける理由。
- Context Windowへ情報を大量投入するより、Taskに必要なCharacter設定だけを抽出してPrompt Noiseを減らす設計。
- Confluence HTML、過去Scenario、独自Vocabulary等を、AIが扱いやすいStructured Dataへ変換する実践方法。
- DifyをPrototypeに使う強みと、外部File・Python Module・Knowledge移送等で現れるPlatform Boundary。
- 「AIの指摘が正しい」ことと「Writerがそのまま採用できる」ことを分離し、Human Judgmentを残す考え方。

## 情報境界

本NoteはCygamesの講演資料81ページをSourceとする。資料は専門用語を抑えて業務Toolの設計・Prompt・Dify運用を説明しており、特定LLMの一般BenchmarkやDify全機能の評価ではない。Sourceで示された「精度が高い」「回答が良くなる」等は講演内Prototype / Production Feedbackに基づく表現であり、任意のGame ScenarioやModelで同等結果を保証しない。

## 1. Problem — Writerの仕事を1 Promptへまとめない

シナリオ制作では、Character数やScenario量が増えるほど、Writerが把握すべき設定・過去表現・用語が増える。Sourceは「AIにScenarioを書かせればよい」という大きな問題設定ではなく、制作工程の中にある具体的なBottleneckを切り分ける。

![Scenario AI Tool Suite](./images/scenario_ai__tool_suite_ja.svg)

*図: Character consistency / Dialogue / Dialect / Typoを別Toolとして扱う既存V2 Figure。*

講演で扱われるToolは大きく4つある。

1. ScenarioがCharacter設定と矛盾していないか調べる。
2. Character固有のVocabularyを使った台詞作成を支援する。
3. Character性を考慮した方言監修を支援する。
4. 誤字・表記上の問題を複数観点で検出する。

この分割には運用上の意味がある。各Taskで必要Data、正解の定義、Prompt、評価方法が異なるため、1つの万能Promptへ集約すると改善箇所を特定しにくい。Sourceでも誤字検出を個別Promptへ分けることで、単独実行の精度とTest容易性が高まると説明される。

## 2. Context Reduction — 「入る量」ではなく「必要な量」を考える

Character consistency Toolでは、Character設定がConfluenceの1 Character 1 PageのHTMLとして保持されていた。しかしPageには今回使わない補足や長文が大量に含まれる。

近年ModelのContext Windowに「一応入る」場合でも、Sourceは次の問題を挙げる。

- Token / Money Costが増える。
- Responseまで時間がかかる。
- 不要情報がNoiseになり、回答が不正確になりやすい。

そのため「読める最大量」を目標にせず、**Taskに必要な情報だけを短いContextとして作る**。

![Character Setting Context Reduction Pipeline](./images/scenario_ai__context_reduction_pipeline_ja.svg)

*図: Confluence HTMLから必要Fieldだけを抽出してConsistency Checkへ渡すFlowを再構成。*

具体的には、BeautifulSoupでHTML Tagを落とし、そのTextからAIへ必要項目だけ抽出させる。抽出結果はJSONを経由し、名前・身長・性格・好き嫌い等の必要Fieldを安定して取り出す。

```text
Confluence HTML
    ↓ BeautifulSoup
plain text
    ↓ AI extraction + required fields
structured JSON
    ↓ compact formatting
Character settings + target Scenario
    ↓
Consistency Check
```

Sourceの例では最大10 Character分の設定をScenarioと合わせてPromptにする。ここでの重要点は、巨大Contextを許容することではなく、**Character設定を短くして比較対象を限定する**ことである。

## 3. Character Consistency — AIの「厳しさ」もFailureになる

![Character Consistency Flow](./images/scenario_ai__character_consistency_ja.svg)

*図: Compact Context → AI Check → Result → Writer Judgmentの既存V2 Figure。*

Prototypeでは、Character設定とScenarioの一致点・矛盾点をAIが指摘する。FeedbackではCheck精度が高い一方、指摘が厳しく、AIの言うとおりに直すとScenarioとして成立しないことがあるとされた。

これは重要なBoundaryである。Character設定は制約であっても、物語では例外、成長、嘘、演技、意図的な違和感が存在し得る。資料はそこまで一般化して説明していないが、実運用Feedbackとして**結果をWriter側で解釈して扱う必要がある**ことを明示している。

したがってToolの役割は「自動修正して正解へ収束させる」ではなく、Writerが見落とした可能性のある矛盾Candidateを短時間で提示することにある。

## 4. Dialogue Support — 1000語のVocabularyを意味から探す

一部Characterは独自Vocabularyを持ち、例えば一般語をCharacter固有の別表現へ置き換える。Source例ではVocabulary Listが約1000語あり、従来Searchが完全一致中心で、近い意味の表現を探すのに時間がかかっていた。

Toolでは、AIに次をContextとして与える。

- 指示とOutput Format。
- 作成したい台詞の意味。
- 過去の台詞 約100行。
- 独自Vocabulary List 約1000語。

AIは入力文を文節単位に見ながら、使えそうな固有語Candidateを提示する。ここでも「完成台詞をAIが決める」より、**探索しづらい大きなVocabularyから意味の近い候補を見つける**ことへ問題を限定している。

## 5. Dialect Review — 「方言」ではなくCharacterとしての方言を参照する

一般的な関西弁を生成できても、Game Characterでは年齢・性格・演出意図により言い回しが異なる。同じDialectでも、元気なCharacterと上品なCharacterでは自然な表現が変わる。

SourceはTraining用の特別Dataを新規作成するのではなく、**Release済みで方言監修済みのScenario**を正解Dataとして利用する。そこへCharacter設定を加え、なぜその表現が適切か説明できる形へする。

![Dialect Review Human Loop](./images/scenario_ai__dialect_human_loop_ja.svg)

*図: 監修済みScenarioとCharacter設定をReferenceにし、AI提案をWriterが判断するLoopを再構成。*

Prototype Feedbackでは「迷ったときに使える回答」が出た一方、「そのままで過去に使用例がある語は、そのままで大丈夫と教えてほしい」という改善要望も出ている。つまりUserが欲しいのは単なる生成ではなく、**過去の正解例に照らした安心材料と理由**である。

## 6. Typo Detection — 難しいTaskほど分解する

既存のBERTベース誤字検出機能が古くなったため、新しいAIで作り直す。Sourceでは検出観点を分ける。

- 一般的な誤字。
- ら抜き / い抜き / さ入れ言葉。
- 補助動詞の漢字表記。
- 常用漢字表にない読み方。

これらを一度の呼び出しでまとめず、個別Prompt / 複数回のAI Callとして実行する。特に難しい漢字読みの判定は二段階へ分け、Modelが「読み方を知っているか」と「文章を正しく解釈できるか」を分離して評価しやすくする。

Production Feedbackでは、AIが「理解った」を誤字として検出しても、Writerの装飾表現かもしれない、また「僕」が「しもべ」と読める可能性もある、というHuman側の指摘が示される。**複数解釈をまとめ上げる最後の判断はHumanの仕事として残る**。

## 7. Dify — Prototype速度は高いが、Boundaryを見極める

![Dify Prototype / Production Boundary](./images/scenario_ai__dify_constraints_ja.svg)

*図: Difyで速くPrototypeできる領域と、外部Data / Python Module / Production配置の制約を示す既存V2 Figure。*

講演ではWindows上のDify Community版を利用し、WorkflowをLow-codeで構築している。PromptやNodeを視覚的に繋ぎ、Python Code自体もAIで生成できるため、WriterからFeedbackを受けてPrototypeを素早く修正する用途と相性が良い。

一方で、Productionへ進むとPlatform Constraintが見える。

- WorkflowからCharacter名を指定して任意のTextを参照するような処理が簡単ではない。
- Knowledge機能にはKeyword Search APIの不具合があり、構築したKnowledgeを別Dify環境へ移すことやApp配布も負担になる例が示される。
- 外部Databaseを別途導入すると、今度は将来Maintenanceが増える。
- Typo Toolでは外部File読み込みやPython Module利用が必要な箇所をDifyで完結できず、Production版をAWS上へ構築した。

つまりDifyを「本番基盤として必ず使い続ける」と決めていない。**Prototypeで素早く業務価値とPromptを検証し、Platform Boundaryを超える部分は別実装へ移す**という使い分けになっている。

## 8. Human-in-the-Loop — AIはWriterのDecisionを閉じない

4 Toolに共通するのは、AIのOutputを最終成果物として固定しないことだ。

| Tool | AIが支援すること | Humanへ残る判断 |
|---|---|---|
| Character consistency | 設定との一致・矛盾Candidate | Scenarioとして例外を許すか |
| Dialogue | Vocabulary Candidate探索 | どの語を台詞へ採用するか |
| Dialect | 過去監修例に基づく候補・理由 | Character表現として自然か |
| Typo | 複数観点の検出 | 装飾表現・多義性をどう扱うか |

この構造により、AIが「正しすぎる」ことでCreative Workを壊すFailureを避ける。SourceはHumanを単なる承認Buttonとして置くのではなく、**意図・例外・表現の最終解釈を担う主体**として残している。

## 9. 主要ポイント

- AI導入対象を「シナリオ制作全部」にしない。具体的Bottleneckへ分解する。
- Context Windowに入るからといって全部入れない。Noise / Cost / Latencyを減らすためTask関連情報へ圧縮する。
- HTML等の既存DataをAIへ直接投げ続けず、必要FieldをStructured JSONへ変換する。
- 過去のRelease済み・監修済みDataは、Character性を含むReferenceとして利用価値が高い。
- 難しいTypo判定をTask分割することで、どこでModelが失敗したか評価しやすくする。
- DifyはPrototypeの高速化に使い、外部Data / Module / Distribution等のBoundaryを超えたら無理に閉じ込めない。
- 最終的なCreative JudgmentはWriterに残し、AIは検索・比較・Candidate提示を高速化する。

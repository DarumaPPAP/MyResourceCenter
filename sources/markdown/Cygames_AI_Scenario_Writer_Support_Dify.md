# ゲームシナリオライターを支援するAIツール開発の実践 — Dify・Prompt・Human-in-the-Loop

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: LLM, Dify, ScenarioWriting, PromptEngineering, StructuredOutput, HumanInTheLoop
level: production / AI tooling
engine: Dify / Cygames internal tools
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料81ページを、Toolごとの目的・Input・Prompt設計・Prototype結果・運用上の制約まで残す詳細版として再構成しています。technical identifierは英語表記を維持します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。原本はGoogle Driveを正本として保持します。

- **原資料**: `ゲームシナリオライターを支援するAIツール開発の実践 ― 設計とプロンプトの工夫 ―.pdf`
- **登壇**: 株式会社Cygames 開発運営支援 / ゲームエンジニア
- **ページ数**: 81
- **主題**: Scenario Writerの作業を丸ごと生成AIへ置き換えるのではなく、独立した小さな支援Taskへ分解して既存制作Flowへ組み込む

## この資料で分かること

- 長いCharacter設定をそのままPromptへ入れず、**Taskに必要な情報だけへ圧縮する**方法。
- AIに「完成原稿」を作らせるより、矛盾候補・語彙候補・監修候補・誤字候補を出させる方がHuman-in-the-Loopへ載せやすいこと。
- Difyを使ったPrototypeで、API連携・JSON整形・Python処理を組み合わせる実践例。
- 「Context windowに入るか」ではなく、Cost / Latency / Accuracyを含めてPrompt量を決める考え方。
- Low-code Toolの制約にぶつかったとき、複雑な外部Systemを増やすより単純な実装を選んだ事例。

---

# 1. 背景 — Scenario制作で何が重くなっていたか

長期運用GameではCharacter数が増え、Writerが把握すべき情報も増える。

さらに制作するScenario自体が大量になるため、Scenario Writerには:

- Character設定との整合性確認
- 過去発言・固有語彙の検索
- 方言や口調の監修
- 誤字・読みの確認

といった「書くこと以外」の確認作業が積み上がる。

講演では、既存のScenario執筆ToolそのものをAI化するのではなく、**独立したAI ToolでCoverできる狭いTaskを見つける**方向を取っている。

DifyのCommunity版をWindows上で利用し、Workflow型のAI Applicationを低CostでPrototypeした。

---

# 2. 対象にした4つのTool

講演で扱う主な支援Taskは:

1. ScenarioがCharacter設定と矛盾していないか調べる
2. 特徴的なCharacterの台詞作成を支援する
3. 方言監修を支援する
4. 誤字検出を支援する

この4つに共通するのは、**AIが最終成果物の責任者ではない**こと。

AIはCandidate / Warning / Supporting Informationを出し、Writerが採否を決める。

![Tool suite](./images/scenario_ai__tool_suite_ja.svg)

*図: 支援Tool群 — **原資料の技術内容を基に日本語で再構成***

---

# 3. Character設定との矛盾Check

## 3.1 解決したい課題

Scenarioに登場するCharacterが、設定と矛盾した発言・行動をしていないか確認したい。

AI単体でも比較は可能だが、毎回:

- ScenarioをCopy
- Character設定を探す
- Promptを作る

のでは定着しない。

目標はScenario IDだけ指定すれば、既存Systemから必要情報を集めてCheckできるTool。

## 3.2 最初の設計

DifyからAPIを呼び、Scenario本文を取得する。

次に登場Characterを特定し、それぞれのCharacter設定をPromptへ入れる。

概念的には:

```text
Scenario ID
  ↓
Scenario writing tool API
  ↓
Scenario text
  ↓
Detect participating characters
  ↓
Load character settings
  ↓
LLM consistency check
  ↓
一致点 / 矛盾候補
```

## 3.3 Character設定が長すぎる

設定はConfluenceで1 Character 1 Page程度だが、Pageには今回のTaskでは不要な補足や長文も含まれる。

最近のModelなら大量TextをContextへ入れられるが、資料では明確に:

- Costが増える
- 処理時間が増える
- 回答も不正確になりやすい

と整理している。

つまり:

> Context Windowに入る = 入れるべき

ではない。

## 3.4 必要な情報だけ抽出する

まずBeautifulSoupでHTML tagを除去する。

その後、AIに必要な項目だけ抽出させる。

例:

```json
{
  "character": {
    "名前": "...",
    "身長": "...",
    "性格": "...",
    "好き": "...",
    "嫌い": "..."
  }
}
```

情報が存在しない項目は空にする。

ここでJSONを挟む理由は、単なる見栄えではなく**必要項目を安定して取り出すため**。

![Character consistency](./images/scenario_ai__character_consistency_ja.svg)

*図: Character consistency check — **原資料の技術内容を基に日本語で再構成***

## 3.5 最終Promptの考え方

Scenarioと、最大10 Character程度のCompactな設定TextをPromptへ入れる。

重要なのはCharacter Page全体を渡さず、Taskに必要な情報へ絞ったこと。

## 3.6 Prototype結果

設定との矛盾判定自体は精度が高かった。

ただし問題もあった。

**指摘が厳しすぎる**。

AIの指摘をすべて正しいものとして修正すると、Scenarioとして成立しなくなる場合がある。

つまりAIはConsistency checkerとして有効だが、Narrative上の意図や例外まで最終判断できるわけではない。

最終的な解釈はWriter側が行う。

## 3.7 Productionへ進めると別問題が出る

Prototypeでは特定ProjectのCharacter設定形式へ合わせれば動く。

しかし実運用では:

- Scenario Toolは複数Projectで使う
- ProjectごとにCharacter設定の持ち方が違う

ため、GenericなIntegrationが難しくなる。

AI精度だけでなく、**Source Dataの標準化・Integration設計がProduction化の壁になる**好例。

---

# 4. 特徴的な台詞作成支援

## 4.1 課題

一部Characterは:

- 独自の語彙
- 特殊な言い換え
- 大量の固有表現

を持つ。

Writerは口調そのものは書けても、「この意味に対応する固有語は何か」を探すのに時間がかかる。

資料例では独自語彙Listが**約1000語**。

完全一致検索だけでは、意味が近い語を探しづらい。

## 4.2 AIへ任せる範囲

AIに最終台詞を書かせるのではなく、入力文を文節へ分け、各文節に使えそうな固有語のCandidateを返す。

Promptへ入れる情報は:

- 作成したい台詞の内容
- 過去の台詞 約100行
- 独自語彙List 約1000語

資料では、Characterが実際にどのように固有語を使うかを過去例から理解させる。

## 4.3 Output設計

例えば:

```text
入力:
動物園でパンダが元気に笹を食べる姿が公開されました

候補:
動物園:
- 禁足地
- 百獣の監獄
- 異界の檻
...
```

のようにCandidateを出す。

Writerは候補から選び、自分で台詞を仕上げる。

## 4.4 Prototypeで出た要望

実際に使うと、単に候補が出ればよいだけではない。

例えば:

- その語が実際に過去使用されているかSourceを確認したい
- Scenario Toolから直接呼びたい
- Copy & Pasteを減らしたい

といったWorkflow側の要望が出る。

ここでもAI性能より**既存制作ToolとのIntegration**が重要になる。

---

# 5. 方言監修Tool

## 5.1 課題

方言や特殊口調は、文法変換だけでは不十分。

Character性や過去の言い回しに合っている必要がある。

## 5.2 Input

- 過去の台詞
- Character設定
- 監修対象Text

を使う。

## 5.3 良かった点と限界

AIは多くの候補を出せるが、同じ語でもContext次第で複数の読み・解釈が成立する。

資料例では「温い」の読みや、「僕」が別の意味で成立する可能性など、機械的に一意へ決められないCaseが示される。

最終的には:

> 複数可能性を考慮して指摘をまとめるのは人間の仕事かもしれない

という結論が出ている。

これはHuman-in-the-Loopを残す理由として重要。

---

# 6. 誤字検出Tool

## 6.1 「難しいTaskを一発で解かせない」

誤字検出を作り直す中で、難読語などを一度に判定させると不安定になる。

そこでTaskを2段階へ分ける。

概念的には:

```text
Step 1
難しい読み / 怪しい箇所を抽出

Step 2
抽出された候補だけを詳細判定
```

## 6.2 Task分割の利点

- 各Stageを個別にPrompt改善できる
- 各Stageを個別に評価できる
- 何が失敗したか切り分けやすい
- 全部を1 Promptへ押し込むよりReasoning scopeを限定できる

講演全体でも重要なPattern。

---

# 7. Difyを使う上で直面した制約

![Dify constraints](./images/scenario_ai__dify_constraints_ja.svg)

*図: Dify制約と回避 — **原資料の技術内容を基に日本語で再構成***

Low-code ToolはPrototype速度を上げる一方、Production要件で制約も出る。

## 7.1 「特定CharacterのTextを正確に取りたい」問題

DifyにはKnowledge機能がある。

しかしKnowledge検索は、

- 文書を登録
- 後から類似検索

という用途に向く。

今回欲しいのは:

> Character名を指定したら、そのCharacterの設定Textを確実に1件取得する

というKey-Value的な参照。

Semantic Searchはこの用途に対してOverkillであり、Exactnessも扱いづらい。

## 7.2 最終的にPythonへTextを埋め込む

いくつか方法を検討した結果、非常に単純な方式を採用した。

```python
chara_info = {
    "キャラA": "キャラAの設定",
    "キャラB": "キャラBの設定",
}

def main(chara_name):
    return chara_info[chara_name]
```

洗練された外部Databaseではないが:

- 他Softwareが不要
- Workflow内で完結
- Exact lookupできる
- 管理対象が小さいなら十分

という利点がある。

「AI SystemだからVector DBを使うべき」のような過剰設計を避けた事例。

## 7.3 Access Control

Dify ApplicationへAccess制限を付けたい。

専用Authentication Systemを新設せず、Application Proxyを使い、既存User管理へ乗せる。

Dify側URLを外部URLへ変更し、Proxy側に必要URLを設定する。

実装作業自体は比較的小さかったが、実運用ではIT管理側との検証に時間がかかる。

AI ToolのProduction化では、Model / Promptより**社内Access controlや運用承認の方が長い**こともある。

---

# 8. Prompt設計で繰り返し出てくる原則

## 8.1 Contextは短い方がよい

資料ではContext Windowの最大量を追うのではなく:

- 安い
- 速い
- 正確

になる方向で不要情報を落とす。

## 8.2 先にDataを整形する

Raw HTMLや長文を直接Main Taskへ入れず、必要情報をJSONへ抽出してから使う。

## 8.3 Output形式を決める

Candidate / Field / Check resultなど、Writerが比較しやすい形にする。

## 8.4 難しいTaskは分割する

一発の巨大Promptを避け、Stageごとに評価可能にする。

## 8.5 AIへ最終責任を渡さない

Scenario / Character表現はCreative intentがある。

AIの判定は「絶対に直すべきError」ではなく、**Writerが見るべきCandidate**として提示する。

---

# 9. 4 Toolを横断して見える設計Pattern

| Task | AIに渡すもの | AIが返すもの | Humanの役割 |
|---|---|---|---|
| Character consistency | Scenario + Compact設定 | 一致点 / 矛盾候補 | 物語上許容するか判断 |
| 台詞支援 | Input文 + 過去台詞 + 語彙List | 文節ごとの語彙候補 | 最終台詞を構成 |
| 方言監修 | 台詞 + 過去例 + Character性 | 修正候補 / 注意点 | 複数解釈を判断 |
| 誤字検出 | Text | 怪しい箇所 / 詳細判定 | Context上の正誤を決定 |

共通しているのは、**AIが最終成果物をCommitしない**こと。

---

# 10. 実装・設計へ持ち帰るポイント

- Context Window容量ではなく**Task relevance**で入力を決める。
- Source HTML / Wiki Pageは、Main Prompt前にNormalizeする。
- 抽出StageではJSON等のStructured Outputを使い、必要fieldを安定させる。
- Creative work支援は「完成品生成」より「候補提示」「矛盾検出」「検索支援」に寄せるとHuman reviewしやすい。
- Prototype精度が高くても、ProjectごとのSource Data構造が違えばProduction化は難しい。
- Semantic Search / Vector DBはExact lookupが欲しいCaseでは必ずしも最適ではない。
- Low-code Toolの制約は、外部Systemを増やさず単純なPython処理で解ける場合もある。
- Authentication / Access Control / IT validationもProduction scopeに含める。

---

# 11. 読むときの注意点

- 「短いPromptが常に正しい」という一般則ではない。ここではTaskに不要な情報が大量に含まれていたCaseで有効だった。
- Character consistencyのAI判定はNarrative intentを完全には扱えない。
- 過去台詞やCharacter設定を使う場合、権限・更新頻度・Source freshnessを別途管理する必要がある。
- PythonへText直書きする方式はData量・更新頻度が小さい場合のTrade-offであり、大規模Data管理にそのまま拡張する設計ではない。

---

## Knowledge Notes — 検証チェック

- [ ] Promptへ不要なSource全文を入れていないか
- [ ] Main Task前にData normalization stageを置けないか
- [ ] Structured Outputでfield欠損を防げるか
- [ ] AI OutputをCandidateとして扱うべきTaskか
- [ ] HumanがSourceへ戻って確認できるか
- [ ] ProjectごとのSource format差を吸収できるか
- [ ] Semantic Searchが本当に必要か、Exact lookupでよくないか
- [ ] Access controlと更新運用まで設計されているか

### Knowledge化するときに残すべき情報

- **採用理由**: Writerの判断を置き換えず、検索・確認Costを下げる
- **失敗しやすい案**: 長いSourceをそのままPromptへ投入する
- **重要な工夫**: HTML cleanup → AI extraction → JSON → Main Task
- **Human-in-the-Loop**: AIの指摘を最終判断にしない
- **Production制約**: ProjectごとのData形式、Difyの参照機能、Access control

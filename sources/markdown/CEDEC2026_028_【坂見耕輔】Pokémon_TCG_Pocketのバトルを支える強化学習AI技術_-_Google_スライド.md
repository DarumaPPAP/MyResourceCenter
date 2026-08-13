<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, ReinforcementLearning, PokemonTCGPocket, Transformer, AtomicAction, LiveOps, GameAI
level: production / machine learning
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# Pokémon TCG PocketのBattleを支える強化学習AI技術

## この資料で分かること

この講演が解くのは「強い対戦AIを一つ作る」問題ではない。2026年7月時点で約540のDeck、約3,500枚のCardというLive Service環境で、**Playerが使う多様なDeckを代わりに操作でき、Card追加後もMaintenance Costを抑えられる対戦AI**を作る問題である（pp.18, 67）。

強化学習を採用しつつ、複雑なGame Actionを`AtomicAction`へ分解し、Deck Distribution、Card Synergy、Inference Cost、Rare Effectの探索不足といったProduction固有の課題へ個別対策を入れている。

---

## なぜ強化学習か — DeckごとのHand Ruleを増やさない

対戦AIはPlayerのDeckを使って代わりにPlayするため、Playerが使用するDeck全体へ対応する必要がある（p.18）。DeckごとにHand-crafted Ruleを持つと、Card追加・Meta変化のたびにRule Maintenanceが増える。

強化学習は大量のSelf-play / TrialからAction Policyを改善する方式として紹介される（p.23）。目的は「RLなら万能」ではなく、**Live Serviceで増え続ける組合せに対してManual Rule増加を抑える**ことにある。

## Training Distribution — Playerが使うDeck分布へ近づける

対戦AIModelはTransformer、Parameter数約2Mの例が示される（p.36）。RLはTrainingで与えられたDeckを使って学ぶため、Training Deck Distributionを実際のPlayer使用分布へ近づける必要がある。

ここはData問題である。Model Architectureだけ変えても、Playerが使わないDeckばかりSelf-playすればProduction分布へ合わない。

## Card Synergy — CandidateをHierarchyで管理する

Deck / Card候補では、Parent Candidateが編成された場合だけChild Candidateを候補へ入れるTree構造を使い、一方向Synergyを表現しやすくする（p.44）。

全Card pairをFlatに管理するのではなく、**Dependencyのある候補だけを条件付きで展開する**。

---

## AtomicAction — 複雑なActionを一回の巨大Classificationにしない

Game Actionは「進化する」だけでも、Action Type、対象Pokémon等、複数選択を含む。そこでActionを細かい`AtomicAction`へ分解し、必要な選択が揃うまでAIへStateを再入力する（p.51）。

例では、

1. `ActionType: 進化`を選ぶ。
2. Actionが未完成なので次のStateをAIへ渡す。
3. 進化対象を選ぶ。
4. Actionが完成したらGame Engineへ渡す。

というFlowになる。

AtomicAction分解によりAction Spaceを扱いやすくする一方、同一Board Stateで複数推論するCostが増える。

## Model Separation — AtomicAction部分だけ分離する

特徴量の大半はBoard Stateを表すため、AtomicAction選択のたびに重いBoard Encodingをやり直すのは無駄になる。そこでAtomicAction情報を処理するModelを分離し、同一Boardについては計算を使い回してInference / Training Costを削減する（p.63）。

これはAction Decompositionが作ったCostをArchitecture側で回収するDecisionである。

---

## Rare Card Effect — Textを読ませるだけでは解けない

Card約3,500枚の環境で、対戦AIはEffect Textを読んでその場でReasoningする方式ではない（p.67）。Rare Effectを使えるState自体にTraining中到達できなければ、良いActionを学べない。

したがってRare Scenarioを学習させるには、同一Boardから複数Scenarioを探索する、Effectが有効になるStateへData Distributionを作る等、**Experience Generationの設計**が必要になる。

## Live Service向けRLの条件

講演まとめでは、Live Service Battle AIにRLは有力な選択肢の一つとし、Maintenance Costを抑えつつ強いModelを作れる点、AtomicAction分解、分解によるズレを吸収するLoss、同一Boardから複数Scenario探索等を挙げる（p.80）。

ここから持ち帰るべきことは、「RLを使う」ではなく次のProduction Packageである。

- Player distributionに近いTraining Deck
- Complex ActionのAtomic decomposition
- Shared Board computation
- Rare Scenarioへ到達するExperience generation
- Card / Deck更新へ耐えるMaintenance model

## 情報境界

約540 Deck、約3,500 Card、2M Parameter等は講演時点の値。Loss詳細やTraining Cluster規模、Win Rate等、Evidenceにない数値は補完していない。RLが全Card Gameへ最適という一般化もしない。

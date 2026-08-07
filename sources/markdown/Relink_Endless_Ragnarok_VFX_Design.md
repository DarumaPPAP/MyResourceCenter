# アートとゲームデザインをつなぐVFX設計 — Endless Ragnarokにおける表現と可読性の両立

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: VFX, Readability, CombatDesign, InformationDensity, ArtDirection, Relink, Playability
level: visual design / game design
engine: GRANBLUE FANTASY: Relink - Endless Ragnarok
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: Google Drive原本PDFは100MBを超え、現在のConnectorではraw本文を全取得できません。本稿は原本を正本として保持しつつ、**CEDEC 2026公式セッション説明で確認できる設計思想を詳細に整理した補完版**です。公式説明を越える具体実装・Parameter・数値は追加していません。

> **情報境界**: 「VFX = 補助情報」「見る→判断する→入力する」「Art調和と可読性のConflict」「4人同時・高密度3D Action」「空間方向 / Energy量 / 時間方向の3軸」はCEDEC公式説明で確認できる内容です。原本Slide固有の実例詳細は未取得です。

- **原資料**: `アートとゲームデザインを繋ぐVFX設計.pdf`
- **公式セッション**: CEDEC 2026
- **講演者**: 蔦 直樹 / Cygames
- **対象**: Console / PC
- **分野**: Visual Arts + Game Design

## この資料で分かること

- VFXを「最後に派手さを足す演出」ではなく、Game DesignとPlayer Inputをつなぐ**設計Layer**として扱う考え方。
- 4人同時Play × 3D Action × 高頻度・高密度Battleで、なぜ普通のVFX Reviewが破綻しやすいか。
- 可読性だけを強めると世界観から浮き、Artへ馴染ませすぎるとGameplay Signalが消えるという構造的Trade-off。
- Playerの`見る → 判断する → 入力する`を支援する「補助情報」としてVFXの役割を再定義する方法。
- 情報過多を感覚語だけで扱わず、**空間方向 / Energy量 / 時間方向**の3軸へ分解する考え方。

---

# 1. なぜVFX Designを構造化する必要があるのか

CEDEC公式説明では、多くの現場でVFX問題が:

- 「眩しい」
- 「読めない」

といった体感語で現れやすいことが問題として提示される。

この状態ではReviewが:

```text
もっと弱く
もっと派手に
もう少し見やすく
世界観に合わせて
```

のような相対的な指示になりやすく、根本原因を共有しにくい。

VFXをGame Design layerとして整理する目的は、**「何のためにこのEffectが存在するか」を共通言語にすること**。

![Support information](./images/relink_vfx__support_information_ja.svg)

*図: VFXは補助情報 — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

---

# 2. VFXを「補助情報」として再定義する

公式説明で示される中心Concept:

> Playerの「見る → 判断する → 入力する」という瞬間を支える補助情報

これはVFXの責務をVisual Appealだけから拡張する。

## 2.1 見る

Playerが画面から必要な変化を発見する。

## 2.2 判断する

発見した情報から:

- 危険か
- 攻撃機会か
- 自分 / 味方 / 敵のどのActionか

などを判断する。

具体Signal分類の全一覧は公式説明では公開されていないため、本稿では追加推測しない。

## 2.3 入力する

判断した結果をController Inputへ変換する。

つまりVFXが読めないと、Graphicの問題ではなく**Action GameのInput Loop自体が遅れる**。

---

# 3. 4人同時Playが情報密度を増幅する

Relinkは4人同時Playの3D Action。

Single-playerの1 Characterだけを考えたEffectでも、4人が同時に:

- 攻撃
- Ability
- Large effect

を発生させれば画面占有が重なる。

さらにEnemy側のActionやEnvironmentが同時に存在する。

公式説明はこの状態を**情報過多環境**として扱う。

問題はEffect単体の出来ではなく、**複数Effectが重なったときのScreen全体**で起きる。

---

# 4. Art HarmonyとReadabilityのConflict

![Art readability](./images/relink_vfx__art_readability_ja.svg)

*図: Art Harmony × Readability — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

公式説明が示す構造的課題は2方向。

## 4.1 可読性を優先しすぎる

Gameplay Signalを強調するため:

- 色差を大きくする
- Brightnessを上げる
- Screen占有を増やす

等へ寄せすぎると、Effectが世界観から浮いて見える。

※ここで挙げた具体操作は一般的なVisual例であり、原資料が個別にこれらを採用したという意味ではない。公式に確認できる事実は「可読性を重視するとVFXが世界観から浮く」というConflict。

## 4.2 Artへの調和を優先しすぎる

BackgroundやCharacterのPaletteへ馴染ませすぎると、重要な判断情報が背景に埋もれる。

結果としてVisual Artとしては綺麗でも、Playerが反応すべきTimingを見失う。

## 4.3 正解は片側ではない

この資料の核は「Readabilityを上げろ」ではない。

**Art Harmony / Readability / Playabilityを同時に成立させるため、VFXの強度を構造的にControlする**こと。

---

# 5. Effect単体ReviewからScreen全体Reviewへ

公式セッションの「画面全体を俯瞰したVFX強度Control」という表現が重要。

1つのEffectをSolo Previewで見ると問題なくても、Battle中には他の情報とCompetitionする。

したがってReview対象を:

```text
Effect Aの綺麗さ
```

だけでなく:

```text
Effect A
+ Effect B
+ Enemy Action
+ Background
+ Character silhouette
+ Camera
= Playerが読むScreen
```

として扱う必要がある。

上記は公式Conceptを理解するための構造化であり、個別Rendering implementationを示すものではない。

---

# 6. 「情報過多」を3軸へ分解する

![Three axis](./images/relink_vfx__three_axis_density_ja.svg)

*図: 3軸情報密度Control — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

Endless Ragnarokでは、前作でUserから指摘された情報過密問題への対策として:

1. **空間方向**
2. **Energy量**
3. **時間方向**

の3軸を導入したと公式説明にある。

ここから先の具体Parameter式やThresholdは公開説明にないため、本稿では推測しない。

---

# 7. 空間方向という軸

空間方向は「Effectがどこに、どのように重なるか」を考えるための軸と解釈できる。

ただし、原資料の具体分類や実装Ruleは確認できていない。

確実に言えるのは、情報過多を単純なParticle countではなく、**Spatialな重なりとしても分解した**こと。

Knowledgeとして持ち帰る場合は、実Projectで:

- Screen region
- World-space overlap
- Character silhouetteとの重なり

等のどれを採用するかを別途定義する必要がある。

この3例は適用候補であり、原資料の採用仕様ではない。

---

# 8. Energy量という軸

公式説明では2本目をEnergy量としている。

「強い / 弱い」という感覚を、1つのControl dimensionとして分けて考えるための枠組み。

Energyが何のParameter Combinationで算出されるかは公開情報では確認できない。

したがって:

- Brightness
- Size
- Particle count
- Distortion

等を勝手に公式仕様として結び付けるべきではない。

重要なのは、**Visual intensityを独立した調整軸として扱う設計思想**。

---

# 9. 時間方向という軸

3本目は時間方向。

高密度Actionでは、一瞬だけ強いEffectと、長時間居座るEffectではScreenへの影響が違う。

公式が具体的なDuration Ruleを公開しているわけではないが、情報密度をTemporal dimensionでもControlする考え方が明示されている。

この軸を入れることで「同時に全部強い」状態を避ける設計が可能になる。

---

# 10. 3軸へ分ける価値

「読めない」というProblemを1 Parameterで解こうとすると:

```text
全部小さくする
全部暗くする
```

のような一律弱体化になりやすい。

3軸へ分ければConceptually:

```text
Spatial densityは高いが短時間
Energyは高いが孤立している
長時間残るのでEnergyを抑える
```

のようにTrade-offを議論できる。

これは3軸Conceptから導く設計上の解釈であり、原資料の具体Ruleそのものではない。

---

# 11. VFXをGame Designerと共有できるLanguageへする

CEDEC公式の対象AudienceにはVFX ArtistだけでなくPlanner / Directorも含まれる。

つまり目的はVFX Artist内部の制作Techniqueだけではない。

`補助情報`という定義を使うとReviewで:

- このEffectは何を知らせるか
- その情報はいつ必要か
- 他の情報よりPriorityが高いか
- Screen全体で競合していないか

をGame Design側と共有しやすい。

これらはConceptから導かれるReview questionであり、公開された専用Tool仕様ではない。

---

# 12. 「派手さを削る」のがGoalではない

講演者Messageでは、Endless Ragnarokで:

> ド派手なVFX表現の魅力を損なわず、状況を読み取りやすくしてActionへ集中できること

を目指したと説明される。

つまりGoalはOptimization的なVFX削減ではない。

```text
Visual spectacle
       ×
Readable information
       ×
Player action focus
```

を共存させる。

---

# 13. Production Reviewへ落とすときの考え方

原資料の具体Review Sheet等は確認できていないため、以下は**公式ConceptをProjectへ適用する際の一般化**として分離する。

## Source Fact

- VFXを補助情報として捉える
- 4人同時の情報過多を扱う
- Art調和と可読性を両立する
- 3軸で情報密度をControlする

## 適用時の質問例

- このEffectがPlayerへ伝える情報は何か
- 同Timingに他の重要Signalはあるか
- どの空間で競合するか
- どの程度のVisual intensityが必要か
- どのDurationだけ強調すべきか

この区別をMarkdown内で明示しておくことで、Source Factと派生Design Ruleを混同しない。

---

# 14. 実装・設計へ持ち帰るポイント

- VFX Reviewを「綺麗 / 眩しい」の感想だけで終わらせず、Player information flowへ紐づける。
- Character / Enemy / Background / VFXを別々にReviewせず、最終Screen全体のInformation Densityを見る。
- Visual intensityを一律に下げず、Spatial / Energy / Temporalのように分解できるか検討する。
- Gameplay SignalのPriorityをGame Design側と共有する。
- Art Harmonyを守ることとGameplay Signalを守ることを二者択一にしない。
- VFX調整のGoalを「弱くする」ではなく「派手さを残しつつ判断可能にする」と定義する。

---

# 15. 読むときの注意点

- 本稿はDrive原本全Slideを取得できていないため、CEDEC公式説明から確認できる範囲のみをSource Factとしている。
- 3軸の具体数式、Threshold、Tool UI、Shader Parameter等は公開情報から確認できない。
- 本文中の「適用時の質問例」や3軸から導く一般化はSource FactではなくKnowledge化のための解釈。
- `Energy量`をBrightnessやParticle countの単純和と決めつけない。原資料の定義詳細は未確認。

---

## Knowledge Notes — 検証チェック

- [ ] VFXの役割をGameplay informationとして説明できるか
- [ ] Playerの見る→判断→入力を阻害していないか
- [ ] Art HarmonyとReadabilityの両方をReviewしているか
- [ ] Solo Effectではなく4人 / 高密度状態で確認しているか
- [ ] Spatial / Intensity / Temporalの複数軸でProblemを分解できるか
- [ ] Source FactとProject向け派生Ruleを分けて記録しているか

### Knowledge化するときに残すべき情報

- **Core definition**: VFX = Player判断を支える補助情報
- **Conflict**: 世界観への調和 ↔ 可読性
- **Environment**: 4人同時 × 3D Action × 高頻度・高密度Battle
- **Control axes**: 空間方向 / Energy量 / 時間方向
- **Goal**: 派手さを失わず、状況を読み取りやすくする
- **制約**: 原本全Slide未取得。具体実装は未確認

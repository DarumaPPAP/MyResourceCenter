# 派手さと見やすさは両立できる — Shadowverse: Worlds Beyond エフェクト・3D背景のVisual設計

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_raw_pdf_visual_review_155_pages
coverage_status: complete
language: ja
source_id: 1vQI3dSSIZQXPSFXbxOqqFVDdgHqxfBNI
document_id: DOC-993E844262D1
-->

## この資料で分かること

- 「正統進化したVisual」と「直感的な視認性」を、別目標ではなくPlayabilityの同一要件として扱う設計。
- Effectの方向性「明るくモダン」を、緩急・視覚的な新鮮さ・明るさへ分解して具体化する方法。
- NovaShader、Post Effect、Effect Layerをどう役割分担し、表現を増やしてもScreenを破綻させないか。
- Fixed Camera前提の3D Backgroundで、PBR・Lighting・Object配置・Card/UIとの重なりをどう制御するか。
- Battleに反応するDynamic Gimmickで没入感を増やしながら、視認性と描画CostをTestplayで調整する考え方。

## 情報境界

原本PDFは152MB超・155ページの画像主体資料でText Layerが利用できなかったため、本Noteは全155ページをRenderしてVisual Reviewした結果に基づく。図中UI、比較画像、登壇資料の説明から確認できる範囲だけを採用し、NovaShader内部実装、具体Shader code、Renderer構成、Platform別CostなどSourceに明示されない情報は補完しない。

## 1. Playability — 「正統進化」と「視認性」を同じGoalへ置く

![Visual Goal Balance](./images/svwb_visual__design_balance_ja.svg)

Shadowverse: Worlds BeyondがBattle Visualに置く要件は、「前作より豪華にする」だけではない。新規Userにも既存Userにも遊びやすくするため、**正統進化したVisual / 演出**と**直感的な視認性**を同時に成立させる。

ここでReadabilityは最後のQA項目ではなく、Art Directionの入力条件である。Effect、Stage、Card Frame、Dynamic Backgroundを個別に完成させてから調整するのではなく、最終Battle ScreenでAttentionが競合しないよう設計する。

## 2. Effect — 「明るくモダン」を3つの設計軸へ分解する

![Effect Design Axes](./images/svwb_visual__effect_design_axes_ja.svg)

Effectは前作の意図を継承しつつ「明るくモダン」へ更新する。その言葉を感覚のまま使わず、Sourceでは次の3軸へ分解する。

- **緩急** — 常に最大輝度・最大密度にせず、見せ場と抜きを作る。
- **視覚的な新鮮さ** — 新しいTexture処理やDistortion、Outline等で前作との差を感じさせる。
- **明るさ** — 暗い/重いだけでなく、作品全体の現代的なToneへ寄せる。

これにより「派手にして」という抽象要求を、どの軸を動かすかという制作判断へ変換できる。

## 3. NovaShader — 表現力だけでなくIteration Costで選ぶ

Sourceでは標準機能だけで要求表現を作り切る難しさからNovaShaderを導入する。選定理由は機能数だけでなく、開発Cycleの速さ、学習Costの低さ、Customization、Artistが扱いやすいGUIを含む。

Production Toolは最終Frameの表現力だけで評価しない。大量のEffectを反復制作する場合、**一回の表現上限よりIterationの速さが総品質へ効く**というDecisionとして読める。

## 4. Effect Composition — Shader / Post / Layerを役割分担する

![Effect Design Factors](./images/svwb_visual__effects_ja.svg)

資料中では、TintとGradation Map、DimpleとBloom、複数Map、Distortion、Chromatic Aberration、Outline抽出、Color調整等が紹介される。単一Shaderに「豪華さ」を背負わせず、複数の処理を組み合わせて新鮮さと緩急を作る。

さらに描画順の違うEffect Layerを用意し、BloomやAdditiveの見え方を制御する。これは単にPassを増やす話ではなく、Card / Character / UIと競合した際に**どの表現を前へ出すかを制作側が制御できるようにする**ための仕組みである。

## 5. 3D Background — Fixed CameraをDesign Constraintにする

Battle StageではPBRを導入する一方、物理的に正しい質感をそのまま最終像にするのではなく、ShadowverseらしいImageへ調整する。Camera Angleが固定されることを前提に、Object配置、段差、Lighting、Tile variation、草等の細部を最終Viewに合わせる。

固定Cameraは制約であると同時に最適化されたArt Directionを可能にする。2D的な絵作りを3Dへ取り込む例や、特定Viewから成立する破壊表現もこの前提の上にある。

## 6. Readability — Background単体ではなくBattle Screen全体で制御する

![Background Readability](./images/svwb_visual__background_readability_ja.svg)

Stage単体で美しくても、Cardを置いた瞬間に情報が衝突すればBattle Screenとして失敗する。SourceではBackground Objectの高さ、段差、Cardとの重なり、明暗差などを調整し、最大数のCardが並んでも読める状態を確保する。

特に重要なのは、視認性を「Effectを弱くする」だけで解決していないことだ。Screen Areaごとに情報量をRegulateし、前景のCard/UIへAttentionを残しながらBackgroundの世界観を維持する。

## 7. Card Frame — 立体感と質感で「実在感」を作る

資料は複数種のCard Frameを3Dとして扱い、Material / Lightingを状態に応じて変化させる。狙いはDecoration量ではなく、立体感と質感からCard自体の「実在感」と操作時の気持ちよさを上げることにある。

ここでも派手さはReadabilityと対立させない。CardはBattle情報そのものなので、最も目立たせたい瞬間と通常状態の差を作り、情報を読む操作と演出の快感を両立させる。

## 8. Dynamic Gimmick — 「目立ちすぎないけど感じる」を狙う

Battle進行へ反応してBackgroundが変化すると、StageがDecorationからGameplayに反応するLayerへ変わり、没入感を上げられる。一方でBackgroundが主役になるとCard Battleを阻害する。

Sourceが示す理想は、Background変化を「目立ちすぎないけど確かに感じる」強度へ置くことだ。Fogの流れ、Light変化、Stage gimmick等は、変化そのものを見せるのではなくBattle体験を補助する。

## 9. Trade-off — 派手さ・視認性・描画Costを同時に調整する

![Dynamic Gimmick Trade-off](./images/svwb_visual__dynamic_gimmick_tradeoff_ja.svg)

Dynamic EffectやLightを増やせば、没入感と同時に2つのFailureが増える。

- 画面が明るくなりすぎる、Cardと重なる、Attentionを奪うなどの**Readability Failure**。
- Effect / Light / Material処理増加による**Draw Cost Failure**。

対策は、Cardへ重ねない、Whiteoutさせない、Timingを選ぶ、Pseudo Lightingを使う、Material表現を調整する、といった複数手段の組み合わせになる。最終判断はTestplayを繰り返し、Battle Screen全体で確認する。

## 10. Production Ruleとして残るもの

この資料から残る最も強いRuleは、ArtとReadabilityを二者択一にしないことだ。

```text
Visual Evolution
      +
Readability
      ↓
Playability
```

Effect、Background、Card、Gimmickのどれかを単独で最大化せず、最終Screenで情報の優先順位を保つ。派手さを減らすのではなく、**どこで、いつ、どのLayerが目立つかを設計する**ことで両立させる。

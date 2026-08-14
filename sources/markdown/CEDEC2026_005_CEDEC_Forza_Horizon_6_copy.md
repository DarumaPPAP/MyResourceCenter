# 「日本らしさ」の作り方 — FORZA HORIZON 6 における文化監修

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_and_visual_review_27_pages
coverage_status: complete
language: ja
source_id: 1MaCTeCC7YrN4W9ZbYWi88RoJaBZK3fat
document_id: DOC-B6C26991DBE4
-->

## この資料で分かること

- Cultural Consultant（文化アドバイザー）をLocalizationの後工程ではなく、**何を作るかを決める開発初期の判断機能**として置く理由。
- 日本未訪問の開発者が多いTeamへ、言語・文化・クルマ・Art・Soundまで含めたOnboardingを行う方法。
- 「日本らしさ」を記号の寄せ集めにせず、生活感・敬意・細部・地域差・Forza HorizonらしいFUNを同時に成立させる考え方。
- Research Tripを観光ではなく、道路・住宅・食・音・車文化・人の振る舞いを観測するProduction Researchへ変える方法。
- 看板、地名、祭、歴史建築、Player House、Emote、Missionまで文化監修が横断する実際のScope。

## 情報境界

本NoteはGoogle Drive原本PDF 27ページをTextとRenderの双方で全ページReviewして再構成した。講演内の観察・表現判断はFORZA HORIZON 6開発における文化監修の事例であり、「日本文化の唯一の正解」や他Projectへそのまま適用すべきChecklistとして扱わない。講演者・開発TeamがResearch Tripで得た観察も、統計的な社会調査ではなくProduction Researchとして読む。

## 1. Cultural ConsultantはLocalizationと入口が違う

![Cultural Consulting Pipeline](./images/cedec2026_005_cultural_consulting_pipeline_ja.svg)

Localizationは、作られていくText / UI / Scenario / Voice等を各言語・地域へ適応する。一方Cultural Consultantは、世界観・Character・歴史・文化描写等の**Contentそのものが文化的に妥当か**を開発初期から見る。

Sourceの比較で重要なのは「どちらが上位か」ではなく、関わるTimingとDecisionの種類が違うことだ。

| 観点 | Localization | Cultural Consultant |
|---|---|---|
| 主目的 | 言語・表現を対象市場へ適応 | Content自体の文化的妥当性・敬意を確認 |
| 主対象 | Text / UI / Scenario / Voice等 | World / Character / History / Culture表現 |
| 主なTiming | 初期〜Masterまで各工程 | World / Scenario / Character設計段階から |
| 判断 | 「どう伝えるか」 | 「何を作るか」「何を避けるか」 |

文化的な誤りや不快なStereotypeを最後のQAで修正するのではなく、**設計のInputとして早く入れる**ことが中心思想になる。

## 2. Onboarding — Teamへ日本の前提Contextを配る

資料では、開発Staff約100人に対して日本を訪れたことのある人がごく少数という前提からOnboardingを始めている。最初は「こんにちは」から入り、日本語のひらがな・カタカナ・漢字、敬語、四季、食、Entertainment、Sport、職人文化等を扱う。

さらにGame Design / Car Culture / Art / Soundへ広げる。

- 海外の人が日本をどう誤解しやすいか。
- 日本と海外のGame Cultureの違い。
- 避けるべきStereotype。
- 日本人自身が「日本特有」と気づきにくい習慣。
- 国産 / 海外Car、Motorsport、Subculture。
- Location、Biome、Music Genre、Soundscape、楽器。

Onboardingは知識講座ではなく、**以後のDesign Reviewで共通語彙を持つためのContext Sync**と読むと分かりやすい。

## 3. 目標は「正確な日本」だけではない

![Japanese-ness Target](./images/cedec2026_005_japaneseness_target_ja.svg)

FORZA HORIZON 6で目指す「日本らしさ」はSourceで3つの方向へ整理できる。

1. 海外から見ただけの記号的な日本ではなく、生活感がある。
2. 日本人や日本を深く知る人から見ても違和感が少ない。
3. Forza HorizonシリーズらしいFantasy / FUNを失わない。

文化監修はDocumentaryの完全再現を目指す役割ではない。Accuracyだけを最大化してGameとして退屈になってもGoalを外すし、FUNだけを優先してStereotypeへ落ちてもGoalを外す。**AuthenticityとGame IdentityのTrade-offを早期に会話できる状態**を作ることが役割になる。

## 4. Research Tripを「現地のTexture収集」にする

![Research Observation Lenses](./images/cedec2026_005_research_observation_lenses_ja.svg)

主要Memberは東京都内〜郊外、横浜、鎌倉、箱根等を回り、観光名所だけでなく住宅街・海岸沿い・徒歩移動・食事・Shopping・公共交通・Car meet等を体験する。

ここで観測対象はAsset Referenceより広い。

- **Street / City**: 街の清潔さ、案内、工事、広告、道路、駐車場。
- **Behavior**: 列、礼儀、時間の正確さ、食事の作法、参拝作法。
- **Car Culture**: 車両の清潔さ、Hornの少なさ、PA / SA、Taxi、Tuning、Car meet。
- **Sound**: 歩行者Noise、Game Center、新幹線、店舗Music、Soundscape。
- **Food / Commerce**: コンビニ、デパ地下、喫茶、飲食店の密度。
- **Season / Nature**: 梅雨、夏、植生、地形、温泉・旅館。

「写真を撮る」だけでなく、**その場所で人がどう振る舞い、何が聞こえ、どの程度静かか**までDataにしている点が重要である。

## 5. 「秩序ある混沌」「敬意」「細部」は直接Asset名ではない

Research Tripの観察には`organized / orderly chaos`、文化の根底にある「敬意」、細部への強い配慮といった抽象語が出てくる。

これらをそのまま「敬意Texture」「秩序Prefab」へ変換することはできない。価値は、後のDesign Decisionに対して問いを立てられることにある。

- この街並みのNoise levelは現地の感覚と合うか。
- Signageは情報量が多いだけでなく、配置や用途に必然性があるか。
- Shrine / Temple / Stone Lantern等を雰囲気Propとして混同していないか。
- Car sceneが「派手で騒がしい日本」という単一Stereotypeへ寄っていないか。

抽象Observationを具体Assetへ直結させるのではなく、**Review Questionへ変換する**のが安全である。

## 6. Cultural ConsultationはAMA型でProject全域へ広がる

SourceではAMA（Ask Me Anything）として、非常に細かい相談例が並ぶ。

- Car Liveryへ使うことわざ。
- Mascot候補とFood Ranking。
- 日本でよく見るPose / Emote。
- Food DeliveryをMissionへ使う場合の自然さ。
- 伝統文様、家紋、表札、玄関の土間。
- 石塔と灯籠の違い。
- 神話・民話のCreature。

このScopeは「文化監修担当が全Assetを承認する」という意味ではない。制作Teamが迷った時に、**小さな疑問を早く投げられるCommunication Channelを常時持つ**ことが重要である。

## 7. Season / Festival / Signage / Landmarkも同じ原則で見る

後半のSourceは四季、祭・風習、Shop名 / Signage、歴史的建築・Landmark、Map / Area Name、Player Houseまで具体化する。

四季では単に桜・雪を置くのではなく、季節に伴うLandscape / Event / Weatherの変化を扱う。Festivalでは文化的意味とGame上の演出を両立する。Signageでは実在Brandをそのまま使うだけでなく、Naming Candidateや素材制作と合わせて街中配置まで検討する。

歴史建築は「日本っぽい建物」として一括りにせず、寺社・城・門・塔等の役割と文脈を確認する。Area Name / Player Houseも、響きだけの日本語ではなく、場所の性格・生活・Game Fantasyとの関係を見る。

## 8. Cultural AccuracyはConstraintではなくDesign Materialになる

文化監修をComplianceだけとして置くと、「これは禁止」「これは修正」という後ろ向きなGateになりやすい。Sourceの実践は逆で、ResearchとAMAを通してDesign Teamへ材料を供給している。

「Collectする文化」「Mascot文化」「地域差」「Soundscape」「Car meetの雰囲気」等は、Accuracy確認を超えてMission / Environment / UI / AudioのIdeaへつながる。

つまり文化監修は**誤りを減らすだけでなく、現地ContextからGame DesignのOptionを増やす**ことができる。

## 9. Productionで持ち帰るWorkflow

```text
Cultural Context不足
    ↓
Onboardingで共通語彙を作る
    ↓
Research Tripで現地Observationを集める
    ↓
ObservationをDesign Questionへ変換
    ↓
AMA / Reviewで制作中に短く相談
    ↓
World / Mission / Art / Audio / Namingへ反映
    ↓
Authenticity × Forza FUNを再評価
```

Sourceから持ち帰る中心は、「文化を最後にCorrectする」のではなく、**制作初期から継続的に問いを供給し、Design Decisionの質を上げる**ことである。

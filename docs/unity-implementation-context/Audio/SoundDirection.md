# Sound Direction

> 音をAssetの集合ではなく、作品の世界観・距離・感情・空気を、声・効果音・音楽へ翻訳して統合する演出設計として扱う。

- Knowledge ID: `audio.sound_direction`
- Evidence maturity: **High**
- Context: Creative direction source
- Primary resources: `RES-20260724-011`

---
## Source-derived facts

- 音響監督は監督・脚本・演出・Character design・Animation・Music staffの意図を、音によって実体化する役割と説明される。
- 音の三層は台詞、音響効果、劇伴であり、言葉の感情、画面の生命感・説得力、Sceneの感情・Tempo・伏線を担当する。
- 制作Flowは脚本→絵コンテ→映像編集→アフレコ→選曲→効果音→Dubbing→完成とされる。
- 役者への演出は正解の指示より世界観・価値観の共有を重視し、呼吸・間・語尾・距離感・Camera位置へ合わせる。

## Direction layers

| 層 | 目的 | Game implementation |
| --- | --- | --- |
| Voice | 人物像、距離、感情、呼吸。 | Dialogue mix、Spatial、State。 |
| SE | 接触、環境、魔法、世界の説得力。 | Event、Surface、Priority、Concurrency。 |
| Music | 感情、Tempo、Theme、伏線。 | State/Parameter、Transition、Mix。 |
| Mix | 全要素をScene意図へ統合。 | Bus、Duck、Loudness、Platform。 |

## Implementation contract

- Sound Event名より先にScene intent、Listener perspective、Priorityを定義する。
- Visual timingと音のTimingをFrame/Event単位で接続し、Animationへ埋め込みすぎない。
- Dialogue、SE、Musicの競合をCategory/Bus/Concurrencyで管理する。
- Headphone、TV、Mobile speaker、Surround等の再生環境を分けて確認する。

## Failure signatures

### 音は豪華だがSceneに合わない

作品意図、距離、Camera、感情の翻訳が不足。

### 台詞が聞こえない

Priority、Duck、Loudness、SE密度、Music帯域を確認。

### 世界が平坦

Environment、Surface、Occlusion、Reverb、Distance variationを確認。

## Validation

音だけ、映像だけ、統合状態を別々にReviewし、Dialogue intelligibility、Distance、Timing、Loudness、Platform再生、長時間疲労を確認する。

## Primary resource

RES-20260724-011

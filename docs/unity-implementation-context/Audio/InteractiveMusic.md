# Interactive Music

> Vertical layeringとHorizontal transitionに加え、同一MIDIの骨格を保ったまま調性・感情Parameterを連続制御する第三のApproachを評価する。

- Knowledge ID: `audio.interactive_music`
- Evidence maturity: **Medium**
- Context: Concept + PoC source
- Primary resources: `RES-20260724-016`

---
## Source-derived facts

- 従来のVertical approachはVariation増加に伴いAsset容量が増え、Horizontal approachは小節待ちによる操作との遅延が課題となる。
- 資料は音楽を「骨格」と「雰囲気」に分解し、同一MIDI Sequenceの音高・調性ParameterをGame Eventへ接続する。
- 明度・輝度・彩度等に相当する感情Parameterを連続制御し、Asset切替なしで雰囲気を変えるPoCを示す。
- 発表は独自理論とPoCを中心とし、商用Gameでの一般的な品質・Composer workflow・CPU負荷は未確定である。

## Approach comparison

| 方式 | 長所 | 課題 |
| --- | --- | --- |
| Vertical | LayerごとのMixで変化。 | Stem数と容量、制作Cost。 |
| Horizontal | 楽曲Sectionを明確に切替。 | Beat/Bar待ち、反応遅延。 |
| Tonal parameter | 同じSequenceで連続感情変化。 | Harmony品質、Instrument、Composer Tool。 |

## Implementation contract

- Game Parameterと音楽Parameterの意味・範囲・Smoothingを定義する。
- MIDI再生、Instrument、Voice count、DSP、Platform latencyを測る。
- Composerが結果をPreview・Authoring・OverrideできるToolを用意する。
- 従来のVertical/Horizontalを置換せず、SceneごとにHybrid選択する。

## Failure signatures

### 音程が不自然

Voice leading、Scale、Chord、Instrument range、Transition speedを確認。

### 変化が伝わらない

Parameter mapping、Mix、Scene event、Listener contextを確認。

### CPU/DSP負荷が高い

Realtime transposition、Voice数、Effect、Middleware実装を測定。

## Validation

同一SceneでVertical、Horizontal、Tonal parameterを比較し、Latency、Memory、DSP、感情認識、Loop continuity、Composer修正工数を記録する。

## Primary resource

RES-20260724-016

# Knowledge Figure Style Guide

## Goal
MyResourceCenterのKnowledge Note図版を、資料ごとに色やレイアウトが崩れない一貫したEditorial Technical Styleへ揃える。

## Semantic tokens
色はhexを直接意味として扱わず、semantic roleで扱う。

| Role | Purpose | Default |
|---|---|---|
| `canvas` | 全体背景 | `#111318` |
| `surface` | node / panel背景 | `#181c23` |
| `surface-2` | secondary group背景 | `#202631` |
| `ink` | primary text / strong stroke | `#f4f6f8` |
| `muted` | secondary text / default connector | `#a8b0bd` |
| `soft` | tertiary label / boundary | `#778190` |
| `rule` | hairline border | `#343c49` |
| `accent` | focal 1〜2要素 | `#ff8a3d` |
| `accent-tint` | focal background | `#2b211a` |
| `link` | external / API / published flow | `#67a7ff` |
| `success` | Sourceで明示されたsuccessful result | `#78c995` |
| `warning` | Sourceで明示されたrisk / constraint | `#e2b85c` |
| `danger` | Sourceで明示されたfailure / rejected state | `#e27c7c` |

## Color rules
- `accent`は原則1〜2要素だけに使う。
- `success / warning / danger`はSource上の意味があるときだけ使用する。装飾目的で増やさない。
- 多系列Chartのみ追加series colorを許可する。System/Flow図へrainbow paletteを持ち込まない。
- 同一概念は資料内で同じsemantic roleを維持する。
- 背景と本文文字は高コントラストを維持する。

## Typography
外部Fontを要求しない。SVGは次のfallbackを優先する。

```text
font-family="Inter, Noto Sans JP, Yu Gothic UI, Yu Gothic, Meiryo, sans-serif"
```

technical identifier / command / API / numerical tagだけmonospaceを許可する。

```text
font-family="SFMono-Regular, Consolas, Liberation Mono, monospace"
```

### Roles
- Figure title: 34〜42px / 700
- Section / group label: 20〜24px / 700
- Node title: 22〜28px / 600〜700
- Node detail: 16〜20px / 400〜500
- Connector label: 14〜18px / 500
- Tiny metadataは14px未満にしないことを原則とする。

GitHub上で画像が縮小されるため、PC上の100%表示だけで読める小文字を作らない。

## Shape language
- radiusは4 / 8 / 12px程度の小さな語彙に限定。
- 巨大なpill / `rounded-2xl`風のboxを標準にしない。
- Shadow / glowは使わない。階層はfill / border / spacingで表現する。
- Node typeごとに形を増やしすぎない。意味差はlabel + border + fillで表現する。

## Grid
- 基本Grid: 8px。
- 座標・padding・gapは可能な限り8の倍数。
- 最小node間隔: 24px。
- connector corridorを確保するため、関係線が多い図では32〜48pxのgapを使う。

## Density
Target densityは4〜6/10。

- 低すぎる: decorative posterになり情報価値が薄い。
- 高すぎる: slide screenshotの再現になり、Knowledge Figureとして読めない。
- 9 node超はOverview + Detail分割を最初に検討する。

## Focal hierarchy
優先順位は次で作る。

1. focal 1〜2要素
2. primary flow / result
3. ordinary nodes
4. supporting metadata
5. provenance / note

すべてを太字・accent・大サイズにしない。

## Japanese reconstruction
- 一般説明は日本語化する。
- API / Algorithm / Shader keyword / GPU名 / Product名などidentifierは原表記を保持する。
- 長文をnode内へ詰め込まず、短い主語 + 動作 + 結果へ分解する。
- 原資料の英語Labelを単純直訳するより、Knowledge Note本文と同じ用語へ統一する。

## Canvas
- 原則1600×900。
- Diagramの意味上、縦長・横長が明確に有利な場合はviewBox変更可。
- 最外周safe margin: 64px以上。
- Titleを入れる場合はdiagram bodyと48px以上離す。

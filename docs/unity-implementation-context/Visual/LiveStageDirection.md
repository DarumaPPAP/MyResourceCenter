# Live Stage Direction

> ライブSceneの臨場感を、Character lighting、Stage light、Monitor/Decal light、Reflection、Camera、Gaze、VFX readability、Post、UIの同期として構築する。

- Knowledge ID: `visual.live_stage_direction`
- Evidence maturity: **High**
- Context: Mobile live-stage cases
- Primary resources: `RES-20260714-002`, `RES-20260714-004`, `RES-20260714-007`, `RES-20260714-008`, `RES-20260724-009`, `RES-20260724-015`, `RES-20260726-001`

---
## Source-derived facts

- 学園アイドルマスター資料は多数Light、Decal Light、Monitor Texture連動Emission/Light、Character専用Lighting、Planar/SSR/Probe、TAA/FSRを統合する。
- 専用CameraでUIをHDR Textureへ描き、Monitor、Emission Mesh、Decal Lightを同じ映像Sourceから駆動する。
- IDOLY PRIDE資料はTimeline Camera、360°Camera、Track Dolly、Dedicated Camera、Gaze誘導を用い、観客がCharacterとの関係を感じられるようにする。
- VFX資料は派手さの増加がGameplay情報を隠す問題を示し、Silhouette、Hit通知、表示尺、Draw order、Platform budgetで整理する。

## Direction layers

1. **Character**Face、Hair、Costume、Rim、Gaze。
2. **Stage**Key/Fill、Moving light、Decal、Fog。
3. **Media**Monitor、UI texture、Emission、Reflection。
4. **Camera**Shot、Dolly、Audience、Drone、DOF。
5. **Readability**Silhouette、Hit、VFX、UI、ToneMap。

## Production contract

| 領域 | 必須 | 禁止 |
| --- | --- | --- |
| Concept | 曲、感情、色、Camera、LightのIntent sheet。 | 個別Effectから作り始める。 |
| Synchronization | Timeline/Beat/EventとLight・Camera・VFXを接続。 | 各Systemの独立Timing。 |
| Character | 顔、髪、衣装の見え方を全Shotで確認。 | 背景LightだけでCharacterを照らす。 |
| Performance | Light overlap、Transparent、Reflection、PostをBudget化。 | 最終段階で一括削減。 |
| Readability | Character位置、UI、Hit、Camera motionを優先。 | 派手さを無制限にInflation。 |

## Failure signatures

### 明るいだけで立体感がない

Key/Fill/Rim、Reflection、Material response、Exposureを分離。

### Cameraが豪華だがCharacterを見失う

LookAt、Damping、Shot duration、Silhouette、Stage layoutを確認。

### 低性能機で別物になる

Platform ProfileごとにLight、Reflection、VFX、Fog、PostのArt fallbackを設計。

## Validation

曲SectionごとにReference shot、Character close-up、Wide shot、Audience view、Camera motion、VFX peakをCaptureし、Visual intent、Readability、GPU/CPU/Memoryを同時評価する。

## Primary resources

RES-20260714-002 / 004 / 007 / 008、RES-20260724-009 / 015、RES-20260726-001

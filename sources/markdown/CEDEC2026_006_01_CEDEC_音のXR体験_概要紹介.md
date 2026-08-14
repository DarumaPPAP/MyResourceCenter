# 音のXR体験 — 映像・振動・立体音響をCo-Createする大規模Immersive Audio

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_20_pages
coverage_status: complete
language: ja
source_id: 1ms7jwDrHNh4pFYrXvE6foZvz665AI8Ci
document_id: DOC-C274581AA41B
-->

## この資料で分かること

- 「音のXR体験」が固定Channel Formatではなく、空間形状に合わせてSpeakerを自由配置する思想で作られていること。
- Realtime Game Sound Engineを使い、歩き回れる空間とSensor入力をInteractiveな音演出へつなぐ方法。
- ANIMA!でSpeaker 20chとFloor Haptics 236chを、映像と合わせて1つの体験へ統合した構成。
- 超時空シアターで、HMD側のHead-relative Spatial AudioとVenue Speaker側の大Scale Audioを役割分担した構成。
- 映像・振動・立体音響を別々に完成させて最後に同期するのではなく、制作段階から同じAuthoring ContextでCo-Createする考え方。

## 情報境界

本NoteはGoogle Drive原本PDF 20ページのText Layerを全範囲Reviewして再構成した。ANIMA!のSpeaker 20ch / Floor Haptics 236ch、超時空シアターのHMD 2ch×30 / Venue Speaker 10ch + LFEは当該万博展示の構成であり、一般的なImmersive Audioの推奨Channel数ではない。`vaud®`内部AlgorithmやSony Spatial Audioの内部実装はSourceに記載された範囲を超えて補完しない。

## 1. 「音のXR体験」はSpeaker Formatを先に決めない

資料では、専用Software `vaud®`により「あらゆる形状の空間」で立体音響を作ることを目標にしている。Speakerを7.1.4等の規格位置へ固定するのではなく、空間の形状・制約に合わせて自由な位置へ配置し、その環境で3D Audioを成立させる。

さらに体験者は空間内を自由に歩き回る。つまりListener Positionが固定席ではないため、単に多Channel Audioを再生するだけでは足りない。Realtimeに音を生成し、位置・Sensor・演出状態へ応答できるGame Sound Engine由来の構造が必要になる。

## 2. Audio Engineを「Interactive Experience Engine」として使う

Sourceが強調する3要素は次の通りである。

- 空間形状に合わせた自由なSpeaker配置。
- GameのようにRealtimeに音を生成し、Sensingと組み合わせられるInteractive性。
- 音の空間表現やAnimation表現を3Dで直感的にDesignできるAuthoring Tool。

この3つは別々の便利機能ではない。**RuntimeがInteractiveであることと、DesignerがそのRuntime結果を直感的に作れることが対**になっている。

## 3. ANIMA! — SpeakerとFloor Hapticsを同じ演出へ置く

![Two Immersive Systems](./images/cedec2026_006_xr_audio_systems_ja.svg)

ANIMA!は空間内に多数の紗幕が吊られ、映像・立体音響・床振動を組み合わせる展示である。SourceではSpeaker 20ch、Floor Haptics 236chが示される。

配置には役割がある。

- 正面中央は演出の中心としてSpeaker密度を上げ、Immersionを強める。
- 紗幕映像に連動して上下へ動く音をSpeakerで表現する。
- Floor Hapticsは体験者が実際に歩けるAreaへ配置し、音だけでなく身体へ振動を渡す。

重要なのは、SpeakerのSpatial Audioと床下のSound / Vibrationを別Systemとして個別再生するのではなく、**`vaud`で統合制御可能な状態へしたこと**である。

## 4. 「Co-Create」は同期だけではない

![Co-Create Roles](./images/cedec2026_006_cocreate_roles_ja.svg)

Session Titleにある`Co-Create`は、完成した映像・振動・音を最後にTimecodeで合わせるだけの意味ではない。

映像が空間内のどこに出るか、体験者がどこを歩けるか、どこで床振動を出すか、どこから音を動かすかが互いに制約になる。したがって各Departmentが独立して完成させるより、**同じ体験空間を見ながら互いのDecisionを調整する制作形態**が必要になる。

```text
Visual placement
    ↕
Spatial Audio motion
    ↕
Floor Haptics position
    ↕
Visitor movement / walkable area
```

この関係では、Audioは映像へ追従するだけの下流工程ではない。Spatial MotionやVibrationが体験の構成自体へ影響する。

## 5. 超時空シアター — LocalとGlobalのAudio Scaleを分ける

超時空シアターでは30人が同時にMR / VRを体験する。Source構成はHMD 2ch × 30台とVenue Speaker 10ch + LFEである。

ここでは同じ音を二重に鳴らすのではなく、2つのSystemへ役割を分ける。

| System | 主な役割 |
|---|---|
| HMD Spatial Audio | 顔向きへ追従し、耳元で細かな方向・近接感を作る |
| Venue Speaker + LFE | 物語の大きなScale、会場全体で共有する身体感覚を作る |

HMDは各UserにPersonalなReference Frameを持つ。一方Venue Speakerは全員が共有するPhysical Spaceへ音を出す。**Personal Spatial DetailとShared Physical Scaleを分担**することで、片方だけでは作りにくい体験を構成している。

## 6. 2つのSpatial Audio Systemを同じ制作環境へ置く

Sourceでは、HMD側にSonyのSpatial Audioを適用し、Venue Speaker側のSpatial Audioと`vaud`で統合制御し、2つのSystemを同時に制作可能な環境を構築したとされる。

これはRuntime同期だけでなくAuthoring上も重要である。HMD音場だけをHeadphoneで仕上げ、Venue側だけを別Sceneで仕上げると、両者が同時に鳴った時のBalanceを最後まで確認できない。

同じTimeline / Parameter Contextで制作できれば、例えば「耳元で説明する音」と「会場全体を揺らす音」の役割が競合していないかを体験単位でReviewできる。

## 7. Device統合より先に「体験の役割」を分ける

ANIMA!と超時空シアターはDevice構成が大きく異なるが、共通Patternがある。

1. まず何を身体へ伝えたいかを決める。
2. その役割をSpeaker / HMD / Hapticsへ分ける。
3. `vaud`上で同じ演出Contextへ統合する。
4. 実空間で組み合わせた結果を調整する。

Deviceを大量に追加すること自体がImmersionではない。**各Deviceが同じ情報を重複して出すのではなく、異なるScale / Sensationを担当する**ことが重要である。

## 8. Game Audio由来Architectureが効く理由

「音のXR体験」は、Game Sound Engineを展示へ持ち込んだCaseとして読める。Game Audioでは、Listener / Sourceが動き、Eventが状態で分岐し、ParameterがRealtimeに変化することが通常である。

LBEでも、Visitorが歩き、映像・Sensor・Hapticsと連動するなら同じ性質が現れる。したがってGame Audio由来のRealtime State / Event / 3D Authoringは、映画館型の固定再生とは異なるInteractive Exhibitionと相性が良い。

Sourceから一般化できるのは特定Engine名ではなく、**体験状態の変化をRealtimeに扱えるArchitectureが必要**という設計条件である。

## 9. Productionで持ち帰る設計図

```text
Experience Goal
    ↓
Physical Space / Walkable Areaを定義
    ↓
役割を分解
    ├─ Personal detail → HMD
    ├─ Shared scale → Venue Speaker
    └─ Body sensation → Haptics
    ↓
Realtime Authoring / Controlへ統合
    ↓
映像・振動・音響を同時に試聴 / 体験
    ↓
全体として再調整
```

本資料の中心は「Speakerを何本置くか」ではなく、**異なる感覚Deviceを体験上の役割へ分解し、それらを同じRealtime制作環境でCo-Createすること**にある。

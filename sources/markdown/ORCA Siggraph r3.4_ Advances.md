# ORCA — Online Radiance Cache AccelerationでPath Tracingを1 SPP未満へ落とす

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PPTX
source_scope: full_pptx_text_and_speaker_notes
coverage_status: complete
language: ja
source_id: 1olyBBMv7ioCNT0VayTXI48rbunSXM1jx
document_id: DOC-03C63F025BC3
-->

## この資料で分かること

- Real-time Path Tracingを「1 pixel = 1 full path」のまま高速化するのではなく、**一部pixelだけFull Pathを生成し、残りはRadiance Cacheへ接続する**設計。
- Texture Space Shadingのcache pressureから、World-space GPU HashMapへ発想を移したDecision Trail。
- Position / Direction / Scaleを使うRadiance Cacheと、fine voxel miss時にcoarse voxelへfallbackするMulti-scale Hierarchy。
- Sparse pixelとReconstruction pixelを分離し、Full Pathのtailを別pixelから再利用するData Flow。
- Cacheを毎frame作り直し、暗黙のTemporal Historyへ依存しない理由。
- Thin wall / tunnellingによる誤集約を抑えるため、**first indirect hitだけ**をcacheへ入れる理由。
- Specular reflectionのdetailを守るheuristicと、それがpath countを膨らませるFailure。
- Content依存で増えたpath数をGlobal Budgetへrenormalizeし、frame costを安定させる方法。
- Xbox Series X / 1536×864の講演例で、PT部分14.2 msからBasic ORCA 5.035 msまで下げた条件と限界。

## 問題設定 — 1 SPPでも高価すぎる

講演はPath Tracingを、cameraからpathを伸ばし、複数bounceを通してlightingを積分する方式として説明する。Offlineでは多数sampleを使って収束させられるが、game向けReal-time PTでは通常1 SPP程度でも高価で、強いdenoisingやupscalingへ依存する。

さらに講演では、ここでいうPath Tracingを**primary viewのdirect lightingまでray traceする完全なend-to-end PTとは定義していない**。低負荷化を狙うため、G-Bufferはrasterized、primary direct lightingは別経路とし、主にindirect lightingのPath Tracingを対象にする。

目標は単なる「1 SPPを速くする」ではなく、**1 SPPを大きく下回るfull-path密度でも、missing path informationを他pixelのpath tailから再利用して成立させること**にある。

Offline Path TracingではVCMやMetropolis Light Transportのように既存pathを再利用し、Path Filteringでは近傍vertex情報を平均化する。ORCAはこれらの「高価なpathを一度作ったら、別の場所でも再利用する」という方向をReal-time向けRadiance Cacheへ持ち込む。

## Decision Trail — Texture Space CacheからWorld Spaceへ

発想の起点はEA SEEDのRayMachineで使われたTexture Space Shadingだった。8×8 texel patchをJIT allocationし、indirect rayがhitしたtexelをlighting / shading cacheとして使おうとした。

しかしindirect rayはcoherenceが低く、world内の離れた場所へhitする。1 texelだけ必要なのに8×8 patch全体をallocation / shadeするcaseが増え、cache pressureとovershadingを生んだ。Sourceはworst caseとして64:1のovershadingを挙げる。

Mip biasingだけでは根本解決にならず、SSRのlit-color mipから着想を得つつも、depth discontinuityや方向・空間の不一致により、単純なcoarse mip集約はrobustでない。

そこでTexture Spaceそのものを捨て、**world-spaceでradiance sampleを集約するVoxel Cache**へ移る。

## GPU HashMap — VoxelをVolume Textureへ固定しない

World-space voxelを3D textureで全面確保するとscene規模に対して高価になる。ORCA側の基礎は、必要なVoxelだけをGPU HashMapへ格納する方式である。

講演が参照するJittered Spatial Hashing系の基本は次の流れ。

```text
World Position / Direction / Scale
        ↓ quantize
initial-address hash + checksum hash
        ↓
base address
        ↓
linear probing
        ↓
empty slot または matching checksum
```

Initial addressとcollision確認用checksumを分け、GPU上でatomic compare/exchangeを使いながらparallelにinsert / findする。

ただしGPU HashMapには明確なcostがある。

- 良いhashほどmemory accessが散らばり、cache coherenceが悪くなる。
- Mapが大きいほどincoherent accessのcostが増える。
- Collision resolutionが限定的なので、ある程度のover-allocationが必要。
- Initial hashからnormal / sizeを外してchecksum側へ寄せる案は近傍entryを寄せられる一方、collisionを増やす場合がある。
- Coarse spatial binningは一定のlocalityを作れるが、platform / scene依存のtrade-offである。

したがって「HashMapならVolume Textureより常に速い」ではない。ORCAでは**sparseなworld-space cacheを成立させるcontrol freedom**を優先している。

## Multi-scale Radiance Cache — Fine missをCoarseへfallbackする

単一Voxel sizeだけでは、細かいdetailとhit rateを同時に取れない。Voxelを小さくすれば分類は正確になるがmissが増え、大きくすればhit率は上がるが無関係なradianceを混ぜるriskが増える。

ORCAは同じhit pointを複数scaleでhashし、小さいVoxelから大きいVoxelへ検索する。

![ORCA Multi-Scale Radiance Cache Hierarchy](./images/orca__hierarchy_reconstructed_ja.svg)

*講演のMulti-scale hash / voxel down-rezの関係をEvidenceから再構成。*

講演では小さいVoxelをG-Buffer pixelのworld-space size付近から始め、**scaleを8のpowerで拡大**していく実装例を説明する。Fine voxelが存在すればdetailを保持し、存在しなければcoarse voxelへfallbackする。

複数sampleが同じVoxelへ入る場合はradianceをaggregate / averageする。これは単なる誤差ではなく、perfect mirror以外では本来lobe内の複数sampleを積分したいというPath Filtering的な意味も持つ。ただしcoarse voxelがlobeやsurface boundaryを跨げば当然errorになるため、無条件に粗くしてよいわけではない。

## Sparse Path / Reconstruction Path — Path Tailを共有する

Hierarchyにより少数seed pathから高いcache hit率を得られるようになると、各pixelでfull pathを試して途中でcache hitを待つ必要がなくなる。最初からpixelを二種類へ分ける。

![Sparse PathとReconstruction Path](./images/orca__sparse_reconstruction_reconstructed_ja.svg)

### Sparse pixel

1. G-BufferからFull Pathをtraceする。
2. First indirect hit位置を取得する。
3. そのhit以降のpath radianceを記録する。
4. 複数Voxel scaleへradianceをinjectする。

### Reconstruction pixel

1. G-Bufferからfirst hitまでのrayだけをtraceする。
2. hit position / directionからRadiance Cacheをlookupする。
3. Fine → Coarseの順でcacheへ接続する。
4. Cache radianceへreconstruction pixel側のthroughputを掛け戻す。

これにより、Reconstruction pixelは高価な残りのpath tailを再traceせず、Sparse pixelが作ったtailへ接続できる。

講演の初期targetは**1 path / 16 pixels = 約6.25%**。1536×864ではFull path count 1,327,104に対してSparse path countは約82,944になる。

ただしReconstructionも無料ではない。各Reconstruction pixelでfirst-hit connection rayをtraceし、HashMap lookupも行う。Sourceのperformance breakdownでも、最終costはRay Tracing側が依然dominantである。

## Cacheを毎Frame作り直す — Temporal Cacheではない

ORCAの重要な性質は、Radiance Cacheを前frameからagingしながら保持する方式ではないこと。

講演は**cacheを毎frame resetし、そのframeのSparse Pathから再構築する**と説明する。これにより、camera movementに伴うcache age管理や古いentryのinvalid化を避け、camera-relative positionも使える。

Cache lookup failureは0ではないが、講演者の観測では通常1%を大きく超えないとしている。Missを検出してFull Pathへfallbackすることもできるし、rareであればzero-length扱いとして後段denoiserへ委ねる選択肢も示される。

この「毎frame再構築」はTemporal accumulationを不要にする代わりに、**毎frame HashMap / Voxel hierarchy生成costを払う**設計である。

## First Hitだけを保存する — Thin Wall / Tunnelling対策

全Path vertexをcacheへ入れればsample densityはさらに上げられる。しかしSourceはそれを採用しない。

理由はVoxel aggregationがsurface境界を跨ぎやすくなるため。壁の反対側やoccluded surfaceのpath tailまで同じVoxelへ混ぜると、light bleeding / tunnellingを起こす。

ORCAは次でfalse-positive aggregationを減らす。

- Cacheへ入れるPath Vertexをfirst indirect hitへ限定する。
- Positionだけでなくincoming directionもhash classificationへ使う。
- 必要ならfirst segment lengthのquantized logを追加keyにする案もある。

FAQではdirectionをoctahedral coordinatesへ変換し4 bitずつへtruncateし、合計256 directional slotsを使う例が説明される。ただしVoxel sizeに応じてdirection quantization rateを変える案は「まだ試していない」と明言されており、実装済みFeatureとして扱わない。

## Pixel Picking — White NoiseよりBlue / FAST Noise

Sparse pixelを選ぶ最も単純な方法は各pixelで確率判定すること。25%なら各pixelでrandom値を振り25%だけSparseにする。

講演はpure white noiseでも動くが、Blue NoiseやFAST Noiseの方が良い選択肢とする。Target 6.25%では各frameのFull Pathを大幅に減らせる一方、sceneやvertex costによって最適rateは変わる。

ここで重要なのは、**固定6.25%を品質保証値として扱わないこと**。これは講演者が狙ったoperating pointであり、Specular contentによって後述の補正が必要になる。

## Failure — Uniform SparsityではSpecular Detailが壊れる

Basic Sparse ORCAはDiffuse中心では強いが、Specular reflectionでdetailとstabilityを失う。

理由は、鋭いSpecular lobeは少数pathだけでは重要sampleを拾えないため。そこでBSDF samplingがSpecular lobeを選んだpixelではSparse thresholdを上げる。

SourceはSpecular lobe probabilityをreasonableな出発点としつつ、高roughness metalではpathを増やしすぎる可能性も指摘する。さらにroughness / Fresnel由来scoreを組み合わせるheuristic例を示す。

この補正によりqualityは改善するが、別のFailureが出る。あるviewでは約82,944 pathsから約162,000 pathsへ、よりshinyな別viewでは約330,000 pathsまで増える例が示される。

つまり**品質heuristicをlocal decisionだけで動かすと、onscreen contentがframe costを支配する**。

## Global Path Budget — HeuristicをBudgetへ戻す

GameではsceneによってPath countが倍増する仕組みは扱いづらい。そこでORCAは各pixelのimportance scoreをそのまま採用せず、Global path budgetへrenormalizeする。

処理は3段階。

```text
1. 全pixelのSparse probability scoreを計算
2. score総和を取り、budget / totalScoreからscale factorを作る
3. 各pixel scoreへscale factorを掛けて最終thresholdを得る
```

これにより、Specular areaへ相対的に多くpathを配りつつ、全体Path countをbudget付近へ戻す。講演例ではheuristic後約162kまで増えたviewを、balancingによって約84k pathsへ戻している。

これは「全pixelを同じ確率で削る」のではなく、**Path budgetを固定したまま、重要pixelへsampleを再配分する**考え方である。

## Performance — 14.2 ms → 5.035 msの意味

講演の代表値はXbox Series X、1536×864、PT部分のみの計測。

| 項目 | Source値 |
|---|---:|
| Baseline PT | 14.2 ms |
| Full path count | 1,327,104 |
| Basic Sparse path count | 約82,944 |
| Basic ORCA total | 5.035 ms |
| Specular heuristic適用例 | 6.488 ms |
| Heuristic後path count例 | 約162,000 |
| Budget balancing後path count例 | 約84,000 |

![ORCA Path Tracing Acceleration Performance](./images/orca__performance_reconstructed_ja.svg)

Basic ORCAではPT部分が14.2 msから5.035 msへ下がり、Full Path countは狙い通り約1/16になる。ただしSource自身が説明する通り、5.035 msでもcostの中心はray tracingであり、Reconstruction pixelのconnection rayは残る。

またBasic SparseではSpecular detailが不安定になり、heuristicでqualityを戻すとcostが約30%増える例がある。したがって「ORCAは常に約3倍高速」という一般化はできない。**Sparse rate、Material、view、Specular比率、Reconstruction hit、GPU条件**に依存する。

## Architectureとしての要点

ORCAの中心はRadiance Cache単体ではなく、次の責務分離にある。

```text
Full Path生成
    ↓ Sparse pixelsのみ
First-hit Path Tail
    ↓
Multi-scale World-space Radiance Cache
    ↓
Reconstruction pixelsがfirst-hit rayで接続
    ↓
Importance Heuristic
    ↓
Global Budgetでrenormalize
```

この構造により、「Sampleを減らす」「不足情報を再利用する」「Specularへ追加sampleを回す」「しかしFrame Budgetは固定する」を別問題として扱える。

## Decision Trail

| 問題 | 試行 / Failure | 採用判断 | 残る制約 |
|---|---|---|---|
| Real-time PTが1 SPPでも高価 | Hardware高速化だけではlow-endへ降りない | << 1 SPPを目標化 | Denoising / reconstructionが必要 |
| Texture-space radiance cache | Incoherent indirect rayでsingle-texel patch allocation / overshading | World-space GPU HashMap | Hash accessがincoherent |
| Single voxel scale | Fineはmiss、Coarseは誤集約 | Multi-scale hierarchy | Coarse fallbackのbias |
| 全pixel Full Path | Path countが高い | Sparse / Reconstruction分離 | Reconstruction rayは残る |
| 全Path vertexをcache | Thin-wall / tunnelling risk | First hitだけcache | Cache densityは下がる |
| Uniform 1/16 sparsity | Specular detailが欠落・不安定 | BSDF / roughness系heuristic | Content依存でpath count増 |
| Local heuristicのみ | Viewにより162k〜330k級へ増加 | Global budget renormalization | Importance modelの品質に依存 |

## 情報境界

- Primary SourceはGoogle Drive登録`ORCA Siggraph r3.4_ Advances.pptx`（Drive ID `1olyBBMv7ioCNT0VayTXI48rbunSXM1jx`）。Catalog上のoriginal sizeは446,946,351 bytes。
- 本NoteはGoogle Drive connectorで取得したPPTX本文とSpeaker NotesをSourceとして再構成した。停止した旧Agentの完了宣言だけを根拠にDONEへしていない。
- 講演内の「Path Tracing」はprimary direct lightingを含む完全なall-ray pipelineではなく、主にindirect path部分を指す。
- 14.2 ms、5.035 ms、6.488 ms、1536×864、約82,944 / 162,000 / 84,000 path等は講演条件のSource値。他GPU・他sceneへの保証値ではない。
- 6.25% Sparse rateは講演者のtarget operating pointで、全Contentの最適値ではない。
- Cacheは毎frame再構築する。Persistent Temporal Radiance Cacheとして説明しない。
- Direction quantizationをVoxel scale別に変える案や、miss時の高度なfallback等、講演で未検証 / optionalとされた案を採用済みFeatureへ昇格していない。
- Figureは既存Evidenceから作成済みの3枚を再利用した。Relation / Flow / Quantitative Patternに対応しており、装飾目的の新規Figureは追加していない。

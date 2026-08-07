from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "sources" / "markdown"
IMG = MD / "images"
IMG.mkdir(parents=True, exist_ok=True)

STYLE = """<style>
text{font-family:'Noto Sans JP','Yu Gothic','Meiryo',sans-serif;fill:#eef4ff}
.title{font-size:42px;font-weight:700}.sub{font-size:22px;fill:#a9b8d0}.h{font-size:25px;font-weight:700}.body{font-size:20px}.small{font-size:17px;fill:#a9b8d0}.metric{font-size:36px;font-weight:800}.card{fill:#141b2d;stroke:#2a3855;stroke-width:2}.line{stroke:#48cae4;stroke-width:5;fill:none;marker-end:url(#m)}
</style><defs><marker id='m' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' markerHeight='8' orient='auto'><path d='M0 0L10 5L0 10Z' fill='#48cae4'/></marker></defs>"""


def esc(s: str) -> str:
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def card(x, y, w, h, title, lines, fill="#141b2d"):
    out = [f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='18' fill='{fill}' stroke='#2a3855' stroke-width='2'/>",
           f"<text x='{x+26}' y='{y+48}' class='h'>{esc(title)}</text>"]
    yy = y + 88
    for i, line in enumerate(lines):
        cls = 'body' if i == 0 else 'small'
        out.append(f"<text x='{x+26}' y='{yy}' class='{cls}'>{esc(line)}</text>")
        yy += 34
    return ''.join(out)


def arrow(x1, y1, x2, y2):
    return f"<path d='M{x1} {y1}L{x2} {y2}' class='line'/>
"


def svg(title, subtitle, body, footer):
    return f"""<svg xmlns='http://www.w3.org/2000/svg' width='1600' height='900' viewBox='0 0 1600 900'>
<rect width='1600' height='900' rx='24' fill='#0b1020'/>{STYLE}
<text x='48' y='66' class='title'>{esc(title)}</text>
<text x='48' y='104' class='sub'>{esc(subtitle)}</text>
{body}
<text x='48' y='852' class='small'>{esc(footer)}</text>
</svg>"""


def write(name, content):
    (IMG / name).write_text(content, encoding='utf-8')

# Frostbite Volumetrics — shared by PDF/PPTX
body = card(60,180,390,520,'Camera Frustum',['見える領域だけを3D Grid化','Froxel = Frustum Voxel','World-space全体を保持しない'],'#19324a')
body += arrow(450,440,520,440)
body += card(540,180,470,520,'Froxel Grid',['XY: 8×8 pixels / froxel','Z: 64 depth slices','Nearほどsample densityを高くする'],'#203d55')
body += arrow(1010,440,1080,440)
body += card(1100,180,430,520,'Lightingとの共有',['Tiled light listを再利用','Visible regionへmemoryを集中','Pixel→Froxel lookupが容易'],'#244a45')
write('frostbite_vol__012_ja.svg', svg('Frostbite — Froxel / Clip-Space Volume','Camera aligned 3D textureへParticipating MediaとLightingを集約',body,'基本思想：画面に寄せた3D分割で、Volumeのsample数・memory・light cullingを同時に制御する。'))

body = card(55,230,270,360,'Volume Sources',['Height / Depth Fog','Local Fog / Particle','Density Texture'],'#19324a')
body += arrow(325,410,385,410)
body += card(405,230,300,360,'V-BufferへVoxelize',['Scattering RGB + Extinction','Emissive RGB + Phase g','RGBA16F × 2'],'#203d55')
body += arrow(705,410,765,410)
body += card(785,230,300,360,'Froxel Lighting',['Indirect SH / Sun','Local Lights / Shadows','1 sample / froxel'],'#244a45')
body += arrow(1085,410,1145,410)
body += card(1165,230,370,360,'Integration',['Temporal Reprojection','Analytic Transmittance','Scene ColorへApply'],'#315a48')
write('frostbite_vol__016_ja.svg', svg('Frostbite — Unified Volumetric V-Buffer','Density生成とLightingを分離し、同じFroxel表現へ統一',body,'Fog・Particle・Local Volumeを別systemにせず、同じextinction/scattering表現へ集約する。'))

body = card(70,215,300,410,'1. Jitter',['Halton sequence','View ray上のsample位置を変更'],'#19324a')
body += arrow(370,420,430,420)
body += card(450,215,300,410,'2. Current',['Material + Lightingを同じoffsetでsample','1 sample/froxelのaliasを分散'],'#203d55')
body += arrow(750,420,810,420)
body += card(830,215,300,410,'3. Reproject',['Previous scattering/extinction','Previous frustum外はreject'],'#244a45')
body += arrow(1130,420,1190,420)
body += card(1210,215,320,410,'4. EMA',['Current contribution 約5%','Historyを強く利用','Animated volumeはtrail注意'],'#315a48')
write('frostbite_vol__021_ja.svg', svg('Frostbite — Temporal Volumetric Integration','低sample densityを時間方向へ分散し、Froxel aliasingを抑える',body,'品質の代償はhistory依存。Camera cut、animated fog/light、複数volume交差ではreprojection設計が重要。'))

body = card(70,180,680,560,'8×8 Froxel',['Voxelization 0.45 ms','Scattering 2.00 ms','Final Integration 0.40 ms','Fog Apply +0.10 ms','TOTAL 2.95 ms'],'#203d55')
body += card(850,180,680,560,'16×16 Froxel',['Voxelization 0.15 ms','Scattering 0.50 ms','Final Integration 0.08 ms','Fog Apply +0.10 ms','TOTAL 0.83 ms'],'#315a48')
body += "<text x='120' y='685' class='metric'>2.95 ms</text><text x='900' y='685' class='metric'>0.83 ms</text>"
write('frostbite_vol__035_ja.svg', svg('Frostbite — PS4 900p Volumetric Performance','64 depth slices。XY Froxel Sizeが非常に強いQuality / Performance scaler',body,'8×8 Scattering内訳：Local Lights 1.1 ms / Sun +0.5 ms / Temporal +0.4 ms。'))

# GIBS
body = card(55,210,250,390,'GBuffer',['New Surfelをspawn','Screen coverageからsample生成'],'#19324a')
body += arrow(305,405,355,405)+card(375,210,250,390,'RT Scene',['TLAS build','Persistent + New Surfelをtrace'],'#203d55')
body += arrow(625,405,675,405)+card(695,210,250,390,'Surfel Cache',['Irradiance更新','Ray rateとShading rateを分離'],'#244a45')
body += arrow(945,405,995,405)+card(1015,210,250,390,'Probe Cache',['約100K probe target','空間fallback / transparent用'],'#315a48')
body += arrow(1265,405,1315,405)+card(1335,210,210,390,'Apply',['Indirect buffer','Deferred Lighting'],'#4b3b58')
write('gibs__007_ja.svg', svg('Frostbite GIBS — Surfel + Probe Dynamic GI','Surfelでsurface lightingをcacheし、Probeで空間coverageとfallbackを補う',body,'核心：Fully Dynamicでも全pixelを直接RTせず、Surfel・Probe・RTを役割分担させる。'))

body = card(60,180,430,540,'Offline Geometry',['Large geometryをsplit','Small geometryをmerge','Local axisへrotation','Static BLAS precompute'],'#19324a')
body += card(585,180,430,540,'Traversal最適化',['Offline BLAS: 約15%改善','Selective rebraiding: さらに約5%','Opaque中心の簡略RT scene'],'#203d55')
body += card(1110,180,430,540,'Ray Budget制御',['Primary ray例: 1000m → 20m','MissはProbe irradianceへfallback','Shadow Mapでshadow rayを代替'],'#315a48')
write('gibs__029_ja.svg', svg('Frostbite GIBS — Ray Traversalを「Scene側」から軽くする','Shader最適化だけでなく、BLAS入力・Ray長・fallback設計でworst-caseを縛る',body,'Acceleration Structure品質はoffline mesh pipelineから作る。長いrayをcacheへ逃がし、waveの長時間laneを減らす。'))

body = card(55,180,460,560,'Skate 条件',['Xbox Series X / 1440p','60 FPS target','最大200K rays/frame','約100K active Surfels','Probe: 3 clipmaps / 約25K'],'#19324a')
body += card(570,180,460,560,'Baseline',['Misc compute ~0.5 ms','Surfel apply ~0.5 ms','Probe update ~0.7 ms','Surfel spawn + RT ~1.64 ms','TOTAL ~3.2 ms avg / peak ~4 ms'],'#203d55')
body += card(1085,180,460,560,'最終最適化',['Offline BLAS + rebraid: -0.35 ms','Ray limiting + Shadow Map: -0.33 ms','~2.5 ms average','run全体で3 ms未満','Probe tracing -34% / Surfel -60%'],'#315a48')
write('gibs__053_ja.svg', svg('Frostbite GIBS — Shipping Performance','2021年 約6 msから、production最適化で約2.5 ms averageへ',body,'新手法の追加より、Ray数・Traversal・fallback・Apply rateを個別に削る積み重ねがshipping budgetを作る。'))

# STB
body = card(50,240,240,340,'CPU',['Camera FoV Light Culling','Scene light list'],'#19324a')
body += arrow(290,410,340,410)+card(360,240,250,340,'Big Tile',['128×128 px','16 unique light samples','SRS / rough PDF'],'#203d55')
body += arrow(610,410,660,410)+card(680,240,250,340,'Small Tile',['Big Tile 16候補から','1〜4 lightsを再sample','高品質PDF'],'#244a45')
body += arrow(930,410,980,410)+card(1000,240,250,340,'Deferred Shadow',['1 eval / 2×2 quad','Shadow codeを分離'],'#315a48')
body += arrow(1250,410,1300,410)+card(1320,240,230,340,'Lighting + TAA',['Lambert + GGX','TAAをDenoiser利用'],'#4b3b58')
write('stb__overview_reconstructed_ja.svg', svg('Stochastic Tile-Based Lighting — 全体フロー','Per-pixel reservoirではなくTileでLight Sampleを共有し、MobileのBandwidthとDivergenceを抑える',body,'固定1〜4 samples/tileにより、UGCでLight数が増えてもFinal Lighting costをboundedにしやすい。'))

body = card(65,185,470,560,'Big Tile Sampling',['128×128 px','16 reservoir slots','A-Chao Weighted Reservoir Sampling','16 unique light samples','1080p storage: 約60×36 px'],'#19324a')
body += arrow(535,465,610,465)
body += card(630,185,470,560,'Small Tile Resampling',['256 pixels相当','16 candidates → 1〜4 lights','64 quad sampleからPDF評価','Lambert + Blinn-Phong近似','Storage 約32〜128 KB'],'#203d55')
body += arrow(1100,465,1175,465)
body += card(1195,185,340,560,'Artifact対策',['32×32 footprintへinterleave','Gaussian-Poisson配置','Stochastic bilinear filtering','Square / Boundary artifactを低減'],'#315a48')
write('stb__tile_sampling_reconstructed_ja.svg', svg('STB Lighting — Big-Tile → Small-Tile 2段Sampling','安い粗選別の後に、少数candidateだけ高品質に再評価する',body,'「全Lightを正確にCull」するより、低cost PDF → 高品質 PDFの2段階に分けて固定budget化する。'))

body = card(65,190,470,530,'1 spp Local Light追加',['Adreno 610: 約 +0.66 ms','Adreno 830 / RTX 4070: 約 +0.35 ms','Scene light countに対してFinal costを固定化'],'#19324a')
body += card(565,190,470,530,'50 Local Lights Scene',['Budget phone: 約 +1.5 ms','High-end phone/laptop: 約 +0.5 ms','4 sppはhigh-end向け'],'#203d55')
body += card(1065,190,470,530,'500 Lights Test',['Big-Tile Sampling: 約0.02 ms','各platformで非常に小さい','ボトルネックはSampling後段へ移る'],'#315a48')
write('stb__performance_reconstructed_ja.svg', svg('STB Lighting — Performance Findings','Light数が増えてもsampling stageを小さく保ち、1〜4 sppでqualityをscaleする',body,'MobileではALUだけでなくDRAM traffic・thermal・wave divergenceを同時にbudget化する。'))

# SSS
body = card(60,210,430,500,'0 / 1 Scatter',['Geometry依存が強い','Ray Tracingで明示的に計算','Thin feature / Transmission detailを保持'],'#19324a')
body += card(585,210,430,500,'Higher-order Scatter',['Dense / softな成分','Diffusion Profileで高速近似','Flat / thick assumptionが効く領域'],'#203d55')
body += card(1110,210,430,500,'Hybrid Result',['Multiple-only = Burley - Single','Double Countを防止','Normal variationでDiffusionを抑制'],'#315a48')
write('sss__hybrid_pipeline_reconstructed_ja.svg', svg('Hybrid SSS — 必要なScatter Orderだけ正確に解く','Single ScatteringはGeometry-aware RT、高次Multiple ScatteringはDiffusionへ分担',body,'完全Random Walkではなく、誤差が目立つorderだけ正確に解くのがreal-time向けの核心。'))

body = card(70,220,360,430,'候補生成',['Transmission directionをsample','Boundary termをRIS targetへ'],'#19324a')
body += arrow(430,435,500,435)+card(520,220,360,430,'Reservoir',['候補をweight付きで保持','EstimatorへReservoir weightを利用'],'#203d55')
body += arrow(880,435,950,435)+card(970,220,360,430,'Reuse',['Temporal reuse','Screen-space 約3×3 spatial reuse'],'#244a45')
body += arrow(1330,435,1390,435)+card(1410,220,140,430,'効果',['約1 boundary ray/frame','少数rayでvariance低減'],'#315a48')
write('sss__restir_reconstructed_ja.svg', svg('Hybrid SSS — ReSTIRで内部Ray DirectionをReuse','Transmission direction選択をreservoir化し、追加geometry rayを抑えながらvarianceを下げる',body,'History rejection / disocclusion時のnoiseは別途設計が必要。ReSTIRは「SSS内部direction」にも適用できる。'))

body = card(70,190,450,540,'Rendering条件',['1080p / DLAA','RTX 5090','13.74M triangles','7M groom'],'#19324a')
body += card(575,190,450,540,'Main Kernel',['2.38 ms','SSS vertexあたり概ね4 ray casts','うち2 shadow rays'],'#203d55')
body += card(1080,190,450,540,'含まれる処理',['Primary Hit / NEE Shadow','Diffusion geometry sample','Single-scattering internal ray','Layered geometryも同framework'],'#315a48')
write('sss__performance_reconstructed_ja.svg', svg('Hybrid ReSTIR SSS — Performance Snapshot','Geometry-aware SSSをfull random walkせず、限定ray budgetで成立させる',body,'講演例の数値。GPU・resolution・scene complexityをセットで比較し、単純なms値だけを横展開しない。'))

# CBT
body = card(70,205,430,500,'Bitfield',['Leafが0 / 1を保持','1 = active / allocated','Atomic allocation / deallocation'],'#19324a')
body += arrow(500,455,575,455)+card(595,205,430,500,'Sum-Reduction Tree',['各node = subtree内の1の数','Root = active count','Tree descentでn-th bitを検索'],'#203d55')
body += arrow(1025,455,1100,455)+card(1120,205,410,500,'GPU Memory Pool',['Sparse slotを列挙','Adaptive subdivisionへ利用','active elementを並列管理'],'#315a48')
write('cbt__033_ja.svg', svg('Concurrent Binary Tree — 基本構造','Bitfield + Sum-Reduction TreeでGPU上のSparse Allocationと列挙を両立',body,'CBTは単なるLOD treeではなく、GPU上でactive/inactive slotを高速に管理するMemory Pool Managerとして使える。'))

body = card(60,205,350,500,'Half-Edge Mesh',['各half-edgeからtriangle生成','3頂点をheapIDへ圧縮'],'#19324a')
body += arrow(410,455,480,455)+card(500,205,350,500,'Adaptive Bisection',['必要なtriangleだけsplit','Memory Poolからslotを確保'],'#203d55')
body += arrow(850,455,920,455)+card(940,205,350,500,'Neighbor Propagation',['Neighbor pointerを保持','隣接triangleへsplitを伝播'],'#244a45')
body += arrow(1290,455,1360,455)+card(1380,205,160,500,'Result',['T-junction抑制','Crack-free surface','128K entries ≈ 7 MB'],'#315a48')
write('cbt__041_ja.svg', svg('CBT-V2 — Crack-Free Adaptive Triangulation','Triangle bisectionをNeighborへ伝播し、動的細分化でもSurface continuityを維持',body,'必要な細分化要素そのものをGPU上で生成・破棄し続ける点が固定LOD meshとの大きな違い。'))

body = card(55,185,350,560,'Atomic-friendly Top',['Level 0〜6','uint32_tへ統一','複数threadからatomic更新'],'#19324a')
body += card(435,185,350,560,'Thread Sub-trees',['Level 7〜9: 16 bit','Level 10: 8 bit','1 threadがsubtreeを担当'],'#203d55')
body += card(815,185,350,560,'Virtual Tree',['下位levelは明示保存しない','保持level / bitfieldから導出'],'#244a45')
body += card(1195,185,350,560,'Raw Bitfield',['uint64_t StructuredBuffer','groupshared外へ配置','128K CBTでgroupshared約3 KB'],'#315a48')
write('cbt__056_ja.svg', svg('CBT-V2 — Compact GPU Memory Representation','Atomic範囲だけ32-bit、下位は16/8-bit、さらにVirtual化してgroupsharedを圧縮',body,'128K CBTを愚直に保持せず、更新競合の有無に合わせてbit幅と保存場所を変える。'))

# Markdown rewrites
replacements = {
    'Frostbite PB and unified volumetrics__PDF.md': ['frostbite_vol__012','frostbite_vol__016','frostbite_vol__021','frostbite_vol__035'],
    'Frostbite PB and unified volumetrics__PPTX.md': ['frostbite_vol__012','frostbite_vol__016','frostbite_vol__021','frostbite_vol__035'],
    'Apers_Advances-s2024_Shipping-Dynamic-GI.md': ['gibs__007','gibs__029','gibs__053'],
    's2025_stb_lighting_v1.1.md': ['stb__overview_reconstructed','stb__tile_sampling_reconstructed','stb__performance_reconstructed'],
    'sss-siggraph-2025-advances-published.md': ['sss__hybrid_pipeline_reconstructed','sss__restir_reconstructed','sss__performance_reconstructed'],
    'large_scale_cbt_slides_siggraph_advances_2024.md': ['cbt__033','cbt__041','cbt__056'],
}
policy = '> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。\n'
for filename, stems in replacements.items():
    path = MD / filename
    text = path.read_text(encoding='utf-8')
    for stem in stems:
        text = text.replace(f'./images/{stem}.webp', f'./images/{stem}_ja.svg')
    text = text.replace('原資料スライド／ページから抽出', '原資料の技術内容を基に日本語で再構成')
    text = text.replace('原資料の記載内容・数値を基に再構成', '原資料の技術内容を基に日本語で再構成')
    if policy.strip() not in text:
        pos = text.find('\n---\n')
        if pos != -1:
            insert = pos + len('\n---\n')
            text = text[:insert] + '\n' + policy + text[insert:]
    path.write_text(text, encoding='utf-8')

print('Generated 16 Japanese SVG figures and updated 6 Markdown documents.')

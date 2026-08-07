from __future__ import annotations

from pathlib import Path
from html import escape
import re

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "sources" / "markdown" / "images"
MD = ROOT / "sources" / "markdown"

W, H = 1600, 900
BG = "#0b1020"
PANEL = "#141b2d"
BORDER = "#2a3855"
TEXT = "#eef4ff"
MUTED = "#a9b8d0"
CYAN = "#48cae4"
GREEN = "#67d391"
ORANGE = "#f2b84b"
PURPLE = "#b792ff"
RED = "#ff7b7b"
BLUE = "#6ca8ff"


def header(title: str, subtitle: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" rx="24" fill="{BG}"/>',
        '<style>text{font-family:\'Noto Sans JP\',\'Yu Gothic\',\'Meiryo\',sans-serif;fill:#eef4ff}.title{font-size:42px;font-weight:700}.sub{font-size:22px;fill:#a9b8d0}.h{font-size:25px;font-weight:700}.body{font-size:20px}.small{font-size:17px;fill:#a9b8d0}.metric{font-size:34px;font-weight:800}.card{fill:#141b2d;stroke:#2a3855;stroke-width:2}.line{stroke:#48cae4;stroke-width:5;fill:none;marker-end:url(#m)}</style>',
        f'<defs><marker id="m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{CYAN}"/></marker></defs>',
        f'<text x="48" y="66" class="title">{escape(title)}</text>',
        f'<text x="48" y="104" class="sub">{escape(subtitle)}</text>',
    ]


def rect(x, y, w, h, fill=PANEL, stroke=BORDER, r=18) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'


def txt(x, y, s, cls="body", anchor=None, fill=None) -> str:
    attrs = f' class="{cls}"'
    if anchor:
        attrs += f' text-anchor="{anchor}"'
    if fill:
        attrs += f' fill="{fill}"'
    return f'<text x="{x}" y="{y}"{attrs}>{escape(str(s))}</text>'


def line(x1, y1, x2, y2) -> str:
    return f'<path d="M{x1} {y1}L{x2} {y2}" class="line"/>'


def footer(s: str) -> str:
    return txt(48, 854, s, "small")


def save(name: str, parts: list[str]) -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    parts.append('</svg>')
    (IMG / name).write_text("\n".join(parts) + "\n", encoding="utf-8")


def flow(name: str, title: str, subtitle: str, stages: list[tuple[str, str, str]], note: str) -> None:
    p = header(title, subtitle)
    n = len(stages)
    x0, x1 = 70, 1530
    gap = 22
    w = (x1 - x0 - gap * (n - 1)) / n
    y, h = 270, 300
    for i, (head, body, color) in enumerate(stages):
        x = x0 + i * (w + gap)
        p.append(rect(x, y, w, h, fill=color))
        p.append(txt(x + 22, y + 52, head, "h"))
        lines = body.split("\n")
        for j, t in enumerate(lines):
            p.append(txt(x + 22, y + 102 + j * 34, t, "small" if j else "body"))
        if i < n - 1:
            p.append(line(x + w + 4, y + h / 2, x + w + gap - 4, y + h / 2))
    p.append(footer(note))
    save(name, p)


def columns(name: str, title: str, subtitle: str, cols: list[tuple[str, list[str], str]], note: str) -> None:
    p = header(title, subtitle)
    n = len(cols)
    gap = 24
    x0 = 48
    w = (1504 - gap * (n - 1)) / n
    for i, (head, items, color) in enumerate(cols):
        x = x0 + i * (w + gap)
        p.append(rect(x, 165, w, 610, fill=color))
        p.append(txt(x + 28, 220, head, "h"))
        yy = 275
        for item in items:
            p.append(txt(x + 30, yy, f"• {item}", "body"))
            yy += 54
    p.append(footer(note))
    save(name, p)


def metrics(name: str, title: str, subtitle: str, rows: list[tuple[str, str, str]], note: str) -> None:
    p = header(title, subtitle)
    y = 170
    for label, value, desc in rows:
        p.append(rect(70, y, 1460, 112))
        p.append(txt(104, y + 45, label, "h"))
        p.append(txt(640, y + 65, value, "metric", fill=CYAN))
        p.append(txt(920, y + 48, desc, "body"))
        y += 132
    p.append(footer(note))
    save(name, p)


# -----------------------------------------------------------------------------
# idTech 8 GI
# -----------------------------------------------------------------------------
flow(
    "idtech8_gi__011_ja.svg",
    "idTech 8 — Real-Time GI フレームパイプライン",
    "Ray Tracingはvisibility取得へ絞り、shading結果を多段Cacheへ再利用する",
    [
        ("Light Grid", "16³ × 8 cascades\nWorld-space light/decal/probe IDs", "#19324a"),
        ("Visibility", "RTでhit情報だけ取得\nPacked 128-bit hit", "#203d55"),
        ("Radiance Cache", "Spatial Hashへ集約\n約20k entries/frame", "#244a45"),
        ("Irradiance", "16³ × 6 cascades\nOctahedral atlas", "#3d3c5c"),
        ("Final Gather", "1 ray / pixel\nCache lookup中心", "#4d3a2a"),
        ("Denoise / Upscale", "Bilateral + Temporal\n2-band SHを維持", "#3b3155"),
    ],
    "ポイント：『rayごとに毎回shade』せず、World Radiance CacheとIrradiance Volumeへ仕事を集約する。",
)

flow(
    "idtech8_gi__019_ja.svg",
    "World Radiance Cache — hit shadingを空間Cacheへ集約",
    "Visibility hitをSpatial Hashへ量子化し、同じ空間領域のradianceを複数frameで再利用する",
    [
        ("RT Hit", "Position / Direction\nMaterial / Primitive情報", "#19324a"),
        ("Quantize", "約25 cm³ + LOD\nCamera距離でcell拡大", "#203d55"),
        ("GPU Hash", "1D Hash Map\nCollisionはlinear probe", "#244a45"),
        ("Shade", "Light Grid + Material\nAsync Indirect Dispatch", "#3d3c5c"),
        ("Reuse", "約14 MB Cache\n複数frameで再利用", "#4d3a2a"),
    ],
    "約20k active cache entries/frameを更新。高価なMaterial + LightingをRay単位からSpatial Cache単位へ変換する。",
)

flow(
    "idtech8_gi__020_ja.svg",
    "Irradiance Volume Update — VisibilityとShadingを分離",
    "各ProbeはRT hitを直接shadeせず、World Radiance Cacheからlightingを回収してOctahedral atlasへ保存する",
    [
        ("Probe Rays", "64 / 32 / 16 rays\nQualityで段階化", "#19324a"),
        ("Cache Lookup", "World Radiance Cache\nMissはSkyへfallback", "#203d55"),
        ("LDS Gather", "8×8 thread group\nGroup Sharedへ集約", "#244a45"),
        ("Irradiance", "Previous frameとblend\nMultiple bounceを反映", "#3d3c5c"),
        ("Atlas", "RGB9E5 + RG16F\n約64 MB / Low 30 MB", "#4d3a2a"),
    ],
    "Update costの例：約0.08 ms。Probe lightingをCache化し、Final Gather側を軽量lookupへする。",
)

metrics(
    "idtech8_gi__031_ja.svg",
    "idTech 8 GI — Shipping Hotspot Performance",
    "Series SからPS5 Pro / PCまで同じ基本構造をresolution・ray数・cascade密度でscale",
    [
        ("Series S 900p", "~1.71 ms", "Async effective / Serial total ~2.11 ms"),
        ("Series X 1440p", "~1.40 ms", "Async effective / Serial total ~1.90 ms"),
        ("PS5 1440p", "~1.55 ms", "Async effective / Serial total ~2.05 ms"),
        ("PS5 Pro 1800p", "~1.82 ms", "Async effective / Serial total ~1.923 ms"),
        ("PC 4K", "~1.70 ms", "Serial total（Async effective値は資料上N/A）"),
    ],
    "Series X / PS5では約0.5 ms、Series Sでは約0.4 msをAsync Computeで隠した例。",
)

# -----------------------------------------------------------------------------
# Visibility Buffer + VRS
# -----------------------------------------------------------------------------
columns(
    "visibility_vrs__031_ja.svg",
    "Quad Utilization — Tiny Triangleで何が無駄になるか",
    "Pixel Shaderは2×2 quad単位で動くため、細いTriangleほどHelper Laneの無駄実行が増える",
    [
        ("Large Triangle", ["通常：約1×", "Hardware 2×2 VRS：約0.25×", "Software VRS理想：約0.25×"], "#19324a"),
        ("約10 pixel", ["通常：約2×", "Hardware 2×2 VRS：約1×", "Software VRS理想：約0.25×"], "#244a45"),
        ("1 pixel Triangle", ["通常：4×", "Hardware 2×2 VRS：4×", "Software VRS理想：約0.25×"], "#4d3a2a"),
    ],
    "Hardware VRSだけではtiny triangleのquad生成自体は消えない。重いShadingをRasterizationから分離することが鍵。",
)

columns(
    "visibility_vrs__045_ja.svg",
    "Forward / Deferred / Visibility Buffer の仕事分担",
    "Visibility BufferはPrimitive IDだけを先に描き、MaterialとLightingをscreen-space側へ移す",
    [
        ("Forward", ["Rasterize + Material + Lighting", "Tiny triangleで全部がQuad Overdraw", "実装は単純だが高密度Geometryに弱い"], "#4d3a2a"),
        ("Deferred", ["GBuffer Material", "Fullscreen / Compute Lighting", "Lightingは分離できるがMaterialはQuad Overdraw"], "#3d3c5c"),
        ("Visibility Buffer", ["Primitive / Triangle IDのみRasterize", "Materialを後段screen-space評価", "Software VRSでMaterial + Lightingを減らせる"], "#19324a"),
    ],
    "VBufferは固定費が増えるため、Large Triangle / Simple MaterialではForward/Deferredが勝つ場合もある。",
)

metrics(
    "visibility_vrs__145_ja.svg",
    "March of the Monkeys — 実Scene性能比較",
    "RTX 3070 / 1080p / DX12。Dense geometry + trivial material + lighting環境での比較",
    [
        ("Forward", "2.47 ms", "Material + Lighting系"),
        ("Deferred", "1.94 ms", "Forwardより改善"),
        ("VBuffer 1×", "1.67 ms", "RasterizationとShadingを分離"),
        ("VBuffer 2×", "1.44 ms", "Software VRSでShading削減"),
        ("VBuffer 4×", "1.35 ms", "固定費が支配的になり始める"),
    ],
    "Variable 4×は1.47 ms。sampling rateを落とすほどMaterial/Lightingは縮むが、Reconstruction固定費は残る。",
)

# -----------------------------------------------------------------------------
# Neural Light Grid
# -----------------------------------------------------------------------------
flow(
    "neural_lightgrid__pivot_reconstructed_ja.svg",
    "Neural Light Grid — 失敗したML案からのPivot",
    "高周波lightingそのものを学習させるのではなく、Probeのgeometry-aware weightingへ問題を絞った",
    [
        ("失敗1", "VoxelごとにRadiance MLP\n品質○ / 学習時間×", "#4d2d35"),
        ("失敗2", "Latent Space + Decoder\nRuntime costが大きすぎる", "#4d3a2a"),
        ("観察", "Light Gridは低周波\nLookup回数も限定的", "#203d55"),
        ("Pivot", "Probe WeightだけML化\nGeometry-aware補間", "#244a45"),
        ("成立", "Tiny MLP + Cache\nProduction budget内", "#19324a"),
    ],
    "成功のポイント：MLへ任せる問題を『低次元・目的が明確・低頻度評価』まで縮めた。",
)

flow(
    "neural_lightgrid__weighting_reconstructed_ja.svg",
    "Geometry-Aware Probe Weighting — Offline生成からTiny MLPへ",
    "Visibility-awareなweight functionをsupport points上で作り、3→8→8→1の極小MLPへ圧縮する",
    [
        ("Support Points", "8192 points / probe\n近傍visibilityを保持", "#19324a"),
        ("Diffusion", "Visible neighborへweight伝播\nWallで止まりfree-spaceで滑らか", "#203d55"),
        ("Lighting", "256 pointsを選択\nWeighted integration", "#244a45"),
        ("Tiny MLP", "3 → 8 → 8 → 1\nLeakyReLU", "#3d3c5c"),
        ("Adaptive Grid", "Factor 4 hierarchy\n最大3 levels", "#4d3a2a"),
    ],
    "Hypernetworkで『小MLPを学習する処理』自体も近似し、bake時間を大きく短縮した。",
)

metrics(
    "neural_lightgrid__performance_reconstructed_ja.svg",
    "Neural Light Grid — Memory / Runtime",
    "Direct per-pixel MLではなく、低頻度evaluate → 3D textureへresampleすることでProduction成立",
    [
        ("Memory", "31.2–125 MB", "Scene A–C。旧Tetrahedronは58.9–163 MB"),
        ("DDGI概算", "139–390 MB", "Depth map保持でmemoryが増える"),
        ("PS4 Pro lookup", "~0.22 ms", "約65k probe lookup相当のresampled path"),
        ("PS5 lookup", "~0.08 ms", "同条件"),
        ("RTX 3090 lookup", "~0.06 ms", "同条件"),
    ],
    "MLPをper-pixelで直接回すのではなく、Cache/Resample層を挟むことが実用化の核心。",
)

# -----------------------------------------------------------------------------
# ORCA
# -----------------------------------------------------------------------------
flow(
    "orca__hierarchy_reconstructed_ja.svg",
    "ORCA — Multi-Scale Radiance Cache Hierarchy",
    "1つのfirst-hit radianceを複数voxel scaleへ格納し、QueryはFine→Coarseへfallbackする",
    [
        ("First Hit", "Sparse full pathの\n最初のindirect hit", "#19324a"),
        ("Fine Voxel", "高detail\nsampleがあれば最優先", "#203d55"),
        ("Medium", "Fine miss時のfallback\nRadianceをaggregate", "#244a45"),
        ("Coarse", "疎な領域をcoverage\nCache missを低減", "#3d3c5c"),
        ("Reconstruct", "Closest available voxel\nPath tailとして再利用", "#4d3a2a"),
    ],
    "Cacheは基本毎frame再構築。Temporal historyなしでもmulti-scale hierarchyで高いhit率を狙う。",
)

columns(
    "orca__sparse_reconstruction_reconstructed_ja.svg",
    "ORCA — Sparse Path と Reconstruction Path",
    "全pixelでfull pathを作らず、少数のtrue pathをcurrent-frame Cacheへ共有する",
    [
        ("Sparse Pixel — 約6.25%", ["通常のfull indirect Path Trace", "first-hit以降のradianceをCacheへinject", "高価だがGround Truthに近いseed"], "#19324a"),
        ("Shared Cache", ["Multi-scale voxel hierarchy", "Position + Directionでhash", "Fine miss時はCoarseへfallback"], "#244a45"),
        ("Reconstruction Pixel — 残り", ["first indirect rayだけtrace", "hit位置からCache lookup", "path tailをSparse pixelから借りる"], "#3d3c5c"),
    ],
    "固定path budgetをspecular importance等に再配分し、scene/view依存でpath数が暴れないようrenormalizeする。",
)

metrics(
    "orca__performance_reconstructed_ja.svg",
    "ORCA — Path Tracing Acceleration Performance",
    "少数true path + reconstructionでPath Tracing workloadを『1 pixel = 1 path』から切り離す",
    [
        ("Xbox Series X Baseline", "14.2 ms", "1536×864 / full indirect PT"),
        ("Xbox Basic Sparse", "5.035 ms", "約83k sparse paths"),
        ("F1 PS5 Pro — ORCA Off", "38.42 ms", "1080p PT total（WIP integration）"),
        ("F1 PS5 Pro — ORCA On", "7.42 ms", "1080p PT total（WIP integration）"),
        ("F1 PS5 Pro — 864p", "5.01 ms", "ORCA On / PT total"),
    ],
    "注意：F1値は発表時点のWIP。shipping保証ではない。",
)

# -----------------------------------------------------------------------------
# Strand Hair
# -----------------------------------------------------------------------------
flow(
    "hair__pipeline_reconstructed_ja.svg",
    "Indiana Jones — Strand Hair Shipping Pipeline",
    "Series Sを含む60 FPS向けに、Simulation以降をGPU workloadとして分離しAsync Computeへ寄せる",
    [
        ("CPU / LOD", "Visible groom収集\nStrand / Segment budget決定", "#19324a"),
        ("Simulation", "PBD + SDF collision\nDensity grid生成", "#203d55"),
        ("Skin / Cull", "Root skinning\nFrustum / Occlusion / Fedora", "#244a45"),
        ("Raster", "Software Rasterizer\nLayered Visibility Atlas", "#3d3c5c"),
        ("Shade", "Per-vertex Marschner\nPrecomputed self visibility", "#4d3a2a"),
        ("Compose", "Depth / Motion Vector\nTransparencyへ統合", "#3b3155"),
    ],
    "Hard upper bound：最大65k strands/asset（High）、32k（Low）、全体約2M segments/frame。",
)

metrics(
    "hair__performance_reconstructed_ja.svg",
    "Strand Hair — Shipping Performance",
    "Async Computeを無効化した平均shot。実運用では約0.5 msを隠せるケースがある",
    [
        ("Series S 1080p", "2.39 ms", "Simulation + Skin + Cull + Raster + Shade + Compose"),
        ("Series X 1800p", "1.94 ms", "同一pipeline"),
        ("PS5 1800p", "1.95 ms", "同一pipeline"),
        ("PS5 Pro 2160p", "1.64 ms", "同一pipeline"),
        ("Prototype", "11.0 ms", "2 hair modelsで8.4 + 2.6 ms → Shippingで大幅改善"),
    ],
    "最適化の中心は、workload上限化・wave divergence削減・LDS活用・Async Compute。",
)

columns(
    "hair__visibility_wave_reconstructed_ja.svg",
    "Layered Visibility Atlas と Wave-level Optimization",
    "Hairをfull-screen bufferへ描かず、tile atlas + 32-bit payload + wave request stackでRaster costを抑える",
    [
        ("Visibility Atlas", ["64×64 pixel tile単位でallocate", "約2M pixels / 32 MB", "不足時はx2 downscale"], "#19324a"),
        ("32-bit Payload", ["22-bit segment ID", "10-bit normalized depth", "Front 3 layers + additive coverage"], "#244a45"),
        ("Wave Request Stack", ["Depth / Visibility writeをLDSへqueue", "Divergence 約55% → 20%", "Raster shader 約2×高速化"], "#3d3c5c"),
    ],
    "Heavy global memory operationを『必要laneだけ即実行』せず、wave全体でまとめて処理するのが効いた。",
)

# -----------------------------------------------------------------------------
# Smolder
# -----------------------------------------------------------------------------
columns(
    "smolder__attempts_reconstructed_ja.svg",
    "Smolder — Volumetric Particles案からRaymarchへ再設計",
    "性能だけでなくArtist Workflowを最上位要件にして、失敗案を捨てた",
    [
        ("Attempt 1：Volumetric Particles", ["GPU Particle Systemをbase", "Small = dotted / Large = blurry", "Moment accumulation高価", "Authoringが難しく不採用"], "#4d2d35"),
        ("Attempt 2：Smolder", ["Sampling-based Raymarch", "Moment-based Volumetric Shadow", "OpenVDB authoring", "同一contentでLow〜Highへscale"], "#19324a"),
    ],
    "『速いか』だけでなく『Artistが制約を意識せず置けるか』をsystem successの指標にした。",
)

flow(
    "smolder__runtime_format_reconstructed_ja.svg",
    "Smolder — OpenVDBからCustom Sparse Brick Runtime Formatへ",
    "NanoVDBはregister pressureが高く、4-bit density + sparse brick + occupancy bitmaskへ専用化した",
    [
        ("OpenVDB", "Houdini / EmberGen\nArtist authoring", "#19324a"),
        ("Frame Header", "Bounds / Brick Count\nOffsets / GI Occlusion", "#203d55"),
        ("Indirection", "16-bit Brick Index\n0xFFFF = Empty", "#244a45"),
        ("Brick Data", "4-bit density\n4³ logical → 5³ with border", "#3d3c5c"),
        ("Skip", "1 bit / brick occupancy\nEmpty spaceを高速skip", "#4d3a2a"),
    ],
    "GI Occlusionは1 byte / 8×8×8 bricks。Density detailとruntime sample costの両方を狙う。",
)

columns(
    "smolder__adaptive_performance_reconstructed_ja.svg",
    "Adaptive Sampling Groups — Lightingだけを共有する",
    "sample costの80〜85%を占めるLightingをFull / Half / Quarter rateへ段階化し、Density integrationはper-pixel維持",
    [
        ("Full Rate", ["Camera近傍 / 低transmittance前", "per-pixel lighting", "最も高品質"], "#19324a"),
        ("Half / Quarter", ["Volume内部でrateを低下", "Group sampleをLDSへ保存", "Blue Noiseでper-pixel補間"], "#244a45"),
        ("効果", ["Dense Smokeで最大約50% saving", "Series S low mipでMemory 80〜85%削減", "TAA用noise characteristicを維持"], "#3d3c5c"),
    ],
    "単純half-res renderingはblock artifact / TAA ghostingで不採用。『Lightingだけ共有』が品質と性能の妥協点。",
)


# -----------------------------------------------------------------------------
# Markdown reference update
# -----------------------------------------------------------------------------
DOCS = {
    "SOUSA_SIGGRAPH_2025_Final.md": [
        "idtech8_gi__011", "idtech8_gi__019", "idtech8_gi__020", "idtech8_gi__031"
    ],
    "Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.md": [
        "visibility_vrs__031", "visibility_vrs__045", "visibility_vrs__145"
    ],
    "Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.md": [
        "neural_lightgrid__pivot_reconstructed", "neural_lightgrid__weighting_reconstructed", "neural_lightgrid__performance_reconstructed"
    ],
    "ORCA Siggraph r3.4_ Advances.md": [
        "orca__hierarchy_reconstructed", "orca__sparse_reconstruction_reconstructed", "orca__performance_reconstructed"
    ],
    "Strand Hair in IJGC - Final Slides (Post-Conference).md": [
        "hair__pipeline_reconstructed", "hair__performance_reconstructed", "hair__visibility_wave_reconstructed"
    ],
    "AlexanderMueller_Smolder_Siggraph26.md": [
        "smolder__attempts_reconstructed", "smolder__runtime_format_reconstructed", "smolder__adaptive_performance_reconstructed"
    ],
}

for filename, stems in DOCS.items():
    path = MD / filename
    text = path.read_text(encoding="utf-8")
    if "**図版方針**" not in text:
        marker = "---\n\n"
        pos = text.find(marker)
        if pos >= 0:
            insert_at = pos + len(marker)
            policy = "> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元のWebPは比較・出典確認用に残しています。\n\n"
            text = text[:insert_at] + policy + text[insert_at:]
    for stem in stems:
        text = text.replace(f"./images/{stem}.webp", f"./images/{stem}_ja.svg")
    # Source-page captions in these two decks described the old extracted image.
    if filename in {
        "SOUSA_SIGGRAPH_2025_Final.md",
        "Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.md",
    }:
        text = text.replace(
            "— **原資料スライド／ページから抽出**",
            "— **原資料の技術内容を基に日本語で再構成**",
        )
    path.write_text(text, encoding="utf-8")

# Strict checks.
expected = sum(len(v) for v in DOCS.values())
svg_files = [IMG / f"{stem}_ja.svg" for stems in DOCS.values() for stem in stems]
assert len(svg_files) == expected == 19
assert all(p.exists() and p.stat().st_size > 1000 for p in svg_files)
for filename, stems in DOCS.items():
    text = (MD / filename).read_text(encoding="utf-8")
    for stem in stems:
        assert f"./images/{stem}_ja.svg" in text
        assert f"./images/{stem}.webp" not in text

print(f"Localized {expected} figures across {len(DOCS)} Markdown documents.")

from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / 'sources/markdown/images'
MD = ROOT / 'sources/markdown'
IMG.mkdir(parents=True, exist_ok=True)

STYLE = """text{font-family:'Noto Sans JP','Yu Gothic','Meiryo',sans-serif;fill:#eef4ff}.title{font-size:42px;font-weight:700}.sub{font-size:22px;fill:#a9b8d0}.h{font-size:25px;font-weight:700}.body{font-size:19px}.metric{font-size:32px;font-weight:800;fill:#7dd3fc}.small{font-size:16px;fill:#a9b8d0}.card{fill:#141b2d;stroke:#2a3855;stroke-width:2}.line{stroke:#48cae4;stroke-width:5;fill:none;marker-end:url(#m)}"""

def text(x,y,s,cls='body'):
    return f'<text x="{x}" y="{y}" class="{cls}">{escape(s)}</text>'

def diagram(title, subtitle, cards, footer):
    n=len(cards); gap=24; left=48; top=190; total=1504; w=(total-gap*(n-1))/n; h=520
    out=["<svg xmlns='http://www.w3.org/2000/svg' width='1600' height='900' viewBox='0 0 1600 900'>",
         "<rect width='1600' height='900' rx='24' fill='#0b1020'/>",f'<style>{STYLE}</style>',
         "<defs><marker id='m' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' markerHeight='8' orient='auto'><path d='M0 0L10 5L0 10Z' fill='#48cae4'/></marker></defs>",
         text(48,66,title,'title'),text(48,104,subtitle,'sub')]
    xs=[]
    for i,c in enumerate(cards):
        x=left+i*(w+gap); xs.append(x)
        out.append(f'<rect x="{x:.1f}" y="{top}" width="{w:.1f}" height="{h}" rx="20" class="card"/>')
        out.append(text(x+28,top+55,c['h'],'h'))
        y=top+112
        if c.get('metric'):
            out.append(text(x+28,y,c['metric'],'metric')); y+=54
        for line in c.get('lines',[]):
            out.append(text(x+28,y,line,'body')); y+=38
        for line in c.get('small',[]):
            out.append(text(x+28,y,line,'small')); y+=30
        if i<n-1:
            x1=x+w; x2=x+w+gap-5; ym=top+h/2
            out.append(f'<path d="M{x1:.1f} {ym:.1f}L{x2:.1f} {ym:.1f}" class="line"/>')
    out.append(text(48,835,footer,'small')); out.append('</svg>')
    return '\n'.join(out)

specs={
'avboit__049_ja.svg':('AVBOIT — Adaptive Voxel Depth Distribution','透明eventをsortせず、view-space depth sliceへextinctionを集約する',[
 {'h':'1. Depth Slice','metric':'128 / 1024 slices','lines':['Near側の精度を優先','Log系分布でFarまで拡張'],'small':['Far plane / Linearization factorを調整']},
 {'h':'2. Extinction Splat','lines':['alpha → -log(1-alpha)','U32 atomic / Packed U8','RGB 10|10|10も単一atomic'],'small':['透明fragmentを低解像度volumeへ蓄積']},
 {'h':'3. Robustness','metric':'Overflow-Min','lines':['最初の飽和depthを記録','以後の積分をearly stop'],'small':['Complexity / Shiftに強い局所表現']}
 ],'ポイント：透明度を直接blendせず、depth方向のtransmittance functionをvoxel化して扱う。'),
'avboit__061_ja.svg':('AVBOIT — Integration Pipeline','Voxelized extinctionをfront-to-back積分し、任意順序のtransparent shadingから参照する',[
 {'h':'Extinction Volume','lines':['Lower-resolution splat','Linear SplatでZ/Z+1へ分配']},
 {'h':'Compute Integration','lines':['Front-to-back scan','Saturation / overflow depthで停止']},
 {'h':'3D LUT','lines':['Integrated extinctionを保持','Surface depthでlookup']},
 {'h':'Final Transparency','lines':['Opaque後に任意順序で描画','Backgroundとのocclusionをresolve']}
 ],'PS5 1080p / 17M overdraw例では、RGB Linear splatでも約0.95 ms。'),
'avboit__100_ja.svg':('AVBOIT — Packed Extinction Performance','正確なspinlockより、飽和位置だけを保存する設計が高速',[
 {'h':'MRT RGB10 MUL','metric':'0.81 ms','lines':['Blendベース','比較基準']},
 {'h':'U8 + Spinlock','metric':'1.95 ms','lines':['Saturating addは正確','競合時costが大きい']},
 {'h':'U8 Overflow-Min','metric':'0.91 ms','lines':['Packed byte維持','最初のoverflowだけ保存']},
 {'h':'RGB 10|10|10','metric':'0.95 ms','lines':['Polychromic対応','Single U32 atomic']}
 ],'条件：1080p PS5、17M overdraw pixels。原資料に記載された値のみ使用。'),
'ac_shadows__028_ja.svg':('Assassin’s Creed Shadows — Coarse RT Scene','Raster sceneをそのままBVH化せず、RT用途へ大胆に簡略化してthroughputを優先する',[
 {'h':'Geometry','lines':['Low LODを積極利用','Skinning / moving vegetationなし','Small clutterを強くcull'],'small':['Terrainはplayer周辺のみdynamic load']},
 {'h':'Material','lines':['統一PBR representation','Complex shaderはatlasへbake','平均Roughness/Metalnessへ簡略化']},
 {'h':'Runtime Update','lines':['Streaming add/remove','Dynamic transform更新','Distance + solid angle culling'],'small':['TLAS rebuildはAsync queue']}
 ],'設計原則：RT sceneは「精密な複製」ではなく、GI queryに必要な最低限のworld representation。'),
'ac_shadows__037_ja.svg':('Assassin’s Creed Shadows — Cascaded Probe Volume','Camera追従のProbe cacheで、geometry traceとrelightingを分離する',[
 {'h':'Volume Layout','metric':'5 cascades','lines':['各16×16×8','Spacing 2m → 32m','Coverage 約512m']},
 {'h':'Probe Storage','metric':'約73 MB','lines':['GBuffer / Depth / Visibility','Radiance / Irradiance atlas']},
 {'h':'Update Budget','metric':'512 / 1024 probes','lines':['New: quarter-res full update','Round-robin: full update','残り: relight + convolution']}
 ],'Probe GBufferをcacheすることで、light変化時にrayを再traceせずlightingだけ更新できる。'),
'ac_shadows__129_ja.svg':('Assassin’s Creed Shadows — RTGI Shipping Strategy','Quarter-resolution tracingとHybrid traceでconsole budgetへ収める',[
 {'h':'Per-Pixel Diffuse','metric':'1 ray / pixel','lines':['基本はQuarter Resolution','Full-resは4×costに対しgain小']},
 {'h':'Hybrid Trace','lines':['13% skip','38% Screen RT only','49% World RT'],'small':['Coarse BVHの欠落geometryもscreen-spaceで補完']},
 {'h':'Denoise / Upscale','lines':['Directional radianceをSH encode','Spatial + Temporal','Bilateral upscale'],'small':['Full-res normalでSH再評価']}
 ],'Platform tierごとにbaked / mixed / RT diffuse-specularを切り替えるscalable構成。'),
'caldera__statistics_reconstructed_ja.svg':('Caldera OpenUSD Dataset — Scale','Production級game worldをScene Graph研究へ持ち込むための大規模公開dataset',[
 {'h':'World Scale','metric':'約2 mile × 2 mile','lines':['Z-up / unit: inch','配布サイズ 約3 GB']},
 {'h':'Geometry','metric':'17.5M primitives','lines':['2B+ points','Mesh 5.47M','Instances 2.8M']},
 {'h':'Scene Graph','metric':'XForm 3.99M','lines':['GeomSubset 5.89M','Scope 1.61M','Skeleton 167.6K']}
 ],'特徴は単体model fidelityより、非常に高いScene Graph complexityにある。'),
'caldera__conversion_reconstructed_ja.svg':('Caldera — Production Data → OpenUSD','Call of Duty独自の深い参照Graphを、研究可能なOpenUSD Sceneへ変換する',[
 {'h':'Production Source','lines':['map files / xmodels / GDTs','深くnestedした独自Graph']},
 {'h':'Conversion','lines':['元構成とほぼ1:1','Skeleton / Instancing保持','Scene annotations保持']},
 {'h':'OpenUSD Dataset','lines':['Proxy variants','Point instancing','Sub-maps'],'small':['Texture / Materialは対象外']}
 ],'目的は最終画の完全再現ではなく、geometry・hierarchy・object relationshipの研究。'),
'caldera__player_data_reconstructed_ja.svg':('Caldera — Geometry + Player Telemetry','Scene Graphと実プレイPoint Cloudを同じ空間で解析できる',[
 {'h':'Geometry','lines':['OpenUSD scene hierarchy','Proxy / High-detail geometry']},
 {'h':'Player Positions','metric':'36 matches','lines':['Animated player positions','移動経路を直接解析']},
 {'h':'Death Positions','metric':'1,000,000 points','lines':['Heat Map生成','Level Designとの相関'],'small':['実データでは建物内部の死亡が多かった']}
 ],'Game environment生成だけでなく、空間構造とplayer behaviorを結びつける研究に利用できる。'),
'gakumas__015_ja.svg':('学園アイドルマスター — Mobile Rendering Pipeline','描画特性ごとにDeferred / Forward / Downscaleを分担してmobile budgetへ最適化',[
 {'h':'Background','lines':['Deferred Lighting','GBuffer Decal','GTAO / SSR'],'small':['Tile-Based GPUのtile memoryを活用']},
 {'h':'Character','lines':['Plain Forward','Light数を制限','Planar Reflection併用'],'small':['Forward+より実用上高速']},
 {'h':'Heavy Transparent','metric':'1/4 resolution','lines':['Particle / Lens Flare','Volumetric Light'],'small':['Upscaleして合成']},
 {'h':'Final Image','lines':['TAA','FSR Upscaling','High-quality Post FX']}
 ],'Unity 2022.3 / URP14、約100万polygons scene。すべてを同一pipelineへ押し込まないのが核心。'),
'gakumas__026_ja.svg':('学園アイドルマスター — Background Deferred + Character Forward','GBufferをstage間で再利用し、backgroundとcharacterで最適なlighting pathを選ぶ',[
 {'h':'Background Deferred','lines':['GBuffer0〜4','Baked GIもGBuffer4へ','PBR Decalを直接反映']},
 {'h':'Shared Buffers','lines':['GBuffer2: Motion/Depth/MaterialID','GBuffer4: Emission / GI'],'small':['Memoryless attachmentも活用']},
 {'h':'Character Forward','lines':['必要Lightだけ評価','既存GBufferを再利用','高品質character shading']}
 ],'Mobileではattachment bit budget・SubPass cost・tile memoryを実機で測って分割を決める。'),
'gakumas__037_ja.svg':('学園アイドルマスター — SSR + Planar Reflection','SSRの苦手なCharacterを意図的に除外し、Planar Reflectionへ役割分担する',[
 {'h':'Hi-Z SSR','lines':['Depth + Face Normal','Hi-Z ray march','Scene complexity依存を抑制']},
 {'h':'Character Exclusion','lines':['複雑geometryをtrace sceneから除外','Screen trace failureを削減']},
 {'h':'Planar Reflection','lines':['Character + Emissionのみ反転描画','AlphaへPlanar mask','SSR resolveで優先']}
 ],'Normal Map distortionはFace Normalとの差からpseudo offsetを作り、reflection detailを補う。'),
'serac__029_ja.svg':('Serac — Component Replacement','Shader featureをruntime virtual dispatchではなく、code generation時の型置換としてcomposeする',[
 {'h':'Interface','lines':['IPosition / IGI / ITextureSample','利用側はinterfaceだけ参照']},
 {'h':'Replacement','lines':['Mesh / Terrain / Particle','Rigid / Skinned / Crowd','Lightmap / Probe / Surfel']},
 {'h':'Generated HLSL','lines':['Concrete componentへ置換','通常のinline HLSL call','Runtime dispatch overheadなし']}
 ],'Productionでは130以上のcomponent/interfaceがどこかでreplacementされている。'),
'serac__038_ja.svg':('Serac — DAG / Domain / Automatic Interpolation','依存Graphからshader stage境界を見つけ、必要dataだけを自動接続する',[
 {'h':'Component DAG','lines':['exportから依存を追跡','externがGraph input','Unused pathをcull']},
 {'h':'Domain Partition','lines':['PerVertex / PerView / PerInstance','Vs / Psへ配置','Backendがbindingを生成']},
 {'h':'Interpolation','lines':['PSがPerVertexを参照','VS→PS interpolatorを自動挿入','float4 packingもbackendで処理']}
 ],'便利さと同時に「知らないうちにinterpolatorが増える」危険もあるためdebug visibilityが重要。'),
'serac__047_ja.svg':('Serac — Production Lessons','巨大shader codebaseを長期運用するSoftware Engineeringとしての成果と課題',[
 {'h':'What Went Well','lines':['実際にshipping','Live edit','Node Graph双方向統合'],'small':['直接shader logicを書ける']},
 {'h':'Strongest Idea','metric':'Component Replacement','lines':['Modularity / Extensibility','Game team固有実装をcoreから分離']},
 {'h':'Trade-offs','lines':['Generated HLSLがverbose','Fake virtual callの限界','Auto interpolationの見えづらさ']}
 ],'新しいshading modelより「composition・binding・toolingをlanguageで解く」ことがSeracの価値。'),
'hemisphere__017_ja.svg':('Hemispherical Lighting — Directional Lightmap Models','Normal Mapに反応するbaked lightingを、runtime costとblendabilityの両面で比較する',[
 {'h':'Scalar Irradiance','lines':['1 texel = 1 color','Normal Map方向性を失う']},
 {'h':'AHD','lines':['Ambient + Highlight Direction','軽量だがnonlinear'],'small':['Parameter blendでovershootしやすい']},
 {'h':'IrradZ / HHD','metric':'2.5 bytes / texel','lines':['Vertex normal irradianceを保持','Hemisphere + Highlight','Blend安定性を改善']}
 ],'Directional representationは係数数だけでなく、最終BRDF・normal map・runtime blendとの相性で選ぶ。'),
'hemisphere__026_ja.svg':('HHD — Hemisphere and Highlight Direction','Constant ambientをhemisphere lightへ置換し、self-occlusionとblendabilityを改善する',[
 {'h':'Hemisphere Term','lines':['(1 + nv·n) / 2 × Ca','Steep normalで自然に減衰']},
 {'h':'Highlight Term','lines':['max(n·d, 0) × Cd','Direction dはsearchで最適化']},
 {'h':'Least-Squares','metric':'RMSE 0.0166','lines':['Hemispherical Gramを使用','Spherical Gram 0.0473より改善'],'small':['Upper hemisphereだけを評価domainにする']}
 ],'HHDはLinear SHへ投影してblendし、再びHHDへ戻すことでruntime Lightset blendingを安定化できる。'),
'hemisphere__061_ja.svg':('Hemisphere Cone Occlusion — SH Lighting','AOをscalar multiplyせず、visibility coneとしてSH radianceへ適用する',[
 {'h':'Problem','lines':['Probe SHをnormal方向で直接評価','Lower hemisphereからlight leak']},
 {'h':'Cone Multiply','lines':['Visibilityをdirectional cone化','SH radianceへocclusion適用','その後irradianceを評価']},
 {'h':'Scalable Runtime','lines':['Low-end: VertexでLinear SH/HHD','High-end: PixelでHLSH'],'small':['Contact / grounding / normal-map整合を改善']}
 ],'方向を持つocclusionとして処理することで、AOとindirect lightingの方向関係を一致させる。')
}

for name,(title,sub,cards,footer) in specs.items():
    (IMG/name).write_text(diagram(title,sub,cards,footer),encoding='utf-8')

replacements={
'AVBOIT_SIG2025_MDROBOT-final.md': [('avboit__049.webp','avboit__049_ja.svg'),('avboit__061.webp','avboit__061_ja.svg'),('avboit__100.webp','avboit__100_ja.svg')],
'Advances 2025 - Raytracing the world of Assassin’s Creed Shadows.md':[('ac_shadows__028.webp','ac_shadows__028_ja.svg'),('ac_shadows__037.webp','ac_shadows__037_ja.svg'),('ac_shadows__129.webp','ac_shadows__129_ja.svg')],
'Advances_2024_Caldera_Atvi_new_template.md':[('caldera__statistics_reconstructed.webp','caldera__statistics_reconstructed_ja.svg'),('caldera__conversion_reconstructed.webp','caldera__conversion_reconstructed_ja.svg'),('caldera__player_data_reconstructed.webp','caldera__player_data_reconstructed_ja.svg')],
'CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.md':[('gakumas__015.webp','gakumas__015_ja.svg'),('gakumas__026.webp','gakumas__026_ja.svg'),('gakumas__037.webp','gakumas__037_ja.svg')],
'Flexible and Extensible Shader Authoring in Frostbite with Serac-SIGGRAPH2024Advances_8.2.2024.md':[('serac__029.webp','serac__029_ja.svg'),('serac__038.webp','serac__038_ja.svg'),('serac__047.webp','serac__047_ja.svg')],
'SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.md':[('hemisphere__017.webp','hemisphere__017_ja.svg'),('hemisphere__026.webp','hemisphere__026_ja.svg'),('hemisphere__061.webp','hemisphere__061_ja.svg')]
}
policy='> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。\n\n'
for fn,pairs in replacements.items():
    p=MD/fn; s=p.read_text(encoding='utf-8')
    if '**図版方針**' not in s:
        marker='---\n\n'; s=s.replace(marker,marker+policy,1)
    for old,new in pairs:
        s=s.replace(f'./images/{old}',f'./images/{new}')
    s=s.replace('**原資料スライド／ページから抽出**','**原資料の技術内容を基に日本語で再構成**')
    s=s.replace('**原資料の記載内容・数値を基に再構成**','**原資料の技術内容を基に日本語で再構成**')
    p.write_text(s,encoding='utf-8')
print(f'Generated {len(specs)} Japanese SVGs and updated {len(replacements)} Markdown files.')
from __future__ import annotations
import json,re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CAT=ROOT/"catalog"
TODAY="2026-08-12"
NINJA_ID="1aIh8G1f7sp6jpSv6wvryKO9B9qJI_6dz"
NINJA_NOTE="sources/markdown/CEDEC2026_NINJA_GAIDEN_4_120FPS.md"
RAW=r"""1ssd2tIg1parmC8DhOnTqiIuSEKcOE9iX|CEDEC2026_続！ニューラルネットワークを用いた音声信号によるリップシンク（口パク生成）技術.pdf|7092459
1GtPxX1jI6lriw4WUnVnuxkzEgURFD8Wg|CEDEC 2026 Wwise Acoustics (JPN).pdf|10383858
1szfKfyl5pDaViOhGHo3HMXSzHMMZCkAc|CEDEC2026_REALITY-asset-flow.pdf|13832868
1ky7YRXXV0xMdgeAxXSIb1v1k9zJN2JZy|02_CEDEC_音のXR体験_大規模イマーシブシステム構築紹介.pdf|1266873
1MaCTeCC7YrN4W9ZbYWi88RoJaBZK3fat|CEDEC_Forza_Horizon_6_copy.pdf|123661129
1ms7jwDrHNh4pFYrXvE6foZvz665AI8Ci|01_CEDEC_音のXR体験_概要紹介.pdf|3955216
14T_tNrdLaMUYXHRW8OepFA-cbAxSqvQw|GPGPU × クロスシミュレーション：物理初心者でも「リッチな布表現」を自在に操る！独自の構築アプローチとUE5での最適化の実践.pdf|7018523
1xCFGRnfIEqsL_QJeAol9NKVo1e0gczU3|When AAA Fits in Your Hand - Efficient High Quality GI, AO and DOF on Mobile - Jose Schneider.pptx|239137424
1o4ac9OZbTpmKnJG7WHGceGfTX6m3cBst|Creativity in the age of AI - CEDEC - Fawzi Mesmar.pptx|105838151
1UqayIPQgbmoPavJoSoLTGo--LjU5gUXR|CEDEC2026_フルスクラッチ3D生成AI_荒木.pdf|10922611
1aIh8G1f7sp6jpSv6wvryKO9B9qJI_6dz|NINJAGAIDEN4_120FPSへの道_CEDil.pdf|15389853
1kceQPOtu9T1waylbAmVrKTNwOqwCSfrz|【提出用】長期運営で肥大化したExcelマスターデータの解消に向けた移行事例.pdf|5785486
12bsaVMrX9VUd9WtEKYp93162wCvGP4RT|cedec2026-gorillatest-fixed.pdf|4645758
1XE6T6wEKI5xGPzBqr1WVQ3Qn8CTezTBU|【UE5×RIGDOCKS】自社専用システム『RIGDRED』を構築!~SKYSQUAREから始まる次世代の音響ワークフロー~.pdf|14352800
1b9ZSX_zE9aUgLvmZwEZll3i5TA-OND46|CEDEC2026_REALITY_課題発見から始めるプロダクト密着型TA組織立ち上げ.pdf|14611912
10zFNOHQodVxP2TelEIiGj-JzTC9ugEy1|AI画像認識を活用した ゲーム内決済処理検証の自動化.pdf|4996082
1yHepuucokPGHFP1IUmRAvQ1SO5cBUDGd|CEDEC2026_スクリプト不要、仕込みも最小限。動画と生成AIで挑むゲームQAの現在地.pdf|29644260
19JfTQGZd3vbohqRKnwKv5LNn9BtyAKfJ|CEDEC2026_GNB_ラクしたいので作ってみた.pdf|4072822
1l8I9r1qvAKohf0R18p6EVnlPKho0QRuy|CEDEC2026_iwasaki_SH.pdf|4384263
187oCS2D4G1QCmurWFwAgJCSb010ZzKRw|CEDEC2026Readability.pdf|1903831
1bIeCjU0r52I7iOKz4Gml2vLNQD-5OEqz|slides-export.pdf|51396982
1_3gsAzvuwRCVYoFBeM27Zy9hSW6aP22d|CEDEC2026_Unity 3D&2Dグラフィックス最新情報.pdf|11231442
1TXKCSCTh-6rkG8SvKVOvU_ZskMeCAknO|0721講演資料.pdf|1250335
12DkBA-ojCvgQN-abfTVYtqDz-cMw3fWm|CEDEC2026_「SOL-AVES」とゲームで実践した描画最適化事例_20260723.pdf|12013907
1MW1xyfZMHH94TSffUtr7VZU55fmqTfgK|CEDEC2026_Mori_Bike_提出用_前半.pptx|93338247
1Qwi3KM9tMrS5l6UTV2hxq-2bdKZ_I65D|CEDEC2026_Mori_Bullet_提出用_後半.pptx|100117040
1Y-R-DwBYPMKwS9C820yJ70hj8_VaX6N0|CEDEC2026_LIVING with LIVLIES を支える技術_アップロード用.pdf|6030213
1V8gITXlLssvbEAZHd-uKJbxI6Fj-b8SV|【坂見耕輔】Pokémon TCG Pocketのバトルを支える強化学習AI技術 - Google スライド.pdf|7620713
1vbtIa3I4mv2L98E6PC6EJ-oK6Uq3IHE5|CEDEC2026_fix_補足付き.pdf|2669709
1gTU7-a3An9wlC3AVzKAhA3RrM9PVfsgn|AIネイティブゲームの面白さはどこで決まるのか.pdf|1050199
1gFN8l2A4BNnbgUU3oKv_oZxaQUMDFXLo|CEDEC2026_HEXADRIVE_Ritaro_WarterColorToon.pdf|24617574
14H8ECh-O866I5cARXLfWZfikDimyAS1F|CEDEC2026_ムービーカットシーンデザイナーの集い～正解のない制作現場での戦い方を共に考える～完成版.pptx|33680463
16YCdrP1NAUyg_EWqol3deC41VaHkhsop|大量のデータから「いい感じに」抽選する時系列バケット式抽選法.pdf|3165787
1EI-NZzaPy1LNZIMUgZFYCi3MIHWJd7nV|CEDEC2026_game_engine.pptx|80816006
1WVkQmKsAjFjz7uvpBC3t8DOK4cMSQEIZ|『モンスターハンターストーリーズ３』 共に闘うキャラの個性：RPGバトルAIにおける機械学習と従来手法の融合.pdf|6658701
1oHnzMyLgRXhQd69bWqOyVbFL-2T9QaSQ|CEDEC2026-yaegashi-20260724b.pdf|5771867
144DJBRmrXRklb0etsYoKPKljSyN6BPPo|CEDEC2026_day1_LT_MIXI永沼.pdf|314100
1ivLkFzmx9FJ4RJdUDnuVOwy5F6f-HLKD|【EIZO】モニター色管理による制作環境の効率化_ColorEdge初のOLEDモデル登場！_CEDEC2026.pdf|3469310
1dPb3E3lj8-IIYNNQlMM_K6RRy_Ryz_xo|『プラグマタ』における髪・表情表現の開発事例.pdf|13644682
1awwUC_Nd2jP9ZgDmoFcJ1_7uWIHmxz7k|脱Jenkins、 インターン生が挑んだCIツールGitHub Actions移行.pdf|2084656
1EjDPNwlzQTuIx6GwEIabRH5q3z77AtGc|CEDEC2026_BuildSystemInTheAutonomousAgentEra.pptx|22401014
1i1FK7Ig1EzsaNEIl1vlLyiTF-k33dC_t|Expanding to Diverse Battlefields-Marvel Rivals Architecture Built to Support Mass Monster Assault.pdf|12726024
1Exs8DZWIN3wlGiGtCK3TtU0CDCo2UrW8|CEDEC2026_『モンスターハンターストーリーズ3』 におけるアニメ調レンダリングを徹底解剖！.pptx|855086301
1uIWchYADc5p09gCRYiGKgcMyV64T3_it|CEDEC2026_Agent_last_mile_JP_Final_260724.pdf|3211050
1Gc_Mw-S-UPiEqmOVL5KgU7plnGVfYFpK|【当日用】260723_CEDEC2026_レベル職人に依存しない！ ギミックを活かしたパズルゲームのレベル自動生成.pdf|16243328
17-yrGrVPJOjvxko_4l1rP3qxOM5KLPRg|20年続く社内勉強会 ALMの運用哲学.pdf|2779736
1orsyVBEVxIxgSGwnscSMjXTFNjakatNO|ミアレシティがメガシンカ⁉ 『Pokémon LEGENDS Z-A』の描画技術.pdf|10048148
1CwsHvlKO86aDHQh2QqZEGIf1jdH3uyt6|「集める」のではなく、データが「勝手に集まる」世界へ。定点観測から始まる「令和」のパフォーマンス改善ライフ_CEDiL用.pdf|2563078
1ydyK0Uy7ZLLm8be6638JbIflCoeUZt-6|CEDEC2026_SiliconStudio_配布用（YouTube埋め込み）.pptx|28018635
1Rb5W0y2ugXeDr1Kw4MpN3lybaxz0TXYr|CEDEC2026.pptx|25104128
1dsJvLZ2s9nNg5tkC6XUqxcG_6_Nerxju|CEDEC2026Chinen.pdf|4574579
16wnioqm_60l4h2QwXe0luS11tapMct_p|『モンスターハンターストーリーズ3』LLM×VLMで拡張する自動プレイエージェントの構築と運用.pdf|26790034
12XC7oTvPkVmWpykGZI_Hn-EZZFvcOIBf|CEDEC2026_100名規模のVTuberコラボ配信を実現するために刷新した配信システムについて.pdf|3575788
1B-ZjqYDk7U7m1zkpTTpYTes01SnEiA0w|『モンスターハンターストーリーズ３』QAQCを変革する自律型マルチAIエージェント ～課題予測から修正提案までを完結させる「先回り」のデバッグ手法～.pdf|41954991"""
OV={int(k):v for k,v in json.loads(r"""{"8":{"title":"When AAA Fits in Your Hand — Efficient High Quality GI, AO and DOF on Mobile","topic":"Mobile RTXGI / GTAO / Diaphragm DOF optimization","engine":"Unreal Engine 5 Mobile Renderer","facts":["UE5 Mobile Renderer上でPluginベース・最小Engine改変の構成を採用。","RTXGI、GTAO、Diaphragm Depth of FieldをiPhone 14 Pro級へ最適化する。"]},"11":{"title":"NINJA GAIDEN 4 — 120fps達成の道","topic":"120 FPS production optimization","engine":"PlatinumGames custom engine / DirectX 12"},"13":{"title":"「壊れないテスト」から「10分で作り直せるテスト」へ — LLM×ノーコードの自動テスト手法","topic":"LLM-assisted no-code E2E testing","engine":"Gorilla Test Runner / Android","facts":["Android端末の操作記録をLLMがScenario Moduleへ整理するGorilla Test Runnerを扱う。","壊れないTestより、壊れても約10分で作り直せる運用を狙う。"]},"18":{"title":"ラクしたいので作ってみた — サウンド内製波形ファイル管理ツール育成日記","topic":"Wwise / WAAPI / Python audio tooling","engine":"Wwise / WAAPI / Python","facts":["WAAPIとPythonによる小型Tool群と、波形管理基盤GST SoundFilerを扱う。"]},"19":{"title":"球面調和関数の新展開 — 回転・積分・勾配計算の最新技術","topic":"Spherical Harmonics / Zonal Harmonics","engine":"General rendering math","facts":["SH/ZHを基礎に回転・積分・勾配・Solid SHまで扱う。"]},"20":{"title":"「作ること」と「価値を生むこと」はなぜズレるのか — アウトプットと価値の断絶を乗り越える","topic":"Product value / outcome vs output","engine":"General","facts":["Graphics Readability資料ではなく、OutputとUser Valueの断絶を実験・会話・KPIで橋渡しするProduct Management講演。"]},"21":{"title":"Developing with Unity AI — Practical Use Cases","topic":"Unity AI practical use cases","engine":"Unity","facts":["Mirror Mage、Dungeon Match Heroes、Drift Mayhem、Mesh Slicer等のProject名とShader Function Reflection API、glTFast、Testabilityを確認。"]},"23":{"title":"ゲームオーディオ実装の現在と未来 — サウンドミドルウェアは何を支え、どこへ向かうのか","topic":"Game audio / engine vs middleware","engine":"Game audio middleware","facts":["Engine標準AudioとMiddlewareの役割分担、AI支援、手作業が残る領域を扱うPanel Discussion。"]},"25":{"title":"CODE VEIN II — バイクのリアルな物理表現と手触り設計","topic":"UE5 Chaos Vehicle / motorcycle physics","engine":"Unreal Engine 5 / Chaos Vehicle","facts":["Chaos Vehicleを基盤に、物理安定性とGame的な手触りを両立する。"]},"26":{"title":"CODE VEIN II — テーブル＋モジュール＋ランチャー方式のバレットシステム","topic":"Data-driven bullet system","engine":"CODE VEIN II","facts":["Table管理・Module方式・Launcher機能を組み合わせ、安定性とGame Designerの自由度を両立する。"]},"29":{"title":"UIの実装に強くなる！ゲームでUIを動かすための知識と考え方","topic":"Game UI implementation literacy","engine":"General game UI","facts":["UI制作を設計・Visual Design・実装の3工程として整理し、UIを動くSoftwareとして捉える。"]},"34":{"title":"内製ゲームエンジンのスマートフォンデバイスへの対応 — ハイエンド向けレンダリングをモバイルで実現する技術","topic":"C++ engine porting / iOS / Metal","engine":"Square Enix in-house engine / Metal","facts":["iOS/macOS移植、Game Porting Toolkit、Metal、CMake、Clang、GPU Debugを扱う。"]},"36":{"title":"TB級アセット時代の開発基盤再構成 — COW・CAS・コンテナ技術で実現するAIワークフロー","topic":"VHDX / COW / CAS workspace distribution","engine":"Windows / Azure / Perforce","facts":["数TB・数百万FileのWorkspaceをVHDX Snapshot化し、ReFS COWとCASで差分配布する。","AI Agent向けWorkspace View / OS Sandboxも扱う。"]},"37":{"title":"『モンスターストライク』の運営に伴走する — データ民主化への3つのアプローチ","topic":"Data democratization / BI / AI bot","engine":"Monster Strike / BI","facts":["声を聴く・最初の一歩を後押し・自走を支える、の3軸でData Democratizationを進める。"]},"44":{"title":"AI Agent導入のラストマイル — Agentはなぜ本番で止まるのか","topic":"Enterprise AI agents / Knowledge / Skill / Data","engine":"ThinkingAI Agentic Engine","facts":["Knowledge Base・Skill・User Dataの三本柱とHuman approvalを含むAgent Team運用を扱う。"]},"49":{"title":"高品質な表現をもっと現実的に — Enlighten & Bone Dynamics 最新技術と導入事例","topic":"Enlighten GI / Bone Dynamics","engine":"Enlighten / Unreal Engine","facts":["Enlighten 4のProbe中心Workflow、World Partition/Nanite対応、導入事例を扱う。"]},"50":{"title":"GS2-Studio — 運営型ゲームの開発を再構成するモデル・コード・UI生成","topic":"Backend orchestration / Unity code generation","engine":"GS2-Studio / Unity","facts":["Microserviceの組み合わせをPackage化し、Client Model、Unity C# Code、UI Component生成へ接続する。"]},"51":{"title":"「カミとミコ」開発におけるCMSとFigma活用 — エンジニアなしでゲーム内容を更新する","topic":"Headless CMS / Figma / React workflow","engine":"React / microCMS / Figma","facts":["microCMSでScenarioやAssetを非Engineerが更新し、Figma Pluginから座標・画像をCMSへ送る。"]}}""").items()}

def rj(p): return json.loads(p.read_text(encoding="utf-8"))
def wj(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def clean_title(name):
    stem=Path(name).stem
    stem=re.sub(r"^(?:【[^】]+】)?(?:CEDEC\s*2026|CEDEC2026)[_\-\s]*","",stem,flags=re.I)
    return stem.replace("_"," ").strip()
def recs():
    out=[]
    for i,line in enumerate(RAW.splitlines(),1):
        did,name,size=line.split("|",2); o=OV.get(i,{})
        title=o.get("title",clean_title(name))
        out.append({"i":i,"driveId":did,"original":name,"sizeBytes":int(size),"title":title,"topic":o.get("topic",title),"engine":o.get("engine","General"),"facts":o.get("facts",[]),"sourceFormat":"PPTX" if name.lower().endswith(".pptx") else "PDF"})
    return out
def slug(row):
    base=re.sub(r"[^A-Za-z0-9]+","_",row["topic"]).strip("_")[:55].rstrip("_") or "Intake"
    return f'CEDEC2026_{row["i"]:03d}_{base}.md'
def note(row):
    facts=row["facts"] or [f'原資料タイトルから主題は **{row["topic"]}** と確認できる。','未確認の実装詳細・数値・結論は補完しない。']
    bullets="\n".join("- "+x for x in facts)
    return f"""<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026
level: reference / intake
engine: {row["engine"]}
source_format: {row["sourceFormat"]}
source_scope: partial
coverage_status: partial
language: ja
original: {row["original"]}
drive_id: {row["driveId"]}
registered_at: {TODAY}
-->

# {row["title"]}

## この資料で分かること

CEDEC 2026で共有された **{row["title"]}** をMyResourceCenterへ取り込むためのKnowledge Note。
初回登録ではDrive原本メタデータ、資料タイトル、取得できたSource Textだけを根拠に、検索・分類・後続のProgressive Synthesisへ接続できる状態を作る。

### 現時点でSourceから確認できていること

{bullets}

## 技術分類

| 項目 | 値 |
|---|---|
| Topic | {row["topic"]} |
| Engine / Context | {row["engine"]} |
| Source Format | {row["sourceFormat"]} |
| Event | CEDEC 2026 |

## 原資料

- Original: `{row["original"]}`
- Google Drive ID: `{row["driveId"]}`
- Source size: {row["sizeBytes"]} bytes
- Registered: {TODAY}

## 次の解析で優先すること

1. 全ページ / 全SlideをUnit化してSource Factを抽出する。
2. Architecture・Algorithm・Performance・Constraint・Failure CaseをEvidenceへ分離する。
3. FigureがProse/Tableより有効な箇所だけRepresentation Decisionを行う。
4. Source Coverage完了後に`coverage_status: complete`へ昇格する。

## 情報境界

このNoteは **Partial Intake**。原資料の存在と主題をLibraryへ正式登録することを優先しており、全ページの網羅的な再構成はまだ完了していない。
Source Textで確認していないParameter、Threshold、Performance値、因果関係、採否理由、実装手順を推測で追加していない。
"""
def image_paths(note_rel):
    p=ROOT/note_rel; refs=re.findall(r"!\[[^\]]*\]\(([^)]+)\)",p.read_text(encoding="utf-8"))
    return [((p.parent/ref).resolve().relative_to(ROOT.resolve()).as_posix()) for ref in refs]
def main():
    rows=recs(); docs_p=CAT/"documents.json"; orig_p=CAT/"originals.json"; man_p=CAT/"resources.json"; shard_p=CAT/"resources-05.json"; meta_p=CAT/"meta.json"
    docs=rj(docs_p); orig=rj(orig_p); man=rj(man_p); shard=rj(shard_p); meta=rj(meta_p)
    doc_orig={x.get("original") for x in docs}; orig_ids={x.get("driveId") for x in orig}; ids=set(); urls=set()
    for s in man["shards"]:
        for x in rj(CAT/s): ids.add(x.get("id")); urls.add(x.get("url"))
    added={"notes":0,"docs":0,"originals":0,"resources":0}
    for row in rows:
        if row["driveId"]==NINJA_ID:
            rel=NINJA_NOTE
            if not (ROOT/rel).is_file(): raise RuntimeError("NINJA full note missing")
            tags=["PerformanceOptimization","120FPS","GPUOptimization","CPUOptimization","JobSystem","Profiling","ContentOptimization"]; level="production / optimization"; engine="PlatinumGames custom engine / DirectX 12"
        else:
            rel="sources/markdown/"+slug(row); p=ROOT/rel
            if not p.exists(): p.write_text(note(row),encoding="utf-8"); added["notes"]+=1
            tags=["CEDEC2026"]; level="reference / intake"; engine=row["engine"]
        if row["original"] not in doc_orig:
            imgs=image_paths(rel)
            docs.append({"file":Path(rel).name,"path":rel,"title":row["title"],"original":row["original"],"sourceFormat":row["sourceFormat"],"level":level,"engine":engine,"tags":tags,"imageCount":len(imgs),"images":imgs,"localizedImageCount":sum(x.endswith("_ja.svg") for x in imgs),"sourceImages":[],"sourceImageCount":0})
            doc_orig.add(row["original"]); added["docs"]+=1
        if row["driveId"] not in orig_ids:
            orig.append({"kind":row["sourceFormat"].lower(),"file":row["original"],"driveId":row["driveId"],"sizeBytes":row["sizeBytes"],"url":f'https://drive.google.com/file/d/{row["driveId"]}/view'})
            orig_ids.add(row["driveId"]); added["originals"]+=1
        rid=f'RES-20260812-{row["i"]:03d}'; url=f'https://drive.google.com/file/d/{row["driveId"]}/view'
        if rid in ids: raise RuntimeError("Resource ID collision: "+rid)
        if url not in urls:
            shard.append({"id":rid,"title":row["title"],"url":url,"kind":"drive","topic":row["topic"],"reviewState":"Reviewed" if row["driveId"]==NINJA_ID else "NeedsReview","useState":"Reference","tags":["CEDEC2026"]})
            ids.add(rid); urls.add(url); added["resources"]+=1
    wj(docs_p,docs); wj(orig_p,orig); wj(shard_p,shard)
    total=sum(len(rj(CAT/s)) for s in man["shards"]); man["count"]=total; wj(man_p,man)
    disp={x for d in docs for x in d.get("images",[])}; src={x for d in docs for x in d.get("sourceImages",[])}; loc={x for x in disp if x.endswith("_ja.svg")}
    meta.update({"generatedAt":TODAY,"resourceCount":total,"documentCount":len(docs),"originalCount":len(orig),"imageCount":len(disp),"localizedImageCount":len(loc),"sourceImageCount":len(src),"imageAssetCount":len(disp|src)}); wj(meta_p,meta)
    rep=ROOT/"reports"; rep.mkdir(exist_ok=True)
    lines=["# CEDEC 2026 Drive Intake Registration — 2026-08-12","",f"- Intake files: {len(rows)}",f"- New partial Knowledge Notes: {added['notes']}",f"- Catalog Documents added: {added['docs']}",f"- Originals added: {added['originals']}",f"- Resources added: {added['resources']}","- NINJA GAIDEN 4は既存Full V2 Noteを再利用。","","> 53件はPartial Intake。未確認の実装詳細を推測せず、後続Progressive Synthesis対象として登録。",""]
    (rep/"cedec2026-drive-intake-2026-08-12.md").write_text("\n".join(lines),encoding="utf-8")
    wf=ROOT/".github/workflows/_register-cedec2026-drive-batch.yml"
    if wf.exists(): wf.unlink()
    Path(__file__).unlink()
    print(json.dumps({"records":len(rows),**added,"resourceCount":total,"documentCount":len(docs),"originalCount":len(orig),"imageCount":len(disp)},ensure_ascii=False))
if __name__=="__main__": main()

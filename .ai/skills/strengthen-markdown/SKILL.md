# strengthen-markdown

## Purpose
単純な文字起こし/翻訳を、検索・再利用しやすいKnowledge資料へ強化する。原資料の内容は削らない。

## Add to the beginning
- tags
- level
- engine / target context（原資料側の対象。Unityへの適用解釈ではない）
- source_format
- この資料で分かること
- 実装・設計へ持ち帰れる一般的ポイント
- 読むときの注意点
- 検索キーワード

## Body rules
- 原資料の章構成・性能値・コード・失敗案を保持する。
- 数値はGPU、resolution、quality、scene条件とセットで残す。
- 採用案だけでなく捨てた案と理由を残す。
- Sourceから直接言えないことは「解釈」「推測」「再構成」と明示する。
- Unity固有のAPI移植案はMyResourceCenterでは深掘りしない。必要ならUnity-Knowledge-Productsへ派生させる。

## Figure policy
- GitHub Markdown上で直接理解できることを優先する。
- まず「文章・表より図の方が速く正確に理解できるか」を判定する。Noなら装飾目的の図を増やさない。
- 英語ラベル中心の技術図、余白が大きいスライド図、複数要素の関係を説明する図は、原資料の内容を保持した日本語SVGへ再構成する。
- **再構成SVGを作る場合は `.ai/skills/knowledge-figure-design/SKILL.md` を適用する。** 27 Diagram Typeから主題に合うTypeを選び、Diagram Model → Layout → SVG → Visual QAの順で作る。
- 日本語SVGは原則1600×900を基準とし、余白を抑え、`knowledge-figure-design/references/style-guide.md` の黒基調Figure Styleへ揃える。
- Architecture / Flow / Sequence / State / ER / Timeline / Swimlane / Chart等を何でも同じ箱と矢印へ潰さず、Type固有のvisual grammarを使う。
- 1枚1メッセージを基本とし、複雑すぎる場合はOverview + Detailへ分割する。
- focal elementは原則1〜2個。色を重要度の代用として乱用しない。
- Connectorは原則orthogonal routingとし、node貫通・線重複・label衝突を避ける。
- API名、Algorithm名、Shader/HLSL識別子、GPU用語など検索性が重要なtechnical identifierは英語を維持してよい。
- 原資料で確認できない数値、関係、性能差を図へ追加しない。
- 再構成図のcaptionには「原資料の技術内容を基に日本語で再構成」と明記する。
- 元の抽出WebP/PNGや既存再構成画像はsource provenance確認用として保持し、削除しない。
- Screenshot、visual comparison、写真など、翻訳より原像保持が重要なfigureは無理にSVG化せず、日本語captionで補足してよい。
- `catalog/documents.json` の `images` はMarkdownで実際に表示する図、`sourceImages` は元図を指す。
- Markdownの画像参照とCatalogの `images` は一致させる。
- SVG採用前に `knowledge-figure-design/references/figure-review.md` を実施する。

## Add to the end
- Knowledge Notes / 検証チェック
- 採用理由 / 捨てた案 / 性能条件 / 制約 / 再現方法を確認するchecklist

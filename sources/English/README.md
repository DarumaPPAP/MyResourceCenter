# English Presentation Registry

このフォルダにはEnglish Originalから生成・Deployする**日本語HTML PresentationのDeployment Record**を置きます。元資料本体は `../Original/` が正本です。

## Current index

- Registry: `index.json`
- Classified: **21 documents**
  - PDF: 8
  - PPTX: 13
- Storage: Git LFS

```text
sources/Original/PDF|pptx/<english-original>
        ↓
Source-faithful Japanese rebuild
        ↓
knowledge-figure-design when needed
        ↓
MyResourceCenter-Portal/documents/English/<slug>/index.html
        ↓
sources/English/<deployment-record>
```

## Rebuild requirements

- Original全Page / Slideを確認
- Relevant Speaker Notes / Appendix / Figure / Table / Codeを確認
- 日本語Source-faithful contentを作成
- generated / reconstructed visualは `knowledge-figure-design` を必須適用
- Figure Review / Overflow / Readability QAを実施
- Static HTMLとしてPortalへDeploy
- OriginalへのlinkをHTML内に常設

`index.json` はLanguage RoutingのRegistryであり、AIのEvidenceではありません。AIが登録資料を根拠に作業するときは必ずOriginalへ戻ります。

ファイル名だけでは主言語を断定できない資料は `sources/Original/unclassified.json` に残します。

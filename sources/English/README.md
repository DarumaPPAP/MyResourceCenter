# English Presentation Registry

このフォルダにはEnglish Originalから生成・Deployした**日本語HTML PresentationのDeployment Record**を置きます。

元資料本体は置きません。Originalは常に `../Original/` が正本です。

## Purpose

英語資料は日本語で読めるHuman Presentationへ再構築し、PortalへDeployする。

```text
sources/Original/<english-original>
        ↓
Source-faithful Japanese rebuild
        ↓
knowledge-figure-design when needed
        ↓
MyResourceCenter-Portal/documents/English/<slug>/index.html
        ↓
sources/English/<deployment-record>
```

## Record minimum

推奨:

```json
{
  "documentId": "DOC-...",
  "sourceLanguage": "en",
  "originalPath": "sources/Original/example.pptx",
  "presentationMode": "translated-html",
  "portalPath": "documents/English/example/index.html",
  "portalUrl": "https://...",
  "deployStatus": "deployed",
  "sourceHash": "...",
  "generatedFrom": "original"
}
```

## English rebuild requirements

- Original全Page / Slideを確認
- Relevant Speaker Notes / Appendix / Figure / Table / Codeを確認
- 日本語Source-faithful contentを作成
- generated / reconstructed visualは `knowledge-figure-design` を必須適用
- Figure Review / Overflow / Readability QAを実施
- Static HTMLとしてPortalへDeploy
- OriginalへのlinkをHTML内に常設

## Do not place here

- PDF / PPTX等の元資料本体
- AI Source of Truthとして扱う本文

HTML本体はPortal repositoryに置き、このフォルダはDeploy先とOriginalを結ぶRegistryとして使います。

AIが登録資料を根拠に作業するときはPortal HTMLではなく `originalPath` のOriginalを直接参照します。

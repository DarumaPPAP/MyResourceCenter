# English Presentation Registry

このフォルダはEnglish Originalから生成・Deployする日本語HTML PresentationのRouting / Deployment stateを管理します。Original binaryの正本はGoogle Drive `/Sources` です。

```text
Google Drive English Original
        ↓ Source-faithful rebuild
sources/evidence/<DOC-ID>/ + generated/figures/
        ↓
MyResourceCenter-Portal/documents/English/<slug>/index.html
        ↓
sources/English/ registry
```

Original全Page/Slide、Relevant Notes/Figure/Table/Codeを確認し、QA・Deploy・read-back後だけ `DONE_JAPANESE_PRESENTATION` とします。RepositoryへOriginal binaryや全文Markdown copyを保存しません。

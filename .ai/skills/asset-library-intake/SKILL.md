---
name: asset-library-intake
description: Google Drive KnowledgeLibrary/Assets へ再利用・解析対象Artifactを安全に取り込み、主用途で分類し、必要時のみ解析する。
---

# asset-library-intake

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` と `.ai/skills/source-safety/SKILL.md` を適用する。

## Canonical artifact layer

実物Artifactの正本は Google Drive `KnowledgeLibrary/Assets`。Repositoryの `Asset/` は、ライセンス・所有権・AI利用条件を確認したうえで明示的に作る **任意の解析Snapshot** であり、Drive Artifactを自動Mirrorしない。

Storage topologyは `catalog/knowledge-library.json` を正本とする。

## Intake

1. 新規Artifactは `KnowledgeLibrary/Assets/00_Inbox` で受ける。
2. 内容・形式・主用途を確認して1つのPrimary placementを決める。
3. 元Archive/Native形式を維持する。分類のためにArtifact内部を恒久的に組み替えない。
4. 同じArtifactを複数Categoryへ複製しない。複数属性はCatalog/metadata/tagで表現する。
5. 深い解析はユーザー要求時だけ行い、AI Access Policyを先に確認する。
6. 商用Asset、Asset Store、第三者配布物を自動でGitへCopyしない。
7. PortalへArtifact本文・Drive ID・内部Pathを公開しない。

## UnityPackages

`KnowledgeLibrary/Assets/Unity/UnityPackages` は次を基準とする。

```text
UnityPackages/
├─ 00_Inbox/
├─ Tools/
├─ Shaders/
│  ├─ Lighting/
│  ├─ Effects/
│  ├─ PostProcess/
│  ├─ Environment/
│  └─ VFX/
└─ Other/
```

基本単位は:

```text
PrimaryCategory/
└─ PackageTitle/
   └─ native data (.unitypackage / README / PDF / ZIP ...)
```

`Shader` と `Tool` の両方に該当しても二重配置しない。主用途をPrimary placementにし、補助属性をmetadataへ残す。

## Analysis boundary

- `.unitypackage` / ZIPは必要時に一時展開して解析できる。
- Original Archiveは変更しない。
- 解析結果はSource全文のコピーではなく、構造・依存・互換性・リスク・適応案として扱う。
- Repository `Asset/` Snapshotを作る場合は `analysisPolicy.aiAccess` / license / provenanceを明示する。
- `unknown` は安全側に倒し、解析許可へ自動昇格しない。

## Acceptance

- Drive Artifactが1つのPrimary placementに存在する。
- Original Archive/Native形式が保持される。
- Git Snapshotは明示的・許可済みの場合だけ作られる。
- AssetsはPortal public projectionへ入らない。

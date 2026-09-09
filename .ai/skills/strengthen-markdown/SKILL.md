---
name: strengthen-markdown
description: English Originalから日本語Source-faithful contentを構築する互換Skill。Markdownは一時表現に限定しRepositoryへ永続保存しない。
---

# strengthen-markdown

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

このSkill名は既存workflow互換のため維持するが、**MarkdownをRepositoryへ永続保存しない。**

## Purpose

Canonical Google Drive English Originalを直接読み、日本語Source-faithful content modelをBuildする。Markdown形式が便利な場合はtemporary workspace内だけで使用する。

```text
Google Drive Original
  ↓
Temporary Japanese content / Markdown
  ├─ source coverage → sources/evidence/
  ├─ figures → generated/figures/
  └─ final → Portal HTML
  ↓
Temporary text is discarded
```

Unique semantic content、Source order、Definition、Code、Equation、数値条件、Failure、Caveat、Relevant Notes/Figureを保持する。

Original取得不能時は `BLOCKED_ORIGINAL_UNREADABLE`。既存Derived ArtifactだけからBuildを完了しない。

このSkill完了だけで `DONE_JAPANESE_PRESENTATION` にしない。

---
name: register-repository
description: Use when registering a public GitHub source code repository as an implementation reference in MyResourceCenter.
---

# register-repository

Apply `.ai/skills/resource-center-governance/SKILL.md` and its `references/knowledge-brain-contract.md` first. A Repository is an implementation Reference, not a Website subtype or a GitHub storage location. Confirm that the code itself is useful for implementation investigation, learning or comparison.

Use the shared CLI; inspect its current arguments:

```bash
python tools/register_knowledge_resource.py repository --help
python tools/register_knowledge_resource.py repository https://github.com/owner/name --metadata /tmp/repository-metadata.json
```

Metadata contains a human-provided `title`, canonical `tags`, and optional technical `topics` and `registeredAt`. Do not create tags, require Website publisher/authors/category/contentType, or store GitHub stars, language, owner or other live facts. Root URL only: nested file/tree/issue/PR URLs are rejected. Trailing slash and `.git` normalize to HTTPS root. Duplicates are checked case-insensitively across Resources.

Verify public availability through the connected GitHub API when possible. If Source access is unavailable, preserve `Inbox`, `Unverified`, `Unknown` and `PENDING_SOURCE_VERIFICATION`; never claim the Source was read, supply a fabricated summary, or label the registration source-verified. The CLI intentionally does not accept unverified summaries. `--public` is an explicit public metadata decision, not a claim that code or README inspection is complete.

The shared transaction owns lock, identity, taxonomy, duplicate checks, rollback, Collection evaluation, Relation candidates, compact retrieval and public projection. Do not duplicate these in this skill. Never clone/mirror the repository, README or source tree.

```bash
python tools/build_public_projection.py --output /tmp/public-catalog
python tools/validate_safe_pipeline.py
python tools/validate_skill_contracts.py
```

Only validated public output can be synced to Portal. `repositories.json` is a derived public shape; `catalog/resources.json` plus shards remains the canonical registry. Preserve RES IDs and canonical Collection/Relation references during an explicitly selected Website migration.

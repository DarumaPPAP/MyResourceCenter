# Repository Resources Implementation Plan

> For agentic workers: execute inline using superpowers:executing-plans.

**Goal:** Register, retrieve and publish implementation repositories across MRC and Portal.
**Architecture:** Third resource kind in the shared pipeline; separate derived public shape; static Portal frontend.
**Tech Stack:** Python, JSON, plain JavaScript/HTML/CSS.
**Spec:** ../specs/2026-10-08-repository-resources.md and the complete user-supplied goal.

## Global Constraints
Keep canonical resources shards, RES identities, collection/relation ownership and allowlist publication. No new taxonomy, source mirrors, framework or GitHub live dashboard.

## Review Focus
URL parsing and case duplicates; rollback of staged writes; summary provenance and private leakage; membership and relation preservation; keyboard/mobile/filter history behavior.

### Task 1: MRC contract and intake
- [x] Add repository tests for URL, identity, registration, compact and public isolation; run RED.
- [x] Add repository_resource.py normalization/row validation, schema kind, registration subcommand, compact source pointer and repositories public allowlist.
- [x] Run new tests and existing registration/projection suites GREEN.

### Task 2: Migration and rebuild
- [x] Test selected migration preserves IDs and graph, removes Website fields and is idempotent.
- [x] Implement explicit candidate migration through transaction; rebuild facets, brain and snapshot; run MRC validators.

### Task 3: Portal
- [x] Add JS tests for URL safety, search/filter, routing, card/detail graph and query state.
- [x] Sync validated public output; implement repositories.html/repository.html and assets/repositories.js/css; update catalog helper, nav and Home search.
- [x] Extend Portal validation and browser smoke; run existing frontend regression.

### Task 4: Documentation and final review
- [x] Update governance, registration skill, catalog/brain and Portal docs plus CI commands.
- [x] Run all workflow validations; inspect both diffs; commit and open separately identified PRs with dependency/lineage.

## Execution evidence

MRC: all 21 test files pass, including 14 repository contract/intake/migration tests. Workflow validators pass, including temporary generated Evidence/Search indexes. Brain outputs are byte-stable across rebuilds; migration reruns return no changes. Portal: public boundary/viewer/trend validators and all JS suites pass; Chromium smoke validates 390/768/1280 widths, canonical graph routing, Home repository search and 45-row fixture pagination/history. Independent review identified asymmetric Website duplicate protection and URL parser normalization; both regressions were reproduced and fixed. Empty query/fragment delimiters are also rejected. No production seed additions; public CAS/FSR2 availability verified through GitHub API. Remaining publication step: separate PRs, with Portal projection lineage set to MRC feature commit; merge/deploy remain review actions.

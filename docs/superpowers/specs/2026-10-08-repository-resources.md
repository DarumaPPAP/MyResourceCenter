# Repository Knowledge Resources

Implement the user-supplied repository resource specification against main ee227ad (MRC) and 41265da (Portal), verified through GitHub on 2026-10-08.

`repository` is a third semantic kind for implementation references, stored only in catalog/resources.json shards. Reuse RES identity, registration transactions, collection evaluation, relation candidates, compact retrieval, and the publication firewall. Accept credential-free GitHub root URLs only; normalize HTTP, trailing slash and .git to HTTPS root, reject nested paths, ports, fragments, queries and encoded components. Duplicate keys are case insensitive. Offline intake stays Inbox / Unverified / Unknown, with no fabricated summary or public-status assertion.

Generate repositories.json solely as a filtered, allowlisted public projection of resources. Never broaden Document summary publication. Migrate only explicitly selected FidelityFX CAS / FSR2 implementation references, preserving IDs, memberships and relations; remove Website-only metadata and rebuild derived outputs.

Portal uses this projection for neutral one-column repository cards and details, search/tag/reset/pagination and URL filter state. Derive owner/name from validated URL; primary card link opens GitHub, separate detail link routes internally. Preserve keyboard accessibility, themes and responsive nav. Collections and related resources show only canonical graph edges. Add repository navigation and global search routing without a framework, source mirror or volatile GitHub facts.

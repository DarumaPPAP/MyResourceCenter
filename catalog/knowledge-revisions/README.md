# Knowledge Index Revisions

This directory stores validated, publishable revision metadata. The lexical/search payload is rebuilt from `sources/evidence/`; it is not the canonical source and can be regenerated.

`tools/publish_knowledge_revision.py` validates Evidence, Search Index, provenance, and the retrieval evaluation before atomically updating `catalog/knowledge-index-state.json`. A failed validation does not change the Current pointer. Previous revision records remain available for rollback planning by the separately authorized operations workflow.

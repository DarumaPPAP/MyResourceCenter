from datetime import date
import sys
import unittest
import json
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_catalog_schema as validator
from validate_catalog_schema import iso_date, requires_registration_metadata


class RegistrationMetadataCutoverTests(unittest.TestCase):
    def test_schema_requires_existing_content_type_and_category_separately(self):
        root=Path(__file__).resolve().parents[1]
        schema=json.loads((root/'catalog/schema-v1.2.json').read_text())
        self.assertIn('category',schema['website']['required'])
        self.assertIn('category',schema['website']['registrationRequired'])
        self.assertIn('contentType',schema['website']['registrationRequired'])
        self.assertIn('contentType',schema['website']['optional'])
        self.assertNotIn('contentType',schema['website']['required'])

    def test_iso_date_preserves_valid_calendar_dates(self):
        self.assertEqual(iso_date("2024-02-29"), date(2024, 2, 29))
        self.assertIsNone(iso_date("2026-02-30"))

    def test_new_intake_id_cannot_backdate_around_required_metadata(self):
        self.assertTrue(requires_registration_metadata("RES-WEB-ABC123", date(2020, 1, 1), date(2026, 10, 1)))
        self.assertTrue(requires_registration_metadata("RES-WEB-ABC123", None, date(2026, 10, 1)))

    def test_post_cutover_catalog_rows_require_editorial_metadata(self):
        self.assertTrue(requires_registration_metadata("RES-20261001-001", date(2026, 10, 1), date(2026, 10, 1)))

    def test_legacy_rows_before_cutover_remain_in_inventory(self):
        self.assertFalse(requires_registration_metadata("RES-20260930-001", date(2026, 9, 30), date(2026, 10, 1)))

    def test_catalog_validator_requires_content_type_after_cutover(self):
        schema={
            "schemaVersion":"1.2.0",
            "resourceKinds":["website","document"],
            "website":{"required":["id","title","url","canonicalUrl","kind","reviewState","useState","confidence","freshness","category","tags"],
                       "registrationRequired":["publisher","authors","publishedAt","contentType","category"]},
            "enums":{"category":["Tech","Idea"],"reviewState":["Inbox","Triaged","Reviewed","NeedsReview","Archived"],
                     "useState":["Reference","ToTry"],"confidence":["Unverified","Low","Medium","High"],
                     "freshness":["Unknown","Stale","Current"]},
            "migrationPolicy":{"websiteRegistrationMetadataRequiredFrom":"2026-10-01","legacyWebsiteMetadataMaxId":"RES-20260930-999"}
        }
        website={"id":"RES-WEB-ABC123","title":"Article","url":"https://example.com/article","canonicalUrl":"https://example.com/article",
                 "kind":"website","reviewState":"Triaged","useState":"Reference","confidence":"Unverified","freshness":"Unknown",
                 "category":"Tech","tags":[],"registeredAt":"2026-10-03","publisher":"Example","authors":["A. Author"],"publishedAt":"2026-10-02"}
        resource={"id":website["id"],"kind":"website",**{key:website.get(key) for key in ("url","canonicalUrl","reviewState","useState","confidence","freshness","registeredAt","category","tags")}}
        taxonomy={"categories":{"Tech":{},"Idea":{}}}
        manifests={"websites.json":{"schemaVersion":"1.2.0"},"resources.json":{"schemaVersion":"1.2.0"}}
        rows={"websites.json":[website],"resources.json":[resource]}
        with patch.object(validator,"SCHEMA_PATH",Path("schema.json")), patch.object(validator,"TAXONOMY_PATH",Path("taxonomy.json")), \
             patch.object(validator,"load_json",side_effect=lambda path: schema if path.name=="schema.json" else taxonomy), \
             patch.object(validator,"load_manifest",side_effect=lambda name:(manifests[name],rows[name])):
            errors=validator.validate()
        self.assertTrue(any("new Website registration requires contentType" in error for error in errors),errors)
        self.assertTrue(any("contentType must be a non-empty string" in error for error in errors),errors)

    def test_catalog_validator_rejects_legacy_drive_resource_kind(self):
        schema={
            "schemaVersion":"1.2.0",
            "resourceKinds":["website","document"],
            "website":{"required":["id","title","url","canonicalUrl","kind","reviewState","useState","confidence","freshness","category","tags"],
                       "registrationRequired":[]},
            "enums":{"category":["Tech","Idea"],"reviewState":["Inbox","Triaged","Reviewed","NeedsReview","Archived"],
                     "useState":["Reference","ToTry"],"confidence":["Unverified","Low","Medium","High"],
                     "freshness":["Unknown","Stale","Current"]},
            "migrationPolicy":{"websiteRegistrationMetadataRequiredFrom":"2026-10-01","legacyWebsiteMetadataMaxId":"RES-20260930-999"}
        }
        taxonomy={"categories":{"Tech":{},"Idea":{}}}
        manifests={"websites.json":{"schemaVersion":"1.2.0"},"resources.json":{"schemaVersion":"1.2.0"}}
        rows={"websites.json":[],"resources.json":[{"id":"RES-legacy","kind":"drive"}]}
        with patch.object(validator,"SCHEMA_PATH",Path("schema.json")), patch.object(validator,"TAXONOMY_PATH",Path("taxonomy.json")), \
             patch.object(validator,"load_json",side_effect=lambda path: schema if path.name=="schema.json" else taxonomy), \
             patch.object(validator,"load_manifest",side_effect=lambda name:(manifests[name],rows[name])):
            errors=validator.validate()
        self.assertIn("RES-legacy: invalid resource kind: 'drive'",errors)


if __name__ == "__main__":
    unittest.main()

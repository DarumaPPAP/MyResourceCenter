from datetime import date
import sys
import unittest
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_catalog_schema import iso_date, requires_registration_metadata


class RegistrationMetadataCutoverTests(unittest.TestCase):
    def test_schema_requires_website_category_separately_from_content_type(self):
        root=Path(__file__).resolve().parents[1]
        schema=json.loads((root/'catalog/schema-v1.2.json').read_text())
        self.assertIn('category',schema['website']['required'])
        self.assertIn('category',schema['website']['registrationRequired'])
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


if __name__ == "__main__":
    unittest.main()

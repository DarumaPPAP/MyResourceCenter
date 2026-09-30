import json
import tempfile
import unittest
from pathlib import Path
from register_knowledge_resource import register_website,register_document

class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name); c=self.root/'catalog';c.mkdir()
        for name,value in {'resources.json':{'schemaVersion':'1.1.0','count':0,'shards':['resources-01.json']},'resources-01.json':[],
            'websites.json':{'schemaVersion':'1.1.0','count':0,'shards':['websites-01.json']},'websites-01.json':[],
            'legacy-document-metadata.json':[],
            'meta.json':{'resourceCount':0,'websiteCount':0},'document-identities.json':[],
            'collections.json':[],'relations.json':[],'collection-rules.json':{},'taxonomy.json':{'tags':{}},
            'original-storage.json':{'driveSubfolders':[{'id':'source-pdf'}]}}.items():
            (c/name).write_text(json.dumps(value))

    def test_website_actual_title_evaluation_and_compact_are_one_registration(self):
        result=register_website(self.root,'https://example.com/article',html='<article><h1>Actual headline</h1></article>',metadata={'registeredAt':'2026-09-30','title':'Input'},public=False)
        rows=json.loads((self.root/'catalog/resources-01.json').read_text())
        self.assertEqual(rows[0]['title'],'Actual headline')
        self.assertEqual(result['collectionAssignment'],'unassigned')
        idx=json.loads((self.root/'generated/ai/resource-index.json').read_text())
        self.assertEqual(idx['resources'][0]['title'],'Actual headline')
        self.assertEqual(rows[0]['visibility'],'private')
        self.assertEqual(json.loads((self.root/'build/public-catalog/resources.json').read_text()),[])
        self.assertEqual(json.loads((self.root/'catalog/relations.json').read_text()),[])

    def test_public_website_registration_builds_safe_portal_artifact(self):
        result=register_website(self.root,'https://example.com/public',html='<h1>Public headline</h1>',public=True)
        projection=json.loads((self.root/'build/public-catalog/resources.json').read_text())
        self.assertEqual(projection[0]['id'],result['resourceId'])
        self.assertEqual(projection[0]['title'],'Public headline')
        self.assertNotIn('visibility',projection[0])
        self.assertTrue((self.root/'build/public-catalog/manifest.json').is_file())

    def test_existing_symlink_asset_blocks_registration_before_copy(self):
        assets=self.root/'assets/generated/documents';assets.mkdir(parents=True)
        secret=self.root/'private-original.pdf';secret.write_bytes(b'%PDF private original')
        (assets/'DOC-A.png').symlink_to(secret)
        before=(self.root/'catalog/resources-01.json').read_bytes()
        with self.assertRaises(ValueError):
            register_website(self.root,'https://example.com/new',html='<h1>Actual</h1>')
        self.assertEqual((self.root/'catalog/resources-01.json').read_bytes(),before)
        self.assertTrue((assets/'DOC-A.png').is_symlink())

    def test_duplicate_url_does_not_write(self):
        register_website(self.root,'https://example.com/article',html='<h1>Actual</h1>',metadata={'registeredAt':'2026-09-30'})
        before=(self.root/'catalog/resources-01.json').read_bytes()
        with self.assertRaises(ValueError):register_website(self.root,'https://example.com/article',html='<h1>Other</h1>',metadata={'registeredAt':'2026-09-30'})
        self.assertEqual((self.root/'catalog/resources-01.json').read_bytes(),before)

    def test_inaccessible_page_has_explicit_pending_title_not_reviewed(self):
        result=register_website(self.root,'https://example.com/article',html='',metadata={'title':'Input','registeredAt':'2026-09-30'})
        self.assertIn('PENDING',result['registrationStatus'])
        rows=json.loads((self.root/'catalog/resources-01.json').read_text())
        self.assertEqual(rows[0]['reviewState'],'Inbox')

    def test_missing_original_cannot_register_complete_or_claim_summary(self):
        metadata={'driveId':'drive_A','filename':'Document.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','parentIds':['source-pdf']}
        result=register_document(self.root,metadata,self.root/'missing.pdf')
        self.assertIn('PENDING',result['registrationStatus'])
        ids=json.loads((self.root/'catalog/document-identities.json').read_text())
        self.assertEqual(ids[0]['sourceStatus'],'BLOCKED_ORIGINAL_UNREADABLE')
        self.assertEqual(ids[0]['thumbnail'],None)
        self.assertEqual(result['collectionAssignment'],'unassigned')
        self.assertIsNone(json.loads((self.root/'generated/ai/resource-index.json').read_text())['resources'][0]['derivedSummary'])

    def test_document_registration_records_original_inventory(self):
        metadata={'driveId':'drive_A','filename':'Document.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','parentIds':['source-pdf']}
        register_document(self.root,metadata,self.root/'missing.pdf')
        originals=json.loads((self.root/'catalog/originals.json').read_text())
        self.assertEqual(originals[0]['driveId'],'drive_A')
        self.assertEqual(json.loads((self.root/'catalog/meta.json').read_text())['originalCount'],1)

    def test_unregistered_taxonomy_tag_does_not_mutate_catalog(self):
        with self.assertRaises(ValueError):register_website(self.root,'https://example.com/new',html='<h1>Title</h1>',metadata={'tags':['InventedTag']})
        self.assertEqual(json.loads((self.root/'catalog/resources-01.json').read_text()),[])

    def test_duplicate_canonical_tags_rejected_before_catalog_changes(self):
        (self.root/'catalog/taxonomy.json').write_text(json.dumps({'tags':{'CSharp':{}}}))
        before={p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()}
        with self.assertRaisesRegex(ValueError,'duplicate'):
            register_website(self.root,'https://example.com/new',html='<h1>Title</h1>',metadata={'tags':['CSharp','CSharp']})
        self.assertEqual({p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()},before)

    def test_document_duplicate_canonical_tags_rejected_before_inventory_changes(self):
        (self.root/'catalog/taxonomy.json').write_text(json.dumps({'tags':{'CSharp':{}}}))
        metadata={'driveId':'drive_A','filename':'Document.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','parentIds':['source-pdf'],'tags':['CSharp','CSharp']}
        before={p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()}
        with self.assertRaisesRegex(ValueError,'duplicate'):
            register_document(self.root,metadata,self.root/'missing.pdf')
        self.assertEqual({p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()},before)

    def test_invalid_registration_date_rejected_before_catalog_changes(self):
        for index,value in enumerate(('yesterday','2026-9-30','2026-02-30',20260930)):
            with self.subTest(registeredAt=value):
                before={p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()}
                with self.assertRaisesRegex(ValueError,'registeredAt'):
                    register_website(self.root,f'https://example.com/new-{index}',html='<h1>Title</h1>',metadata={'registeredAt':value})
                self.assertEqual({p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()},before)

    def test_valid_leap_date_and_unique_canonical_tags_are_preserved(self):
        (self.root/'catalog/taxonomy.json').write_text(json.dumps({'tags':{'CSharp':{}}}))
        register_website(self.root,'https://example.com/new',html='<h1>Title</h1>',metadata={'registeredAt':'2024-02-29','tags':['CSharp']})
        row=json.loads((self.root/'catalog/websites-01.json').read_text())[0]
        self.assertEqual(row['registeredAt'],'2024-02-29')
        self.assertEqual(row['tags'],['CSharp'])

    def test_credential_bearing_canonical_urls_are_rejected(self):
        with self.assertRaises(ValueError):register_website(self.root,'https://example.com/article',html='<h1>Actual</h1>',metadata={'canonicalUrl':'https://user:plainpassword@example.com/article'},public=True)
        metadata={'driveId':'drive_A','filename':'Document.pdf','canonicalUrl':'https://user:plainpassword@drive.google.com/file/d/drive_A/view','parentIds':['source-pdf']}
        with self.assertRaises(ValueError):register_document(self.root,metadata,self.root/'missing.pdf',public=True)
        self.assertEqual(json.loads((self.root/'catalog/resources-01.json').read_text()),[])

    def test_outside_sources_and_unsupported_input_are_rejected_without_writes(self):
        with self.assertRaises(ValueError):register_document(self.root,{'driveId':'drive_A','filename':'Document.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','parentIds':['private']},self.root/'missing.pdf')
        self.assertEqual(json.loads((self.root/'catalog/document-identities.json').read_text()),[])
        with self.assertRaises(ValueError):register_website(self.root,'javascript:alert(1)',html='<h1>x</h1>',metadata={'registeredAt':'2026-09-30'})

if __name__=='__main__':unittest.main()

import json
import unittest
from unittest.mock import patch
import register_knowledge_resource as intake
import test_register_knowledge_resource as fixtures
from resource_identity import validate_identity
from knowledge_brain import build_compact

class RepositoryTests(unittest.TestCase):
    setUp = fixtures.RegistrationTests.setUp

    def register(self, url='https://github.com/intel/xess', **kwargs):
        return intake.register_repository(self.root,url,metadata={'title':'XeSS','tags':['Rendering'],'topics':['Upscaling']},**kwargs)

    def test_reviewed_canonical_summary_is_a_retrieval_signal(self):
        row={'id':'RES-REPO-X','kind':'repository','title':'CAS','canonicalUrl':'https://github.com/a/b','summary':'Reviewed implementation reference','reviewState':'Reviewed'}
        compact=build_compact([row],[],[],[])['resources'][0]
        self.assertEqual(compact['derivedSummary']['text'],row['summary'])
        self.assertEqual(compact['derivedSummary']['basis'],[row['canonicalUrl']])
        row['reviewState']='Inbox'
        self.assertIsNone(build_compact([row],[],[],[])['resources'][0]['derivedSummary'])

    def test_agent_registration_contract_uses_shared_cli(self):
        from pathlib import Path
        root=Path(__file__).parents[1]
        text=(root/'.ai/skills/register-repository/SKILL.md').read_text()
        for token in ['resource-center-governance','knowledge-brain-contract','register_knowledge_resource.py repository','PENDING_SOURCE_VERIFICATION','build_public_projection.py','validate_safe_pipeline.py']:
            self.assertIn(token,text)

    def test_repository_is_known_kind_without_document_mapping(self):
        self.assertEqual(validate_identity([{'id':'RES-REPO-X','kind':'repository'}],[]),[])
        self.assertTrue(validate_identity([{'id':'RES-X','kind':'unknown'}],[]))

    def test_minimal_registration_builds_assignment_compact_and_private_boundary(self):
        result=self.register()
        row=intake.rows(self.root,'resources.json')[0]
        self.assertEqual(row['kind'],'repository')
        self.assertEqual(row['reviewState'],'Inbox')
        self.assertEqual(row['confidence'],'Unverified')
        self.assertFalse(set(row)&{'category','contentType','publisher','authors','publishedAt'})
        self.assertEqual(intake.rows(self.root,'websites.json'),[])
        self.assertEqual(result['collectionAssignment'],'unassigned')
        compact=json.loads((self.root/'generated/ai/resource-index.json').read_text())['resources'][0]
        self.assertIsNone(compact['category'])
        self.assertEqual(compact['sourcePointer'],{'canonicalUrl':row['canonicalUrl']})
        self.assertEqual(json.loads((self.root/'build/public-catalog/repositories.json').read_text()),[])

    def test_public_projection_uses_only_repository_allowlist(self):
        self.register(public=True)
        row=json.loads((self.root/'build/public-catalog/repositories.json').read_text())[0]
        self.assertEqual(row['title'],'XeSS')
        self.assertEqual(row['kind'],'repository')
        self.assertNotIn('visibility',row)
        self.assertNotIn('summary',row)

    def test_repository_summary_projection_does_not_expand_document_public_fields(self):
        from build_public_projection import build as build_public
        from validate_public_boundary import validate as validate_public
        from build_knowledge_brain import build
        self.register(public=True)
        rows=intake.rows(self.root,'resources.json');rows[0].update(reviewState='Reviewed',summary='Source-confirmed summary',internalNote='private repository note')
        metadata={'driveId':'drive_public','filename':'Public.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_public/view','parentIds':['source-pdf']}
        intake.register_document(self.root,metadata,self.root/'missing.pdf',public=True)
        document=intake.rows(self.root,'resources.json')[1];document['summary']='Private document summary'
        intake.write_json(self.root/'catalog/resources-01.json',[rows[0],document]);build(self.root)
        import shutil
        shutil.copytree(intake.TOOL_ROOT/'security',self.root/'security')
        output=self.root/'new-public';build_public(output,root=self.root)
        repo=json.loads((output/'repositories.json').read_text())[0]
        self.assertEqual(repo['summary'],'Source-confirmed summary')
        self.assertNotIn('internalNote',repo)
        self.assertNotIn('summary',json.loads((output/'resources.json').read_text())[1])
        self.assertEqual(validate_public(output),[])
        repo['internalNote']='leak';intake.write_json(output/'repositories.json',[repo])
        self.assertTrue(validate_public(output))

    def test_root_normalization_and_case_insensitive_duplicates(self):
        self.register('http://github.com/intel/xess.git/')
        row=intake.rows(self.root,'resources.json')[0]
        self.assertEqual(row['canonicalUrl'],'https://github.com/intel/xess')
        before=(self.root/'catalog/resources-01.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'duplicate'): self.register('https://github.com/Intel/XeSS')
        self.assertEqual((self.root/'catalog/resources-01.json').read_bytes(),before)

    def test_unsafe_malformed_nested_and_other_hosts_rejected(self):
        for url in ['javascript:alert(1)','https://user:pass@github.com/a/b','https://gitlab.com/a/b',
                    'https://github.com/a/b/tree/main','https://github.com/a/b/blob/main/a','https://github.com/a/b/issues',
                    'https://github.com/a/b/pull/1','https://github.com/a','https://github.com/a/b?token=x',
                    'https://github.com/a/b#readme','https://github.com/a/b?','https://github.com/a/b#','https://github.com:443/a/b','https://github.com/a/%62',
                    'https://github.com/a/..','https://github.com/a/b c','https://github.com/a/b\\c']:
            with self.subTest(url=url),self.assertRaises(ValueError):self.register(url)
        self.assertEqual(intake.rows(self.root,'resources.json'),[])

    def test_website_cannot_register_existing_repository_identity(self):
        self.register()
        before=(self.root/'catalog/resources-01.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'duplicate'):
            intake.register_website(self.root,'http://github.com/Intel/XeSS.git/',html='<h1>XeSS</h1>',metadata=fixtures.VALID_WEBSITE_METADATA)
        self.assertEqual((self.root/'catalog/resources-01.json').read_bytes(),before)

    def test_catalog_validator_rejects_cross_kind_repository_duplicates(self):
        import validate_catalog_schema as validator
        self.register()
        intake.append_row(self.root,'resources.json',{'id':'RES-WEB-OTHER','kind':'website','url':'http://github.com/Intel/XeSS.git/'})
        with patch.object(validator,'ROOT',self.root),patch.object(validator,'CATALOG',self.root/'catalog'),patch.object(validator,'SCHEMA_PATH',self.root/'catalog/schema-v1.2.json'),patch.object(validator,'TAXONOMY_PATH',self.root/'catalog/taxonomy.json'):
            self.assertTrue(any('duplicate canonical repository' in error for error in validator.validate()))

    def test_taxonomy_rejects_duplicate_and_unknown_tags(self):
        for tags in [['InventedTag'],['Unity','Unity']]:
            with self.assertRaises(ValueError):intake.register_repository(self.root,'https://github.com/a/b',metadata={'title':'Example','tags':tags})
        self.assertEqual(intake.rows(self.root,'resources.json'),[])

    def test_failure_rolls_back_entire_transaction(self):
        before={p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()}
        with patch('register_knowledge_resource.build',side_effect=ValueError('failure')):
            with self.assertRaises(ValueError):self.register(public=True)
        self.assertEqual({p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()},before)
        self.assertFalse((self.root/'build').exists())

    def test_design_example_and_no_unverified_summary(self):
        result=intake.register_repository(self.root,'https://github.com/Unity-Technologies/shading-rate-demo',metadata={'title':'Shading Rate Demo','tags':['Unity','URP'],'summary':'Unverified claim'},public=True)
        row=intake.rows(self.root,'resources.json')[0]
        self.assertNotIn('summary',row)
        self.assertTrue(result['resourceId'].startswith('RES-'))

    def test_explicit_migration_preserves_graph_and_is_idempotent(self):
        from migrate_repository_resources import migrate
        row={'id':'RES-CAS','kind':'website','title':'CAS implementation','url':'https://github.com/GPUOpen-Effects/FidelityFX-CAS','canonicalUrl':'https://github.com/GPUOpen-Effects/FidelityFX-CAS', 'tags':['AMD'],'topics':['CAS'],'reviewState':'Reviewed','useState':'Reference','confidence':'Unverified','freshness':'Unknown','publisher':'AMD','category':'Tech','sourceNote':None}
        intake.append_row(self.root,'resources.json',row);intake.append_row(self.root,'websites.json',row)
        intake.write_json(self.root/'catalog/collections.json',[{'id':'COL-CAS','title':'CAS','description':'','topics':['CAS'],'resources':[{'id':'RES-CAS','role':'implementation'}]}])
        graph=(self.root/'catalog/collections.json').read_bytes()
        self.assertEqual(migrate(self.root),['RES-CAS'])
        self.assertEqual(migrate(self.root),[])
        migrated=intake.rows(self.root,'resources.json')[0]
        self.assertEqual(migrated['id'],'RES-CAS')
        self.assertNotIn('publisher',migrated);self.assertNotIn('category',migrated)
        self.assertEqual(intake.rows(self.root,'websites.json'),[])
        self.assertEqual((self.root/'catalog/collections.json').read_bytes(),graph)

if __name__=='__main__':unittest.main()

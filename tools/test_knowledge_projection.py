import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import build_public_projection as projection
from validate_public_boundary import validate
from validate_sensitive_data import validate as sensitive

class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'catalog').mkdir();(self.root/'security').mkdir()
        schema=json.loads(Path(projection.SCHEMA_PATH).read_text())
        (self.root/'security/public-schema.json').write_text(json.dumps(schema))
        self.schema=self.root/'security/public-schema.json'
        self.docs=[{'resourceId':'RES-A','documentId':'DOC-A','driveId':'drive_A','title':'Actual title','sourceFormat':'PDF','thumbnail':None,'engine':'General','level':'implementation','tags':['OIT'],'domains':['Graphics'],'canonicalUrl':'https://drive.google.com/file/d/drive_A/view','publicationState':'public-metadata-approved','titleProvenance':'native-heading','thumbnailStatus':'PENDING_RENDERER','privateSource':{'secret':'private'}}]
        site={'id':'RES-site','kind':'website','title':'Site article','url':'https://example.com/article','canonicalUrl':'https://example.com/article','publisher':'Example','authors':['Ａlice  Smith'],'publishedAt':'2026-09-30','contentType':'technical-article','category':'Tech','topics':[],'tags':[],'visibility':'public-metadata'}
        for name,value in {'resources.json':{'shards':['resources-01.json']},'resources-01.json':[{'id':'RES-A','kind':'document','title':'Actual title','url':'https://drive.google.com/file/d/drive_A/view','visibility':'public-metadata','token':'private'},site,{'id':'RES-private','kind':'document','title':'Private','visibility':'private','url':'https://example.com/private'}],
            'websites.json':{'shards':['websites-01.json']},'websites-01.json':[site],
            'website-facet-approvals.json':{'schemaVersion':'1.0.0','sites':[{'key':'example.com','displayName':'Example'}],'authors':[{'key':'alice smith','displayName':'Alice Smith'}]},
            'website-facet-candidates.json':[{'kind':'site','key':'private.example','status':'pending','reviewNote':'must stay private'}],
            'legacy-document-metadata.json':[],'document-presentation.json':self.docs,
            'taxonomy.json':json.loads((Path(__file__).parents[1]/'catalog/taxonomy.json').read_text()),'collection-rules.json':{'COL-A':{'category':'Rendering'}},
            'collections.json':[{'id':'COL-A','title':'Guide','description':'A','topics':['OIT'],'resources':[{'id':'RES-A','role':'foundation','evidence':'private'},{'id':'RES-private','role':'advanced'}]}],
            'relations.json':[{'from':'RES-A','to':'RES-private','relation':'related'}]}.items():
            (self.root/'catalog'/name).write_text(json.dumps(value))
        icons=self.root/'assets/generated/site-icons';icons.mkdir(parents=True)
        Image.new('RGBA',(64,64),(20,30,40,128)).save(icons/'example.com.png','PNG')
        Image.new('RGB',(64,64),'red').save(icons/'orphan.example.png','PNG')
        previews=self.root/'assets/generated/link-previews';previews.mkdir(parents=True)
        Image.new('RGB',(1200,630),'white').save(previews/'RES-site.webp','WEBP',quality=82)
        Image.new('RGB',(1200,630),'white').save(previews/'RES-orphan.webp','WEBP',quality=82)

    def build(self):
        output=self.root/'public'
        with patch.object(projection,'ROOT',self.root),patch.object(projection,'SCHEMA_PATH',self.schema):projection.build(output)
        return output

    def test_presentation_uses_dedicated_safe_projection(self):
        output=self.build();path=output/'document-presentation.json'
        self.assertTrue(path.is_file())
        doc=json.loads(path.read_text())[0]
        self.assertEqual(doc['resourceId'],'RES-A')
        self.assertNotIn('driveId',doc)
        self.assertNotIn('titleProvenance',doc)
        self.assertNotIn('privateSource',doc)
        self.assertEqual(doc['title'],'Actual title')
        self.assertEqual(sensitive(output),[])

    def test_private_resources_never_enter_public_graph(self):
        output=self.build();resources=json.loads((output/'resources.json').read_text())
        self.assertEqual([x['id'] for x in resources],['RES-A','RES-site'])
        self.assertEqual(json.loads((output/'relations.json').read_text()),[])
        self.assertEqual(json.loads((output/'collections.json').read_text())[0]['resources'],[{'id':'RES-A','role':'foundation'}])

    def test_unapproved_presentation_excluded(self):
        self.docs[0]['publicationState']='private'
        (self.root/'catalog/document-presentation.json').write_text(json.dumps(self.docs))
        self.assertEqual(json.loads((self.build()/'document-presentation.json').read_text()),[])

    def test_projection_rejects_missing_malformed_duplicate_or_unknown_domains(self):
        invalid_values=(None, 'Graphics', ['Graphics','Graphics'], ['Invented'])
        for domains in invalid_values:
            with self.subTest(domains=domains):
                if domains is None: self.docs[0].pop('domains')
                else: self.docs[0]['domains']=domains
                (self.root/'catalog/document-presentation.json').write_text(json.dumps(self.docs))
                with self.assertRaisesRegex(ValueError,'domains'):
                    self.build()

    def test_empty_domains_are_a_valid_unclassified_public_state(self):
        self.docs[0]['domains']=[]
        (self.root/'catalog/document-presentation.json').write_text(json.dumps(self.docs))
        output=self.build()
        projected=json.loads((output/'document-presentation.json').read_text())
        self.assertEqual(projected[0]['domains'],[])
        self.assertEqual(validate(output),[])

    def test_public_boundary_rejects_noncanonical_document_domains(self):
        output=self.build();path=output/'document-presentation.json'
        for domains in (None, 'Graphics', ['Graphics','Graphics'], ['Invented']):
            with self.subTest(domains=domains):
                rows=json.loads(path.read_text())
                if domains is None: rows[0].pop('domains')
                else: rows[0]['domains']=domains
                path.write_text(json.dumps(rows))
                errors=validate(output)
                self.assertTrue(any('domains' in error for error in errors),errors)

    def test_external_and_traversal_thumbnail_rejected(self):
        for thumbnail in ['https://example.com/image.png','assets/generated/documents/../../private.png','assets/generated/documents/other.png']:
            self.docs[0]['thumbnail']=thumbnail
            (self.root/'catalog/document-presentation.json').write_text(json.dumps(self.docs))
            with self.assertRaises(ValueError):self.build()

    def test_credential_urls_fail_builder_and_both_validators(self):
        output=self.build()
        path=output/'resources.json'
        rows=json.loads(path.read_text());rows[0]['url']='https://user:password@example.com/article'
        path.write_text(json.dumps(rows))
        self.assertTrue(validate(output))
        self.assertTrue(sensitive(output))
        source=self.root/'catalog/resources-01.json'
        source.write_text(json.dumps(rows))
        with self.assertRaises(ValueError):self.build()

    def test_non_png_bytes_cannot_be_published_as_thumbnail(self):
        self.docs[0]['thumbnail']='assets/generated/documents/DOC-A.png'
        (self.root/'catalog/document-presentation.json').write_text(json.dumps(self.docs))
        asset=self.root/'assets/generated/documents/DOC-A.png';asset.parent.mkdir(parents=True)
        asset.write_bytes(b'%PDF original source bytes')
        with self.assertRaises(ValueError):self.build()

    def test_valid_webp_delivery_uses_same_stable_document_identity(self):
        from PIL import Image
        self.docs[0]['thumbnail']='assets/generated/documents/DOC-A.webp'
        (self.root/'catalog/document-presentation.json').write_text(json.dumps(self.docs))
        asset=self.root/self.docs[0]['thumbnail'];asset.parent.mkdir(parents=True)
        Image.new('RGB',(1200,800),'white').save(asset,'WEBP',quality=85)
        try:output=self.build()
        except ValueError as exc:self.fail(f'valid bounded WebP delivery rejected: {exc}')
        self.assertTrue((output/self.docs[0]['thumbnail']).is_file())
        self.assertEqual(validate(output),[])

    def test_standalone_boundary_rejects_cross_document_and_arbitrary_paths(self):
        from PIL import Image
        output=self.build();path=output/'document-presentation.json'
        for thumbnail in ['assets/generated/documents/DOC-B.webp','unexpected.webp']:
            asset=output/thumbnail;asset.parent.mkdir(parents=True,exist_ok=True)
            Image.new('RGB',(100,100)).save(asset,'WEBP')
            rows=json.loads(path.read_text());rows[0]['thumbnail']=thumbnail;path.write_text(json.dumps(rows))
            self.assertTrue(validate(output))

    def test_missing_thumbnail_artifact_rejected(self):
        self.docs[0]['thumbnail']='assets/generated/documents/DOC-A.png'
        (self.root/'catalog/document-presentation.json').write_text(json.dumps(self.docs))
        with self.assertRaises(ValueError):self.build()

    def test_website_projection_omits_normalized_author_keys_and_below_threshold_facets(self):
        output=self.build()
        facets_path=output/'website-facets.json'
        self.assertTrue(facets_path.is_file(),'approved Website facets must be projected')
        facets=json.loads(facets_path.read_text())
        self.assertEqual(facets,{'schemaVersion':'1.0.0','sites':[],'authors':[]})
        website=json.loads((output/'websites.json').read_text())[0]
        self.assertEqual(website['category'],'Tech')
        resource_by_id={row['id']:row for row in json.loads((output/'resources.json').read_text())}
        self.assertEqual(resource_by_id['RES-site']['category'],'Tech')
        self.assertEqual(resource_by_id['RES-site']['tags'],website['tags'])
        taxonomy=json.loads((output/'taxonomy.json').read_text())
        self.assertEqual(set(taxonomy['categories']),{'Tech','Idea'})
        self.assertEqual(len(taxonomy['tags']),50)
        self.assertNotIn('authorKeys',website)
        self.assertEqual(website['previewImage'],'assets/generated/link-previews/RES-site.webp')
        self.assertTrue((output/'assets/generated/site-icons/example.com.png').is_file())
        self.assertFalse((output/'assets/generated/site-icons/orphan.example.png').exists())
        self.assertTrue((output/'assets/generated/link-previews/RES-site.webp').is_file())
        self.assertFalse((output/'assets/generated/link-previews/RES-orphan.webp').exists())
        self.assertFalse(any('reviewNote' in json.dumps(value) for value in facets.values()))
        self.assertEqual(validate(output),[])

    def test_public_boundary_rejects_approved_facets_with_three_or_fewer_websites(self):
        from validate_public_boundary import validate_website_facets
        websites=[{'id':f'RES-{index}','url':'https://example.com/article','authors':['Alice']} for index in range(3)]
        facets={'schemaVersion':'1.0.0','sites':[{'key':'example.com','displayName':'Example'}],
                'authors':[{'key':'alice','displayName':'Alice'}]}
        errors=validate_website_facets(facets,websites)
        self.assertEqual(sum('more than three' in error for error in errors),2,errors)

    def test_public_projection_rejects_malformed_website_authors(self):
        websites=self.root/'catalog/websites-01.json'
        valid_rows=json.loads(websites.read_text())
        for malformed in ('Alice',['Alice',1],['']):
            with self.subTest(authors=malformed):
                rows=[dict(row) for row in valid_rows]
                rows[0]['authors']=malformed
                websites.write_text(json.dumps(rows))
                with self.assertRaisesRegex(ValueError,'authors'):
                    self.build()

    def test_public_boundary_rejects_malformed_website_authors(self):
        from validate_public_boundary import validate_website_facets
        for malformed in ('Alice','',[1],['']):
            with self.subTest(authors=malformed):
                errors=validate_website_facets({'schemaVersion':'1.0.0','sites':[],'authors':[]},[
                    {'id':'RES-1','url':'https://example.com/article','authors':malformed}
                ])
                self.assertTrue(any('authors' in error for error in errors),errors)

    def test_site_icon_projection_refuses_symlink_destination(self):
        output=self.root/'public';target=output/'assets/generated/site-icons/example.com.png'
        target.parent.mkdir(parents=True)
        secret=self.root/'outside.txt';secret.write_text('keep private bytes')
        target.symlink_to(secret)
        with self.assertRaises(ValueError):self.build()
        self.assertEqual(secret.read_text(),'keep private bytes')

    def test_boundary_reports_non_array_website_projection_without_crashing(self):
        output=self.build()
        (output/'websites.json').write_text(json.dumps({'unexpected':'object'}))
        errors=validate(output)
        self.assertTrue(any('must be an array' in error for error in errors),errors)

if __name__=='__main__':unittest.main()

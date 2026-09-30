import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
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
        self.docs=[{'resourceId':'RES-A','documentId':'DOC-A','driveId':'drive_A','title':'Actual title','sourceFormat':'PDF','thumbnail':None,'engine':'General','level':'implementation','tags':['OIT'],'canonicalUrl':'https://drive.google.com/file/d/drive_A/view','publicationState':'public-metadata-approved','titleProvenance':'native-heading','thumbnailStatus':'PENDING_RENDERER','privateSource':{'secret':'private'}}]
        for name,value in {'resources.json':{'shards':['resources-01.json']},'resources-01.json':[{'id':'RES-A','kind':'document','title':'Actual title','url':'https://drive.google.com/file/d/drive_A/view','visibility':'public-metadata','token':'private'},{'id':'RES-private','kind':'document','title':'Private','visibility':'private','url':'https://example.com/private'}],
            'websites.json':{'shards':['websites-01.json']},'websites-01.json':[],
            'legacy-document-metadata.json':[],'document-presentation.json':self.docs,
            'taxonomy.json':{'schemaVersion':'1.0.0','tags':{},'domains':{},'engines':{}},'collection-rules.json':{'COL-A':{'category':'Rendering'}},
            'collections.json':[{'id':'COL-A','title':'Guide','description':'A','topics':['OIT'],'resources':[{'id':'RES-A','role':'foundation','evidence':'private'},{'id':'RES-private','role':'advanced'}]}],
            'relations.json':[{'from':'RES-A','to':'RES-private','relation':'related'}]}.items():
            (self.root/'catalog'/name).write_text(json.dumps(value))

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
        self.assertEqual([x['id'] for x in resources],['RES-A'])
        self.assertEqual(json.loads((output/'relations.json').read_text()),[])
        self.assertEqual(json.loads((output/'collections.json').read_text())[0]['resources'],[{'id':'RES-A','role':'foundation'}])

    def test_unapproved_presentation_excluded(self):
        self.docs[0]['publicationState']='private'
        (self.root/'catalog/document-presentation.json').write_text(json.dumps(self.docs))
        self.assertEqual(json.loads((self.build()/'document-presentation.json').read_text()),[])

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

if __name__=='__main__':unittest.main()

import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from register_knowledge_resource import register_website,register_document
import site_icon
from website_facets import build_candidate_state, project_approved_facets, website_host
from register_websites_batch import register_websites_batch
from website_metadata import acquire_website_metadata, extract_website_metadata
from build_knowledge_brain import build as build_knowledge_brain


def offline_generated_icon(root, url, **kwargs):
    host = website_host(url)
    data = site_icon.generated_icon_bytes(host)
    target = Path(root) / site_icon.site_icon_path(host)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    site_icon._record_provenance(root, host, 'generated', data, 'failed', 'test-offline')
    return 'READY'

VALID_WEBSITE_METADATA = {
    'registeredAt':'2026-09-30',
    'publisher':'Example Site',
    'authors':['Example Author'],
    'publishedAt':'2026-09-29',
    'contentType':'technical-article',
    'category':'Tech',
}

CANONICAL_TAGS = [
    'Unity','UnrealEngine','Godot','Mobile','URP','HDRP','DirectX','Vulkan','C#','C++',
    'Rendering','Shader','ComputeShader','RenderGraph','Lighting','Anti-Aliasing','TAA','STP',
    'Upscaling','PostProcessing','Transparency','Texture','Mesh','Voxel','Optimization',
    'Performance','Memory','Culling','LOD','ECS','AssetManagement','Load','Build','Editor',
    'Animation','UI','Camera','Audio','AI','MachineLearning','LLM','RAG','RayTracing',
    'Particle','AIAgent','Git','GitHub','Physics','AMD','NVIDIA',
]

class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name); c=self.root/'catalog';c.mkdir()
        for name,value in {'resources.json':{'schemaVersion':'1.2.0','count':0,'shards':['resources-01.json']},'resources-01.json':[],
            'websites.json':{'schemaVersion':'1.2.0','count':0,'shards':['websites-01.json']},'websites-01.json':[],
            'website-facet-approvals.json':{'schemaVersion':'1.0.0','sites':[],'authors':[]},'website-facet-candidates.json':[],
            'legacy-document-metadata.json':[],
            'meta.json':{'resourceCount':0,'websiteCount':0},'document-identities.json':[],
            'collections.json':[],'relations.json':[],'collection-rules.json':{},
            'taxonomy.json':json.loads((Path(__file__).parents[1]/'catalog/taxonomy.json').read_text()),
            'original-storage.json':{'driveSubfolders':[{'id':'source-pdf'}]}}.items():
            (c/name).write_text(json.dumps(value))
        schema_path=Path(__file__).parents[1]/'catalog/schema-v1.2.json'
        (c/'schema-v1.2.json').write_text(schema_path.read_text())
        icon_patch=patch('register_knowledge_resource.acquire_site_icon',side_effect=offline_generated_icon)
        icon_patch.start();self.addCleanup(icon_patch.stop)
        preview_patch=patch('register_knowledge_resource.acquire_link_preview',return_value='PENDING_LINK_PREVIEW')
        preview_patch.start();self.addCleanup(preview_patch.stop)

    def register_site(self,url,*,html=None,metadata=None,public=False):
        values=dict(VALID_WEBSITE_METADATA);values.update(metadata or {})
        return register_website(self.root,url,html=html,metadata=values,public=public)

    def write_v2_taxonomy(self):
        taxonomy={'schemaVersion':'2.0.0','categories':{'Tech':{'displayName':'Tech'},'Idea':{'displayName':'Idea'}},
                  'tags':{tag:{'displayName':tag,'aliases':[]} for tag in CANONICAL_TAGS}}
        (self.root/'catalog/taxonomy.json').write_text(json.dumps(taxonomy))

    def test_website_actual_title_evaluation_and_compact_are_one_registration(self):
        result=self.register_site('https://example.com/article',html='<article><h1>Actual headline</h1></article>',metadata={'title':'Input'},public=False)
        rows=json.loads((self.root/'catalog/resources-01.json').read_text())
        self.assertEqual(rows[0]['title'],'Actual headline')
        self.assertEqual(result['collectionAssignment'],'unassigned')
        idx=json.loads((self.root/'generated/ai/resource-index.json').read_text())
        self.assertEqual(idx['resources'][0]['title'],'Actual headline')
        self.assertEqual(rows[0]['visibility'],'private')
        self.assertEqual(json.loads((self.root/'build/public-catalog/resources.json').read_text()),[])
        self.assertEqual(json.loads((self.root/'catalog/relations.json').read_text()),[])

    def test_public_website_registration_builds_safe_portal_artifact(self):
        result=self.register_site('https://example.com/public',html='<h1>Public headline</h1>',public=True)
        projection=json.loads((self.root/'build/public-catalog/resources.json').read_text())
        self.assertEqual(projection[0]['id'],result['resourceId'])
        self.assertEqual(projection[0]['title'],'Public headline')
        self.assertEqual(projection[0]['category'],'Tech')
        self.assertNotIn('visibility',projection[0])
        public_website=json.loads((self.root/'build/public-catalog/websites.json').read_text())[0]
        self.assertEqual(public_website['category'],'Tech')
        taxonomy=json.loads((self.root/'build/public-catalog/taxonomy.json').read_text())
        self.assertEqual(set(taxonomy['categories']),{'Tech','Idea'})
        self.assertEqual(len(taxonomy['tags']),50)
        self.assertTrue((self.root/'build/public-catalog/manifest.json').is_file())
        self.assertEqual(result['siteIconStatus'],'READY')
        self.assertTrue((self.root / site_icon.site_icon_path('example.com')).is_file())
        self.assertEqual(result['linkPreviewStatus'],'PENDING_LINK_PREVIEW')

    def test_existing_symlink_asset_blocks_registration_before_copy(self):
        assets=self.root/'assets/generated/documents';assets.mkdir(parents=True)
        secret=self.root/'private-original.pdf';secret.write_bytes(b'%PDF private original')
        (assets/'DOC-A.png').symlink_to(secret)
        before=(self.root/'catalog/resources-01.json').read_bytes()
        with self.assertRaises(ValueError):
            self.register_site('https://example.com/new',html='<h1>Actual</h1>')
        self.assertEqual((self.root/'catalog/resources-01.json').read_bytes(),before)
        self.assertTrue((assets/'DOC-A.png').is_symlink())

    def test_duplicate_url_does_not_write(self):
        self.register_site('https://example.com/article',html='<h1>Actual</h1>')
        before=(self.root/'catalog/resources-01.json').read_bytes()
        with self.assertRaises(ValueError):self.register_site('https://example.com/article',html='<h1>Other</h1>')
        self.assertEqual((self.root/'catalog/resources-01.json').read_bytes(),before)

    def test_inaccessible_page_has_explicit_pending_title_not_reviewed(self):
        result=self.register_site('https://example.com/article',html='',metadata={'title':'Input'})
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

    def test_public_document_registration_persists_canonical_domains_in_presentation(self):
        metadata={'driveId':'drive_public','filename':'Public.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_public/view',
                  'parentIds':['source-pdf'],'domains':['Graphics']}
        result=register_document(self.root,metadata,self.root/'missing-public.pdf',public=True)
        presentation=json.loads((self.root/'catalog/document-presentation.json').read_text())
        row=next(item for item in presentation if item['documentId']==result['documentId'])
        self.assertEqual(row['domains'],['Graphics'])
        identity=next(item for item in json.loads((self.root/'catalog/document-identities.json').read_text())
                      if item['documentId']==result['documentId'])
        self.assertNotIn('domains',identity)
        projection=json.loads((self.root/'build/public-catalog/document-presentation.json').read_text())
        self.assertEqual([item['domains'] for item in projection],[['Graphics']])

    def test_public_document_registration_rejects_unknown_domains_without_changes(self):
        metadata={'driveId':'drive_public','filename':'Public.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_public/view',
                  'parentIds':['source-pdf'],'domains':['InventedDomain']}
        before={path.name:path.read_bytes() for path in (self.root/'catalog').iterdir()}
        with self.assertRaisesRegex(ValueError,'unknown canonical domain'):
            register_document(self.root,metadata,self.root/'missing-public.pdf',public=True)
        self.assertEqual({path.name:path.read_bytes() for path in (self.root/'catalog').iterdir()},before)

    def test_public_document_registration_allows_unclassified_domains(self):
        metadata={'driveId':'drive_public','filename':'Public.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_public/view',
                  'parentIds':['source-pdf']}
        result=register_document(self.root,metadata,self.root/'missing-public.pdf',public=True)
        presentation=json.loads((self.root/'catalog/document-presentation.json').read_text())
        row=next(item for item in presentation if item['documentId']==result['documentId'])
        self.assertEqual(row['domains'],[])
        projection=json.loads((self.root/'build/public-catalog/document-presentation.json').read_text())
        self.assertEqual(projection[0]['domains'],[])

    def test_unregistered_taxonomy_tag_does_not_mutate_catalog(self):
        with self.assertRaises(ValueError):self.register_site('https://example.com/new',html='<h1>Title</h1>',metadata={'tags':['InventedTag']})
        self.assertEqual(json.loads((self.root/'catalog/resources-01.json').read_text()),[])

    def test_duplicate_canonical_tags_rejected_before_catalog_changes(self):
        (self.root/'catalog/taxonomy.json').write_text(json.dumps({'tags':{'C#':{}}}))
        before={p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()}
        with self.assertRaisesRegex(ValueError,'duplicate'):
            self.register_site('https://example.com/new',html='<h1>Title</h1>',metadata={'tags':['C#','C#']})
        self.assertEqual({p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()},before)

    def test_document_duplicate_canonical_tags_rejected_before_inventory_changes(self):
        (self.root/'catalog/taxonomy.json').write_text(json.dumps({'tags':{'C#':{}}}))
        metadata={'driveId':'drive_A','filename':'Document.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','parentIds':['source-pdf'],'tags':['C#','C#']}
        before={p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()}
        with self.assertRaisesRegex(ValueError,'duplicate'):
            register_document(self.root,metadata,self.root/'missing.pdf')
        self.assertEqual({p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()},before)

    def test_invalid_registration_date_rejected_before_catalog_changes(self):
        for index,value in enumerate(('yesterday','2026-9-30','2026-02-30',20260930)):
            with self.subTest(registeredAt=value):
                before={p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()}
                with self.assertRaisesRegex(ValueError,'registeredAt'):
                    self.register_site(f'https://example.com/new-{index}',html='<h1>Title</h1>',metadata={'registeredAt':value})
                self.assertEqual({p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()},before)

    def test_valid_leap_date_and_unique_canonical_tags_are_preserved(self):
        self.write_v2_taxonomy()
        self.register_site('https://example.com/new',html='<h1>Title</h1>',metadata={
            'registeredAt':'2024-02-29','category':'Idea','tags':['C#','Shader']})
        row=json.loads((self.root/'catalog/websites-01.json').read_text())[0]
        self.assertEqual(row['registeredAt'],'2024-02-29')
        self.assertEqual(row['category'],'Idea')
        self.assertEqual(row['tags'],['C#','Shader'])
        resource=json.loads((self.root/'catalog/resources-01.json').read_text())[0]
        self.assertEqual(resource['category'],'Idea')
        self.assertEqual(resource['tags'],['C#','Shader'])
        compact=json.loads((self.root/'generated/ai/resource-index.json').read_text())['resources'][0]
        self.assertEqual(compact['category'],'Idea')
        self.assertEqual(compact['tags'],['C#','Shader'])

    def test_all_50_canonical_tags_are_accepted_without_a_five_tag_limit(self):
        self.write_v2_taxonomy()
        tags=list(CANONICAL_TAGS)
        self.register_site('https://example.com/all-tags',html='<h1>Title</h1>',metadata={'tags':tags})
        for name in ('websites-01.json','resources-01.json'):
            row=json.loads((self.root/'catalog'/name).read_text())[0]
            self.assertEqual(row['tags'],tags)

    def test_old_or_versioned_tags_are_rejected(self):
        for index,tag in enumerate(('GPUDriven','Unity6','URP17','D3D12')):
            with self.subTest(tag=tag):
                with self.assertRaisesRegex(ValueError,'canonical tags'):
                    self.register_site(f'https://example.com/old-tag-{index}',html='<h1>Title</h1>',metadata={'tags':[tag]})

    def test_category_is_required_and_limited_to_tech_or_idea(self):
        missing=dict(VALID_WEBSITE_METADATA);missing.pop('category')
        with self.assertRaisesRegex(ValueError,'category'):
            register_website(self.root,'https://example.com/no-category',html='<h1>Title</h1>',metadata=missing)
        for index,value in enumerate(('Article','technical-article','')):
            with self.subTest(category=value):
                with self.assertRaisesRegex(ValueError,'category'):
                    self.register_site(f'https://example.com/bad-category-{index}',html='<h1>Title</h1>',metadata={'category':value})

    def test_category_is_preserved_for_tech_and_idea(self):
        self.register_site('https://example.com/tech',html='<h1>Tech</h1>',metadata={'category':'Tech'})
        self.register_site('https://example.com/idea',html='<h1>Idea</h1>',metadata={'category':'Idea'})
        for name in ('websites-01.json','resources-01.json'):
            rows=json.loads((self.root/'catalog'/name).read_text())
            self.assertEqual([row['category'] for row in rows],['Tech','Idea'])

    def test_credential_bearing_canonical_urls_are_rejected(self):
        with self.assertRaises(ValueError):self.register_site('https://example.com/article',html='<h1>Actual</h1>',metadata={'canonicalUrl':'https://user:plainpassword@example.com/article'},public=True)
        metadata={'driveId':'drive_A','filename':'Document.pdf','canonicalUrl':'https://user:plainpassword@drive.google.com/file/d/drive_A/view','parentIds':['source-pdf']}
        with self.assertRaises(ValueError):register_document(self.root,metadata,self.root/'missing.pdf',public=True)
        self.assertEqual(json.loads((self.root/'catalog/resources-01.json').read_text()),[])

    def test_outside_sources_and_unsupported_input_are_rejected_without_writes(self):
        with self.assertRaises(ValueError):register_document(self.root,{'driveId':'drive_A','filename':'Document.pdf','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','parentIds':['private']},self.root/'missing.pdf')
        self.assertEqual(json.loads((self.root/'catalog/document-identities.json').read_text()),[])
        with self.assertRaises(ValueError):self.register_site('javascript:alert(1)',html='<h1>x</h1>')

    def test_new_website_requires_each_source_metadata_field(self):
        for field in ('publisher','authors','publishedAt','contentType'):
            with self.subTest(field=field):
                metadata=dict(VALID_WEBSITE_METADATA);metadata.pop(field)
                with self.assertRaisesRegex(ValueError,field):
                    register_website(self.root,f'https://example.com/new-{field}',html='<h1>Title</h1>',metadata=metadata)
                self.assertEqual(json.loads((self.root/'catalog/resources-01.json').read_text()),[])

    def test_new_website_rejects_empty_content_type(self):
        for index,value in enumerate((None,'','  ',[])):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError,'contentType'):
                    self.register_site(f'https://example.com/empty-content-type-{index}',metadata={'contentType':value})
                self.assertEqual(json.loads((self.root/'catalog/resources-01.json').read_text()),[])

    def test_new_website_persists_required_editorial_metadata_and_content_type(self):
        self.write_v2_taxonomy()
        self.register_site('https://example.com/editorial',html='<h1>Title</h1>',metadata={
            'publisher':'Example Publisher','authors':['佐藤 花子','Jane Doe'],
            'publishedAt':'2026-09-29','category':'Idea','tags':['Unity','Shader'],'contentType':'qa-article'})
        resource=json.loads((self.root/'catalog/resources-01.json').read_text())[0]
        website=json.loads((self.root/'catalog/websites-01.json').read_text())[0]
        for row in (resource,website):
            self.assertEqual(row['publisher'],'Example Publisher')
            self.assertEqual(row['authors'],['佐藤 花子','Jane Doe'])
            self.assertEqual(row['publishedAt'],'2026-09-29')
            self.assertEqual(row['category'],'Idea')
            self.assertEqual(row['tags'],['Unity','Shader'])
            self.assertEqual(row['contentType'],'qa-article')

        self.assertEqual(website['contentType'],'qa-article')

    def test_new_website_rejects_invalid_published_date(self):
        with self.assertRaisesRegex(ValueError,'publishedAt'):
            self.register_site('https://example.com/new-date',html='<h1>Title</h1>',metadata={'publishedAt':'2026-02-30'})

    def test_schema_does_not_treat_content_type_as_registration_category(self):
        schema=json.loads((Path(__file__).parents[1]/'catalog/schema-v1.2.json').read_text())
        self.assertEqual(schema['website']['registrationRequired'],['publisher','authors','publishedAt','contentType','category'])
        self.assertIn('category',schema['website']['required'])
        self.assertNotIn('contentType',schema['enums'])


    def test_batch_extracts_article_facts_and_skips_unreachable_site(self):
        html = """<script type="application/ld+json">
        {"@type":"BlogPosting","headline":"A sourced headline",
         "author":{"name":"Test Author"},"publisher":{"name":"Example Publisher"},
         "datePublished":"2026-11-02T09:00:00Z"}</script>
        <article><h1>A sourced headline</h1></article>"""
        entries = [
            {'url':'https://example.com/valid','category':'Tech',
             'tags':['Rendering'],'html':html},
            {'url':'https://example.com/unreachable','category':'Tech'}
        ]
        def acquire(url, *, html=None, title=''):
            if 'unreachable' in url:
                return {'title': {'sourceStatus':'HTTP_404'}, 'html':None, 'metadata':{}}
            return acquire_website_metadata(url,html=html,title=title)
        result=register_websites_batch(self.root,entries,acquire=acquire,workers=2)
        self.assertEqual((result['registered'],result['skipped']),(1,1))
        self.assertEqual([r['status'] for r in result['results']],
                         ['REGISTERED','SKIPPED_SOURCE_UNAVAILABLE'])
        self.assertEqual(result['results'][1]['reason'],'HTTP_404')
        websites=json.loads((self.root/'catalog/websites-01.json').read_text())
        self.assertEqual(len(websites),1)
        self.assertEqual(websites[0]['title'],'A sourced headline')
        self.assertEqual(websites[0]['publisher'],'Example Publisher')
        self.assertEqual(websites[0]['authors'],['Test Author'])
        self.assertEqual(websites[0]['publishedAt'],'2026-11-02')
        self.assertEqual(websites[0]['contentType'],'blog-post')
        self.assertEqual(json.loads((self.root/'catalog/meta.json').read_text())['websiteCount'],1)

    def test_batch_missing_page_facts_skip_without_placeholder_or_catalog_mutation(self):
        html='<article><h1>Article title</h1></article>'
        result=register_websites_batch(self.root,[{
            'url':'https://example.com/missing-facts',
            'category':'Tech','tags':[],'html':html,
        }])
        self.assertEqual(result['registered'],0)
        self.assertEqual(result['results'][0]['status'],'SKIPPED_MISSING_METADATA')
        self.assertIn('publishedAt',result['results'][0]['missingMetadata'])
        self.assertEqual(json.loads((self.root/'catalog/resources-01.json').read_text()),[])
        self.assertFalse((self.root/'generated/ai/resource-index.json').exists())

    def test_batch_projects_unknown_only_when_author_is_unavailable(self):
        html = """<script type="application/ld+json">
        {"@type":"Article","headline":"No byline","publisher":{"name":"Example Publisher"},
         "datePublished":"2026-12-02"}</script><article><h1>No byline</h1></article>"""
        result = register_websites_batch(self.root, [
            {'url':'https://example.com/no-byline','category':'Tech','html':html},
        ], public=True)
        self.assertEqual(result['registered'], 1, result)
        for path in ('catalog/resources-01.json', 'catalog/websites-01.json',
                     'build/public-catalog/websites.json'):
            row = json.loads((self.root / path).read_text())[0]
            self.assertEqual(row['authors'], ['unknown'])
            self.assertEqual(row['publishedAt'], '2026-12-02')
            self.assertEqual(row['publisher'], 'Example Publisher')

    def test_unknown_author_is_not_a_facet_candidate_or_published_facet(self):
        websites = [{'id':f'RES-{i}', 'url':f'https://example.com/{i}',
                     'authors':['unknown', 'Real Author']} for i in range(4)]
        candidates = build_candidate_state(websites, {}, [])
        self.assertEqual([item['key'] for item in candidates if item['kind'] == 'author'],
                         ['real author'])
        approvals = {'authors':[{'key':'unknown'}, {'key':'real author'}]}
        projected = project_approved_facets(websites, approvals)
        self.assertEqual([item['key'] for item in projected['authors']], ['real author'])

    def test_batch_duplicate_input_registers_only_once(self):
        entry={'url':'https://example.com/duplicate', 'html':'<h1>Actual</h1>',
               'metadata':dict(VALID_WEBSITE_METADATA)}
        result=register_websites_batch(self.root,[entry,entry])
        self.assertEqual((result['registered'],result['skipped']),(1,1))
        self.assertEqual(result['results'][1]['status'],'SKIPPED_DUPLICATE')
        self.assertEqual(len(json.loads((self.root/'catalog/resources-01.json').read_text())),1)

    def test_batch_public_uses_offline_icon_and_delays_preview(self):
        entry={'url':'https://example.com/public-batch', 'html':'<h1>Public batch</h1>',
               'metadata':dict(VALID_WEBSITE_METADATA)}
        with patch('site_icon.fetch_icon_bytes', side_effect=AssertionError('remote icon attempted')):
            result=register_websites_batch(self.root,[entry],public=True)
        self.assertEqual(result['registered'],1)
        self.assertEqual(result['results'][0]['siteIconStatus'],'READY')
        self.assertEqual(result['results'][0]['linkPreviewStatus'],'PENDING_LINK_PREVIEW')
        self.assertEqual(len(json.loads((self.root/'build/public-catalog/websites.json').read_text())),1)

    def test_batch_validation_failure_rolls_back_every_site(self):
        entry={'url':'https://example.com/rollback-batch','html':'<h1>Actual</h1>',
               'metadata':dict(VALID_WEBSITE_METADATA)}
        before={p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()}
        with patch('register_knowledge_resource._verify',
                   side_effect=ValueError('deliberate validation failure')):
            with self.assertRaisesRegex(ValueError,'deliberate validation failure'):
                register_websites_batch(self.root,[entry])
        self.assertEqual({p.name:p.read_bytes() for p in (self.root/'catalog').iterdir()},before)

    def test_batch_retries_transient_source_once_not_http_404(self):
        entry={'url':'https://example.com/transient',
               'category':'Tech', 'tags':[]}
        calls=[]
        html='<article><h1>Recovered</h1></article>'
        def acquire(url, *, html=None, title=''):
            calls.append(url)
            if len(calls)==1:
                return {'title':{'sourceStatus':'HTTP_503'},'metadata':{},'html':None}
            result=acquire_website_metadata(url,html=html or '<h1>Recovered</h1>',title=title)
            return result
        entry['metadata']=dict(VALID_WEBSITE_METADATA)
        result=register_websites_batch(self.root,[entry],acquire=acquire)
        self.assertEqual(result['registered'],1)
        self.assertEqual(len(calls),2)

    def test_extract_metadata_from_og_and_author_meta(self):
        html = """<meta property="og:type" content="article">
        <meta property="og:site_name" content="Graphics Blog">
        <meta name="author" content="Jane Writer">
        <meta property="article:published_time" content="2026-11-05T12:00:00Z">"""
        metadata=extract_website_metadata(html)
        self.assertEqual(metadata['publisher'],'Graphics Blog')
        self.assertEqual(metadata['authors'],['Jane Writer'])
        self.assertEqual(metadata['publishedAt'],'2026-11-05')
        self.assertEqual(metadata['contentType'],'article')


    def test_batch_rebuilds_knowledge_brain_once_for_multiple_sites(self):
        entries=[
            {'url':f'https://example.com/batch-{i}', 'html':f'<h1>Article {i}</h1>',
             'metadata':dict(VALID_WEBSITE_METADATA)}
            for i in range(3)
        ]
        with patch('register_websites_batch.build', wraps=build_knowledge_brain) as build_spy:
            result=register_websites_batch(self.root,entries)
        self.assertEqual(result['registered'],3)
        self.assertEqual(build_spy.call_count,1)
        self.assertEqual(len(json.loads((self.root/'catalog/websites-01.json').read_text())),3)

    def test_batch_fills_explicitly_empty_metadata_from_verified_page(self):
        html='''<script type="application/ld+json">
        {"@type":"Article","headline":"Source Title",
         "publisher":{"name":"Source Publisher"},"author":{"name":"Source Author"},
         "datePublished":"2026-11-09"}</script><article><h1>Source Title</h1></article>'''
        entry={'url':'https://example.com/empty-fields','html':html,
               'metadata':{'category':'Tech','publisher':'','authors':[],
                           'publishedAt':None,'contentType':'','tags':[]}}
        result=register_websites_batch(self.root,[entry])
        self.assertEqual(result['registered'],1)
        row=json.loads((self.root/'catalog/websites-01.json').read_text())[0]
        self.assertEqual(row['publisher'],'Source Publisher')
        self.assertEqual(row['authors'],['Source Author'])
        self.assertEqual(row['publishedAt'],'2026-11-09')
        self.assertEqual(row['contentType'],'article')

if __name__=='__main__':unittest.main()

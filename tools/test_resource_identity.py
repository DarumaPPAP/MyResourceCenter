import copy
import unittest
from resource_identity import migrate_identity, validate_identity, drive_id, safe_http_url
from knowledge_index import stable_document_id

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.originals=[{'driveId':'drive_A','file':'Native.pdf','kind':'pdf','url':'https://drive.google.com/file/d/drive_A/view'}]
        self.legacy=[{'path':'sources/markdown/Native.md','original':'Native.pdf','tags':['OIT','AVBOIT'],'engine':'General','level':'implementation','title':'旧表示'}]

    def test_missing_resource_gets_stable_res_and_existing_doc_identity(self):
        resources, identities, report=migrate_identity([],self.originals,self.legacy,[])
        self.assertEqual(len(resources),1)
        self.assertTrue(resources[0]['id'].startswith('RES-'))
        self.assertEqual(resources[0]['kind'],'document')
        self.assertEqual(identities[0]['documentId'],stable_document_id(self.legacy[0]))
        self.assertEqual(identities[0]['driveId'],'drive_A')
        self.assertEqual(identities[0]['displayTitle'],'Native')
        self.assertEqual(resources[0]['tags'],['OIT','AVBOIT'])
        self.assertEqual(report['newResources'],1)
        self.assertEqual(validate_identity(resources,identities),[])

    def test_existing_res_and_evidence_doc_are_preserved(self):
        resources=[{'id':'RES-old','kind':'drive','title':'Input','url':self.originals[0]['url'],'tags':[]}]
        states=[{'documentId':'DOC-evidence','source':{'driveFileId':'drive_A'}}]
        migrated, identities, _=migrate_identity(resources,self.originals,self.legacy,states)
        self.assertEqual(identities[0]['resourceId'],'RES-old')
        self.assertEqual(identities[0]['documentId'],'DOC-evidence')
        self.assertEqual(resources[0]['kind'],'drive') # inputs remain immutable
        self.assertEqual(migrated[0]['tags'],['OIT','AVBOIT'])

    def test_missing_res_restores_evidence_historic_identity(self):
        states=[{'documentId':'DOC-evidence','source':{'driveFileId':'drive_A'},'catalog':{'resourceId':'RES-historical'}}]
        resources, identities, _=migrate_identity([],self.originals,self.legacy,states)
        self.assertEqual(resources[0]['id'],'RES-historical')
        self.assertEqual(identities[0]['documentId'],'DOC-evidence')

    def test_migration_is_idempotent_and_preserves_manual_presentation(self):
        resources, ids, _=migrate_identity([],self.originals,self.legacy,[])
        ids[0].update(titleOverride='承認済み',displayTitle='承認済み',titleProvenance='manual-override',thumbnail='assets/generated/documents/DOC-X.png',thumbnailStatus='RENDERED')
        resources2, ids2, report=migrate_identity(resources,self.originals,self.legacy,[],existing=ids)
        self.assertEqual(resources2[0]['id'],resources[0]['id'])
        self.assertEqual(ids2,ids)
        self.assertEqual(report['newResources'],0)

    def test_domains_are_removed_from_identity_during_migration(self):
        resources, ids, _=migrate_identity([],self.originals,self.legacy,[])
        ids[0]['domains']=['Graphics']
        _, migrated, _=migrate_identity(resources,self.originals,self.legacy,[],existing=ids)
        self.assertNotIn('domains',migrated[0])
        self.assertTrue(validate_identity(resources,ids))

    def test_same_filename_different_original_has_distinct_identity(self):
        originals=self.originals+[dict(self.originals[0],driveId='drive_B',url='https://drive.google.com/file/d/drive_B/view')]
        _, identities, _=migrate_identity([],originals,self.legacy,[])
        self.assertEqual(len({x['documentId'] for x in identities}),2)
        self.assertEqual(len({x['resourceId'] for x in identities}),2)

    def test_unsafe_canonical_urls_do_not_resolve_drive_identity(self):
        for url in ('https://user:password@drive.google.com/file/d/drive_A/view',
                    'https://@drive.google.com/file/d/drive_A/view',
                    'https://drive.google.com:invalid/file/d/drive_A/view',
                    'https://drive.google.com/file/d/drive_A/view\n',
                    'https://drive.google.com/file/d/drive_A/\u2003view'):
            with self.subTest(url=url):
                self.assertFalse(safe_http_url(url))
                self.assertIsNone(drive_id(url))
        self.assertTrue(safe_http_url('https://example.com/path%20encoded'))

    def test_duplicate_and_mismatched_url_rejected(self):
        with self.assertRaises(ValueError): migrate_identity([],self.originals*2,[],[])
        with self.assertRaises(ValueError): migrate_identity([], [dict(self.originals[0],url='https://drive.google.com/file/d/other/view')],[],[])
        with self.assertRaises(ValueError): migrate_identity([{'id':'RES-x','kind':'drive','url':self.originals[0]['url']}]*2,self.originals,[],[])

    def test_uncatalogued_drive_resource_stays_pending_not_source_read(self):
        res=[{'id':'RES-old','kind':'drive','title':'Unknown','url':'https://drive.google.com/file/d/other/view','tags':[]}]
        resources, identities, _=migrate_identity(res,[],[],[])
        self.assertEqual(resources[0]['kind'],'document')
        self.assertEqual(identities[0]['sourceStatus'],'PENDING_SOURCE_VERIFICATION')
        self.assertEqual(identities[0]['titleProvenance'],'legacy-input')
        self.assertEqual(identities[0]['thumbnail'],None)
        self.assertEqual(validate_identity(resources,identities),[])

    def test_validator_rejects_duplicate_doc_drive_dangling_and_wrong_kind(self):
        resources, ids, _=migrate_identity([],self.originals,[],[])
        self.assertTrue(validate_identity(resources,ids*2))
        bad=copy.deepcopy(ids);bad[0]['resourceId']='RES-missing'
        self.assertTrue(validate_identity(resources,bad))
        resources[0]['kind']='website'
        self.assertTrue(validate_identity(resources,ids))

if __name__=='__main__': unittest.main()

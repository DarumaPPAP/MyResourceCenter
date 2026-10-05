import copy
import unittest
from validate_knowledge_brain import validate_data
from document_domains import validate_document_domains
from collection_assignment import backfill,new_collection_candidates,merge_candidate_queue
from knowledge_brain import build_compact

class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.resources=[{'id':'RES-A','kind':'document','documentId':'DOC-A','title':'Title','tags':[],'url':'https://drive.google.com/file/d/drive_A/view'}]
        self.identities=[{'resourceId':'RES-A','documentId':'DOC-A','driveId':'drive_A','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','filename':'Title.pdf','sourceFormat':'PDF','displayTitle':'Title','titleOverride':None,'extractedTitle':None,'titleProvenance':'filename-fallback','titleStatus':'PENDING_TITLE_EXTRACTION','sourceStatus':'PENDING_ORIGINAL_RETRIEVAL','thumbnail':None,'thumbnailStatus':'PENDING_ORIGINAL_RETRIEVAL'}]
        self.collections=[];self.relations=[];self.rules={}
        _,self.assignments,_,_=backfill(self.resources,[],{})
        self.compact=build_compact(self.resources,self.identities,[],[])
    def validate(self,**changes):
        inputs={'resources':self.resources,'identities':self.identities,'collections':[],'relations':[], 'rules':{},'assignments':self.assignments,'assignment_candidates':[],'collection_candidates':[],'relation_candidates':[],'compact':self.compact,'presentations':None,'domain_registry':None}
        inputs.update(changes);return validate_data(**inputs)
    def test_pending_is_valid_and_missing_evaluation_is_not(self):
        self.assertEqual(self.validate(),[])
        self.assertTrue(self.validate(assignments=[]))
    def test_invalid_title_priority_and_fake_render_completion_rejected(self):
        ids=copy.deepcopy(self.identities);ids[0]['titleOverride']='Manual'
        self.assertTrue(self.validate(identities=ids))
        ids=copy.deepcopy(self.identities);ids[0]['thumbnailStatus']='RENDERED'
        self.assertTrue(self.validate(identities=ids))
    def test_precise_native_first_page_provenance_is_valid(self):
        ids=copy.deepcopy(self.identities);ids[0].update(extractedTitle='Native',displayTitle='Native',titleProvenance='first-page-native-heading',titleStatus='EXTRACTED',firstUnit=1)
        compact=build_compact(self.resources,ids,[],[])
        self.assertEqual(self.validate(identities=ids,compact=compact),[])

    def test_identity_cannot_duplicate_presentation_domain_metadata(self):
        ids=copy.deepcopy(self.identities);ids[0]['domains']=['Graphics']
        self.assertTrue(any('domains belong in document-presentation' in error for error in self.validate(identities=ids)))

    def test_public_document_domains_allow_empty_and_validate_nonempty_values(self):
        presentation=[{'documentId':'DOC-A','publicationState':'public-metadata-approved','domains':['Graphics','AI']}]
        self.assertEqual(self.validate(presentations=presentation,domain_registry={'Graphics','AI'}),[])
        unclassified=[{**presentation[0],'domains':[]}]
        self.assertEqual(self.validate(presentations=unclassified,domain_registry={'Graphics','AI'}),[])
        for malformed in ('Graphics', ['Graphics','Graphics'], ['Invented']):
            with self.subTest(domains=malformed):
                rows=[{**presentation[0],'domains':malformed}]
                errors=self.validate(presentations=rows,domain_registry={'Graphics','AI'})
                self.assertTrue(errors,malformed)
        pending=[{'documentId':'DOC-A','publicationState':'private','domains':[]}]
        self.assertEqual(self.validate(presentations=pending,domain_registry={'Graphics'}),[])

    def test_document_domain_helper_ignores_only_unapproved_presentations(self):
        rows=[
            {'documentId':'DOC-A','publicationState':'public-metadata-approved','domains':['Graphics']},
            {'documentId':'DOC-B','publicationState':'private','domains':[]},
        ]
        self.assertEqual(validate_document_domains(rows,{'Graphics'}),[])
        self.assertEqual(validate_document_domains([{'documentId':'DOC-C','publicationState':'public-metadata-approved','domains':[]}],{'Graphics'}),[])
        self.assertTrue(validate_document_domains([rows[0]],set()))

    def test_duplicate_and_dangling_candidate_references_rejected(self):
        queue=[{'id':'CAN-REL-X','from':'RES-A','to':'RES-missing','relation':'related','reason':'why','evidence':[],'status':'pending-review'}]
        self.assertTrue(self.validate(relation_candidates=queue))
        self.assertTrue(self.validate(relation_candidates=queue*2))
    def candidate_inputs(self):
        resources=[{'id':f'RES-{i}','kind':'website','title':title,'url':f'https://example.com/{i}','category':'Tech','topics':['RayTracing'],'tags':[]} for i,title in enumerate(['Ray tracing basics','Ray tracing implementation','Ray tracing production case'])]
        _,assignments,_,_=backfill(resources,[],{})
        candidates=new_collection_candidates(resources,assignments,{'RayTracing'})
        return {'resources':resources,'identities':[],'assignments':assignments,'collection_candidates':candidates,'compact':build_compact(resources,[],[],[])}

    def test_pending_reading_guide_requires_actual_role_evidence_and_progression(self):
        inputs=self.candidate_inputs();self.assertEqual(self.validate(**inputs),[])
        for field in ('roleEvidence','progressionReason'):
            modified=copy.deepcopy(inputs);modified['collection_candidates'][0].pop(field)
            self.assertTrue(self.validate(**modified),field)
        modified=copy.deepcopy(inputs);modified['collection_candidates'][0]['suggestedReadingPath'][0]['role']='research'
        self.assertTrue(self.validate(**modified))

    def test_candidate_with_unrelated_canonical_membership_is_valid(self):
        inputs=self.candidate_inputs();resources=inputs['resources']
        collections=[{'id':'COL-AUDIO','title':'Audio','topics':['Audio'],
                      'resources':[{'id':r['id'],'role':'overview'} for r in resources]}]
        _,assignments,assignment_candidates,_=backfill(resources,collections,{})
        inputs.update(collections=collections,assignments=assignments,
                      assignment_candidates=assignment_candidates,
                      compact=build_compact(resources,[],collections,[]))
        self.assertEqual(self.validate(**inputs),[])

    def test_pending_duplicate_of_canonical_topic_is_invalid(self):
        inputs=self.candidate_inputs()
        collections=[{'id':'COL-RAY','title':'Ray tracing','topics':['RayTracing'],'resources':[]}]
        _,assignments,assignment_candidates,_=backfill(inputs['resources'],collections,{})
        inputs.update(collections=collections,assignments=assignments,
                      assignment_candidates=merge_candidate_queue(assignment_candidates,[]),
                      compact=build_compact(inputs['resources'],[],collections,[]))
        self.assertEqual(self.validate(**inputs),
                         ['Collection candidate requires diverse evidenced roles and explainable progression'])

    def test_same_topic_all_overview_pending_cluster_is_not_a_reading_guide(self):
        inputs=self.candidate_inputs();candidate=inputs['collection_candidates'][0]
        candidate['suggestedReadingPath']=[{'id':r['id'],'role':'overview'} for r in inputs['resources']]
        self.assertTrue(self.validate(**inputs))

    def test_closed_legacy_history_is_preserved_without_retroactive_role_gate(self):
        inputs=self.candidate_inputs();candidate=inputs['collection_candidates'][0]
        candidate.pop('roleEvidence');candidate.pop('progressionReason');candidate['status']='rejected'
        self.assertEqual(self.validate(**inputs),[])

    def test_private_payload_inside_summary_is_rejected(self):
        idx=copy.deepcopy(self.compact);idx['resources'][0]['derivedSummary']={'text':'x','classification':'source-grounded-derived','basis':[{'token':'private'}]}
        self.assertTrue(self.validate(compact=idx))
if __name__=='__main__':unittest.main()

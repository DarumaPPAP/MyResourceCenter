import copy
import unittest
from validate_knowledge_brain import validate_data
from collection_assignment import backfill
from knowledge_brain import build_compact

class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.resources=[{'id':'RES-A','kind':'document','documentId':'DOC-A','title':'Title','tags':[],'url':'https://drive.google.com/file/d/drive_A/view'}]
        self.identities=[{'resourceId':'RES-A','documentId':'DOC-A','driveId':'drive_A','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','filename':'Title.pdf','sourceFormat':'PDF','displayTitle':'Title','titleOverride':None,'extractedTitle':None,'titleProvenance':'filename-fallback','titleStatus':'PENDING_TITLE_EXTRACTION','sourceStatus':'PENDING_ORIGINAL_RETRIEVAL','thumbnail':None,'thumbnailStatus':'PENDING_ORIGINAL_RETRIEVAL'}]
        self.collections=[];self.relations=[];self.rules={}
        _,self.assignments,_,_=backfill(self.resources,[],{})
        self.compact=build_compact(self.resources,self.identities,[],[])
    def validate(self,**changes):
        inputs={'resources':self.resources,'identities':self.identities,'collections':[],'relations':[], 'rules':{},'assignments':self.assignments,'assignment_candidates':[],'collection_candidates':[],'relation_candidates':[],'compact':self.compact}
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

    def test_duplicate_and_dangling_candidate_references_rejected(self):
        queue=[{'id':'CAN-REL-X','from':'RES-A','to':'RES-missing','relation':'related','reason':'why','evidence':[],'status':'pending-review'}]
        self.assertTrue(self.validate(relation_candidates=queue))
        self.assertTrue(self.validate(relation_candidates=queue*2))
    def test_private_payload_inside_summary_is_rejected(self):
        idx=copy.deepcopy(self.compact);idx['resources'][0]['derivedSummary']={'text':'x','classification':'source-grounded-derived','basis':[{'token':'private'}]}
        self.assertTrue(self.validate(compact=idx))
if __name__=='__main__':unittest.main()

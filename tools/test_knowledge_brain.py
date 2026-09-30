import copy
import json
import tempfile
from pathlib import Path
import unittest
from collection_assignment import evaluate, backfill, new_collection_candidates, relation_candidates, merge_candidate_queue
from knowledge_brain import build_compact, validate_compact
from build_knowledge_brain import build
from validate_knowledge_brain import validate_data

RULES={'COL-OIT':{'anchors':['OIT','AVBOIT','Order Independent Transparency'],'support':['Transparency','Voxel','Blending'],'category':'Rendering'},'COL-VOL':{'anchors':['VolumetricRendering'],'support':['Transparency','Froxel'],'category':'Rendering'}}
COLS=[{'id':'COL-OIT','title':'OIT','description':'Reading guide','topics':['OIT','Transparency'],'resources':[]},{'id':'COL-VOL','title':'Volumetrics','description':'Reading guide','topics':['VolumetricRendering'],'resources':[]}]

def res(key='RES-A',**kw):
    return {'id':key,'kind':'website','title':'Resource','url':'https://example.com/'+key,'tags':[],'topics':[],**kw}

class AssignmentTests(unittest.TestCase):
    def test_oit_metadata_and_title_assign_high(self):
        r=res(tags=['OIT','AVBOIT','Voxel'],title='Adaptive Voxel Based Order Independent Transparency')
        assignment=evaluate(r,COLS,RULES)
        self.assertEqual(assignment['collectionAssignment'],'assigned')
        self.assertEqual(assignment['assignments'][0]['collectionId'],'COL-OIT')
        self.assertEqual(assignment['assignments'][0]['confidence'],'High')

    def test_actual_rules_do_not_auto_assign_broad_mobile_or_character_topics(self):
        root=Path(__file__).resolve().parents[1]
        rules=json.loads((root/'catalog/collection-rules.json').read_text())
        collections=json.loads((root/'catalog/collections.json').read_text())
        cases=[
            ('Mobile app optimization',['Mobile','Optimization']),
            ('モバイルアプリの最適化',['モバイル','Optimization']),
            ('Character modeling workflow',['Character','Modeling']),
            ('キャラクターモデリングの制作',['キャラクター','Modeling']),
        ]
        for title,tags in cases:
            with self.subTest(title=title):
                result=evaluate(res(title=title,tags=tags),collections,rules)
                self.assertEqual(result['assignments'],[])
                self.assertIn(result['collectionAssignment'],{'candidate','unassigned'})

    def test_actual_rules_keep_specific_rendering_topics_high(self):
        root=Path(__file__).resolve().parents[1]
        rules=json.loads((root/'catalog/collection-rules.json').read_text())
        collections=json.loads((root/'catalog/collections.json').read_text())
        for title,tags,collection_id in [
            ('Mobile rendering optimization',['MobileRendering','Optimization'],'COL-MOBILE-RENDERING'),
            ('Character rendering lighting',['CharacterRendering','Lighting'],'COL-CHARACTER-RENDERING'),
        ]:
            with self.subTest(title=title):
                result=evaluate(res(title=title,tags=tags),collections,rules)
                self.assertIn(collection_id,{a['collectionId'] for a in result['assignments']})

    def test_rejected_candidate_blocks_future_high_in_builder_and_validator(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);catalog=root/'catalog';catalog.mkdir()
            def write(name,value):
                (catalog/name).write_text(json.dumps(value))
            def read(name):
                return json.loads((catalog/name).read_text())
            resource=res(tags=['OIT'],title='Resource')
            collections=copy.deepcopy(COLS)
            collections[1]['resources']=[{'id':resource['id'],'role':'research'}]
            for name,value in {
                'resources.json':{'shards':['resources-00.json']},
                'resources-00.json':[resource], 'collections.json':collections,
                'relations.json':[], 'taxonomy.json':{'tags':['OIT']},
                'collection-rules.json':RULES,
            }.items():write(name,value)
            build(root)
            decisions=read('collection-assignment-candidates.json')
            self.assertEqual(len(decisions),1)
            decisions[0]['status']='rejected'
            decisions[0]['reviewReason']='wrong reading guide for this resource'
            write('collection-assignment-candidates.json',decisions)
            resource['title']='Order Independent Transparency'
            write('resources-00.json',[resource])
            report=build(root)
            self.assertEqual(report['automaticAdditions'],0)
            self.assertEqual(read('collections.json'),collections)
            self.assertEqual(read('collection-assignment-candidates.json'),decisions)
            outputs={name:read(name) for name in (
                'collections.json','resource-assignments.json','collection-assignment-candidates.json')}
            build(root)
            self.assertEqual({name:read(name) for name in outputs},outputs)
            errors=validate_data(
                resources=[resource],identities=[],collections=collections,relations=[],rules=RULES,
                assignments=read('resource-assignments.json'),assignment_candidates=decisions,
                collection_candidates=read('collection-candidates.json'),
                relation_candidates=read('relation-candidates.json'),
                compact=json.loads((root/'generated/ai/resource-index.json').read_text()),
            )
            self.assertEqual(errors,[])

    def test_rejected_pair_remains_unassigned_after_metadata_strengthens(self):
        weak=res(tags=['OIT'])
        _,_,candidates,_=backfill([weak],COLS,RULES)
        candidates[0]['status']='rejected'
        strong=res(tags=['OIT'],title='Order Independent Transparency')
        collections,assignments,generated,report=backfill([strong],COLS,RULES,candidates)
        self.assertEqual(report['automaticAdditions'],0)
        self.assertEqual(collections,COLS)
        self.assertEqual(assignments[0]['collectionAssignment'],'unassigned')
        self.assertIn('rejected',assignments[0]['reason'])
        self.assertEqual(merge_candidate_queue(generated,candidates),candidates)
        self.assertEqual(backfill([strong],collections,RULES,candidates)[1],assignments)

    def test_closed_rejection_preserves_existing_reviewed_membership_and_role(self):
        weak=res(tags=['OIT'])
        _,_,candidates,_=backfill([weak],COLS,RULES)
        candidates[0]['status']='rejected'
        collections=copy.deepcopy(COLS)
        collections[0]['resources']=[{'id':weak['id'],'role':'research'}]
        strong=res(tags=['OIT','AVBOIT'],title='Order Independent Transparency')
        output,assignments,_,report=backfill([strong],collections,RULES,candidates)
        self.assertEqual(output,collections)
        self.assertEqual(assignments[0]['assignments'][0]['role'],'research')
        self.assertEqual(assignments[0]['collectionAssignment'],'assigned')
        self.assertEqual(report['automaticAdditions'],0)

    def test_generic_match_is_candidate_not_high(self):
        a=evaluate(res(tags=['Transparency']),COLS,RULES)
        self.assertEqual(a['collectionAssignment'],'candidate')
        self.assertEqual(a['assignments'],[])
        self.assertTrue(a['candidates'])

    def test_title_only_is_not_high(self):
        a=evaluate(res(title='Order Independent Transparency'),COLS,RULES)
        self.assertEqual(a['collectionAssignment'],'candidate')
        self.assertEqual(a['assignments'],[])

    def test_no_match_unassigned_with_reason(self):
        a=evaluate(res(tags=['Audio']),COLS,RULES)
        self.assertEqual(a['collectionAssignment'],'unassigned')
        self.assertTrue(a['reason'])

    def test_independent_strong_signals_allow_multi_membership(self):
        a=evaluate(res(tags=['OIT','AVBOIT','VolumetricRendering','Froxel'],title='AVBOIT and VolumetricRendering'),COLS,RULES)
        self.assertEqual({x['collectionId'] for x in a['assignments']},{'COL-OIT','COL-VOL'})

    def test_backfill_preserves_reviewed_roles_and_is_idempotent(self):
        r=res(tags=['OIT','AVBOIT'],title='AVBOIT')
        cols=copy.deepcopy(COLS);cols[0]['resources']=[{'id':'RES-A','role':'research'}]
        out, assignments, candidates, report=backfill([r],cols,RULES)
        self.assertEqual(out[0]['resources'][0]['role'],'research')
        self.assertEqual(cols[1]['resources'],[])
        out2, _, _, report2=backfill([r],out,RULES)
        self.assertEqual(out,out2)
        self.assertEqual(report2['automaticAdditions'],0)

    def test_new_clusters_stay_candidates_and_relations_are_isolated(self):
        resources=[res('RES-'+c,tags=['FluidSimulation','APIC']) for c in 'ABC']
        queue=new_collection_candidates(resources,[],{'FluidSimulation','APIC'})
        self.assertTrue(queue)
        self.assertEqual(queue[0]['status'],'pending-review')
        self.assertEqual(len(queue[0]['members']),3)
        canonical=[{'from':'RES-A','to':'RES-B','relation':'related'}]
        before=copy.deepcopy(canonical)
        candidates=relation_candidates(resources,canonical)
        self.assertTrue(candidates)
        self.assertEqual(canonical,before)
        self.assertFalse(any(c['from']=='RES-A' and c['to']=='RES-B' for c in candidates))
        self.assertTrue(all(c['status']=='pending-review' and c['reason'] and c['evidence'] for c in candidates))

    def test_reviewed_candidates_survive_rebuild_and_closed_history(self):
        generated=[{'id':'CAN-A','status':'pending-review','reason':'current'}]
        existing=[{'id':'CAN-A','status':'rejected','reason':'old'}, {'id':'CAN-B','status':'approved','reason':'prior'}]
        merged=merge_candidate_queue(generated,existing)
        self.assertEqual([c['status'] for c in merged],['rejected','approved'])
        self.assertEqual(merged[0]['reason'],'current')
        self.assertEqual(existing[0]['reason'],'old')

    def test_duplicate_members_are_rejected(self):
        cols=copy.deepcopy(COLS);cols[0]['resources']=[{'id':'RES-A','role':'research'}]*2
        with self.assertRaises(ValueError): backfill([res()],cols,RULES)

class CompactTests(unittest.TestCase):
    def test_document_direct_pointer_and_final_title(self):
        r=res(kind='document',title='Old',documentId='DOC-A')
        d={'resourceId':'RES-A','documentId':'DOC-A','driveId':'drive_A','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','displayTitle':'Actual','sourceStatus':'PENDING_ORIGINAL_RETRIEVAL'}
        idx=build_compact([r],[d],[],[])
        row=idx['resources'][0]
        self.assertEqual(row['title'],'Actual')
        self.assertEqual(row['sourcePointer']['documentId'],'DOC-A')
        self.assertEqual(row['sourcePointer']['driveId'],'drive_A')
        self.assertEqual(validate_compact(idx,[r],[d],[],[]),[])

    def test_unverified_summary_does_not_gain_source_grounding(self):
        r=res(summary='Unknown summary',reviewState='Reviewed')
        idx=build_compact([r],[],[],[])
        self.assertIsNone(idx['resources'][0]['derivedSummary'])
        self.assertNotIn('thumbnail',str(idx['resources']))

    def test_source_grounded_derived_summary_is_marked(self):
        r=res(derivedSummary={'text':'Read source summary','classification':'source-grounded-derived','basis':['https://example.com/RES-A']})
        idx=build_compact([r],[],[],[])
        self.assertEqual(idx['resources'][0]['derivedSummary']['classification'],'source-grounded-derived')
        self.assertEqual(validate_compact(idx,[r],[],[],[]),[])
        idx['resources'][0]['thumbnail']='private'
        self.assertTrue(validate_compact(idx,[r],[],[],[]))

    def test_source_summary_cannot_carry_private_nested_basis(self):
        r=res(derivedSummary={'text':'Unverified','classification':'source-grounded-derived','basis':[{'token':'private'}]})
        self.assertIsNone(build_compact([r],[],[],[])['resources'][0]['derivedSummary'])

    def test_dangling_graph_and_injected_private_pointer_fail(self):
        r=res();idx=build_compact([r],[],[],[])
        idx['resources'][0]['collections']=['COL-missing']
        self.assertTrue(validate_compact(idx,[r],[],[],[]))
        idx=build_compact([r],[],[],[]);idx['resources'][0]['sourcePointer']['token']='private'
        self.assertTrue(validate_compact(idx,[r],[],[],[]))

if __name__=='__main__':unittest.main()

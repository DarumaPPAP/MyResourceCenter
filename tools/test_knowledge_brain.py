import copy
import json
import tempfile
from pathlib import Path
import unittest
from collection_assignment import evaluate, backfill, new_collection_candidates, relation_candidates, merge_candidate_queue, normalize
from knowledge_brain import build_compact, validate_compact
from build_knowledge_brain import build
from validate_knowledge_brain import validate_data

RULES={'COL-OIT':{'anchors':['OIT','AVBOIT','Order Independent Transparency'],'support':['Transparency','Voxel','Blending'],'category':'Rendering'},'COL-VOL':{'anchors':['VolumetricRendering'],'support':['Transparency','Froxel'],'category':'Rendering'}}
COLS=[{'id':'COL-OIT','title':'OIT','description':'Reading guide','topics':['OIT','Transparency'],'resources':[]},{'id':'COL-VOL','title':'Volumetrics','description':'Reading guide','topics':['VolumetricRendering'],'resources':[]}]

def res(key='RES-A',**kw):
    return {'id':key,'kind':'website','title':'Resource','url':'https://example.com/'+key,'category':'Tech','tags':[],'topics':[],**kw}

class AssignmentTests(unittest.TestCase):
    def test_builder_preserves_domains_from_private_presentation_index(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);catalog=root/'catalog';catalog.mkdir()
            def write(name,value):
                (catalog/name).write_text(json.dumps(value))
            resource={'id':'RES-DOC','kind':'document','documentId':'DOC-A','title':'Title','tags':[],'url':'https://drive.google.com/file/d/drive_A/view'}
            identity={'resourceId':'RES-DOC','documentId':'DOC-A','driveId':'drive_A','canonicalUrl':resource['url'],
                      'displayTitle':'Title','sourceFormat':'PDF','thumbnail':None,'engine':'General','level':'unknown',
                      'tags':[],'domains':['AI'],'sourceStatus':'PENDING_SOURCE_VERIFICATION','publicationState':'public-metadata-approved',
                      'titleProvenance':'legacy-input','thumbnailStatus':'PENDING_ORIGINAL_RETRIEVAL'}
            write('resources.json',{'shards':['resources-00.json']});write('resources-00.json',[resource])
            write('document-identities.json',[identity])
            write('document-presentation.json',[{'resourceId':'RES-DOC','documentId':'DOC-A','domains':['Graphics']}])
            write('collections.json',[]);write('collection-rules.json',{});write('collection-assignment-candidates.json',[])
            write('collection-candidates.json',[]);write('relation-candidates.json',[]);write('relations.json',[])
            write('taxonomy.json',{'tags':[],'domains':{'Graphics':{'displayName':'Graphics'},'AI':{'displayName':'AI'}}})
            build(root)
            result=json.loads((catalog/'document-presentation.json').read_text())
            self.assertEqual(result[0]['domains'],['Graphics'])

    def test_language_tag_normalization_keeps_csharp_and_cpp_distinct(self):
        self.assertEqual(normalize('C#'),'c#')
        self.assertEqual(normalize('C++'),'c++')
        self.assertNotEqual(normalize('C#'),normalize('C++'))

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
        resources=[res('RES-'+c,tags=['FluidSimulation','APIC'],title=title) for c,title in zip(
            'ABC',['Fluid simulation basics','Fluid simulation implementation','Fluid simulation production case study'])]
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

class CollectionCandidateQualityTests(unittest.TestCase):
    def cluster(self, titles, topic='FluidSimulation', **metadata):
        return [res('RES-'+str(i), title=title, tags=[topic], **metadata) for i,title in enumerate(titles)]

    def build_candidate_fixture(self, resources, collections, rules):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);catalog=root/'catalog';catalog.mkdir()
            for name,value in {
                'resources.json':{'shards':['resources-00.json']},
                'resources-00.json':resources,'collections.json':collections,
                'collection-rules.json':rules,'relations.json':[],
                'taxonomy.json':{'tags':['FluidSimulation','Audio','Graphics']},
            }.items():
                (catalog/name).write_text(json.dumps(value))
            build(root)
            self.assertEqual(json.loads((catalog/'collections.json').read_text()),collections)
            return json.loads((catalog/'collection-candidates.json').read_text())

    def test_unrelated_canonical_membership_does_not_block_new_topic_candidate(self):
        resources=self.cluster(['Fluid basics','Fluid implementation','Fluid production case study'])
        collections=[{'id':'COL-OTHER','topics':['Audio'],
                      'resources':[{'id':r['id'],'role':'overview'} for r in resources]}]
        queue=self.build_candidate_fixture(resources,collections,{'COL-OTHER':{'anchors':['Audio']}})
        self.assertEqual(len(queue),1)
        self.assertEqual(queue[0]['members'],sorted(r['id'] for r in resources))
        self.assertEqual([s['role'] for s in queue[0]['suggestedReadingPath']],
                         ['foundation','implementation','production-case'])

    def test_existing_canonical_topic_blocks_duplicate_new_collection(self):
        incoming=self.cluster(['Fluid basics','Fluid implementation','Fluid production case study'])
        existing=[{**r,'id':r['id']+'-old'} for r in incoming]
        collections=[{'id':'COL-FLUID','topics':['FluidSimulation'],
                      'resources':[{'id':r['id'],'role':role} for r,role in zip(
                          existing,['foundation','implementation','production-case'])]}]
        self.assertEqual(self.build_candidate_fixture(existing+incoming,collections,
                         {'COL-FLUID':{'anchors':['FluidSimulation']}}),[])

    def test_specific_anchor_blocks_duplicate_but_support_and_generic_scope_do_not(self):
        resources=self.cluster(['Fluid basics','Fluid implementation','Fluid production case study'])
        collection={'id':'COL-OTHER','topics':['Graphics'],'resources':[]}
        for rule,expected in [({'anchors':['Fluid Simulation']},0),
                              ({'anchors':['Graphics'],'support':['FluidSimulation']},1)]:
            with self.subTest(rule=rule):
                before=copy.deepcopy((resources,collection,rule))
                queue=new_collection_candidates(resources,[],{'FluidSimulation'},
                    collections=[collection],rules={'COL-OTHER':rule})
                self.assertEqual(len(queue),expected)
                self.assertEqual((resources,collection,rule),before)

    def test_three_overviews_do_not_form_a_reading_guide(self):
        resources=self.cluster(['Fluid overview','Fluid overview part 2','Fluid overview part 3'])
        self.assertEqual(new_collection_candidates(resources,[],{'FluidSimulation'}),[])

    def test_foundation_implementation_production_have_evidence_and_order(self):
        resources=self.cluster(['Fluid production case study','Fluid implementation','Fluid basics'])
        before=copy.deepcopy(resources)
        queue=new_collection_candidates(resources,[],{'FluidSimulation'})
        self.assertEqual(len(queue),1)
        candidate=queue[0]
        path=candidate['suggestedReadingPath']
        self.assertEqual([p['role'] for p in path],['foundation','implementation','production-case'])
        self.assertEqual([p['id'] for p in path],['RES-2','RES-1','RES-0'])
        self.assertEqual(candidate['progressionReason']['roleOrder'],['foundation','implementation','production-case'])
        self.assertTrue(candidate['progressionReason']['reason'])
        evidence={e['resourceId']:e for e in candidate['roleEvidence']}
        for step in path:
            self.assertEqual(evidence[step['id']]['role'],step['role'])
            self.assertTrue(evidence[step['id']]['evidence'])
            self.assertTrue(all(e['field']=='title' and e['matched'] for e in evidence[step['id']]['evidence']))
        self.assertEqual(candidate['status'],'pending-review')
        self.assertEqual(resources,before)
        self.assertEqual(new_collection_candidates(list(reversed(resources)),[],{'FluidSimulation'}),queue)

    def test_generic_topics_do_not_form_candidates_even_with_role_diversity(self):
        for topic in ['Unity','Graphics','AI','Tools','Implementation','Overview','Research']:
            with self.subTest(topic=topic):
                resources=self.cluster(['Basics','Implementation','Production case study'],topic)
                self.assertEqual(new_collection_candidates(resources,[],{topic}),[])

    def test_unclassified_members_cannot_receive_default_overview(self):
        resources=self.cluster(['Fluid basics','Fluid implementation','Fluid notes'])
        self.assertEqual(new_collection_candidates(resources,[],{'FluidSimulation'}),[])

    def test_only_supported_members_are_proposed(self):
        resources=self.cluster(['Fluid basics','Fluid implementation','Fluid production case study','Unknown notes'])
        queue=new_collection_candidates(resources,[],{'FluidSimulation'})
        self.assertEqual(queue[0]['members'],['RES-0','RES-1','RES-2'])

    def test_untrusted_summary_and_wrong_basis_cannot_supply_role_diversity(self):
        for summary in [
            {'summary':'Fluid implementation'},
            {'derivedSummary':{'text':'Fluid implementation','classification':'metadata-only','basis':['https://example.com/RES-2']}},
            {'derivedSummary':{'text':'Fluid implementation','classification':'source-grounded-derived','basis':['https://other.example/source']}},
            {'derivedSummary':{'text':'Fluid implementation','classification':'source-grounded-derived','basis':[{'token':'private'}]}},
        ]:
            with self.subTest(summary=summary):
                resources=self.cluster(['Fluid overview','Fluid overview part 2','Fluid notes'])
                resources[2].update(summary)
                self.assertEqual(new_collection_candidates(resources,[],{'FluidSimulation'}),[])

    def test_trusted_summary_supplies_role_with_source_basis(self):
        resources=self.cluster(['Fluid overview','Fluid overview part 2','Fluid notes'])
        resources[2]['derivedSummary']={'text':'Fluid implementation','classification':'source-grounded-derived',
            'basis':['https://example.com/RES-2']}
        candidate=new_collection_candidates(resources,[],{'FluidSimulation'})[0]
        self.assertIn('roleEvidence',candidate)
        evidence=next(e for e in candidate['roleEvidence'] if e['resourceId']=='RES-2')
        self.assertEqual(evidence['role'],'implementation')
        self.assertEqual(evidence['evidence'][0]['field'],'derivedSummary')
        self.assertEqual(evidence['evidence'][0]['basis'],['https://example.com/RES-2'])

    def test_role_tags_supply_independent_evidence(self):
        resources=self.cluster(['One','Two','Three'])
        for resource,tag in zip(resources,['Basics','Implementation','ProductionCase']):resource['tags'].append(tag)
        candidate=new_collection_candidates(resources,[],{'FluidSimulation'})[0]
        self.assertEqual({s['role'] for s in candidate['suggestedReadingPath']},{'foundation','implementation','production-case'})
        self.assertTrue(all(e['evidence'][0]['field']=='tags' for e in candidate['roleEvidence']))

    def test_game_production_talk_requires_named_title_and_engine_corroboration(self):
        resources=self.cluster(['Ray tracing basics','Ray tracing implementation','Ray tracing the world of Example Adventure'], 'RayTracing')
        self.assertEqual(new_collection_candidates(resources,[],{'RayTracing'}),[])
        resources[2]['engine']='Custom Engine / Example Adventure'
        candidate=new_collection_candidates(resources,[],{'RayTracing'})[0]
        evidence=next(e for e in candidate['roleEvidence'] if e['resourceId']=='RES-2')
        self.assertEqual(evidence['role'],'production-case')
        self.assertEqual({e['field'] for e in evidence['evidence']},{'title','engine'})

    def test_role_label_alone_is_not_a_domain_cluster(self):
        resources=self.cluster(['Basics','Production case study','Overview'],'Algorithm')
        self.assertEqual(new_collection_candidates(resources,[],{'Algorithm'}),[])

    def test_game_corroboration_cannot_match_engine_name_substrings(self):
        resources=self.cluster(['Ray tracing basics','Ray tracing overview','Rendering the world of Control'], 'RayTracing')
        resources[2]['engine']='Unity / controller pipeline'
        queue=new_collection_candidates(resources,[],{'RayTracing'})
        self.assertEqual(queue,[])

    def test_engine_and_level_without_title_or_tag_support_do_not_create_roles(self):
        resources=self.cluster(['One','Two','Three'])
        for resource,label in zip(resources,['foundation','implementation','production']):
            resource.update(engine='Production Engine',level=label)
        self.assertEqual(new_collection_candidates(resources,[],{'FluidSimulation'}),[])

    def test_review_history_survives_regeneration_and_removed_candidates(self):
        resources=self.cluster(['Fluid basics','Fluid implementation','Fluid production case study'])
        generated=new_collection_candidates(resources,[],{'FluidSimulation'})
        for status in ['approved','rejected']:
            with self.subTest(status=status):
                existing=copy.deepcopy(generated)
                existing[0].update(status=status,reviewReason='human decision',reviewedAt='2026-09-30')
                rebuilt=merge_candidate_queue(generated,existing)
                self.assertEqual(rebuilt[0]['id'],existing[0]['id'])
                self.assertEqual(rebuilt[0]['status'],status)
                self.assertIn('reviewReason',rebuilt[0])
                self.assertEqual(rebuilt[0]['reviewReason'],'human decision')
                self.assertEqual(rebuilt[0]['reviewedAt'],'2026-09-30')
                removed=new_collection_candidates(self.cluster(['Fluid overview']*3),[],{'FluidSimulation'})
                self.assertEqual(merge_candidate_queue(removed,existing),existing)

class CompactTests(unittest.TestCase):
    def test_category_is_a_website_routing_field_and_null_for_documents(self):
        for category in ('Tech','Idea'):
            website=res(category=category);idx=build_compact([website],[],[],[])
            self.assertEqual(idx['resources'][0]['category'],category)
            self.assertEqual(validate_compact(idx,[website],[],[],[]),[])
        document=res(kind='document',documentId='DOC-A')
        identity={'resourceId':document['id'],'documentId':'DOC-A','driveId':'drive_A','canonicalUrl':'https://drive.google.com/file/d/drive_A/view','displayTitle':'Document','sourceStatus':'PENDING_ORIGINAL_RETRIEVAL'}
        self.assertIsNone(build_compact([document],[identity],[],[])['resources'][0]['category'])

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

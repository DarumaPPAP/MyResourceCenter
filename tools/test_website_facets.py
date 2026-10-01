import sys
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from website_facets import build_candidate_state, normalize_author, project_approved_facets, website_host


def website(resource_id, host='example.com', authors=('Alice',), visibility='public-metadata'):
    return {
        'id': resource_id,
        'kind': 'website',
        'canonicalUrl': f'https://{host}/articles/{resource_id}',
        'publisher': 'Example Site',
        'authors': list(authors),
        'visibility': visibility,
    }


class WebsiteFacetTests(unittest.TestCase):
    def write_catalog(self, root):
        catalog=root/'catalog';catalog.mkdir(parents=True)
        rows=[website(f'RES-{i}') for i in range(4)]
        resources=[{'id':row['id'],'kind':'website','visibility':'public-metadata'} for row in rows]
        for name,value in {
            'websites.json':{'shards':['websites-01.json']},'websites-01.json':rows,
            'resources.json':{'shards':['resources-01.json']},'resources-01.json':resources,
            'website-facet-approvals.json':{'schemaVersion':'1.0.0','sites':[],'authors':[]},
            'website-facet-candidates.json':[],
        }.items():
            (catalog/name).write_text(json.dumps(value),encoding='utf-8')
        return catalog

    def run_manager(self,root,*args):
        script=Path(__file__).with_name('manage_website_facets.py')
        return subprocess.run([sys.executable,str(script),'--root',str(root),*args],capture_output=True,text=True)

    def test_hostname_is_canonical_and_credential_urls_are_rejected(self):
        self.assertEqual(website_host('https://WWW.Example.com/path'), 'www.example.com')
        self.assertEqual(website_host('https://faß.de/article'), 'xn--fa-hia.de')
        for value in ('javascript:alert(1)', 'https://user:pass@example.com/a', 'https:///missing-host'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                website_host(value)

    def test_author_comparison_normalizes_nfkc_whitespace_and_case(self):
        self.assertEqual(normalize_author('  Ａlice\t Smith  '), 'alice smith')
        self.assertEqual(normalize_author('佐藤　花子'), '佐藤 花子')

    def test_site_and_author_need_four_distinct_public_registrations(self):
        rows=[website(f'RES-{i}', authors=('Ａlice', 'alice')) for i in range(1,4)]
        approvals={'schemaVersion':'1.0.0','sites':[],'authors':[]}
        self.assertEqual(build_candidate_state(rows,approvals,[],today='2026-10-01'),[])
        rows.append(website('RES-4',authors=('Alice',)))
        candidates=build_candidate_state(rows,approvals,[],today='2026-10-01')
        self.assertEqual([(x['kind'],x['key'],x['count'],x['status']) for x in candidates],[
            ('author','alice',4,'pending'),('site','example.com',4,'pending')])

    def test_host_candidate_uses_the_most_common_publisher_label(self):
        rows=[website(f'RES-{i}',host='zenn.dev') for i in range(1,8)]
        for row in rows:
            row['publisher']='Zenn'
        for row in rows[4:]:
            row['publisher']='AI Shift Tech Blog'
        existing=[{'id':'SITE-old','kind':'site','key':'zenn.dev','displayName':'AI Shift Tech Blog','count':7,'status':'pending','firstQualifiedAt':'2026-09-01'}]
        candidate=next(item for item in build_candidate_state(rows,{'sites':[],'authors':[]},existing) if item['kind']=='site')
        self.assertEqual((candidate['count'],candidate['displayName']),(7,'Zenn'))
        self.assertEqual((candidate['id'],candidate['firstQualifiedAt']),('SITE-old','2026-09-01'))

    def test_private_rows_do_not_create_public_candidates(self):
        rows=[website(f'RES-{i}',visibility='private') for i in range(4)]
        self.assertEqual(build_candidate_state(rows,{'sites':[],'authors':[]},[],today='2026-10-01'),[])

    def test_approved_and_rejected_facets_are_not_recreated_as_pending(self):
        rows=[website(f'RES-{i}') for i in range(4)]
        approvals={'sites':[{'key':'example.com','displayName':'Example Site'}],'authors':[]}
        rejected=[{'id':'SITE-x','kind':'site','key':'other.example','displayName':'Other','count':3,'status':'rejected','firstQualifiedAt':'2026-09-01'}]
        rows.extend(website(f'RES-O-{i}',host='other.example') for i in range(4))
        candidates=build_candidate_state(rows,approvals,rejected,today='2026-10-01')
        self.assertNotIn(('site','example.com'),{(x['kind'],x['key']) for x in candidates})
        self.assertEqual(next(x for x in candidates if x['key']=='other.example')['status'],'rejected')

    def test_approved_facets_below_threshold_are_not_projected(self):
        rows=[website('RES-1',authors=('Alice',)),website('RES-2',host='other.example',authors=('Bob',))]
        approvals={'schemaVersion':'1.0.0','sites':[{'key':'example.com','displayName':'Example'}],
                   'authors':[{'key':'alice','displayName':'Alice'}]}
        self.assertEqual(project_approved_facets(rows,approvals),{
            'schemaVersion':'1.0.0','sites':[], 'authors':[]})

    def test_approved_facets_are_rechecked_against_four_live_websites(self):
        rows=[website(f'RES-{i}') for i in range(1,5)]
        approvals={'schemaVersion':'1.0.0','sites':[{'key':'example.com','displayName':'Example'}],
                   'authors':[{'key':'alice','displayName':'Alice'}]}
        facets=project_approved_facets(rows,approvals)
        self.assertEqual(len(facets['sites']),1)
        self.assertEqual(len(facets['authors']),1)
        self.assertEqual(project_approved_facets(rows[:3],approvals),{
            'schemaVersion':'1.0.0','sites':[], 'authors':[]})

    def test_explicit_cli_approval_promotes_a_pending_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);catalog=self.write_catalog(root)
            rebuilt=self.run_manager(root,'rebuild')
            self.assertEqual(rebuilt.returncode,0,rebuilt.stderr)
            candidates=json.loads((catalog/'website-facet-candidates.json').read_text())
            self.assertIn(('site','example.com'),{(x['kind'],x['key']) for x in candidates})
            approved=self.run_manager(root,'approve','--kind','site','--key','example.com','--display-name','Example Platform')
            self.assertEqual(approved.returncode,0,approved.stderr)
            approvals=json.loads((catalog/'website-facet-approvals.json').read_text())
            self.assertEqual(approvals['sites'][0]['key'],'example.com')
            self.assertEqual(approvals['sites'][0]['displayName'],'Example Platform')
            self.assertFalse(any(x['kind']=='site' for x in json.loads((catalog/'website-facet-candidates.json').read_text())))

    def test_approval_rebuilds_stale_candidate_count_before_promoting(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);catalog=self.write_catalog(root)
            self.assertEqual(self.run_manager(root,'rebuild').returncode,0)
            (catalog/'websites-01.json').write_text(json.dumps([website(f'RES-{i}') for i in range(3)]))
            result=self.run_manager(root,'approve','--kind','site','--key','example.com')
            self.assertEqual(result.returncode,2)
            approvals=json.loads((catalog/'website-facet-approvals.json').read_text())
            self.assertEqual(approvals['sites'],[])

    def test_rejected_candidate_stays_rejected_until_explicit_reopen(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);catalog=self.write_catalog(root)
            self.assertEqual(self.run_manager(root,'rebuild').returncode,0)
            rejected=self.run_manager(root,'reject','--kind','site','--key','example.com')
            self.assertEqual(rejected.returncode,0,rejected.stderr)
            self.assertEqual(self.run_manager(root,'rebuild').returncode,0)
            candidate=next(x for x in json.loads((catalog/'website-facet-candidates.json').read_text()) if x['kind']=='site')
            self.assertEqual(candidate['status'],'rejected')
            reopened=self.run_manager(root,'reopen','--kind','site','--key','example.com')
            self.assertEqual(reopened.returncode,0,reopened.stderr)
            candidate=next(x for x in json.loads((catalog/'website-facet-candidates.json').read_text()) if x['kind']=='site')
            self.assertEqual(candidate['status'],'pending')


if __name__ == '__main__':
    unittest.main()

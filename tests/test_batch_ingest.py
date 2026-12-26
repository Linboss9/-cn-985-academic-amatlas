import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from atlas_storage import load_atlas
from batch_ingest import stage, read_batch, digest, FORMAT


class BatchIngestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.atlas=load_atlas(ROOT/'data/atlas.json')
        cls.old=next(p for p in cls.atlas['people'] if p['person_id']=='bit-jiang-lan')

    def fixture(self):
        # Synthetic test only. Reuse canonical shape; never publish a synthetic record.
        p=copy.deepcopy(self.old)
        p['person_id']='bit-fixture-test'
        p['name']='合成测试记录'
        p['data_batch_id']='fixture-batch'
        return dict(format=FORMAT,batch_id='fixture-batch',school_id='bit',
                    retrieved_at='2026-12-26',base_commit='0'*40,selection='synthetic test',
                    metrics=dict(minutes=1,discovered=1,reviewed=1,pending=0),
                    org_units=[],people=[p],revisions=[])

    def test_additive_and_preserves_existing(self):
        b=self.fixture()
        snapshot=digest(self.atlas)
        a,report=stage(self.atlas,b)
        self.assertEqual(digest(self.atlas), snapshot)
        self.assertEqual(a['people'][:-1],self.atlas['people'])
        self.assertEqual(report['added'],1)
        self.assertEqual(report['total'],len(self.atlas['people'])+1)
        with self.assertRaisesRegex(ValueError,'Already imported'):
            stage(a,b)

    def test_reject_duplicate_id_or_name(self):
        for key,value in [('person_id',self.old['person_id']),('name',self.old['name'])]:
            b=self.fixture();b['people'][0][key]=value
            with self.assertRaises(ValueError):stage(self.atlas,b)

    def test_reviewed_distinct_requires_exact_record_pair(self):
        b=self.fixture();p=b['people'][0];p['name']=self.old['name']
        decision=(p['person_id'],digest(p),self.old['person_id'],digest(self.old))
        a,report=stage(self.atlas,b,reviewed_distinct=[decision])
        self.assertEqual(report['added'],1)
        self.assertEqual(a['people'][:-1],self.atlas['people'])
        p['listed_title']='changed after review'
        with self.assertRaisesRegex(ValueError,'Same-name'):
            stage(self.atlas,b,reviewed_distinct=[decision])
        with self.assertRaisesRegex(ValueError,'Same-name'):
            stage(self.atlas,b)

    def test_source_binding_and_privacy(self):
        b=self.fixture();b['people'][0]['education'][0]['source_url']='https://example.invalid/'
        with self.assertRaisesRegex(ValueError,'Source mismatch'):stage(self.atlas,b)
        b=self.fixture();b['people'][0]['email']='test@example.invalid'
        with self.assertRaisesRegex(ValueError,'personal field'):stage(self.atlas,b)

    def test_revision_stale_and_valid(self):
        b=self.fixture();b['people']=[]
        p=copy.deepcopy(self.old)
        p['unknowns']=p.get('unknowns',[])+['fixture only']
        b['revisions']=[dict(person_id=p['person_id'],expected_sha256='0'*64,replacement=p,reason='fixture')]
        with self.assertRaisesRegex(ValueError,'Stale revision'):stage(self.atlas,b)
        b['revisions'][0]['expected_sha256']=digest(self.old)
        a,r=stage(self.atlas,b)
        self.assertEqual(r['revised'],1);self.assertEqual(len(a['people']),len(self.atlas['people']))
        self.assertEqual(next(v for v in a['people'] if v['person_id']==p['person_id']),p)

    def test_exact_filename_and_duplicate_json(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'fixture-batch.json';p.write_text(json.dumps(self.fixture()),encoding='utf-8')
            self.assertEqual(read_batch(p)['batch_id'],'fixture-batch')
            p.write_text('{"format":"x","format":"y"}')
            with self.assertRaisesRegex(ValueError,'Duplicate JSON key'):read_batch(p)


if __name__=='__main__':unittest.main()

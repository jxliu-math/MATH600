import json, sqlite3, subprocess, sys, tempfile, unittest
from pathlib import Path
import library as lib
import teaching, sample_course

seed=json.loads((lib.ROOT/'seed.json').read_text(encoding='utf8'))
def fixture(db):
    for x in seed:
        lib.register(db,x)
    for i in ['one','two','three']:
        lib.register(db,dict(type='problem',id=i,name='Test '+i,statement='测试',msc=['35J60']))
    lib.register(db,dict(id='shared',main='one',grade='A',title='Shared',authors='Tester',year=2001,
        summary='测试',url='https://example.org/shared',reason='测试',related={'two':dict(role='other')}))
    notes={}
    for op in sample_course.example():
        teaching.apply(db,notes,op)
    folder=Path(db.execute('pragma database_list').fetchone()[2]).parent.relative_to(lib.ROOT)
    lib.export(db,folder,notes)
    lib.register(db,dict(id='special',grade='B',bs=True,user_authorized=True,title='Exchange',authors='Tester',year=2003,
        summary='测试',url='https://example.org/special',reason='测试',main='three'))
    lib.register(db,paper)
    lib.register(db,dict(paper,id='cmain',main='one',url='https://example.org/cmain'))
paper=dict(id='pending',grade='C',title='Pending',authors='Tester',year=2002,summary='仅在\n测试条件下',url='https://example.org/pending',msc=['35J60','53C21'])

class PhaseOne(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=lib.ROOT/'tests')
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)
        self.folder=self.path.relative_to(lib.ROOT)
        self.db=lib.connect(self.folder)
        self.addCleanup(self.db.close)
        with self.db:
            lib.init(self.db)
            fixture(self.db)
            lib.export(self.db,self.folder)

    def add(self,**kwargs):
        with self.db:
            return lib.register(self.db,kwargs)

    def test_tree(self):
        self.assertEqual([len(lib.rows(self.db,'select code from msc where length(code)=?',n)) for n in [2,3,5]],[63,534,6006])
        self.assertEqual(lib.catalog(self.db,'微分几何')[0]['code'],'53')
        self.assertTrue(lib.catalog(self.db,'Number theory'))
        for code in ['35','35J','35J60']:
            self.assertEqual(lib.query(self.db,msc=code)['counts'],dict(A=1,B=1,C=2))
        self.assertRaises(ValueError,self.add,**dict(paper,id='bad',url='https://example.org/bad',msc=['99Q00']))

    def test_shared(self):
        self.assertEqual(lib.lookup(self.db,'GRH'),'rh')
        self.assertEqual(lib.query(self.db,problem='two')['problems']['two']['representative'],'shared')
        self.assertEqual(lib.query(self.db,problem='正质量定理')['problems']['pmt']['representative'],None)
        self.assertRaises(sqlite3.IntegrityError,self.add,type='representative',problem='pmt',doc='lee-parker',reason='test')
        self.assertRaisesRegex(ValueError,'已有代表',self.add,**dict(seed[3],id='duplicate',main='山边问题',url='https://example.org/d'))
        self.add(**dict(seed[3],id='independent',main='three',url='https://example.org/i'))
        self.assertEqual(lib.query(self.db,msc='35')['counts']['A'],2)

    def test_replace(self):
        self.add(**dict(seed[3],id='new',replace='lee-parker',url='https://example.org/new'))
        p=lib.query(self.db,problem='yamabe')['problems']['yamabe']
        self.assertEqual(p['representative'],'new')
        self.assertEqual(p['history'][-1]['old_doc'],'lee-parker')
        self.assertEqual(self.db.execute('pragma integrity_check').fetchone()[0],'ok')

    def test_identifier(self):
        self.add(grade='B',url='https://arxiv.org/pdf/2604.08473v3.pdf',doi='https://doi.org/10.1234/XX')
        self.add(grade='B',url='https://doi.org/10.1234/xx')
        d=lib.query(self.db,q='2604.08473')['papers']
        self.assertEqual((len(d),d[0]['version'],len(d[0]['versions'])),(1,3,2))

    def test_policies(self):
        self.assertEqual(self.add(grade='D'),'skipped')
        self.assertRaises(ValueError,self.add,grade='B',bs=True)
        self.assertEqual(lib.query(self.db,grade='B-S')['papers'][0]['grade'],'B')
        file=self.path/'C.tsv'
        self.assertEqual(len(file.read_text(encoding='utf8').splitlines()),2)
        file.write_text('manual')
        self.assertRaises(ValueError,lib.export,self.db,self.folder)
        self.assertEqual(file.read_text(),'manual')

    def test_cli(self):
        def call(*args,payload=None):
            r=subprocess.run([sys.executable,'-B','math600.py',*args,'--root',str(self.folder)],input=json.dumps(payload),capture_output=True,encoding='utf8',cwd=lib.ROOT)
            result=json.loads(r.stdout)
            self.assertEqual(r.returncode,0 if result['ok'] else 1)
            return result
        self.assertFalse(call('query','--problem','unknown')['ok'])
        self.assertTrue(call('register',payload=[dict(paper,id='added',url='https://example.org/added'),dict(grade='D')])['ok'])
        self.assertEqual(call('query','--msc','35')['result']['counts']['C'],3)
        self.assertEqual(len((self.path/'C.tsv').read_text(encoding='utf8').splitlines()),3)
        self.assertEqual(call('query','--q','Parker')['result']['counts']['A'],1)

if __name__=='__main__':
    unittest.main()

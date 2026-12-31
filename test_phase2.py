import unittest, tempfile, json, subprocess, sys, sqlite3
from pathlib import Path
from copy import deepcopy
import library as lib
import teaching, sample_course
from test_phase1 import seed

class PhaseTwo(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=lib.ROOT/'tests')
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)
        self.folder=self.path.relative_to(lib.ROOT)
        self.db=lib.connect(self.folder)
        self.addCleanup(self.db.close)
        with self.db:
            lib.init(self.db)
            for x in seed:
                lib.register(self.db,x)
            lib.register(self.db,dict(type='problem',id='extra',name='模拟独立问题',statement='模拟',msc=['53C21']))
            self.db.execute("insert into links(doc,problem,role) values('lee-parker','extra','other')")
            lib.export(self.db,self.folder)
        self.plan,self.first,self.second,self.review=sample_course.example('lee-parker','yamabe','extra','pmt')
        self.first['page']=4
        self.first['papers']=['brendle-wang']

    def cli(self,action,*args,payload=None,success=True):
        r=subprocess.run([sys.executable,'-B','math600.py',action,'--root',str(self.folder),*args],
            input=json.dumps(payload),capture_output=True,encoding='utf8',cwd=lib.ROOT)
        obj=json.loads(r.stdout)
        self.assertEqual(obj['ok'],success,obj)
        self.assertEqual(r.returncode,int(not success))
        return obj.get('result',obj.get('error'))

    def study(self,*ops):
        with self.db:
            notes={}
            for op in ops:
                teaching.apply(self.db,notes,op)
            lib.export(self.db,self.folder,notes)

    def test_cli_complete_and_restart(self):
        saved=self.cli('study',payload=[self.plan,self.first])
        self.assertTrue(saved['backup']['verified'])
        result=self.cli('courses','--problem','山边问题')[0]
        self.assertEqual((result['state'],result['used']),('进行中',95))
        self.assertEqual(self.cli('check','--problem','PMT')['coverage'],'未评估')
        self.cli('study',payload=self.second)
        self.assertEqual(self.cli('courses')[0]['state'],'待验收')
        self.review['assessments'][1]['monitor']=True
        saved=self.cli('study',payload=self.review)
        self.assertEqual(saved['backup']['name'],'latest-data.zip')
        self.assertEqual(self.cli('queue')['queue'][0]['problem'],'extra')
        result=self.cli('query','--problem','extra')
        self.assertEqual(result['problems']['extra']['representative'],'lee-parker')
        self.assertEqual(result['courses'][0]['state'],'已完成')
        pmt=self.cli('check','--problem','正质量定理')
        self.assertEqual((pmt['coverage'],pmt['representative']),('部分覆盖',None))
        self.assertEqual(len(list(self.path.rglob('A.md'))),1)
        self.assertIn('#page=4',self.cli('note','--path','courses/seminar/Session-01.md')['markdown'])
        self.assertIn('小课 2',(self.path/'problems/extra/index.md').read_text(encoding='utf8'))
        self.assertEqual(self.db.execute('pragma integrity_check').fetchone()[0],'ok')
        self.assertFalse(self.db.execute('pragma foreign_key_check').fetchall())

    def test_compact(self):
        self.study(self.plan,self.first,self.second)
        self.cli('compact','--target','seminar',success=False)
        self.study(self.review)
        args=('compact','--target','seminar')
        self.assertEqual(self.cli('courses')[0]['stage'],'待确认归档')
        plan=self.cli(*args)
        self.cli(*args,'--confirmed-archive','wrong',success=False)
        self.assertEqual(len(list(self.path.rglob('Session-*.md'))),2)
        a=(self.path/plan['archive']).read_bytes()
        result=self.cli(*args,'--confirmed-archive',plan['digest'])
        self.assertEqual(result['removed'],2)
        self.assertEqual(self.cli('courses')[0]['stage'],'已结课')
        self.assertNotIn('## 课次',(self.path/plan['index']).read_text('utf8'))
        self.assertFalse(list(self.path.rglob('Session-*.md')))
        self.assertEqual((self.path/plan['archive']).read_bytes(),a)
        self.assertNotIn('Session-',(self.path/plan['index']).read_text('utf8'))
        self.assertEqual(self.cli('courses')[0]['used'],185)
        self.assertIn('brendle-wang',self.cli('courses')[0]['sessions'][0]['papers'])
        import zipfile
        with zipfile.ZipFile(lib.root_path(result['backup'])) as archive:
            self.assertFalse(any('Session-' in name for name in archive.namelist()))
            self.assertEqual(archive.read('data/'+plan['archive']),a)
        self.assertEqual(len(list((self.path/'backups').glob('*.zip'))),1)
        self.assertTrue(self.cli('backup')['verified'])
        self.assertTrue(self.cli('verify','--file',result['backup'])['verified'])

    def test_retention(self):
        self.study(self.plan,self.first,self.second)
        with self.assertRaisesRegex(ValueError,'确认大课'):
            self.study(dict(self.review,retention_confirmed=False))
        with self.assertRaisesRegex(ValueError,'快速复习'):
            self.study(dict(self.review,quick=None))
        self.study(self.review)
        text=(self.path/'notes/lee-parker/A.md').read_text('utf8')
        self.assertIn('数学思想与可迁移方法',text)
        self.assertIn('课后取舍',text)

    def test_approval_and_order(self):
        for change in [dict(lessons=['a']*11),dict(preread=False),dict(doc='brendle-wang')]:
            self.assertRaises(ValueError,self.study,dict(self.plan,**change))
        self.study(self.plan)
        self.assertRaises(ValueError,self.study,self.second)
        self.assertRaises(ValueError,self.study,dict(self.first,minutes=201))
        self.study(self.first)
        self.assertRaises(ValueError,self.study,self.first)
        self.assertRaises(ValueError,self.study,dict(self.second,minutes=106))
        extra=dict(type='extend',course='seminar',minutes=20,reason='模拟批准')
        self.assertRaises(ValueError,self.study,extra)
        self.study(dict(extra,user_approved=True),dict(self.second,minutes=125))
        self.assertEqual(teaching.courses(self.db)[0]['budget'],220)

    def test_failed_review_and_resume(self):
        self.study(self.plan,self.first)
        failed=deepcopy(self.review)
        failed.update(accepted=False,verdict='未通过',sections={'未达标原因':'核心不足','知识缺口':'证明'})
        failed['assessments'][0]['coverage']='部分覆盖'
        failed['assessments'][1]['coverage']='未评估'
        self.study(failed)
        self.assertEqual(teaching.courses(self.db)[0]['state'],'未完成')
        self.assertFalse(list(self.path.rglob('A.md')))
        self.study(self.second,self.review)
        self.assertEqual(len(teaching.check(self.db,'yamabe')['evidence_history']),2)
        self.assertEqual(len(list(self.path.rglob('Review*.md'))),1)

    def test_tool_does_not_auto_promote(self):
        self.study(self.plan,self.first,self.second)
        invalid=deepcopy(self.review)
        invalid['assessments'][-1]['coverage']='充分覆盖'
        self.assertRaises(ValueError,self.study,invalid)
        self.assertEqual(teaching.check(self.db,'yamabe')['coverage'],'未评估')
        self.assertRaises(ValueError,self.study,dict(self.review,assessments=self.review['assessments'][:1]))
        invalid['assessments'][-1].update(confirmed=True,scope='模拟完全范围',evidence='模拟独立验收')
        self.study(invalid)
        self.assertEqual(teaching.check(self.db,'pmt')['representative'],'lee-parker')
        self.assertRaises(ValueError,self.study,self.plan)

    def test_same_family_and_audit(self):
        self.study(dict(type='alias',name='加强变体',relation='stronger',problem='yamabe',reason='测试同源'))
        candidate=dict(seed[3],id='different',url='https://example.org/new',main='加强变体',msc=['11M26'])
        self.cli('register',payload=candidate,success=False)
        self.study(self.plan,self.first,self.second,self.review)
        self.assertTrue(self.cli('check','--problem','加强变体')['review_required'])
        self.cli('register',payload=dict(candidate,replace='lee-parker'),success=False)
        self.cli('register',payload=dict(candidate,grade='B',initial='A',reason='已有代表，模拟 B 门槛证据'))
        result=self.cli('query','--msc','11M26','--grade','B')
        self.assertEqual(result['papers'][0]['decisions'][0]['detail']['prior']['coverage'],'充分覆盖')
        self.assertEqual(lib.lookup(self.db,'GRH'),'rh')
        self.assertEqual(self.cli('query','--problem','加强变体')['counts']['A'],1)

    def test_reading_templates(self):
        b,bs=sample_course.readings()
        b['doc']=bs['doc']='brendle-wang'
        self.assertRaises(ValueError,self.study,bs)
        self.study(b)
        self.study(dict(type='authorize_bs',doc=b['doc'],user_authorized=True))
        self.assertRaises(ValueError,self.study,dict(bs,questions=['相同']*3))
        self.study(bs)
        self.assertIn('交流问题',(self.path/'notes/brendle-wang/B-S.md').read_text(encoding='utf8'))
        self.assertEqual(lib.query(self.db,grade='B-S')['papers'][0]['intrinsic'],'B')
        self.assertEqual(len(list(self.path.rglob('B.md'))),1)
        with self.db:
            lib.register(self.db,dict(id='brief',grade='C',authors='A',year=2020,title='Test',summary='限制\n结论',url='https://example.org/c',main='rh'))
            lib.export(self.db,self.folder)
        self.assertRaises(ValueError,self.study,dict(b,doc='brief'))
        self.assertEqual(len((self.path/'C.tsv').read_text(encoding='utf8').splitlines()),1)

    def test_link_before_plan_and_reading_reference(self):
        link=dict(type='link',problem='rh',role='tool',doc='lee-parker',reason='仅供隔离测试')
        self.study(link,self.plan)
        self.assertRaises(ValueError,self.study,link)
        self.review['assessments'].append(dict(problem='rh',coverage='已接触',scope='引用',
                                             evidence='模拟引用',gaps='未掌握'))
        self.study(self.first,self.second,self.review)
        self.assertEqual(teaching.check(self.db,'GRH')['coverage'],'已接触')
        self.assertIn('关键方法',(self.path/'problems/yamabe/index.md').read_text(encoding='utf8'))
        self.study(dict(link,doc='brendle-wang',problem='yamabe'))
        self.study(dict(sample_course.readings()[0],doc='brendle-wang'))
        self.assertIn('../../notes/lee-parker/A.md',(self.path/'notes/brendle-wang/B.md').read_text(encoding='utf8'))
        self.assertTrue(teaching.check(self.db,'山边问题')['recent'])

    def test_manual_note_and_rollback(self):
        self.study(self.plan,self.first)
        file=self.path/'courses/seminar/Session-01.md'
        file.write_text('手改',encoding='utf8')
        self.study(self.second)
        self.assertEqual(file.read_text(encoding='utf8'),'手改')
        self.cli('note','--path','../../seed.json',success=False)
        target=self.path/'notes/lee-parker/A.md'
        target.parent.mkdir(parents=True)
        target.write_text('保留',encoding='utf8')
        self.cli('study',payload=self.review,success=False)
        self.assertEqual(target.read_text(encoding='utf8'),'保留')
        self.assertEqual(teaching.courses(self.db)[0]['state'],'待验收')

    def test_v1_upgrade(self):
        old=self.path/'old'
        db=lib.connect(old.relative_to(lib.ROOT))
        db.executescript((lib.ROOT/'schema.sql').read_text(encoding='utf8'))
        db.execute("insert into problem(id,name) values('old','Original')")
        db.commit()
        db.close()
        self.cli('upgrade','--root',str(old.relative_to(lib.ROOT)))
        self.cli('upgrade','--root',str(old.relative_to(lib.ROOT)),success=False)
        for name,v in [('before-phase2.sqlite',1),('library.sqlite',3)]:
            db=sqlite3.connect(old/name)
            self.assertEqual(db.execute('pragma user_version').fetchone()[0],v)
            self.assertEqual(db.execute('select name from problem').fetchone()[0],'Original')
            db.close()

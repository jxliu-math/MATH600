import json, sqlite3, tempfile, subprocess, sys, unittest, zipfile, hashlib, copy
from pathlib import Path
from contextlib import closing
import library as lib
import teaching, sample_course, frontier as f, portable as pack

def fixture(db,folder):
    lib.init(db)
    db.execute("update settings set value='1' where key='simulation'")
    for i in range(8):
        lib.register(db,dict(type='problem',id=f'p{i}',name=f'Test problem {i}',statement='模拟',
                             aliases={f'alias{i}':'generalized'},msc=['53C21']))
    lib.register(db,dict(id='testa',grade='A',main='p0',title='Test A',url='https://example.org/a',
        authors='A',year=2000,reason='测试',summary='模拟代表',
        related={f'p{i}':dict(role='other' if i<7 else 'tool') for i in range(1,8)}))
    for doc in ('supplement','exchange'):
        lib.register(db,dict(id=doc,grade='B',main='p0',title=doc,url='https://example.org/'+doc,authors='B',
            year=2001,reason='测试',summary='模拟补充',bs=doc=='exchange',user_authorized=True))
    notes={}
    for op in sample_course.example('testa','p0','p1','p7')+sample_course.readings():
        if op['type']=='review':
            for i in range(2,7):
                op['assessments'].append(dict(op['assessments'][1],problem=f'p{i}'))
            for a in op['assessments']:
                a['monitor']=a['coverage']=='充分覆盖'
        teaching.apply(db,notes,op)
    lib.export(db,folder,notes)

def at(days):
    return (f.datetime.now(f.timezone.utc)+f.timedelta(days=days)).isoformat()

def result(task,ok=True,papers=None):
    return dict(task,type='record',ok=ok,detail='模拟',papers=papers or [])

class PhaseThree(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=lib.ROOT/'tests')
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name).relative_to(lib.ROOT)
        self.folder=self.base/'source'
        self.src=lib.ROOT/self.folder
        self.db=lib.connect(self.folder)
        self.addCleanup(self.db.close)
        with self.db:
            fixture(self.db,self.folder)
        self.paper=dict(grade='C',title='测试结果',summary='仅适用模拟条件',authors='测试',year=2026,
            url='https://arxiv.org/abs/2601.00001v1',doi='10.1000/Test')
    def cli(self,*args,cwd=lib.ROOT,payload=None):
        run=subprocess.run([sys.executable,'-B','math600.py',*args],cwd=cwd,capture_output=True,
            input=json.dumps(payload),encoding='utf8',timeout=35)
        self.assertEqual(run.returncode,0,run.stderr+run.stdout[:400])
        return json.loads(run.stdout)['result']

    def test_fair_and_gaps(self):
        self.assertRaises(ValueError,f.configure,self.db,dict(problem='p7'))
        order=[]
        for n in (1,2,3):
            tasks=f.status(self.db,3,at(n))['tasks']
            for t in tasks:
                order.append(t['problem'])
                with self.db:
                    f.record(self.db,result(t,ok=t['problem']!='p0'),at(n))
        self.assertEqual(order[:7],[f'p{i}' for i in range(7)])
        q=f.status(self.db,7,at(25))
        self.assertEqual(len(q['tasks']),7)
        self.assertTrue(all(w['representative']=='testa' for w in q['queue']))
        windows={t['problem']:t for t in q['tasks']}
        self.assertTrue(windows['p0']['since']<windows['p1']['since'])
        t=windows['p1']
        self.assertTrue(f.datetime.fromisoformat(t['until'])-f.datetime.fromisoformat(t['since'])>f.timedelta(days=21))
        self.assertRaises(ValueError,f.record,self.db,result(dict(t,since=f.timestamp(at(2)))),at(25))
        with self.db:
            f.record(self.db,result(t,False),at(25))
        self.assertRaises(ValueError,f.record,self.db,result(t),at(25))
        retry=next(r for r in f.status(self.db,7,at(30))['tasks'] if r['problem']=='p1')
        self.assertEqual(retry['since'],t['since'])
        self.assertIn('alias1',retry['keywords'])
        self.assertEqual(retry['msc'],['53C21'])
        with self.db:
            f.configure(self.db,dict(problem='alias1',enabled=False),at(30))
        self.assertFalse(any(t['problem']=='p1' for t in f.status(self.db,7,at(31))['tasks']))

    def test_results_and_versions(self):
        t,u=f.status(self.db,2,at(1))['tasks']
        with self.db:
            candidate=dict(grade='A',reason='待核实',title='候选',url='https://arxiv.org/abs/2601.12345v1')
            f.record(self.db,result(t,papers=[self.paper,dict(grade='D'),candidate,dict(candidate,url='https://arxiv.org/abs/2601.12345v2')]),at(1))
            newer=dict(self.paper,url='https://arxiv.org/pdf/2601.00001v3.pdf',doi='https://doi.org/10.1000/test')
            f.record(self.db,result(u,papers=[newer,dict(newer,grade='B',reason='更新预印本')]),at(1))
            lib.export(self.db,self.folder)
        self.assertEqual(lib.query(self.db)['counts'],{'A':1,'B':2,'C':1})
        self.assertEqual(len((self.src/'C.tsv').read_text(encoding='utf8').splitlines()),1)
        self.assertEqual(lib.query(self.db,grade='C')['papers'][0]['version'],3)
        self.assertEqual(len(f.status(self.db)['history'][0]['results']),1)
        self.assertEqual(f.status(self.db)['history'][1]['results'][1]['representative'],'testa')
        self.assertEqual(f.status(self.db)['history'][1]['results'][1]['version'],2)
        self.assertEqual(len(lib.rows(self.db,'select * from versions')),2)

    def test_restore_both_packages(self):
        with self.db:
            task=f.status(self.db,1,at(1))['tasks'][0]
            f.record(self.db,result(task,papers=[self.paper]),at(1))
            lib.export(self.db,self.folder)
            (self.src/'pdf').mkdir()
            (self.src/'pdf/testa.pdf').write_bytes(b'%PDF-1.7\n% mock only')
            pack.register_pdf(self.db,self.folder,'testa')
        for name in ('.env','key.pem','before-phase2.sqlite','private.pdf','unknown.md'):
            (self.src/name).write_text('exclude')
        self.db.execute('pragma journal_mode=wal')
        dest=self.base/'local'
        lib.root_path(dest).mkdir()
        for kind in ('data','project'):
            info=pack.backup(self.folder,kind,destination=dest)
            self.assertTrue(info['verified'])
            self.assertEqual(pack.digest(lib.root_path(info['path'])),pack.digest(lib.root_path(info['local_copy'])))
            target=self.base/('moved '+kind)
            self.cli('restore','--file',info['path'],'--target',str(target))
            self.assertRaises(ValueError,pack.restore,info['path'],target)
            root=lib.root_path(target)
            self.assertFalse((root/'data/.env').exists())
            self.assertFalse((root/'data/private.pdf').exists())
            for n in pack.managed(self.db):
                self.assertEqual((root/'data'/n).read_bytes(),(self.src/n).read_bytes())
            with closing(lib.connect(target/'data')) as other:
                self.assertEqual(lib.snapshot(self.db),lib.snapshot(other))
                self.assertEqual(f.status(self.db,now=at(2))['history'],f.status(other)['history'])
                self.assertEqual(lib.lookup(other,'alias2'),'p2')
                self.assertEqual(len(lib.rows(other,'select * from watch')),7)
                self.assertEqual(other.execute('pragma integrity_check').fetchone()[0],'ok')
            if kind=='project':
                self.assertTrue((root/'Start.cmd').is_file())
                installer=(root/'创建桌面快捷方式.cmd').read_bytes()
                self.assertNotIn(b'^\n',installer)
                self.assertEqual((root/'web/math600.ico').read_bytes(),(lib.ROOT/'web/math600.ico').read_bytes())
                self.assertIn('$$',self.cli('note','--path','notes/testa/A.md',cwd=root)['markdown'])
                self.assertEqual(self.cli('check','--problem','alias1',cwd=root)['representative'],'testa')
                self.assertEqual(len(self.cli('queue',cwd=root)['history']),1)
            else:
                self.assertFalse((root/'math600.py').exists())

    def test_reject_bad_archives(self):
        info=pack.backup(self.folder)
        with zipfile.ZipFile(lib.root_path(info['path'])) as z:
            source={n:z.read(n) for n in z.namelist()}
        old=pack.digest(self.src/'library.sqlite')
        for issue in ('damage','missing','escape','incompatible','database','schema','link','collision'):
            files=source.copy()
            manifest=json.loads(files[pack.MANIFEST])
            if issue=='damage':
                files['data/C.tsv']=b'changed'
            if issue=='missing':
                del files['data/C.tsv']
            if issue=='escape':
                files['../outside.txt']=b'no'
            if issue=='incompatible':
                manifest['version']=100
            if issue=='collision':
                files['data/notes/TESTA/A.md']=b'case'
            if issue in ('database','schema'):
                raw=b'broken'
                if issue=='schema':
                    bad_db=self.src/'bad.sqlite'
                    bad_db.write_bytes(source[pack.DB])
                    with closing(sqlite3.connect(bad_db)) as bad:
                        bad.execute('pragma user_version=100')
                    raw=bad_db.read_bytes()
                files[pack.DB]=raw
                manifest['files'][pack.DB]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
            files[pack.MANIFEST]=json.dumps(manifest).encode()
            path=self.base/(issue+'.zip')
            with zipfile.ZipFile(lib.root_path(path),'w') as z:
                for n,b in files.items():
                    if issue=='link' and n=='data/C.tsv':
                        n=zipfile.ZipInfo(n)
                        n.external_attr=0o120777<<16
                    z.writestr(n,b)
            target=self.base/('reject-'+issue)
            with self.assertRaises((ValueError,sqlite3.Error,zipfile.BadZipFile),msg=issue):
                pack.restore(path,target)
            self.assertFalse(lib.root_path(target).exists())
        self.assertEqual(pack.digest(self.src/'library.sqlite'),old)
        self.assertFalse((lib.root_path(self.base)/'outside.txt').exists())

    def test_latest_only(self):
        from unittest.mock import patch
        dest=self.src/'external'
        dest.mkdir()
        first=pack.backup(self.folder,destination=dest.relative_to(lib.ROOT))
        path=lib.root_path(first['path'])
        prior=path.read_bytes()
        with patch.object(pack,'restore',side_effect=ValueError('invalid archive')):
            self.assertRaises(ValueError,pack.backup,self.folder)
        self.assertEqual(prior,path.read_bytes())
        second=pack.backup(self.folder,'data','session',dest.relative_to(lib.ROOT))
        self.assertEqual(first['path'],second['path'])
        self.assertNotEqual(prior,path.read_bytes())
        self.assertEqual(path.read_bytes(),lib.root_path(second['local_copy']).read_bytes())
        self.assertEqual(len(pack.list_archives(self.folder)),1)
        project=path.parent/'latest-project.zip'
        project.write_bytes(b'not managed')
        self.assertRaises(ValueError,pack.backup,self.folder,'project')
        self.assertEqual(project.read_bytes(),b'not managed')
        self.assertTrue(pack.restore(first['path'])['verified'])

    def test_cli_and_lock(self):
        cfg=dict(type='configure',problem='alias1',enabled=False)
        self.cli('poll','--root',str(self.folder),payload=cfg)
        self.assertFalse(self.cli('queue','--root',str(self.folder),'--problem','p1')['queue'][0]['enabled'])
        self.assertRaises(ValueError,pack.restore,'../elsewhere.zip',self.base/'x')
        self.assertRaises(ValueError,pack.path_for,self.folder,'../b.zip')
        with self.db:
            self.db.execute('begin immediate')
            with closing(lib.connect(self.folder)) as db:
                db.execute('pragma busy_timeout=20')
                self.assertRaises(sqlite3.OperationalError,db.execute,'begin immediate')
        self.assertFalse((self.src/'backups').exists())
        (self.src/'notes/testa/A.md').rename(self.src/'notes/testa/A-edited.md')
        self.assertRaises(ValueError,pack.backup,self.folder)
        self.assertFalse(pack.list_archives(self.folder))


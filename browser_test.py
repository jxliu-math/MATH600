from pathlib import Path
import tempfile, threading, subprocess, re, http.client, os, json
import teaching, sample_course, frontier, portable, time, sys
import library as lib
import math600
from test_phase1 import fixture
from math600 import serve

def test():
    edge=Path(os.environ['ProgramFiles(x86)'])/'Microsoft/Edge/Application/msedge.exe'
    with tempfile.TemporaryDirectory(dir=lib.ROOT/'tests',ignore_cleanup_errors=True) as tmp:
        folder=Path(tmp).relative_to(lib.ROOT)
        db=lib.connect(folder)
        with db:
            lib.init(db)
            fixture(db)
            db.execute("update settings set value='1' where key='simulation'")
            for p in ('one','two'):
                frontier.configure(db,dict(problem=p))
            notes={}
            for action,doc in zip(sample_course.readings(),['brendle-wang','special']):
                if doc=='special':
                    action['sections']['合作设想']='比较不同范数下的最优逼近。'
                teaching.apply(db,notes,dict(action,doc=doc))
            lib.export(db,folder,notes)
        db.close()
        original=lib.snapshot
        calls=0
        def with_change(conn):
            nonlocal calls
            calls+=1
            if calls==3:
                with lib.connect(folder) as writer:
                    lib.register(writer,dict(id='added',grade='C',main='one',title='After Refresh',
                        authors='Tester',year=2002,summary='测试',url='https://example.org/refresh'))
                writer.close()
            view=original(conn)
            view['problems']['yamabe'].update(evidence='内部验收记录',covered_scope='测试数学范围')
            view['problems']['yamabe']['statement']+=r'\[R_g=\mathrm{const}\]'
            for i in range(18):
                name=f'Extra {i}'
                view['problems'][name]=dict(view['problems']['one'],id=name,name=name,aliases=[dict(label=name)])
            old=dict(view['courses'][0],id='earlier',created='2001-01-01',title='Earlier',stage='已结课',
                     doc='lee-parker',sessions=[],assessments=[],used=0,plan=dict(roles=[],papers=[],lessons=[]))
            view['courses'].insert(0,old)
            return view
        math600.lib.snapshot=with_change
        threading.Thread(target=serve,args=(folder,18607,True),daemon=True).start()
        opts=[str(edge),'--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',
              '--disable-background-networking','--disable-sync','--disable-extensions','--disable-crash-reporter',
              '--user-data-dir='+tmp+'/profile','--virtual-time-budget=30000']
        run=subprocess.run(opts+['--dump-dom','http://127.0.0.1:18607/test'],capture_output=True,timeout=45)
        result=re.search(rb'<output>(.*?)</output>',run.stdout,re.S)
        print(result[1].decode() if result else run.stderr[-800:])
        assert result and result[1].startswith(b'PASS')
        conn=http.client.HTTPConnection('127.0.0.1',8601,timeout=4)
        conn.request('GET','/data')
        res=conn.getresponse()
        main=json.loads(res.read())
        assert res.status==200
        if main.get('sync'):
            page=subprocess.run(opts+['--dump-dom','http://127.0.0.1:8601/#backup'],capture_output=True,timeout=45,check=True).stdout.decode()
            assert '一键更新系统到 GitHub' in page and 'github_sync.py' in page and '生成数据 ZIP' in page
            if main['sync'].get('dataRepo'):
                assert '一键备份数据到 GitHub' in page
            print('GitHub preview OK',len(main['sync']['files']))
        if main['hasDemo']:
            conn.request('GET','/demo/data')
            demo=json.loads(conn.getresponse().read())
            assert demo['simulation'] and len(demo['courses'])==1
            print('Main and demo',len(main['courses']),len(demo['courses']))
            conn.request('GET','/note?path=notes/anchor/A.md')
            assert conn.getresponse().status==404
        conn.close()
        for w,h in [(1440,960),(390,1100)]:
            url=('http://127.0.0.1:8601/'+('demo' if main['hasDemo'] else '')+'#queue') if w==1440 else 'http://127.0.0.1:18607/test#preview'
            subprocess.run(opts+['--window-size='+str(max(w,540))+','+str(h),'--screenshot='+str(Path(tmp)/f'phase4-{w}.png'),url],capture_output=True,timeout=40,check=True)
        package=portable.backup(folder,'project')
        target=folder/'new machine'
        portable.restore(package['path'],target)
        with lib.connect(target/'data') as restored:
            assert sorted(r[0] for r in restored.execute('select ok from runs'))==[0,1]
        restored.close()
        run=subprocess.Popen([sys.executable,'-B','math600.py','serve','--port','18608'],cwd=lib.root_path(target),
                             stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            assert run.stdout.readline().strip()==b'http://127.0.0.1:18608/'
            for view,expected in [('queue',['暂无检索结果','成功','Test one','Test two']),('history',['投影与不等式 · 模拟大课','185 分钟','已结课'])]:
                page=subprocess.run(opts+['--dump-dom','http://127.0.0.1:18608/#'+view],capture_output=True,timeout=45,check=True).stdout.decode()
                assert all(k in page for k in expected),page[-800:]
            print('Restored project startup / history / coverage OK')
        finally:
            run.terminate()
            run.wait(timeout=10)

if __name__=='__main__':
    test()

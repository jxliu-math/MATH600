import argparse, json, sys, sqlite3
import http.client, os, subprocess, time
from urllib.parse import urlsplit,parse_qs
import teaching, offline, frontier, portable, re
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import library as lib

def encode(value):
    return json.dumps(value,ensure_ascii=False).encode('utf8')

def main_ready(port):
    with closing(http.client.HTTPConnection('127.0.0.1',port,timeout=4)) as client:
        try:
            client.request('GET','/')
        except ConnectionRefusedError:
            return False
        page=client.getresponse()
        require_main='端口已被其他程序或资料库占用，未打开。'
        lib.require(page.status==200 and page.read(65536)==(lib.ROOT/'web/index.html').read_bytes(),require_main)
        client.request('GET','/data')
        response=client.getresponse()
        lib.require(response.status==200,'主库读取失败，请检查 data 目录。')
        info=json.loads(response.read())
        lib.require(info.get('simulation') is False and info.get('storage')=='backups',require_main)
        return True

def ensure_main(port):
    lib.require((lib.ROOT/'data/library.sqlite').is_file(),'找不到正式数据库 data/library.sqlite，请勿重新初始化。')
    if main_ready(port):
        return None
    python=Path(sys.executable)
    if python.name.lower()=='pythonw.exe':
        python=python.with_name('python.exe')
    child=subprocess.Popen([str(python),'-B','math600.py','serve','--port',str(port)],
        cwd=lib.ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    deadline=time.monotonic()+20
    while time.monotonic()<deadline:
        time.sleep(.2)
        if main_ready(port):
            return child
        if child.poll() is not None:
            break
    raise RuntimeError('本机服务未能启动。请检查 Python 与项目文件，或运行 Start.cmd 查看提示。')

def desktop_open():
    try:
        ensure_main(8601)
        os.startfile('http://127.0.0.1:8601/')
    except Exception as exc:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,str(exc),'MATH 600 · 启动失败',16)
        return 1
    return 0

def recovery_dir(folder):
    return Path('restored') if Path(folder)==Path('data') else Path(folder)/'restored'

def copies(folder):
    base=lib.root_path(recovery_dir(folder))
    if not base.is_dir():
        return []
    return sorted([p.name for p in base.iterdir() if re.fullmatch(r'\d{8}-\d{6}-[a-f0-9]{10}',p.name)
                   and p.resolve().parent==base and (p/'manifest.json').is_file()
                   and (p/'data/library.sqlite').is_file()],reverse=True)

def sync_info(folder):
    if folder!='data':
        return None
    try:
        import github_sync
        return github_sync.preview()
    except Exception as exc:
        return dict(error=str(exc))

def manage(folder,x):
    op=x['op']
    if op in ('github','github-data'):
        lib.require(folder=='data' and x.get('confirm') is True,'需要在主库确认同步')
        with closing(lib.connect(folder)) as db:
            lib.require(not frontier.simulation(db),'模拟库禁止上传')
        import github_sync
        if op=='github-data':
            return github_sync.push_data(x.get('repo'))
        return github_sync.push(x.get('digest'))
    if op=='finalize':
        lib.require(x.get('confirm') is True and isinstance(x.get('digest'),str) and x['digest'],
                    '请确认已核对档案并同意清除该课小课记录')
        with closing(lib.connect(folder)) as db, db:
            return portable.compact(db,folder,x['course'],x['digest'])
    if op=='backup':
        return portable.backup(folder,x['kind'])
    if op in ('verify','restore'):
        path=portable.path_for(folder,x['name']).relative_to(lib.ROOT)
        target=recovery_dir(folder)/portable.ident() if op=='restore' else None
        return portable.restore(path,target)
    lib.require(op in ('simulate','toggle'),'未知操作')
    with closing(lib.connect(folder)) as db:
        lib.require(frontier.simulation(db),'仅模拟库支持演练')
        if op=='toggle':
            return frontier.run(db,folder,dict(type='configure',problem=x['problem'],enabled=x['enabled']))
        task=next((t for t in frontier.status(db,limit=100000)['tasks'] if t['problem']==x['problem']),None)
        lib.require(task and task['revision']==x['revision'],'演练任务已变化，请刷新')
        return frontier.run(db,folder,dict(task,type='record',ok=x['ok'],detail='模拟检索 · 未访问外部网站'))

def serve(folder,port,testing=False):
    vendor=offline.assets()
    assets={'/':('index.html','text/html'),'/theme.css':('theme.css','text/css'),'/app.js':('app.js','text/javascript'),'/study.js':('study.js','text/javascript')}
    assets['/manage.js']=('manage.js','text/javascript')
    demo=folder=='data' and lib.root_path('tests/demo/library.sqlite').is_file()
    if demo:
        assets['/demo']=assets['/']
    if testing:
        assets['/test']=('../tests/browser.html','text/html')

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_POST(self):
            host=self.headers.get('Host')
            if (host not in (f'127.0.0.1:{port}',f'localhost:{port}') or self.headers.get('Origin')!='http://'+host
                or self.headers.get('X-Math600')!='local' or self.headers.get_content_type()!='application/json'):
                return self.send_error(403)
            if self.path!='/manage' and not (demo and self.path=='/demo/manage'):
                return self.send_error(404)
            try:
                length=int(self.headers.get('Content-Length',0))
                lib.require(0<length<=8192,'请求长度无效')
                result=manage(folder if self.path=='/manage' else 'tests/demo',json.loads(self.rfile.read(length)))
                raw=encode(dict(ok=True,result=result))
            except Exception as exc:
                raw=encode(dict(ok=False,error=str(exc)))
            self.reply(raw,'application/json')

        def do_GET(self):
            if self.headers.get('Host') not in (f'127.0.0.1:{port}',f'localhost:{port}'):
                return self.send_error(403)
            request=urlsplit(self.path)
            route=request.path
            active=folder
            if demo and route.startswith('/demo/'):
                active='tests/demo'
                route=route[5:]
            comparison=re.fullmatch(r'/(before|after)(/data|/note|/msc)?',route) if active=='tests/demo' else None
            if comparison:
                active='tests/demo/comparison/'+comparison[1]+'/data'
                if not lib.root_path(active+'/library.sqlite').is_file():
                    return self.send_error(404)
                route=comparison[2] or '/'
            copy=re.fullmatch(r'/copy/(\d{8}-\d{6}-[a-f0-9]{10})(/data|/note|/msc)?',route)
            if copy:
                if copy[1] not in copies(active):
                    return self.send_error(404)
                active=recovery_dir(active)/copy[1]/'data'
                if not lib.root_path(active/'library.sqlite').is_file():
                    return self.send_error(404)
                route=copy[2] or '/'
            if route in vendor:
                raw,mime=vendor[route]
            elif route in assets:
                file,mime=assets[route]
                raw=(lib.ROOT/'web'/file).read_bytes()
            elif route in ('/data','/msc','/note'):
                mime='application/json'
                with closing(lib.connect(active)) as db:
                    db.execute('begin')
                    if route=='/note':
                        try:
                            raw=encode(teaching.read_note(db,active,parse_qs(request.query)['path'][0]))
                        except (KeyError,ValueError,OSError):
                            return self.send_error(404)
                    elif route=='/data':
                        view=lib.snapshot(db)
                        for paper in view['papers']:
                            for note in paper['notes']:
                                try:
                                    note['text']=teaching.read_note(db,active,note['path'])['markdown']
                                except (OSError,ValueError):
                                    note['unavailable']=True
                        if not (copy or comparison):
                            for course in view['courses']:
                                if course['stage']=='待确认归档':
                                    try:
                                        course['confirmation']=portable.compact(db,active,course['id'])['digest']
                                    except (OSError,ValueError,sqlite3.Error) as exc:
                                        course['pending_reason']=str(exc)
                        view['comparison']=comparison[1] if comparison else None
                        view['hasComparison']=active=='tests/demo' and all(lib.root_path('tests/demo/comparison/'+side+'/data/library.sqlite').is_file() for side in ('before','after'))
                        raw=encode(dict(view,hasDemo=demo,sync=None if copy or comparison or frontier.simulation(db) else sync_info(active),simulation=frontier.simulation(db),
                                        frontier=frontier.status(db),archives=[] if copy or comparison else portable.list_archives(active),
                                        copies=[] if copy or comparison else copies(active),storage=portable.archive_dir(active).relative_to(lib.ROOT).as_posix()))
                    else:
                        raw=encode(lib.catalog(db))
            else:
                return self.send_error(404)
            self.reply(raw,mime)

        def reply(self,raw,mime):
            self.send_response(200)
            self.send_header('Content-Type',mime+'; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'; script-src 'self'"+(" 'unsafe-inline'" if testing else ''))
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
    with ThreadingHTTPServer(('127.0.0.1',port),Handler) as server:
        print(f'http://127.0.0.1:{port}/',flush=True)
        server.serve_forever()

class Parser(argparse.ArgumentParser):
    def error(self,message):
        raise ValueError(message)

def run():
    parser=Parser()
    parser.add_argument('action',choices=['init','upgrade','register','query','msc','serve','export','study','check','note','courses',
                                          'queue','poll','backup','restore','verify','attach','compact'])
    parser.add_argument('--limit',type=int,default=3)
    parser.add_argument('--kind',choices=['data','project'],default='data')
    parser.add_argument('--target')
    parser.add_argument('--confirmed-archive')
    parser.add_argument('--authorized-destination')
    parser.add_argument('--path')
    parser.add_argument('--root',default='data')
    parser.add_argument('--file')
    parser.add_argument('--port',type=int,default=8601)
    for k in ['q','msc','grade','state','problem']:
        parser.add_argument('--'+k,default='')
    a=parser.parse_args()
    folder=a.root
    if a.action in ('restore','verify'):
        lib.require(a.file,'请指定项目内 ZIP 路径')
        return portable.restore(a.file,(a.target or recovery_dir(folder)/portable.ident()) if a.action=='restore' else None)
    if a.action!='init':
        lib.require(lib.root_path(Path(folder)/'library.sqlite').is_file(),'请先初始化库')
    with closing(lib.connect(folder)) as db, db:
        if a.action=='init':
            lib.init(db)
        elif a.action=='upgrade':
            version=db.execute('pragma user_version').fetchone()[0]
            lib.require(version in (1,2),'仅适用于旧版库')
            target=lib.root_path(Path(folder)/f'before-phase{version+1}.sqlite')
            with target.open('xb'):
                pass
            with closing(sqlite3.connect(target)) as old:
                db.backup(old)
                lib.require(old.execute('pragma integrity_check').fetchone()[0]=='ok','升级前副本异常')
            scripts=[(lib.ROOT/f'phase{i}.sql').read_text(encoding='utf8') for i in range(version+1,4)]
            db.executescript('BEGIN IMMEDIATE;\n'+'\n'.join(scripts))
            if Path(folder)==Path('tests/demo'):
                db.execute("update settings set value='1' where key='simulation'")
            lib.require(not db.execute('pragma foreign_key_check').fetchall(),'外键异常')
            return {'version':3}
        else:
            lib.require(db.execute('pragma user_version').fetchone()[0]==3,'请先执行 upgrade')
        if a.action=='queue':
            db.execute('begin')
            return frontier.status(db,a.limit,problem=a.problem)
        if a.action=='poll':
            return frontier.run(db,folder,json.loads(lib.root_path(a.file).read_text(encoding='utf-8-sig') if a.file else sys.stdin.read()))
        if a.action=='backup':
            return portable.backup(folder,a.kind,destination=a.authorized_destination)
        if a.action=='compact':
            return portable.compact(db,folder,a.target,a.confirmed_archive)
        if a.action=='attach':
            raise ValueError('已停用 PDF 登记，请保留原文链接与页码，笔记整理为系统内正文')
        if a.action in ('init','register','export','study'):
            if not db.in_transaction:
                db.execute('begin immediate')
            ids=[]
            notes={}
            if a.action in ('register','study') or a.file:
                payload=json.loads(lib.root_path(a.file).read_text(encoding='utf-8-sig') if a.file else sys.stdin.read())
                ids=[teaching.apply(db,notes,x) if a.action=='study' else lib.register(db,x) for x in (payload if isinstance(payload,list) else [payload])]
            lib.export(db,folder,notes)
            result=dict(ids=ids,metadata=lib.rows(db,'select * from metadata'))
            if a.action=='study':
                actions=payload if isinstance(payload,list) else [payload]
                complete=any(r['type']=='review' and r.get('accepted') for r in actions)
                if complete or any(r['type']=='session' for r in actions):
                    db.commit()
                    try:
                        result['backup']=portable.backup(folder,'data','course' if complete else 'session')
                    except Exception as exc:
                        result['backup_error']='归档已提交，备份失败，请单独重试备份。'+str(exc)
            return result
        if a.action in ('check','note','courses','query'):
            db.execute('begin')
            if a.action=='check':
                return teaching.check(db,a.problem)
            if a.action=='note':
                return teaching.read_note(db,folder,a.path)
            if a.action=='courses':
                return lib.query(db,problem=a.problem)['courses']
            return lib.query(db,a.problem,a.msc,a.q,a.grade,a.state)
        if a.action=='msc':
            return lib.catalog(db,a.q)
    serve(folder,a.port)

if __name__=='__main__':
    if sys.argv[1:]==['open']:
        sys.exit(desktop_open())
    for stream in [sys.stdin,sys.stdout]:
        stream.reconfigure(encoding='utf8')
    try:
        result=run()
        print(encode(dict(ok=True,result=result)).decode())
    except Exception as e:
        print(encode(dict(ok=False,error=str(e))).decode())
        sys.exit(1)

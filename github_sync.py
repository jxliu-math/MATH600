"""Only reviewed program files go into an isolated, disposable Git object store."""
import io, zipfile, hashlib, json, os, re, subprocess, tempfile, threading
from pathlib import Path
from urllib import request, error
from library import ROOT

OWNER = 'jxliu-math'
NAME = OWNER + '/MATH600'
URL = 'https://github.com/' + NAME + '.git'
FILES = sorted('''.gitignore .gitattributes README.md Start.cmd Restore.cmd 创建桌面快捷方式.cmd
library.py math600.py teaching.py offline.py frontier.py portable.py github_sync.py setup_assets.py
schema.sql phase2.sql phase3.sql seed.json sample_course.py browser_test.py
test_phase1.py test_phase2.py test_phase3.py test_phase4.py tests/browser.html
web/index.html web/app.js web/study.js web/manage.js web/theme.css web/math600.ico'''.split())
LOCK = threading.Lock()
STATE = ROOT / '.github-head'
SECRET = re.compile(rb'github_pat_[a-zA-Z0-9_]{20}|gh[pousr]_[a-zA-Z0-9]{20}|-----BEGIN [A-Z ]*PRIVATE KEY-----|sk-[a-zA-Z0-9_-]{25}|AKIA[A-Z0-9]{16}|(?i:(?:password|api_key|secret|token)\s*[:=]\s*["\x27][^"\x27]{8})')

def check(ok, message):
    if not ok:
        raise ValueError(message)

def snapshot():
    files = {}
    for name in FILES:
        path = ROOT/name
        check(path.is_file() and path.resolve()==path and path.stat().st_nlink==1,
              '源码缺失或为链接，请核对 '+name)
        raw = path.read_bytes()
        check(not SECRET.search(raw), '疑似凭据，停止同步 '+name)
        files[name] = raw
    digest = hashlib.sha256(json.dumps([(k,hashlib.sha256(v).hexdigest())
                                        for k,v in files.items()]).encode()).hexdigest()
    return files,digest

def data_config():
    path=ROOT/'.github-data.json'
    check(path.resolve()==path and path.is_file(),'本机尚未绑定私有数据仓库')
    config=json.loads(path.read_text('utf8'))
    repo=config['repo']
    check(re.fullmatch(OWNER+r'/[A-Za-z0-9_.-]+',repo) and repo.lower()!=NAME.lower()
          and type(config['id']) is int and config['id']!=1518814932,'数据仓库配置无效')
    return repo,config['id']

def preview():
    files,digest = snapshot()
    try:
        data_repo,_=data_config()
    except (OSError,KeyError,TypeError,ValueError):
        data_repo=None
    return dict(repo=NAME,dataRepo=data_repo, files=list(files), size=sum(map(len,files.values())), digest=digest)

def git(cwd,*args,data=b''):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('GIT_','GCM_'))}
    env.update(GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='never',GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM='1',GIT_CEILING_DIRECTORIES=str(ROOT.parent),
               GIT_AUTHOR_NAME='MATH600',GIT_COMMITTER_NAME='MATH600',
               GIT_AUTHOR_EMAIL=OWNER+'@users.noreply.github.com',
               GIT_COMMITTER_EMAIL=OWNER+'@users.noreply.github.com')
    cmd=['git','-c','credential.helper=manager','-c','credential.username='+OWNER,
         '-c','http.followRedirects=false','-c','http.sslBackend=schannel',
         '-c','core.hooksPath=NUL',*args]
    try:
        p=subprocess.run(cmd,cwd=cwd,input=data,capture_output=True,env=env,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=90)
    except subprocess.TimeoutExpired:
        raise ValueError('Git 网络超时，请检查私有仓库后重试') from None
    except OSError:
        raise ValueError('无法启动 Git，请检查 Git for Windows') from None
    if p.returncode:
        err=p.stderr.lower()
        if args[0]=='credential-manager' or b'authenticat' in err or b'credential' in err:
            raise ValueError('Git 登录失效，请重新授权 Git Credential Manager')
        if b'rejected' in err or b'non-fast-forward' in err:
            raise ValueError('推送被拒绝，可能有远端更新或分支保护，请先核对')
        raise ValueError('Git 操作失败，请检查网络、仓库权限或本地 Git 配置 · '+args[0])
    return p.stdout if args[0]=='cat-file' else p.stdout.strip()

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def api(route, payload=None):
    auth=git(ROOT,'credential-manager','get',
             data=('protocol=https\nhost=github.com\nusername='+OWNER+'\n\n').encode())
    password=dict(line.split(b'=',1) for line in auth.splitlines() if b'=' in line).get(b'password')
    check(password,'需要先授权 Git Credential Manager')
    headers={'Authorization':'Bearer '+password.decode(),'User-Agent':'MATH600','Content-Type':'application/json'}
    req=request.Request('https://api.github.com/'+route,
                        None if payload is None else json.dumps(payload).encode(),headers)
    try:
        with request.build_opener(NoRedirect()).open(req,timeout=20) as response:
            return json.load(response)
    except error.HTTPError as e:
        raise ValueError('GitHub HTTP %s，请核对账号、私有仓库和读写权限'%e.code) from None
    except (OSError,ValueError):
        raise ValueError('GitHub 网络或响应异常，无法核验仓库') from None

def verify(target=None):
    check(api('user')['login']==OWNER,'GitHub 登录账号不匹配')
    repo,ident=target or (NAME,1518814932)
    private=target is not None
    r=api('repos/'+repo)
    check(r['id']==ident and r['full_name']==repo and r['private'] is private and r['visibility']==('private' if private else 'public')
          and r['permissions']['push'] and not r['archived'],'仓库身份、可见性或写权限不符，已停止')
    check(r['default_branch']=='main','默认分支不是 main，请先核对')
    return r['id']

def head(tmp,url):
    line=git(tmp,'ls-remote',url,'refs/heads/main')
    if not line:
        return ''
    sha=line.split()[0].decode()
    check(re.fullmatch('[0-9a-f]{40}',sha),'远端版本无法识别')
    return sha

def contents(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        m=json.loads(z.read('manifest.json'))
        check(m['kind']=='data' and m['simulation'] is False,'仅支持主库数据快照')
        return m['files']

def publish(tmp,files,target=None):
    name=target[0] if target else NAME
    url='https://github.com/'+name+'.git' if target else URL
    state=ROOT/'.github-data-head' if target else STATE
    if target:
        check(target==data_config() and set(files)=={'latest.zip'},'仅可上传指定数据快照')
    else:
        check(set(files)<=set(FILES),'源码清单外文件禁止公开')
    git(tmp,'init','--bare','-b','main','.')
    entries=[]
    for name,raw in files.items():
        blob=git(tmp,'hash-object','-w','--stdin',data=raw)
        entries.append(b'100644 '+blob+b'\t'+name.encode()+b'\0')
    git(tmp,'update-index','-z','--index-info',data=b''.join(entries))
    tree=git(tmp,'write-tree')
    repo=verify(target)
    old=head(tmp,url)
    check(not state.is_symlink() and state.resolve()==state,'同步记录路径异常')
    previous=json.loads(state.read_text()) if state.exists() else {}
    if previous:
        check(previous['repo']==repo,'仓库身份变更，已停止')
    same=False
    if old:
        git(tmp,'fetch','--depth=1','--no-tags',url,'refs/heads/main')
        check(git(tmp,'rev-parse','FETCH_HEAD').decode()==old,'远端正在更新，请重试')
        same=git(tmp,'rev-parse','FETCH_HEAD^{tree}')==tree
        if target and not same and git(tmp,'ls-tree','--name-only','FETCH_HEAD')==b'latest.zip':
            # Compare snapshot contents independently of ZIP timestamps.
            blob=git(tmp,'rev-parse','FETCH_HEAD:latest.zip').decode()
            if previous.get('blob')==blob and previous.get('files')==contents(files['latest.zip']):
                same=True
            elif not previous and int(git(tmp,'cat-file','-s',blob))<=95*1024*1024:
                import portable
                remote=git(tmp,'cat-file','blob',blob)
                (tmp/'remote.zip').write_bytes(remote)
                portable.restore((tmp/'remote.zip').relative_to(ROOT))
                same=contents(remote)==contents(files['latest.zip'])
        check(same or previous.get('head')==old,'远端版本与上次同步不一致，请先核对并合并，未覆盖')
    else:
        check(not previous and not git(tmp,'ls-remote',url),'远端分支发生变化，已停止')
    commit=old
    if not same:
        commit=git(tmp,'commit-tree',tree.decode(),*(['-p',old] if old else []),
                   '-m','Back up learning data' if target else 'Update MATH 600 application and tests').decode()
        check(verify(target)==repo and head(tmp,url)==old,'远端已变化，推送停止')
        git(tmp,'push','--no-follow-tags',url,commit+':refs/heads/main')
    check(verify(target)==repo and head(tmp,url)==commit,'远端复核失败，请检查 GitHub 提交')
    record=tmp/'confirmed.json'
    info=dict(repo=repo,head=commit)
    if target:
        info.update(blob=git(tmp,'rev-parse',commit+':latest.zip').decode(),files=contents(files['latest.zip']))
    record.write_text(json.dumps(info))
    record.replace(state)
    return dict(repo=target[0] if target else NAME,commit=commit,changed=not same,count=len(files))

def push(digest):
    check(LOCK.acquire(False),'同步进行中')
    try:
        files,current=snapshot()
        check(current==digest,'源码已变化，请刷新后重新确认')
        with tempfile.TemporaryDirectory(dir=ROOT,prefix='.sync-') as tmp:
            return publish(Path(tmp),files)
    finally:
        LOCK.release()


def push_data(repo):
    import portable
    check(LOCK.acquire(False),'同步进行中')
    try:
        target=data_config()
        check(repo==target[0],'数据仓库已变化，请刷新确认')
        verify(target)
        backup=portable.backup('data','data')
        check(not backup['simulation'] and backup['verified'],'仅可上传校验通过的主库快照')
        path=ROOT/backup['path']
        check(backup['size']<=95*1024*1024,'快照超过本应用 95 MiB 限制，仅保留本地 ZIP')
        raw=path.read_bytes()
        check(portable.HANDOFF<=contents(raw).keys(),'缺少交接手册、进度文件或上课指令，已停止上传')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for name in portable.HANDOFF:
                check(not SECRET.search(z.read(name)), '交接文件疑似包含凭据，已停止上传 '+name)
        with tempfile.TemporaryDirectory(dir=ROOT,prefix='.sync-') as tmp:
            tmp=Path(tmp)
            # Recheck the exact bytes that will be pushed, independent of the backup path.
            (tmp/'check.zip').write_bytes(raw)
            portable.restore((tmp/'check.zip').relative_to(ROOT))
            result=publish(tmp,{'latest.zip':raw},target)
            return dict(result,local=backup['path'])
    finally:
        LOCK.release()

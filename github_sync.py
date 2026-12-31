"""Only reviewed program files go into an isolated, disposable Git object store."""
import hashlib, json, os, re, subprocess, tempfile, threading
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

def preview():
    files,digest = snapshot()
    return dict(repo=NAME, files=list(files), size=sum(map(len,files.values())), digest=digest)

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
    return p.stdout.strip()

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

def verify():
    check(api('user')['login']==OWNER,'GitHub 登录账号不匹配')
    r=api('repos/'+NAME)
    check(r['id']==1518814932 and r['full_name']==NAME and r['private'] is True and r['visibility']=='private'
          and r['permissions']['push'] and not r['archived'],'目标非指定私有仓库或无写权限')
    check(r['default_branch']=='main','默认分支不是 main，请先核对')
    return r['id']

def head(tmp):
    line=git(tmp,'ls-remote',URL,'refs/heads/main')
    if not line:
        return ''
    sha=line.split()[0].decode()
    check(re.fullmatch('[0-9a-f]{40}',sha),'远端版本无法识别')
    return sha

def publish(tmp,files):
    git(tmp,'init','--bare','-b','main','.')
    entries=[]
    for name,raw in files.items():
        blob=git(tmp,'hash-object','-w','--stdin',data=raw)
        entries.append(b'100644 '+blob+b'\t'+name.encode()+b'\0')
    git(tmp,'update-index','-z','--index-info',data=b''.join(entries))
    tree=git(tmp,'write-tree')
    repo=verify()
    old=head(tmp)
    check(not STATE.is_symlink() and STATE.resolve()==STATE,'同步记录路径异常')
    previous=json.loads(STATE.read_text()) if STATE.exists() else {}
    if previous:
        check(previous['repo']==repo,'仓库身份变更，已停止')
    same=False
    if old:
        git(tmp,'fetch','--no-tags',URL,'refs/heads/main')
        check(git(tmp,'rev-parse','FETCH_HEAD').decode()==old,'远端正在更新，请重试')
        same=git(tmp,'rev-parse','FETCH_HEAD^{tree}')==tree
        check(same or previous.get('head')==old,'远端版本与上次同步不一致，请先核对并合并，未覆盖')
    else:
        check(not previous and not git(tmp,'ls-remote',URL),'远端分支发生变化，已停止')
    commit=old
    if not same:
        commit=git(tmp,'commit-tree',tree.decode(),*(['-p',old] if old else []),
                   '-m','Update MATH 600 application and tests').decode()
        check(verify()==repo and head(tmp)==old,'远端已变化，推送停止')
        git(tmp,'push','--no-follow-tags',URL,commit+':refs/heads/main')
    check(verify()==repo and head(tmp)==commit,'远端复核失败，请检查 GitHub 提交')
    record=tmp/'confirmed.json'
    record.write_text(json.dumps(dict(repo=repo,head=commit)))
    record.replace(STATE)
    return dict(repo=NAME,commit=commit,changed=not same,count=len(files))

def push(digest):
    check(LOCK.acquire(False),'同步进行中')
    try:
        files,current=snapshot()
        check(current==digest,'源码已变化，请刷新后重新确认')
        with tempfile.TemporaryDirectory(dir=ROOT,prefix='.sync-') as tmp:
            return publish(Path(tmp),files)
    finally:
        LOCK.release()


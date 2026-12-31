"""Portable, allowlisted archives. No remote services, credentials or live DB files."""
import hashlib, json, os, re, shutil, sqlite3, stat, tempfile, uuid, zipfile
from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
from library import ROOT, SHA, root_path, rows, require, connect
from frontier import simulation

COMMON={'MSC_2020.csv','policy/CLASSIFICATION.md'}
CODE=set('''library.py math600.py teaching.py offline.py frontier.py portable.py
schema.sql phase2.sql phase3.sql README.md PROGRESS.md Start.cmd Restore.cmd seed.json
MATH600_V1_Handoff.md MATH600_UI_Reference.html web/index.html web/app.js web/study.js
web/manage.js web/theme.css web/vendor/katex.tgz web/vendor/markdown-it.tgz
sample_course.py browser_test.py test_phase1.py test_phase2.py test_phase3.py tests/browser.html'''.split())
MANIFEST='manifest.json'
SYNC=set('.gitignore .gitattributes github_sync.py setup_assets.py test_phase4.py'.split())
LEGACY_HANDOFF={'PROGRESS.md','MATH600_V1_Handoff.md'}
LESSON_GUIDE='上课指令.md'
HANDOFF=LEGACY_HANDOFF|{LESSON_GUIDE}
LOCAL=HANDOFF|{'MATH600_UI_Reference.html'}
SHORTCUT={'创建桌面快捷方式.cmd','web/math600.ico'}
DB='data/library.sqlite'
CAP=16*1024**3
def ident():
    return datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:10]

def permitted(name):
    return name in COMMON|CODE|SHORTCUT|SYNC|{DB,LESSON_GUIDE,'data/C.tsv','data/MSC2020.md'} or bool(re.fullmatch(
        r'data/(?:problems/[\w-]+/index\.md|courses/[\w-]+/(?:index|(?:Session|Review)-\d+)\.md|notes/[\w-]+/(?:A|B|B-S)\.md|pdf/[\w-]+\.pdf)',name))

def safe(name):
    require(isinstance(name,str) and len(name)<500 and (name==MANIFEST or permitted(name)) and
            not any(os.path.isreserved(s) if hasattr(os.path,'isreserved') else s in ('.','..') for s in name.split('/')),
            '归档路径非法或非管理文件 '+str(name)[:120])

def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def archive_dir(folder):
    return root_path('backups' if Path(folder)==Path('data') else Path(folder)/'backups')

def list_archives(folder):
    return [dict(name=f.name,size=f.stat().st_size,updated=int(f.stat().st_mtime*1000)) for f in sorted(archive_dir(folder).glob('*.zip'),reverse=True)
            if f.is_file() and not f.is_symlink()]

def managed(db):
    paths={r['path'] for table in ('notes','exports','attachments') for r in rows(db,'select path from '+table)}
    paths.update(('MSC2020.md','C.tsv'))
    paths.update('problems/'+r['id']+'/index.md' for r in rows(db,'select id from problem'))
    paths.update('courses/'+r['id']+'/index.md' for r in rows(db,'select id from courses'))
    for name in paths:
        safe('data/'+name)
    return paths

def register_pdf(db,folder,doc):
    require(re.fullmatch(r'[\w-]+',doc) and rows(db,'select 1 from paper where id=?',doc),'文献不存在')
    name='pdf/'+doc+'.pdf'
    file=root_path(Path(folder)/name)
    require(file.is_relative_to(root_path(folder)),'PDF 路径异常')
    with file.open('rb') as f:
        require(f.read(5)==b'%PDF-','文件缺少 PDF 文件头')
    db.execute('insert or ignore into attachments values(?,?)',(doc,name))
    return name

def validate_db(path,manifest):
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        db.row_factory=sqlite3.Row
        db.execute('pragma trusted_schema=OFF')
        db.execute('pragma temp_store=MEMORY')
        require(db.execute('pragma user_version').fetchone()[0]==3,'数据库版本不兼容')
        require(db.execute('pragma integrity_check').fetchall()[0][0]=='ok' and not db.execute('pragma foreign_key_check').fetchall(),'数据库完整性错误')
        with closing(sqlite3.connect(':memory:')) as expected:
            for sql in ('schema.sql','phase2.sql','phase3.sql'):
                expected.executescript((ROOT/sql).read_text(encoding='utf8'))
            query="select type,name,sql from sqlite_master where name not like 'sqlite_%' order by type,name"
            require([tuple(r) for r in db.execute(query)]==expected.execute(query).fetchall(),'数据库结构不匹配')
        require(db.execute('select count(*) from msc').fetchone()[0]==6603 and
                db.execute('select sha256 from metadata').fetchone()[0]==SHA,'MSC 索引不匹配')
        require(simulation(db)==manifest['simulation'] and
                db.execute("select value from settings where key='policy'").fetchone()[0]==manifest['policy'],'资料库类型或规则版本错误')
        required=COMMON|{DB}|{'data/'+s for s in managed(db)}
        if manifest['kind']=='project':
            required|=CODE
            if manifest.get('phase4'):
                required|=SYNC
                if manifest.get('source_only'):
                    required-=LOCAL
            if manifest.get('desktop_shortcut'):
                required|=SHORTCUT
        if manifest.get('handoff') is True:
            require(manifest['kind']=='project' or not manifest['simulation'],'模拟数据包不得夹带交接文件')
            required|=HANDOFF if manifest.get('lesson_guide') is True else LEGACY_HANDOFF
        require(set(manifest['files'])==required,'缺少必要文件或包含未登记文件')

def unpack(zip_path,stage):
    with zipfile.ZipFile(zip_path) as z:
        seen=set()
        total=0
        for entry in z.infolist():
            n=entry.filename
            safe(n)
            require(n==entry.orig_filename and n.casefold() not in seen and not entry.flag_bits&1 and
                    stat.S_IFMT(entry.external_attr>>16) in (0,stat.S_IFREG),'重复、加密或链接条目')
            total+=entry.file_size
            require(total<=CAP,'解压总量超过限制')
            seen.add(n.casefold())
        require(MANIFEST in seen and z.getinfo(MANIFEST).file_size<=8*1024**2,'清单缺失或过大')
        m=json.loads(z.read(MANIFEST))
        require(m['format']=='MATH600' and m['version']==1 and m['schema']==3 and
                m['kind'] in ('data','project') and m['policy']=='V1-2026-12-30' and
                type(m['simulation'])==bool and m['msc']=='MSC2020','备份版本或格式不兼容')
        require(set(m['files'])==set(z.namelist())-{MANIFEST} and COMMON|{DB}<=set(m['files']),'清单与文件不符')
        for n,info in m['files'].items():
            target=stage/n
            target.parent.mkdir(exist_ok=True,parents=True)
            with z.open(n) as source,target.open('xb') as out:
                shutil.copyfileobj(source,out,1024*1024)
            require(target.stat().st_size==info['size'] and digest(target)==info['sha256'],'文件校验错误 '+n)
        require(digest(stage/'MSC_2020.csv')==SHA,'MSC 原表不匹配')
        validate_db(stage/DB,m)
        (stage/MANIFEST).write_bytes(z.read(MANIFEST))
        return m

def path_for(folder,name):
    base=archive_dir(folder)
    require(isinstance(name,str) and re.fullmatch(r'[\w.-]+\.zip',name) and
            (base/name).resolve().parent==base,'仅允许选择本库备份')
    return base/name

def restore(zip_path,target=None):
    zip_path=root_path(zip_path)
    require(zip_path.is_file(),'未找到 ZIP')
    if target is not None:
        target=root_path(target)
        require(not target.exists() and target!=ROOT,'恢复目录已存在，拒绝覆盖')
    base=target.parent if target else zip_path.parent
    base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base,prefix='verify-') as tmp:
        stage=Path(tmp)/'content'
        stage.mkdir()
        m=unpack(zip_path,stage)
        if target:
            require(not target.exists(),'恢复目录已存在')
            stage.rename(target)
    return dict(kind=m['kind'],verified=True,count=len(m['files']),simulation=m['simulation'],
                restored=target.relative_to(ROOT).as_posix() if target else None)

def publish_zip(source,target,kind,simulated):
    require(not target.is_symlink() and target.resolve()==target,'备份路径异常')
    if target.exists():
        require(target.is_file() and target.stat().st_nlink==1 and zipfile.is_zipfile(target),'已有同名文件，未覆盖')
        with zipfile.ZipFile(target) as previous:
            require(MANIFEST in previous.namelist() and previous.getinfo(MANIFEST).file_size<=8*1024**2,'非系统生成的备份，未覆盖')
            meta=json.loads(previous.read(MANIFEST))
            require(meta.get('format')=='MATH600' and meta.get('slot')==target.name
                    and meta.get('kind')==kind and meta.get('simulation') is simulated,'同名文件不属于当前备份，未覆盖')
    source.replace(target)

def backup(folder,kind='data',reason='manual',destination=None):
    require(kind in ('data','project') and reason in ('manual','session','course','upgrade'),'非法备份类型')
    base=archive_dir(folder)
    base.mkdir(exist_ok=True,parents=True)
    name=f'latest-{kind}.zip'
    with tempfile.TemporaryDirectory(dir=base,prefix='snapshot-') as tmp:
        temp=Path(tmp)
        archive=temp/'package.tmp'
        snapshot=temp/'snapshot.sqlite'
        # Lock out every application writer across processes. Use a separate reader for backup().
        with closing(connect(folder)) as lock, lock:
            lock.execute('begin immediate')
            with closing(connect(folder)) as reader,closing(sqlite3.connect(snapshot)) as snap:
                reader.backup(snap)
            files={DB:snapshot}
            for s in managed(lock):
                p=root_path(Path(folder)/s)
                require(p.is_relative_to(root_path(folder)) and p.is_file(),'缺少管理文件 '+s)
                files['data/'+s]=p
            source_only=not (ROOT/'MATH600_UI_Reference.html').exists()
            handoff=kind=='project' or (Path(folder)==Path('data') and not simulation(lock))
            handoff=handoff and any((ROOT/n).exists() or (ROOT/n).is_symlink() for n in HANDOFF)
            if handoff:
                guide=ROOT/LESSON_GUIDE
                for n in (HANDOFF if guide.exists() or guide.is_symlink() else LEGACY_HANDOFF):
                    p=ROOT/n
                    require(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and p.stat().st_size>0,'交接文件缺失、为空或链接异常 '+n)
                    files[n]=p
            for n in COMMON|(((CODE-LOCAL if source_only else CODE)|SHORTCUT|SYNC) if kind=='project' else set()):
                files[n]=root_path(n)
            m=dict(format='MATH600',version=1,schema=3,kind=kind,reason=reason,slot=name,
                   created=datetime.now(timezone.utc).isoformat(),policy='V1-2026-12-30',
                   msc='MSC2020',simulation=simulation(lock),phase4=True,source_only=source_only,handoff=handoff,
                   lesson_guide=LESSON_GUIDE in files,desktop_shortcut=kind=='project',files={})
            with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
                for n,p in sorted(files.items()):
                    safe(n)
                    m['files'][n]=dict(size=p.stat().st_size,sha256=digest(p))
                    z.write(p,n)
                z.writestr(MANIFEST,json.dumps(m,ensure_ascii=False,indent=2))
            require(all(digest(p)==m['files'][n]['sha256'] for n,p in files.items()),'备份期间文件变化，请重试')
            result=restore(archive.relative_to(ROOT))
            publish_zip(archive,base/name,kind,m['simulation'])
    result.update(name=name,path=(base/name).relative_to(ROOT).as_posix(),size=(base/name).stat().st_size)
    if destination:
        try:
            # Optional explicitly selected local directory. Never persist the absolute location.
            dest=Path(destination).resolve() if Path(destination).is_absolute() else root_path(destination)
            require(dest.is_dir() and dest!=base and not str(dest).startswith('\\\\'),'目标必须是已授权的本地目录')
            with tempfile.TemporaryDirectory(dir=dest,prefix='math600-') as tmp:
                temp=Path(tmp)/'closed.part'
                shutil.copyfile(base/name,temp)
                require(digest(temp)==digest(base/name),'本地副本校验失败')
                publish_zip(temp,dest/name,kind,m['simulation'])
            result['local_copy']=(dest/name).relative_to(ROOT).as_posix() if dest.is_relative_to(ROOT) else name
            result['remote_sync']='未核验'
        except Exception as exc:
            result['copy_error']=str(exc)
    return result

def compact(db,folder,cid,confirmed=None):
    """Explicit second step after a human has read the completed archive."""
    import teaching
    require(isinstance(cid,str) and re.fullmatch(r'[\w-]+',cid),'请选择一门大课')
    base=root_path(folder)
    def inspect():
        c=next((c for c in teaching.courses(db) if c['id']==cid),None)
        require(c and c['state']=='已完成','仅允许整理已完成大课')
        archive=f"notes/{c['doc']}/A.md"
        index=f'courses/{cid}/index.md'
        paths=[s['path'] for s in c['sessions']]
        require(paths and all(p==f"courses/{cid}/Session-{s['seq']:02}.md" for p,s in zip(paths,c['sessions'])),'小课已整理或路径异常')
        require({n['path'] for n in c['notes'] if n['kind']=='Session'}==set(paths)
                and any(n['kind']=='A' and n['path']==archive for n in c['notes']),'归档索引不一致')
        hashes={}
        for name in [archive,index,*paths]:
            safe('data/'+name)
            path=base/name
            require(path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'文件缺失或存在链接')
            hashes[name]=digest(path)
            require(db.execute('select 1 from exports where path=? and digest=?',(name,hashes[name])).fetchone(),'检测到手工修改，停止整理')
        text=(base/archive).read_text('utf8')
        require('\n## 课后取舍\n' in text and 'Session-' not in text,'请先确认取舍并将独立小课引用整理进档案')
        token=hashlib.sha256(json.dumps([str(Path(folder)),cid,hashes],sort_keys=True).encode()).hexdigest()
        return dict(course=cid,archive=archive,index=index,sessions=paths,digest=token)
    preview=inspect()
    if confirmed is None:
        return preview
    require(confirmed==preview['digest'],'未确认当前档案版本')
    saved=backup(folder,'data')
    require(saved['verified'],'备份校验失败')
    db.execute('begin immediate')
    require(inspect()==preview,'整理期间内容变化')
    paths=preview['sessions']
    index=preview['index']
    originals={name:(base/name).read_bytes() for name in paths+[index]}
    with zipfile.ZipFile(root_path(saved['path'])) as z:
        require(all(z.read('data/'+name)==raw for name,raw in originals.items())
                and z.read('data/'+preview['archive'])==(base/preview['archive']).read_bytes(),'快照与当前文件不符')
    try:
        for path in paths:
            db.execute("delete from notes where course=? and kind='Session' and path=?",(cid,path))
            db.execute('delete from exports where path=?',(path,))
        db.execute('update lessons set path=NULL where course=?',(cid,))
        files={}
        teaching.indices(dict(courses=[c for c in teaching.courses(db) if c['id']==cid],problems={}),files)
        raw=files[index].encode()
        db.execute('update exports set digest=? where path=?',(hashlib.sha256(raw).hexdigest(),index))
        (base/index).write_bytes(raw)
        for path in paths:
            require((base/path).read_bytes()==originals[path],'小课内容发生变化')
            (base/path).unlink()
        db.execute("insert into decisions(event,target,detail) values('compact',?,?)",(cid,confirmed))
        db.commit()
    except Exception:
        db.rollback()
        for name,raw in originals.items():
            if name==index or not (base/name).exists():
                (base/name).write_bytes(raw)
        raise
    # Keep the pre-cleanup snapshot until its successor is verified.
    try:
        latest=backup(folder,'data','course')
    except Exception as exc:
        return dict(course=cid,removed=len(paths),backup=saved['path'],
                    backup_error='已结课，但最新备份更新失败，保留清理前副本。请重新生成数据 ZIP。'+str(exc))
    return dict(course=cid,removed=len(paths),backup=latest['path'])

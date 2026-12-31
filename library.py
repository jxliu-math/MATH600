import csv, hashlib, json, re, sqlite3, unicodedata, uuid
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SOURCE = 'https://msc2020.org/MSC_2020.csv'
SHA = 'f7c889354c202551fe01f89bad2ae95ccadec4c57ac1f6f9de38bbd658d3c78c'
ZH = """综合 数学史与传记 数理逻辑与基础 组合数学 序与格及有序代数结构 一般代数系统 数论 域论与多项式 交换代数 代数几何 线性与多重线性代数 矩阵论与结合环及代数 非结合环与代数 范畴论与同调代数 K理论 群论与推广 拓扑群与李群 实函数 测度与积分 单复变函数 位势论 多复变函数 特殊函数 常微分方程 偏微分方程 动力系统与遍历论 差分与函数方程 序列级数与可和性 逼近与展开 欧氏空间调和分析 抽象调和分析 积分变换与运算微积分 积分方程 泛函分析 算子理论 变分法与最优控制 几何学 凸与离散几何 微分几何 一般拓扑 代数拓扑 流形与胞腔复形 流形上的分析 概率论与随机过程 统计学 数值分析 计算机科学 质点与系统力学 可变形固体力学 流体力学 光学与电磁学 热力学与传热 量子理论 统计力学 相对论与引力理论 天文学与天体物理 地球物理 运筹学与数学规划 博弈论经济与社会行为科学 生物学与自然科学其他领域 系统与控制理论 信息通信与电路 数学教育""".split()
GLOSS = dict(zip("53C 53C21 83C 11M 11M26".split(),["整体微分几何","整体黎曼几何方法与曲率限制","广义相对论","ζ 函数与 L 函数","非实零点、黎曼猜想及其他猜想"]))

def require(ok, message):
    if not ok:
        raise ValueError(message)

def rows(db, sql, *args):
    return [dict(r) for r in db.execute(sql,args)]

def key(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())

def root_path(relative):
    p = (ROOT/relative).resolve()
    require(not Path(relative).is_absolute() and p.is_relative_to(ROOT),'仅允许项目内相对路径')
    return p

def connect(folder='data'):
    path = root_path(folder)
    path.mkdir(exist_ok=True,parents=True)
    db = sqlite3.connect(path/'library.sqlite')
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA temp_store=MEMORY')
    return db

def init(db):
    require(db.execute('pragma user_version').fetchone()[0]==0,'数据库已初始化')
    raw = ROOT/'MSC_2020.csv'
    require(hashlib.sha256(raw.read_bytes()).hexdigest()==SHA,'MSC2020 文件校验失败')
    db.executescript('BEGIN;\n'+ '\n'.join((ROOT/name).read_text(encoding='utf8') for name in ('schema.sql','phase2.sql','phase3.sql')))
    heads = iter(ZH)
    with raw.open(encoding='latin1',newline='') as f:
        for c,en,desc in list(csv.reader(f,delimiter='\t'))[1:]:
            if c.endswith('-XX'):
                code,parent,zh = c[:2],None,next(heads)
            else:
                code = c[:3] if c.endswith('xx') else c
                parent = c[:2] if len(code)==3 or c[2]=='-' else c[:3]
                zh = GLOSS.get(code,'')
            db.execute('insert into msc values(?,?,?,?,?)',(code,parent,en,zh,desc))
    require(db.execute('select count(*) from msc').fetchone()[0]==6603,'MSC 数量异常')
    db.execute("insert into metadata(version,source,sha256) values('MSC2020',?,?)",(SOURCE,SHA))

def lookup(db,name):
    row = db.execute('select problem from names where key=?',(key(name),)).fetchone()
    require(row,'未知问题 '+name)
    return row[0]

def subjects(db,item,p=None,d=None):
    for i,c in enumerate(dict.fromkeys(item.get('msc',[]))):
        c = c.upper()
        require(db.execute('select 1 from msc where code=?',(c,)).fetchone(),'未知 MSC '+c)
        db.execute('insert into subjects values(?,?,?,?,?)',(p,d,c,'主' if not i else '次','待核实' if not item.get('msc_source') else item['msc_source']))

def assign(db,p,d,reason,replace=None):
    require(reason.strip(),'须记录理由')
    if replace:
        require(not rows(db,"select 1 from courses where problem=? and state!='已完成'",p),'请继续已有大课')
        require(db.execute('delete from representatives where problem=? and doc=?',(p,replace)).rowcount,'原代表不匹配')
    db.execute('insert into representatives values(?,?)',(p,d))
    db.execute('insert into history(problem,old_doc,doc,reason) values(?,?,?,?)',(p,replace,d,reason))

def identifiers(x):
    url = x['url'].strip()
    require(urlparse(url).scheme in ('https','http') and urlparse(url).hostname,'链接无效')
    doi = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',x.get('doi',url if urlparse(url).hostname=='doi.org' else '').strip().lower()) or None
    require(not doi or re.fullmatch(r'10\.\d{4,9}/\S+',doi),'DOI 无效')
    ar = re.sub(r'^(?:https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/|arxiv:\s*)','',x.get('arxiv',url if urlparse(url).hostname=='arxiv.org' else '').strip().lower()).removesuffix('.pdf')
    m = re.fullmatch(r'(\d{4}\.\d{4,5}|[a-z.-]+/\d{7})(?:v([1-9]\d*))?',ar)
    require(not ar or m,'arXiv ID 无效')
    aid,v = (m[1],int(m[2] or 0)) if m else (None,0)
    return url,doi,aid,v

def register(db,x):
    import teaching
    uid = x.get('id',uuid.uuid4().hex)
    require(re.fullmatch('[a-zA-Z0-9_-]+',uid),'ID 格式错误')
    if x.get('type')=='problem':
        db.execute('insert into problem(id,name,statement,scope,origin) values(?,?,?,?,?)',
                   (uid,x['name'],x['statement'],x.get('scope','待核实'),x.get('origin','待核实')))
        seen = set()
        for label,relation in [(x['name'],'original'),*x.get('aliases',{}).items(),(uid,'id')]:
            require(key(label),'空名称')
            if key(label) in seen:
                continue
            seen.add(key(label))
            db.execute('insert into names values(?,?,?,?)',(key(label),label,uid,relation))
        subjects(db,x,p=uid)
        return uid
    if x.get('type')=='representative':
        p=lookup(db,x['problem'])
        if teaching.check(db,p)['coverage']=='充分覆盖':
            teaching.required(x,'correction')
        assign(db,p,x['doc'],x['reason'],x.get('replace'))
        teaching.audit(db,'representative',p,x)
        return x['doc']
    require(x.get('type','paper')=='paper','未知操作')
    g = x['grade']
    bs = x.get('bs',False)
    require(type(bs)==bool and (not bs or x.get('user_authorized') is True),'B-S 需要用户明确指定')
    if g=='D' and not bs:
        return 'skipped'
    url,doi,aid,v=identifiers(x)
    found = rows(db,'select * from paper where doi=? or arxiv=? or id=? or url=?',doi,aid,uid,url)
    require(len(found)<=1,'标识指向不同文献')
    if found:
        old = found[0]
        for field,val in [('doi',doi),('arxiv',aid),('id',x.get('id'))]:
            require(not val or not old[field] or val==old[field],'标识冲突')
        uid = old['id']
        db.execute('update paper set doi=coalesce(doi,?),arxiv=coalesce(arxiv,?),version=max(version,?) where id=?',(doi,aid,v,uid))
    else:
        require(g in ('A','B','C') or (bs and g=='D'),'等级无效')
        require(x.get('state','待阅读') in ('候选','待阅读','分类样本','待核实','已收录'),'学习状态须经课程或阅读归档更新')
        require(all(x.get(k,g) in ('A','B','C','D') for k in ('initial','intrinsic')),'评级无效')
        main = x.get('main')
        require(main or (g=='C' and x.get('msc')),'需要主要问题或 C 待归类索引')
        reason = x.get('reason','')
        require(g=='C' or reason.strip(),'须记录评级理由')
        if g in ('A','B') or x.get('initial') in ('A','B'):
            teaching.classify(db,x,lookup(db,main),uid)
        require(all(str(x[k]).strip() for k in ['authors','title','year','summary']),'书目信息不完整')
        db.execute('''insert into paper(id,title,authors,year,url,doi,arxiv,version,initial,intrinsic,grade,bs,state,summary,reason,policy)
            values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(uid,x['title'],x['authors'],int(x['year']),url,doi,aid,v,x.get('initial',g),x.get('intrinsic',g),g,bs,x.get('state','待阅读'),x['summary'],reason,'V1-2026-12-30'))
        subjects(db,x,d=uid)
        if main:
            p = lookup(db,main)
            db.execute("insert into links(doc,problem,role) values(?,?,'main')",(uid,p))
            if g=='A':
                assign(db,p,uid,reason,x.get('replace'))
        for name,rel in x.get('related',{}).items():
            p = lookup(db,name)
            require(rel['role'] in ('tool','other') and rel.get('coverage','未评估')=='未评估'
                    and not rel.get('representative') and not rel.get('evidence'),'关联覆盖和共享须经大课验收')
            db.execute('insert into links(doc,problem,role) values(?,?,?)',(uid,p,rel['role']))
    if aid:
        db.execute('insert or ignore into versions(doc,version) values(?,?)',(uid,v))
    return uid

def snapshot(db):
    problems = {p['id']:p for p in rows(db,'''select p.*,r.doc representative from problem p
                     left join representatives r on p.id=r.problem order by p.rowid''')}
    docs = rows(db,'select * from paper order by rowid')
    subjects_all = rows(db,'select * from subjects')
    for pid,p in problems.items():
        p['aliases'] = rows(db,'select label,relation from names where problem=?',pid)
        p['msc'] = [s for s in subjects_all if s['problem']==pid]
        p['history'] = rows(db,'select * from history where problem=?',pid)
        if p['representative']:
            evidence = rows(db,'select coverage,evidence,scope from links where doc=? and problem=?',p['representative'],pid)[0]
            if evidence['evidence']:
                p.update(coverage=evidence['coverage'],evidence=evidence['evidence'],covered_scope=evidence['scope'])
    for d in docs:
        d['links'] = rows(db,"select * from links where doc=? order by role",d['id'])
        d['msc'] = [s for s in subjects_all if s['doc']==d['id']]
        d['versions'] = rows(db,'select * from versions where doc=?',d['id'])
        d['codes'] = sorted({s['code'] for s in d['msc']+[s for r in d['links'] for s in problems[r['problem']]['msc']]})
        d['search'] = key(' '.join(str(d[k] or '') for k in ['title','authors','summary','year','doi','arxiv','id'])+' '+
                          ' '.join(a['label'] for r in d['links'] for a in problems[r['problem']]['aliases']))
    import teaching
    cs=teaching.attach(db,problems,docs)
    return dict(problems=problems,papers=docs,courses=cs,metadata=rows(db,'select * from metadata')[0])

def query(db,problem='',msc='',q='',grade='',state=''):
    data = snapshot(db)
    pid = lookup(db,problem) if problem else None
    msc = msc.upper()
    require(not msc or db.execute('select 1 from msc where code=?',(msc,)).fetchone(),'未知 MSC')
    docs = [d for d in data['papers'] if
            (not pid or any(r['problem']==pid for r in d['links'])) and
            (not msc or any(c.startswith(msc) for c in d['codes'])) and
            (not grade or grade==d['grade'] or (grade=='B-S' and d['bs'])) and
            (not state or state==d['state']) and key(q) in d['search']]
    linked = {r['problem'] for d in docs for r in d['links']}
    ps = {i:p for i,p in data['problems'].items() if i in linked or
          ((not pid or i==pid) and (not msc or any(s['code'].startswith(msc) for s in p['msc']))
           and (not q or any(key(q) in key(a['label']) for a in p['aliases'])))}
    cs=[c for c in data['courses'] if (pid and c['id'] in ps.get(pid,{}).get('courses',[])) or
        (not pid and (c['problem'] in ps or (q and key(q) in key(c['title']))))]
    return dict(selected=pid,problems=ps,papers=docs,courses=cs,counts={g:sum(d['grade']==g for d in docs) for g in 'ABC'})

def catalog(db,q=''):
    return rows(db,"select * from msc where instr(lower(code||' '||en||' '||zh),lower(?)) order by rowid",q)

def export(db,folder,notes=None):
    import teaching
    data = snapshot(db)
    ps = data['problems']
    files = {}
    refs = {}
    for i,p in ps.items():
        rep=next((d for d in data['papers'] if d['id']==p['representative']),None)
        lines = ['# '+p['name'],p['statement'],p['scope'],'历史源头 · '+p['origin'],
                 'A 代表 · '+(f"[{rep['title']}]({rep['url']}) · {rep['id']}" if rep else '暂无'),
                 '别名与谱系 · '+(', '.join(a['label'] for a in p['aliases'] if a['relation'] not in ('original','id')) or '暂无'),
                 '覆盖 · '+p['coverage']+' '+p['evidence'],'MSC · '+', '.join(s['code']+' '+s['status'] for s in p['msc'])]
        for s in p['msc']:
            refs.setdefault(s['code'],[]).append('['+p['name']+'](problems/'+i+'/index.md)')
        for d in data['papers']:
            for r in d['links']:
                if r['problem']==i:
                    role = {'main':'主要问题','other':'其他关联覆盖问题','tool':'证明工具 / 相关问题'}[r['role']]
                    lines.append(f"- {d['grade']} · {role} · [{d['title']}]({d['url']}) · {d['state']} · {d['id']}")
        files[f'problems/{i}/index.md'] = '\n\n'.join(lines)+'\n'
    index = []
    for d in data['papers']:
        for s in d['msc']:
            refs.setdefault(s['code'],[]).append(f"[{d['id']}]({d['url']}) · {s['status']}")
        if d['grade']=='C':
            names = ', '.join(ps[r['problem']]['name'] for r in d['links']) or '所属问题待归类'
            line = [d['id'],names,d['authors'],str(d['year']),d['title'],d['summary'],d['url'],','.join(s['code'] for s in d['msc'])]
            index.append('\t'.join(' '.join(v.split()) for v in line)+'\n')
    files['C.tsv'] = ''.join(index)
    tree = ['# MSC2020 · '+SOURCE,'英文为官方名称，中文为辅助译名。问题索引中的拟定编码待核实。']
    for s in catalog(db):
        c = s['code']
        tree.append(({2:'## ',3:'### ',5:'- '}[len(c)])+c+' '+s['zh']+' '+s['en']+' '+' '.join(refs.get(c,[])))
    files['MSC2020.md'] = '\n'.join(tree)+'\n'
    teaching.indices(data,files)
    files.update(notes or {})
    pending = []
    destinations=set()
    for name,body in files.items():
        path = root_path(Path(folder)/name)
        require(path.is_relative_to(root_path(folder)) and path not in destinations,'归档路径冲突')
        destinations.add(path)
        raw = body.encode('utf8')
        if path.exists():
            require(not notes or name not in notes,'已有笔记，停止覆盖 '+name)
            old = path.read_bytes()
            if raw==old:
                continue
            require(db.execute('select 1 from exports where path=? and digest=?',(name,hashlib.sha256(old).hexdigest())).fetchone(),'检测到手工修改，停止写入 '+name)
        pending.append((path,raw))
        db.execute('insert or replace into exports values(?,?)',(name,hashlib.sha256(raw).hexdigest()))
    for path,raw in pending:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)


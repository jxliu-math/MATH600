"""Phase 2. Mutations run inside the caller's transaction and stage new Markdown."""
import json, re, uuid
from pathlib import Path
from library import rows, require, lookup, assign, key, root_path

LEVELS = ['未评估','已接触','部分覆盖','充分覆盖']
FIELDS = {
    'Session': '原文结论 自己的推导 未验证猜想 讨论成果 知识缺口',
    'A': '历史与背景 定义与假设 核心结论 证明框架 关键方法 讨论与推导 未验证猜想 知识缺口',
    'B': '重大问题 先前困难 准确结论 证明框架 关键突破 新增价值 讨论与推导 知识缺口',
    'B-S': '交流背景 核心问题 主要定理 方法 研究联系 合作设想 知识缺口',
    'Review': '未达标原因 知识缺口'
}
QUICK = {
    'A':'核心问题 结论与条件 核心困难 数学思想与可迁移方法 数学联系 记忆要点',
    'B':'重大问题 结论与条件 先前困难 数学思想与可迁移方法 新增价值'
}

def recap(kind,values):
    require(isinstance(values,dict),'请先整理快速复习内容')
    required(values,QUICK[kind])
    parts=['## 快速复习']
    for key in QUICK[kind].split():
        value=values[key].strip()
        require(not re.search(r'(?im)^#|https?://|\]\(',value),'速览请直接写数学内容，不嵌入标题或链接')
        parts.extend(['### '+key,value])
    return '\n\n'.join(parts)

def dump(x):
    return json.dumps(x,ensure_ascii=False)

def required(x,fields):
    for k in fields.split():
        require(isinstance(x.get(k),str) and x[k].strip(),'缺少 '+k)

def single(db,sql,*args):
    result=rows(db,sql,*args)
    require(len(result)==1,'记录不存在或不唯一')
    return result[0]

def audit(db,event,target,detail):
    db.execute('insert into decisions(event,target,detail) values(?,?,?)',(event,target,dump(detail)))

def courses(db):
    result=rows(db,'select * from courses order by rowid desc')
    for c in result:
        c['plan']=json.loads(c['plan'])
        c['sessions']=rows(db,'select * from lessons where course=? order by seq',c['id'])
        for s in c['sessions']:
            s['papers']=json.loads(s['papers'])
        c['used']=sum(s['minutes'] for s in c['sessions'])
        # Learning assessment and final archival are two separate milestones.
        c['stage']=c['state']
        if c['state']=='已完成':
            c['stage']='待确认归档' if any(s['path'] for s in c['sessions']) else '已结课'
        c['assessments']=rows(db,'select * from assessments where course=? order by rowid',c['id'])
        c['notes']=rows(db,'select * from notes where course=? order by rowid',c['id'])
        c['changes']=rows(db,"select event,detail,created from decisions where target=? and event in ('plan','extend','review')",c['id'])
    return result

def check(db,name):
    p=lookup(db,name)
    obj=single(db,'select p.*,r.doc representative from problem p left join representatives r on p.id=r.problem where p.id=?',p)
    obj['aliases']=rows(db,'select label,relation from names where problem=?',p)
    obj['history']=rows(db,'select * from history where problem=?',p)
    obj['evidence_history']=rows(db,'select * from assessments where problem=? order by rowid desc',p)
    obj['msc']=rows(db,'select code,status from subjects where problem=?',p)
    obj['related']=rows(db,'''select distinct p.id,p.name,p.coverage,r.doc representative from problem p
        left join representatives r on r.problem=p.id where p.id<>? and (p.id in
        (select problem from links where doc in (select doc from links where problem=?))
        or p.id in (select problem from subjects where substr(code,1,2) in
        (select substr(code,1,2) from subjects where problem=?)))''',p,p,p)
    obj['active']=rows(db,"select id,state from courses where problem=? and state!='已完成'",p)
    obj['papers']=rows(db,'''select l.doc,l.role,l.scope,l.coverage,l.evidence,d.title,d.grade,d.state,d.reason
        from links l join paper d on d.id=l.doc where l.problem=?''',p)
    obj['recent']=rows(db,'''select n.kind,n.title,n.path,n.gaps,n.created,l.problem from notes n
        join links l on l.doc=n.doc where l.problem=? order by n.rowid desc limit 10''',p)
    obj['recent_library']=rows(db,'select title,path,gaps,created from notes order by rowid desc limit 5')
    obj['review_required']=bool(obj['representative'] or obj['coverage']=='充分覆盖')
    obj['guidance']=('继续已有大课，禁止新增同源 A' if obj['active'] else
        '已有代表或充分覆盖，按 B/C/D 门槛复核' if obj['review_required'] else '核实独立性、覆盖缺口与代表价值')
    return obj

def classify(db,x,p,uid):
    prior=check(db,p)
    g=x['grade']
    if g=='A' and prior['review_required'] and not x.get('replace'):
        raise ValueError(prior['guidance'])
    if g=='A' and x.get('replace'):
        require(not prior['active'],'正在学习，须继续已有大课')
        if prior['coverage']=='充分覆盖':
            required(x,'correction')
    if x.get('initial',g)!=g:
        required(x,'reason')
    audit(db,'classification',uid,dict(prior=prior,initial=x.get('initial',g),grade=g,
        reason=x.get('reason'),source=x['url'],correction=x.get('correction'),topics=x.get('topics',[]),
        msc=x.get('msc',[]),related=x.get('related',{}),bs_authorized=x.get('user_authorized',False)))

def plan(db,x):
    p=lookup(db,x['problem'])
    context=check(db,p)
    d=context['representative']
    require(d and d==x['doc'],'必须使用该问题的有效 A 代表')
    require(not context['active'] and context['coverage']!='充分覆盖','请继续已有大课或复习已覆盖内容')
    require(x.get('preread') is True,'须完成预读')
    required(x,'title goal scope prerequisites dependencies categories criteria')
    lessons=x['lessons']
    require(isinstance(lessons,list) and lessons and all(isinstance(t,str) and t.strip() for t in lessons),'须逐节规划')
    require(type(x['budget']) is int and x['budget']>0,'总分钟数无效')
    if len(lessons)>10:
        require(x.get('user_approved') is True,'超过十节须用户批准')
    refs=x.get('papers',[])
    require(isinstance(refs,list),'配套文献须为 ID 列表')
    for ref in refs:
        single(db,'select id from paper where id=?',ref)
    links=rows(db,'select problem,role from links where doc=?',d)
    require(any(l['problem']==p and l['role']=='main' for l in links),'共享已覆盖问题不另开课')
    cid=x.get('id',uuid.uuid4().hex)
    require(re.fullmatch('[a-z0-9_-]+',cid),'课程 ID 请用小写英文、数字、下划线或短横线')
    details={k:x[k] for k in 'goal scope prerequisites dependencies categories criteria lessons'.split()}
    details.update(papers=refs,roles=links)
    db.execute("insert into courses(id,problem,doc,title,plan,budget,state) values(?,?,?,?,?,?,'待开始')",
               (cid,p,d,x['title'],dump(details),x['budget']))
    audit(db,'plan',cid,dict(context=context,plan=details,budget=x['budget'],approved=x.get('user_approved',False)))
    return cid

def note(db,files,x,kind,d,cid=None,seq=None):
    paper=single(db,'select title,url from paper where id=?',d)
    body=x['sections']
    required(body,FIELDS[kind])
    required(x,'locator')
    for value in body.values():
        require(isinstance(value,str) and not re.search(r'(?i)https?://|file:|\]\(',value),'请将笔记正文在系统内整理，原文位置单独填写')
    url=paper['url']
    if 'page' in x:
        require(type(x['page']) is int and x['page']>0,'PDF 页码无效')
        url=url.split('#')[0]+'#page='+str(x['page'])
    if kind=='Session':
        path=f'courses/{cid}/Session-{seq:02}.md'
        title=x['title']
    elif kind=='Review':
        path=f'courses/{cid}/Review-{seq:02}.md'
        title='阶段复核 · 未完成'
    else:
        path=f'notes/{d}/{kind}.md'
        title=paper['title']
    parts=[f'# {title}',f'[{x["locator"]}]({url})']
    for name in FIELDS[kind].split():
        parts.extend(['## '+name,body[name].strip()])
    if kind in QUICK:
        parts.append(recap(kind,x.get('quick')))
    if kind=='A':
        require(x.get('retention_confirmed') is True,'请先与用户讨论并确认大课保留内容')
        required(x,'retention')
        parts.extend(['## 课后取舍',x['retention'].strip()])
    if kind=='B-S':
        qs=x['questions']
        require(isinstance(qs,list) and 3<=len(qs)<=5 and all(isinstance(q,str) and q.strip() for q in qs)
                and len(set(map(key,qs)))==len(qs),'须提供 3–5 个不同交流问题')
        parts+=['## 交流问题','\n'.join('- '+q for q in qs),'合作设想仅供讨论，未确认对方意愿。']
    if kind=='B':
        anchors=rows(db,"""select distinct n.title,n.path from links l join representatives r on l.problem=r.problem
            join notes n on n.doc=r.doc and n.kind='A' where l.doc=?""",d)
        if anchors:
            parts.append('## 相关 A 级笔记')
            parts.extend(f"- [{a['title']}](../../{a['path']})" for a in anchors)
    if kind=='Session':
        parts.append('## 接触文献')
        for ref in x.get('papers',[]):
            r=single(db,'select title,url from paper where id=?',ref)
            parts.append(f"- [{r['title']}]({r['url']})")
    db.execute('insert into notes(path,doc,kind,course,title,locator,gaps) values(?,?,?,?,?,?,?)',
               (path,d,kind,cid,title,x['locator'],body['知识缺口']))
    files[path]='\n\n'.join(parts)+'\n'
    return path

def review(db,files,c,x):
    cid,d=c['id'],c['doc']
    require(c['sessions'] and c['state']!='未完成','请先归档小课')
    passed=x.get('accepted')
    require(type(passed)==bool,'须明确验收结果')
    required(x,'verdict')
    if passed and len(c['sessions'])<len(c['plan']['lessons']):
        required(x,'early_reason')
    path=note(db,files,x,'A' if passed else 'Review',d,cid,len(c['sessions']))
    links={r['problem']:r for r in rows(db,'select * from links where doc=?',d)}
    assessed=set()
    for a in x['assessments']:
        p=lookup(db,a['problem'])
        require(p in links and p not in assessed,'未关联或重复评估')
        assessed.add(p)
        role=links[p]['role']
        level=a['coverage']
        require(level in LEVELS,'覆盖等级无效')
        if p==c['problem']:
            require((level=='充分覆盖')==passed,'核心未达标不得标记完成')
        if level=='未评估':
            continue
        required(a,'scope evidence gaps')
        if level=='充分覆盖':
            require(passed,'未完成时不能标记充分覆盖')
            if role!='main':
                require(a.get('confirmed') is True,'附带问题须独立确认达到 A 要求')
                role='other'
        db.execute('update links set role=?,coverage=?,scope=?,evidence=? where doc=? and problem=?',
                   (role,level,a['scope'],a['evidence'],d,p))
        db.execute('insert into assessments(course,problem,role,coverage,scope,evidence,gaps,path) values(?,?,?,?,?,?,?,?)',
                   (cid,p,role,level,a['scope'],a['evidence'],a['gaps'],path))
        old=single(db,'select coverage from problem where id=?',p)['coverage']
        if LEVELS.index(level)>=LEVELS.index(old):
            db.execute('update problem set coverage=?,evidence=? where id=?',(level,a['evidence'],p))
        if level=='充分覆盖' and role=='other' and not rows(db,'select 1 from representatives where problem=?',p):
            assign(db,p,d,a['evidence'])
    require(assessed==set(links),'须逐项说明覆盖，未评估可明确保留')
    state='已完成' if passed else '未完成'
    db.execute('update courses set state=?,finished=case when ? then CURRENT_TIMESTAMP end where id=?',(state,passed,cid))
    if passed:
        import frontier
        for a in x['assessments']:
            if a.get('monitor') is True:
                require(a['coverage']=='充分覆盖','轮询要求充分覆盖')
                p=lookup(db,a['problem'])
                if not rows(db,'select 1 from watch where problem=?',p):
                    frontier.configure(db,dict(problem=p,keywords=a.get('keywords',[]),interval_days=a.get('interval_days',7)))
    db.execute('update paper set state=? where id=?',('已掌握' if passed else '未完成',d))
    audit(db,'review',cid,dict(verdict=x['verdict'],state=state,early_reason=x.get('early_reason'),path=path,
                               methods=x['sections'].get('关键方法','')))
    return path

def apply(db,files,x):
    op=x['type']
    if op=='link':
        p=lookup(db,x['problem'])
        required(x,'reason')
        require(x['role'] in ('other','tool'),'新增关联只允许工具或相关问题')
        require(not rows(db,'select 1 from courses where doc=?',x['doc']),'须在制定大课计划前登记关联')
        db.execute('insert into links(doc,problem,role) values(?,?,?)',(x['doc'],p,x['role']))
        audit(db,op,x['doc'],x)
        return p
    if op=='alias':
        p=lookup(db,x['problem'])
        required(x,'name relation reason')
        db.execute('insert into names values(?,?,?,?)',(key(x['name']),x['name'],p,x['relation']))
        audit(db,op,p,x)
        return p
    if op=='plan':
        return plan(db,x)
    if op in ('reading','authorize_bs'):
        d=x['doc']
        paper=single(db,'select * from paper where id=?',d)
        if op=='authorize_bs':
            require(x.get('user_authorized') is True,'须用户亲自指定 B-S')
            db.execute('update paper set bs=1 where id=?',(d,))
            audit(db,op,d,{'user_authorized':True})
            return d
        kind=x['kind']
        require((kind=='B-S' and paper['bs']) or (kind=='B' and paper['grade']=='B' and not paper['bs']),'文献等级或交流授权不符')
        path=note(db,files,x,kind,d)
        if paper['grade']!='A':
            db.execute("update paper set state='已阅读' where id=?",(d,))
        return path
    cid=x['course']
    c=next((r for r in courses(db) if r['id']==cid),None)
    require(c and c['state']!='已完成','大课不存在或已完成')
    require(single(db,'select doc from representatives where problem=?',c['problem'])['doc']==c['doc'],'代表已变更')
    if op=='review':
        return review(db,files,c,x)
    if op=='extend':
        require(x.get('user_approved') is True,'追加时间或小课须用户批准')
        required(x,'reason')
        extra=x.get('lessons',[])
        delta=x.get('minutes',0)
        require(type(delta) is int and delta>=0 and isinstance(extra,list) and (delta or extra)
                and all(isinstance(t,str) and t.strip() for t in extra),'追加计划无效')
        c['plan']['lessons']+=extra
        db.execute('update courses set budget=budget+?,plan=? where id=?',(delta,dump(c['plan']),cid))
        audit(db,op,cid,x)
        return cid
    require(op=='session','未知课程操作')
    seq=len(c['sessions'])+1
    require(x['seq']==seq and seq<=len(c['plan']['lessons']),'课次重复、跳号或超出计划')
    require(type(x['minutes']) is int and 0<x['minutes']<=c['budget']-c['used'],'分钟数不合法或超出预算')
    required(x,'title')
    require(isinstance(x.get('papers',[]),list),'接触文献须为 ID 列表')
    path=note(db,files,x,'Session',c['doc'],cid,seq)
    db.execute('insert into lessons(course,seq,title,minutes,path,papers) values(?,?,?,?,?,?)',
               (cid,seq,x['title'],x['minutes'],path,dump(x.get('papers',[]))))
    state='待验收' if seq==len(c['plan']['lessons']) or x['minutes']+c['used']==c['budget'] else '进行中'
    db.execute('update courses set state=? where id=?',(state,cid))
    db.execute("update paper set state='阅读中' where id=?",(c['doc'],))
    return path

def attach(db,ps,docs):
    cs=courses(db)
    for p in ps.values():
        p['assessments']=rows(db,'select * from assessments where problem=? order by rowid desc',p['id'])
        p['courses']=[c['id'] for c in cs if any(l['problem']==p['id'] for l in c['plan']['roles'])]
        best=next((a for a in p['assessments'] if a['coverage']==p['coverage']),None)
        if best:
            p.update(covered_scope=best['scope'],gaps=best['gaps'],evidence_path=best['path'])
            current=next(c for c in cs if c['id']==best['course'])
            if best['role']=='main':
                p['methods']=next((json.loads(v['detail']).get('methods','') for v in current['changes']
                                  if v['event']=='review' and json.loads(v['detail'])['path']==best['path']),'')
    for d in docs:
        d['notes']=rows(db,'select * from notes where doc=? order by rowid desc',d['id'])
        d['decisions']=rows(db,"select * from decisions where target=? and event in ('classification','authorize_bs')",d['id'])
        for item in d['decisions']:
            item['detail']=json.loads(item['detail'])
            d['search']+=' '+' '.join(map(key,item['detail'].get('topics',[])))
    return cs

def read_note(db,folder,path):
    item=single(db,'select * from notes where path=?',path)
    target=root_path(Path(folder)/path)
    require(target.is_relative_to(root_path(folder)) and target.suffix=='.md','无效笔记路径')
    return dict(**item,markdown=target.read_text(encoding='utf-8-sig'))

def indices(data,files):
    for c in data['courses']:
        lines=['# '+c['title'],c['state']+f" · {c['used']} / {c['budget']} 分钟",
               f"[主问题](../../problems/{c['problem']}/index.md)",'## 教学计划']
        for k,v in zip('goal scope prerequisites dependencies categories criteria'.split(),
                       '目标 范围 前置知识 证明依赖 内容分类 验收标准'.split()):
            lines.append(v+' · '+c['plan'][k])
        lines+=['## 课次']+[f'{i}. {v}' for i,v in enumerate(c['plan']['lessons'],1)]
        if c['stage']=='已结课':
            lines=['# '+c['title'],f"已结课 · {len(c['sessions'])} 节 · {c['used']} 分钟",c['plan']['goal'],
                   f"[主问题](../../problems/{c['problem']}/index.md)"]
        lines+=['## 归档']+[f"- [{n['kind']} · {n['title']}](../../{n['path']})" for n in c['notes']]
        files[f"courses/{c['id']}/index.md"]='\n\n'.join(lines)+'\n'
    for p in data['problems'].values():
        lines=[]
        for cid in p['courses']:
            c=next(c for c in data['courses'] if c['id']==cid)
            lines.append(f"- [{c['title']}](../../courses/{cid}/index.md) · {c['state']}")
            for link in c['plan']['roles']:
                other=link['problem']
                if other!=p['id']:
                    lines.append(f"- 相关问题 · [{data['problems'][other]['name']}](../{other}/index.md)")
        if p.get('methods'):
            lines.append('- 关键方法 · '+p['methods'])
        for a in p['assessments']:
            lines.append(f"- [{a['coverage']}](../../{a['path']}) · {a['scope']} · {a['evidence']} · 缺口 {a['gaps']}")
        for d in data['papers']:
            if any(l['problem']==p['id'] for l in d['links']):
                lines.extend(f"- [{n['kind']} · {n['title']}](../../{n['path']})" for n in d['notes'] if n['kind'] in ('A','B','B-S'))
        if lines:
            files[f"problems/{p['id']}/index.md"]+='\n## 课程与覆盖依据\n\n'+'\n'.join(lines)+'\n'


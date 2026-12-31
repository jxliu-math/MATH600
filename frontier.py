"""Problem-scoped search windows. Search and mathematical judgement stay external."""
from datetime import datetime, timezone, timedelta
import json
import library as lib
from library import rows, require, lookup
from teaching import single, check, audit, dump, required

def timestamp(value=None):
    dt=datetime.fromisoformat(value) if value else datetime.now(timezone.utc)
    require(dt.tzinfo is not None,'时间须包含 UTC 偏移或 Z')
    return dt.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')

def simulation(db):
    return single(db,"select value from settings where key='simulation'")['value']=='1'

def configure(db,x,now=None):
    now=timestamp(now)
    p=lookup(db,x['problem'])
    completed=rows(db,'''select c.finished from assessments a join courses c on c.id=a.course
        join problem p on p.id=a.problem where p.id=? and p.coverage='充分覆盖'
        and c.state='已完成' and a.coverage='充分覆盖' order by c.finished limit 1''',p)
    require(completed,'仅已完成且充分覆盖的问题可轮询')
    old=next(iter(rows(db,'select * from watch where problem=?',p)),{})
    enabled=x.get('enabled',bool(old.get('enabled',1)))
    require(type(enabled)==bool,'启用状态无效')
    interval=x.get('interval_days',old.get('interval_days',7))
    require(type(interval)==int and 1<=interval<=36500,'轮询间隔须为正整数天')
    baseline=timestamp(x.get('baseline') or old.get('baseline') or completed[0]['finished']+'Z')
    require(baseline<=now,'基线不能晚于当前时间')
    if old:
        require(baseline==old['baseline'],'已有基线不可改写')
    due=timestamp(x.get('due') or old.get('due') or now)
    words=x.get('keywords',json.loads(old.get('keywords','[]')))
    codes=x.get('msc',json.loads(old.get('codes','[]')))
    for items in (words,codes):
        require(isinstance(items,list) and all(isinstance(i,str) and i.strip() for i in items),'关键词和编码须为字符串列表')
    for c in codes:
        require(rows(db,'select 1 from msc where code=?',c),'未知 MSC '+c)
    db.execute('''insert into watch(problem,enabled,baseline,due,interval_days,keywords,codes) values(?,?,?,?,?,?,?)
        on conflict(problem) do update set enabled=excluded.enabled,due=excluded.due,interval_days=excluded.interval_days,
        keywords=excluded.keywords,codes=excluded.codes,revision=revision+1''',
        (p,enabled,baseline,due,interval,dump(words),dump(codes)))
    audit(db,'watch',p,x)
    return p

def status(db,limit=3,now=None,problem=''):
    now=timestamp(now)
    require(type(limit)==int and limit>0,'组大小无效')
    pid=lookup(db,problem) if problem else None
    queue=rows(db,'''select w.*, p.name,p.coverage,r.doc representative,
        coalesce((select max(id) from runs where problem=w.problem),0) turn
        from watch w join problem p on p.id=w.problem left join representatives r on w.problem=r.problem
        order by turn,w.due,w.rowid''')
    tasks=[]
    for w in queue:
        p=w['problem']
        names=[r['label'] for r in rows(db,"select label from names where problem=? and relation!='id'",p)]
        w['keywords']=list(dict.fromkeys(names+json.loads(w['keywords'])))
        w['codes']=json.loads(w['codes']) or [s['code'] for s in rows(db,'select code from subjects where problem=?',p)]
        w['since']=w['success'] or w['baseline']
        w['ready']=bool(w['enabled'] and w['coverage']=='充分覆盖' and w['due']<=now and w['since']<now)
        if w['ready'] and (pid is None or pid==p) and len(tasks)<limit:
            tasks.append(dict(problem=p,name=w['name'],since=w['since'],until=now,revision=w['revision'],
                              keywords=w['keywords'],msc=w['codes']))
    history=rows(db,'select * from runs where (? is null or problem=?) order by id desc',pid,pid)
    for h in history:
        for k in ('task','results'):
            h[k]=json.loads(h[k])
    return dict(as_of=now,queue=[w for w in queue if not pid or w['problem']==pid],tasks=tasks,history=history)

def record(db,x,now=None):
    now=timestamp(now)
    p=lookup(db,x['problem'])
    w=single(db,'select * from watch where problem=?',p)
    require(w['enabled'] and w['revision']==x['revision'],'已停用或任务过期，请重新查询')
    required(x,'since until')
    start,end=timestamp(x['since']),timestamp(x['until'])
    require(start==(w['success'] or w['baseline']) and start<end<=now and w['due']<=end,'不连续、提前或未来的检索窗口')
    ok=x['ok']
    require(type(ok)==bool,'必须说明成功或失败')
    required(x,'detail')
    items=x.get('papers',[])
    require(isinstance(items,list) and (ok or not items),'失败任务不能提交成果')
    results={}
    candidates={}
    for item in items:
        grade=item['grade']
        if grade=='D':
            continue
        require(item.get('type','paper')=='paper' and not item.get('bs'),'轮询只接受常规文献')
        if grade in ('A','B'):
            required(item,'url title reason')
            prior=check(db,item.get('main',p))
            url,doi,aid,v=lib.identifiers(item)
            if rows(db,'select id from paper where doi=? or arxiv=? or url=?',doi,aid,url):
                doc=lib.register(db,item)
                results[doc]=single(db,'select id,title,grade,version,arxiv from paper where id=?',doc)
                continue
            k=aid or doi or url
            if k not in candidates or candidates[k]['version']<v:
                candidates[k]=dict(candidate=grade,title=item['title'],url=url,reason=item['reason'],
                    arxiv=aid,doi=doi,version=v,problem=prior['id'],representative=prior['representative'],
                    coverage=prior['coverage'],guidance=prior['guidance'],evidence=prior['evidence'])
            continue
        require(grade=='C','未知等级')
        data=dict(item)
        data.setdefault('main',p)
        doc=lib.register(db,data)
        results[doc]=single(db,'select id,title,grade,version,arxiv from paper where id=?',doc)
    output=list(results.values())+list(candidates.values())
    tasks=status(db,problem=p,now=end)['tasks']
    require(tasks,'问题当前不适合轮询')
    task=tasks[0]
    db.execute('insert into runs(problem,since,until_time,recorded,ok,detail,task,results) values(?,?,?,?,?,?,?,?)',
               (p,start,end,now,ok,x['detail'],dump(task),dump(output)))
    due=timestamp((datetime.fromisoformat(end)+timedelta(days=w['interval_days'])).isoformat()) if ok else now
    db.execute('update watch set success=case when ? then ? else success end,due=?,revision=revision+1 where problem=?',
               (ok,end,due,p))
    return dict(problem=p,success=end if ok else w['success'],due=due,results=output)

def run(db,folder,x):
    with db:
        db.execute('begin immediate')
        if x['type']=='configure':
            return configure(db,x)
        require(x['type']=='record','未知轮询操作')
        result=record(db,x)
        if x.get('papers'):
            lib.export(db,folder)
        return result

'use strict';
const prefix=location.pathname==='/'?'':location.pathname;
let courseMode=!!prefix||location.hash==='#history', courses=[], activeCourse='', archiveQuery='', notes=[];
// Older sample data includes test instructions in place of mathematical text.
function cleanExamples(data){
 for(const p of Object.values(data.problems)){
   if(p.scope==='模拟知识单元 · 仅用于软件验收')p.scope='';
 }
 for(const d of data.papers){
   if(d.authors==='模拟资料 · 链接仅供概念定位')d.authors='模拟资料';
   if(d.summary==='自编练习 · 仅演示归档与覆盖记录。')d.summary=ps[d.links.find(r=>r.role==='main')?.problem]?.statement||'';
   for(const n of d.notes||[]){
     if(n.text)n.text=n.text.replace('模拟任务：明确取等的必要条件。','明确取等的必要条件。')
       .replace('验收用自编练习，只演示归档。此处不作历史归属或真实评级。','')
       .replace('仅演示交流模板，无真实合作对象。','').replace('没有已确认的合作方向。','');
   }
 }
}
const norm=v=>String(v??'').normalize('NFKC').trim().toLowerCase();
function initStudy(data){
 if(data.simulation){
   cleanExamples(data);
   const examples={inner:'|\\langle x,y\\rangle|\\leq \\|x\\|\\,\\|y\\|',triangle:'\\|x+y\\|\\leq\\|x\\|+\\|y\\|',projection:'P_L x=\\arg\\min_{y\\in L}\\|x-y\\|,\\quad L=\\mathrm{span}\\{v\\}'};
   for(const p of Object.values(ps))if(examples[p.id]&&!p.statement.includes('\\['))p.statement+='\\['+examples[p.id]+'\\]';
 }
 courses=(data.courses||[]).sort((a,b)=>b.created.localeCompare(a.created));
 notes=data.papers.flatMap(d=>d.notes||[]);
 for(const d of data.papers){
   for(const n of d.notes||[]){
     if(n.kind==='B-S'&&n.text)n.text=n.text.replace('合作设想仅供讨论，未确认对方意愿。','');
     n.index=n.kind==='Review'?'':(n.text||'').split('## 课后取舍')[0].normalize('NFKC').toLowerCase();
   }
   d.search+=' '+norm([...d.codes,...d.links.map(r=>ps[r.problem].statement)].join(' '));
 }
 for(const c of courses){
   const papers=new Set([c.doc,...c.plan.papers,...c.sessions.flatMap(s=>s.papers)]);
   c.search=norm([c.title,c.plan.goal,c.plan.scope,c.plan.prerequisites,c.plan.dependencies,c.plan.categories,c.plan.criteria,...c.plan.lessons,
     ...c.sessions.map(s=>s.title),...c.plan.roles.flatMap(r=>ps[r.problem].aliases.map(a=>a.label)),
     ...Array.from(papers,id=>doc(id)?.search),...notes.filter(n=>n.course===c.id).map(n=>n.index),
     ...c.assessments.map(a=>[a.scope,a.gaps].join(' '))].join(' '));
 }
 for(const d of data.papers){
   d.search+=' '+courses.filter(c=>c.doc===d.id||c.plan.papers.includes(d.id)||c.sessions.some(s=>s.papers.includes(d.id))).map(c=>c.title).join(' ').normalize('NFKC').toLowerCase();
 }
 $('switch').innerHTML=data.simulation?'<div class="demo"><strong>模拟验收库 · 不计入真实学习</strong><a href="/">返回主库 →</a></div>':
 '';
 $('developer').hidden=!!prefix||data.simulation||!data.hasDemo;
}
function progressPanel(p){
 const cs=courses.filter(c=>p.courses?.includes(c.id));
 if(!cs.length)return '';
 return `<section class="progress">
 <div class="chips">${cs.map(c=>`<button class="chip problem" data-course="${esc(c.id)}">学习档案 · ${esc(c.title)} →</button>`).join('')}</div></section>`;
}
const mathSections=new Set('原文结论 自己的推导 未验证猜想 讨论成果 知识缺口 历史与背景 定义与假设 核心结论 证明框架 关键方法 讨论与推导 重大问题 先前困难 准确结论 关键突破 新增价值 交流背景 核心问题 主要定理 方法 研究联系 合作设想 交流问题'.split(' '));
function sections(n,exclude=[]){
 if(!n?.text)return '<p class="muted">归档正文暂时无法读取。</p>';
 return n.text.split(/^## /m).slice(1).map(s=>{
   const [heading,...body]=s.trim().split('\n');
   if(!mathSections.has(heading)||exclude.includes(heading)||!body.join('').trim())return '';
   return `<section><h3>${esc(heading==='关键方法'?'数学思想与可迁移方法':heading)}</h3>${md.render(body.join('\n'))}</section>`;
 }).join('');
}
function renderCourses(){
 $('all').classList.remove('active');$('home').classList.remove('active');
 document.querySelectorAll('#menu .active').forEach(b=>b.classList.remove('active'));
 $('title').textContent='学习档案';
 $('results').innerHTML='<div class="control"><input type="search" id="archiveSearch" placeholder="搜索大课、小课、数学问题、文献或关键词" aria-label="搜索大课"></div><div id="archiveList"></div>';
 const search=$('archiveSearch');
 const target=courses.find(c=>c.id===activeCourse);
 if(target&&!target.search.includes(norm(archiveQuery)))archiveQuery='';
 search.value=archiveQuery;
 search.oninput=()=>{archiveQuery=search.value;listCourses()};
 listCourses(target);
 activeCourse='';
}
function listCourses(target){
 const list=$('archiveList'),q=norm(archiveQuery);
 list.replaceChildren();
 for(const c of courses){
   if(!c.search.includes(q))continue;
   const row=document.createElement('details');
   row.className='archive-fold course-entry';
   row.innerHTML=`<summary><strong>${esc(c.title)}</strong>　${esc(c.created.slice(0,10))} · ${c.used} 分钟 · ${esc(c.stage)}</summary><div></div>`;
   list.append(row);
   const body=row.lastElementChild;
   row.ontoggle=()=>{if(row.open&&!body.hasChildNodes())renderCourse(c,body)};
   if(c===target){row.open=true;renderCourse(c,body)}
 }
 if(!list.childElementCount)list.innerHTML='<div class="empty">'+(q?'没有符合条件的大课。':'尚无大课。')+'</div>';
}
function renderCourse(c,body){
 const n=notes.find(v=>v.course===c.id&&v.kind==='A');
 const paper=doc(c.doc);
 const done=c.state==='已完成';
 const pending=c.stage==='待确认归档';
 const sessions=c.sessions.filter(s=>s.path);
 const refIds=new Set([...c.plan.papers,...c.sessions.flatMap(s=>s.papers)]);
 const refs=docs.filter(d=>d.id!==c.doc&&refIds.has(d.id));
 const links=c.plan.roles;
 const assessments=[...new Map((c?.assessments||[]).map(a=>[a.problem,a])).values()];
 const date=c.created.slice(0,10);
 const end=c.finished?.slice(0,10);
 const archive=n?`<div class="archive-text">${sections(n,['知识缺口'])}</div>`:'';
 const records=sessions.length?`<section class="working"><div class="section-head"><h3>小课记录</h3><span>${sessions.length} 节</span></div>
 ${sessions.map((s,i)=>{
   const note=notes.find(v=>v.path===s.path);
   return `<details class="session" ${service.comparison==='before'||i===sessions.length-1?'open':''}>
   <summary>第 ${s.seq} 节　${esc(s.title)} <small>${s.minutes} 分钟</small></summary>
   <div class="session-body"><p class="muted">${esc(note?.locator||'')}</p>${sections(note)}</div></details>`;
 }).join('')}</section>`:'';
 const approval=pending&&!copyMode?(c.confirmation?
 `<div class="finish"><p>请先确认推导、反例和待解问题都已收入档案。系统将校验备份，再清除这 ${sessions.length} 节独立小课正文。</p>
 <button class="save finalize">确认归档并清除小课</button><p role="status" class="finalizeStatus"></p></div>`:
 `<p class="muted">${esc(c.pending_reason||'请先共同整理大课内容。')}</p>`):'';
 const jump=d=>`<button class="paper-jump" data-paper="${esc(d.id)}">${esc(d.title)} →</button>`;
 body.innerHTML=`<article class="archive-view">
 <section class="hero"><div><div class="eyebrow">${esc(date)}${end&&end!==date?' — '+esc(end):''}　·　${c.sessions.length} 节　·　${c.used} 分钟　·　${esc(c.stage)}</div>
 <h2>${esc(c.title)}</h2><p class="hero-desc">${esc(c.plan.goal)}</p>
 <div class="chips">${links.map(l=>tag(l.problem,role[l.role]+' · '+ps[l.problem].name,l.role==='main'?'problem':l.role)).join('')}</div>
 <div class="archive-origin">${badge(paper)} ${jump(paper)} ${esc(n?.locator||'')}</div></div></section>
 ${records}
 ${pending?`<details class="archive-fold draft"><summary>核对整理后的整体档案</summary>${archive}${approval}</details>`:archive}
 ${!done?`<details class="plan"><summary>阅读计划 · ${c.used} / ${c.budget} 分钟</summary>${Object.entries({scope:'范围',prerequisites:'前置知识',dependencies:'证明依赖',categories:'内容分类',criteria:'验收标准'}).map(([k,t])=>`<p>${t} · ${esc(c.plan[k])}</p>`).join('')}${c.plan.lessons.map((v,i)=>`<p>${i+1}. ${esc(v)}</p>`).join('')}</details>`:''}
 ${assessments.length||n?.gaps?`<section class="limits"><h3>知识边界</h3>${assessments.map(a=>`<p><b>${esc(ps[a.problem].name)}</b>　${esc(a.coverage)} · ${esc(a.scope)}<br><span class="muted">${esc(a.gaps)}</span></p>`).join('')}${n?.gaps&&!assessments.some(a=>a.gaps===n.gaps)?`<p>${esc(n.gaps)}</p>`:''}</section>`:''}
 ${refs.length?`<details class="archive-fold"><summary>配套与接触文献 · ${refs.length}</summary>${refs.map(r=>`<p>${badge(r)} ${jump(r)}</p>`).join('')}</details>`:''}
 </article>`;
 const finish=body.querySelector('.finalize');
 if(finish)finish.onclick=async()=>{
   if(busy||!confirm('已核对《'+c.title+'》整体档案，确认清除 '+sessions.length+' 节小课正文并结课？结课成功后，最新数据备份也会移除小课正文。'))return;
   busy=true;finish.disabled=true;
   const status=body.querySelector('.finalizeStatus');
   status.textContent='正在校验备份…';
   try{
     const response=await fetch(prefix+'/manage',{method:'POST',headers:{'Content-Type':'application/json','X-Math600':'local'},
       body:JSON.stringify({op:'finalize',course:c.id,confirm:true,digest:c.confirmation})});
     const result=await response.json();
     if(!result.ok)throw Error(result.error);
     if(courseMode&&body.isConnected)activeCourse=c.id;
     await load();
     if(result.result.backup_error)alert(result.result.backup_error);
     if(courseMode)document.querySelector('.course-entry[open]')?.scrollIntoView();
   }catch(e){status.textContent='请刷新核对结课状态 · '+e.message;finish.disabled=false}
   finally{busy=false}
 };
}
const md=window.markdownit({html:false,linkify:false});
md.disable('image');
md.inline.ruler.before('escape','math',(state,silent)=>{
 const at=state.pos;
 const pair=[['$$','$$'],['\\[','\\]'],['\\(','\\)'],['$','$']].find(([l])=>state.src.startsWith(l,at));
 if(!pair)return false;
 const [l,r]=pair;
 let end=state.src.indexOf(r,at+l.length);
 while(end>0&&state.src[end-1]==='\\'&&r.startsWith('$'))end=state.src.indexOf(r,end+1);
 if(end<=at+l.length||end+r.length>state.posMax)return false;
 if(!silent){
   const token=state.push('math','',0);
   token.content=state.src.slice(at+l.length,end);
   token.block=l==='$$'||l==='\\[';
 }
 state.pos=end+r.length;
 return true;
});
md.renderer.rules.math=(tokens,i)=>{
 const t=tokens[i];
 try{return katex.renderToString(t.content,{displayMode:t.block,trust:false,throwOnError:true,maxExpand:800,maxSize:20})}
 catch{return `<code title="公式未能排版">${esc(t.content)}</code>`}
};
// Mathematical notes are readable in place. Only explicit navigation controls can jump.
md.renderer.rules.link_open=md.renderer.rules.link_close=()=>'';
function bindStudy(){
 function archive(key){
   exitManage();activeCourse=key;courseMode=true;pid='';
   history.replaceState(null,'','#history');
   render();(document.querySelector('.course-entry[open]')||$('title')).scrollIntoView({block:'start'});
 }
 $('history').onclick=()=>archive('');
 document.addEventListener('click',e=>{
   const b=e.target.closest('[data-course]');
   if(b)archive(b.dataset.course);
 });
}

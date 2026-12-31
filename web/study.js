'use strict';
const prefix=location.pathname==='/'?'':location.pathname;
let courseMode=!!prefix||location.hash==='#history', courses=[], activeCourse='', notes=[], readerStack=[], rawMode=false;
function initStudy(data){
 courses=data.courses||[];
 notes=data.papers.flatMap(d=>d.notes||[]);
 $('switch').innerHTML=data.simulation?'<div class="demo"><strong>模拟验收库 · 不计入真实学习</strong><a href="/">返回主库 →</a></div>':
 data.hasDemo?'<div class="sandbox"><a href="/demo">打开模拟课程验收库 ↗</a></div>':'';
}
function linkNote(n,label){
 return `<button class="read" data-note="${esc(n.path)}">${esc(label||n.title)} <span>↗</span></button>`;
}
function noteList(items){
 return items.length?`<div class="detail-block"><h4>归档笔记</h4>${items.map(n=>linkNote(n,(n.kind==='Session'?'小课':n.kind==='Review'?'复核':n.kind)+' · '+n.title)).join('')}</div>`:'';
}
function progressPanel(p){
 const cs=courses.filter(c=>p.courses?.includes(c.id));
 return cs.length?`<section class="progress">${p.covered_scope?`<b>实际范围</b> · ${esc(p.covered_scope)}${p.methods?'<p>关键方法 · '+esc(p.methods)+'</p>':''}<p>知识缺口 · ${esc(p.gaps)}</p>`:''}
 <div class="chips">${cs.map(c=>`<button class="chip problem" data-course="${esc(c.id)}">课程 · ${esc(c.title)} · ${c.state} →</button>`).join('')}
 ${p.evidence_path?linkNote({path:p.evidence_path},'查看覆盖依据'):''}</div></section>`:'';
}
function renderCourses(){
 $('all').classList.remove('active');
 $('home').classList.remove('active');
 document.querySelectorAll('#menu .active').forEach(b=>b.classList.remove('active'));
 $('title').textContent='课程历史';
 const c=courses.find(item=>item.id===activeCourse)||courses[0];
 if(!c){
   $('results').innerHTML='<section class="empty">主库暂无课程记录。完成预读并确定计划后，课程会出现在这里。</section>';
   return;
 }
 const plan=c.plan;
 const a=c.notes.find(n=>n.kind==='A');
 const review=c.notes.filter(n=>n.kind==='Review');
 const refs=[...new Set([...plan.papers,...c.sessions.flatMap(s=>s.papers)])].map(doc).filter(Boolean);
 $('results').innerHTML=`<div class="course-nav">${courses.map(item=>`<button class="chip ${c===item?'problem':'msc'}" data-course="${esc(item.id)}">${esc(item.title)} · ${item.state}</button>`).join('')}</div>
 <section class="hero"><div><div class="eyebrow">大课 · ${esc(c.id)}　${esc(c.created.slice(0,10))}</div>
 <h2>${esc(c.title)}</h2><p class="hero-desc">${esc(plan.goal)}</p>
 <div class="chips">${plan.roles.map(l=>tag(l.problem,(l.role==='main'?'主要问题':l.role==='tool'?'计划工具':'计划关联')+' · '+ps[l.problem].name,l.role==='main'?'problem':l.role)).join('')}</div>
 </div><div class="hero-side">${chip(c.state,'status')}<strong>${c.used} / ${c.budget} 分钟</strong><progress max="${c.budget}" value="${c.used}"></progress>
 <span class="label-sm">已归档 ${c.sessions.length} / ${plan.lessons.length} 节</span></div></section>
 <div class="content"><section class="course-main">
 <div class="section-head"><h3>小课记录</h3><span>剩余预算 ${c.budget-c.used} 分钟</span></div>
 ${plan.lessons.map((t,i)=>{
 const s=c.sessions[i];
 return `<div class="lesson"><span class="num">${String(i+1).padStart(2,'0')}</span><div>${s?linkNote(s):esc(t)}
 <div class="muted">${s?esc(s.created.slice(0,10))+' · '+s.minutes+' 分钟 · '+esc(s.papers.map(id=>doc(id)?.title).join('、')||'主文献'):c.state==='已完成'?'未开展':'计划中'}</div></div></div>`;
 }).join('')}
 <details class="plan"><summary>教学计划与验收标准</summary>${Object.entries({scope:'范围',prerequisites:'前置知识',dependencies:'证明依赖',categories:'内容分类',criteria:'验收标准'}).map(([k,t])=>`<p><b>${t}</b>　${esc(plan[k])}</p>`).join('')}
 ${plan.lessons.map((t,i)=>`<p>${i+1}. ${esc(t)}</p>`).join('')}</details>
 <div class="section-head"><h3>逐问题验收</h3><span>保留历次判断</span></div>
 ${c.assessments.map(r=>`<section class="assessment"><div class="chips">${tag(r.problem,ps[r.problem].name,r.role==='main'?'problem':r.role)}${chip(role[r.role])}${chip(r.coverage,'status')}</div>
 <p>${esc(r.scope)}</p><p>依据 · ${esc(r.evidence)}</p><p class="muted">缺口 · ${esc(r.gaps)}</p></section>`).join('')||'<div class="empty">尚未验收</div>'}
 </section><aside class="detail"><div class="section-title">A 代表 · 综合复习</div><h3>${esc(doc(c.doc).title)}</h3>
 ${a?linkNote(a,'阅读 A 级综合笔记'):'<p class="muted">通过验收后归档</p>'}
 ${noteList(review)}
 ${c.changes.filter(item=>item.event==='review').map(item=>`<p>${esc(JSON.parse(item.detail).verdict)}</p>`).join('')}
 <div class="detail-block"><h4>配套与接触文献</h4>${refs.map(r=>`<p>${badge(r)} ${esc(r.title)}</p>${noteList(r.notes)}`).join('')||'暂无'}</div></aside></div>`;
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
function drawNote(){
 const n=readerStack.at(-1);
 $('back').hidden=readerStack.length<2;
 $('caption').textContent=(prefix?'模拟 · ':'')+n.kind+' · '+n.title;
 $('source').textContent=rawMode?'返回排版':'Markdown 原文';
 $('body').innerHTML=rawMode?'<pre>'+esc(n.markdown)+'</pre>':md.render(n.markdown);
 for(const a of $('body').querySelectorAll('a')){
   const href=a.getAttribute('href');
   if(/^https?:\/\//i.test(href)){a.target='_blank';a.rel='noreferrer';continue}
   a.removeAttribute('href');
   const file=new URL(href,'http://local/'+n.path).pathname.slice(1);
   if(notes.some(v=>v.path===file)){a.href='#';a.dataset.note=file}
 }
 $('body').scrollTop=0;
}
async function openNote(path){
 try{
   const n=await get(prefix+'/note?path='+encodeURIComponent(path));
   readerStack.push(n);rawMode=false;drawNote();
 }catch(e){$('caption').textContent='读取失败';$('body').textContent='无法打开笔记，请检查归档文件。'}
 if(!$('reader').open)$('reader').showModal();
}
function bindStudy(){
 $('history').onclick=()=>{exitManage();courseMode=true;pid='';render()};
 $('close').onclick=()=>$('reader').close();
 $('reader').onclose=()=>{readerStack=[];rawMode=false};
 $('back').onclick=()=>{readerStack.pop();rawMode=false;drawNote()};
 $('source').onclick=()=>{rawMode=!rawMode;drawNote()};
 document.addEventListener('click',e=>{
   const b=e.target.closest('[data-note],[data-course]');
   if(!b)return;
   e.preventDefault();
   if(b.dataset.note)openNote(b.dataset.note);
   if(b.dataset.course){activeCourse=b.dataset.course;$('history').click();$('title').scrollIntoView({block:'nearest'})}
 });
}

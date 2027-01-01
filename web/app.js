'use strict';
const $=s=>document.getElementById(s);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const role={main:'主要问题',other:'其他已关联的覆盖问题',tool:'证明工具 / 相关问题'};
const chip=(v,c='')=>'<span class="chip '+c+'">'+esc(v)+'</span>';
const tag=(id,label,cls='problem')=>'<button class="chip '+cls+'" data-p="'+esc(id)+'">'+esc(label)+'</button>';
const badge=d=>'<span class="grade '+d.grade+'">'+d.grade+'</span>'+(d.bs?'<span class="grade BS">B-S</span>':'');
const mscTags=p=>p.msc.map(s=>chip(s.priority+' MSC '+s.code+' · '+s.status,'msc')).join('')||chip('MSC 待核实','msc');
let ps={},docs=[],pid='',selected='',scope='';
const filters=new Map();
const docFields=['q','grade','state'];
const doc=id=>docs.find(d=>d.id===id);
const alphabet=new Intl.Collator('en',{sensitivity:'base'});
function authorKey(d){
 const first=(d.authors||'').split(/[·;；]/)[0].trim();
 if(!first)return '\uffff';
 if(first.includes(','))return first.replace(/,\s*/,' ');
 const surname=first.match(/(?:^|\s)((?:(?:de|del|van|von|da|di|der|den|la)\s+)*\S+)$/i)[1];
 return surname+' '+first.slice(0,-surname.length).trim();
}
function paperOrder(a,b){
 return a.grade.localeCompare(b.grade)||alphabet.compare(authorKey(a),authorKey(b))
   ||alphabet.compare(a.authors,b.authors)||alphabet.compare(a.title,b.title);
}
const match=(d,p)=>d.links.some(r=>r.problem===p);
function switchScope(id){
 if(scope===id)return;
 filters.set(scope,docFields.map(k=>$(k).value));
 docFields.forEach((k,i)=>$(k).value=filters.get(id)?.[i]||'');
 scope=id;
}
function choose(id){
 exitManage();
 courseMode=false;
 pid=id;selected='';
 if(id)$('home').open=true;
 render();
}
function hero(p){
 const rep=doc(p.representative);
 const [question,formula]=(p.statement||'').split(/\\\[/,2);
 const math=formula?md.renderInline('\\['+formula.split('\\]')[0]+'\\]'):'';
 return `<section class="hero problem-hero"><div><h2>${esc(p.name)}</h2>
 <p class="hero-desc">${esc(question.trim())}</p>${math}</div>
 <div class="hero-side"><span class="label-sm">A 类代表</span>
 <strong>${rep?esc(rep.title):'暂无代表'}</strong></div></section>`;
}
function card(d){
 const main=d.links.find(r=>r.role==='main');
 return `<article class="paper ${d.id===selected?'selected':''}" data-doc="${esc(d.id)}"><div class="paper-line">${badge(d)}
 <div class="paper-body"><div class="chips problem-tag-line">${main?tag(main.problem,'所属问题 · '+ps[main.problem].name):chip('所属问题待归类','status')}</div>
 <h4><button>${esc(d.title)}</button></h4><div class="author">${esc(d.authors)} · ${d.year}</div>
 <div class="chips">${d.links.filter(r=>r!==main).map(r=>tag(r.problem,role[r.role]+' · '+ps[r.problem].name,r.role)).join('')}</div>
 <p class="desc">${esc(d.summary)}</p><div class="chips meta">${chip(d.state,'status')}${mscTags(d)}</div></div><span class="arrow">›</span></div></article>`;
}
function noteHits(d,q){
 return q?(d.notes||[]).filter(n=>n.index?.includes(q)):[];
}
function showPaper(id){
 if(!doc(id))return;
 exitManage();courseMode=false;pid='';switchScope('');selected=id;
 if(!visible(doc(id)))docFields.forEach(k=>$(k).value='');
 history.replaceState(null,'','#paper/'+encodeURIComponent(id));
 render();$('detail')?.scrollIntoView({block:'start'});
}
function digestView(n){
 if(!n?.text)return '';
 const bs=n.kind==='B-S';
 const text=bs?n.text:n.text.split(/^## 快速复习\s*$/m)[1]?.split(/^## /m)[0];
 if(!text)return '';
 const sections=text.split(bs?/^## /m:/^### /m).slice(1);
 const blocks=sections.map(s=>{
   const [name,...lines]=s.trim().split('\n');
   if(!bs&&!['核心问题','重大问题','结论与条件','核心困难','先前困难','数学思想与可迁移方法','数学联系','记忆要点','新增价值'].includes(name))return '';
   if(bs&&!['核心问题','主要定理','方法','研究联系','交流问题'].includes(name))return '';
   const label=name==='方法'?'数学思想与可迁移方法':name;
   return `<section class="recall-item ${label==='数学思想与可迁移方法'?'transfer':label==='记忆要点'?'takeaway':''}"><h4>${esc(label)}</h4>${md.render(lines.join('\n'))}</section>`;
 }).join('');
 return `<div class="recall"><div class="eyebrow">${bs?'交流准备':n.kind==='A'?'快速复习 · 3–5 分钟':'快速复习 · 1–3 分钟'}</div>${blocks}</div>`;
}
function detail(d){
 if(!d)return '';
 const cs=courses.filter(c=>c.doc===d.id||c.plan.papers.includes(d.id)||c.sessions.some(s=>s.papers.includes(d.id)));
 const n=d.notes?.find(v=>v.kind===(d.bs?'B-S':d.grade));
 const review=digestView(n);
 const course=cs.map(c=>`<button class="course-link" data-course="${esc(c.id)}">进入大课${cs.length>1?' · '+esc(c.title):''} →</button>`).join('');
 const reading=(d.notes||[]).filter(v=>v.text&&['B','B-S'].includes(v.kind)).map(v=>{
   const more=sections(v,v===n&&v.kind==='B-S'?['核心问题','主要定理','方法','研究联系','交流问题']:[]);
   return more?`<details><summary>${esc(v.kind)} 阅读笔记 · ${esc(v.title)}</summary>${more}</details>`:'';
 }).join('');
 return `<aside id="detail" class="detail">
 <div class="section-title">文献详情</div>
 <div class="chips">${badge(d)}${chip(d.state,'status')}</div><h3>${esc(d.title)}</h3><p class="author">${esc(d.authors)} · ${d.year}</p>
 <div class="detail-block"><h4>所属数学问题</h4>${d.links.map(r=>`<button class="problem-ref ${r.role==='tool'?'secondary':r.role}" data-p="${esc(r.problem)}"><b>${esc(ps[r.problem].name)}</b>
 <span>${role[r.role]} · ${esc(r.coverage)}${ps[r.problem].representative===d.id?' · 有效 A 代表':''}</span></button>`).join('')||'所属问题待归类'}</div>
 ${review||`<div class="detail-block"><h4>${d.grade==='C'?'一句话进展':'文献概览'}</h4><p>${esc(d.summary)}</p>${n?.unavailable?'笔记暂时无法读取':''}</div>`}
 <div class="paper-side">${reading}
 <details><summary>书目与 MSC 分类</summary><p>${esc([d.doi,d.arxiv,n?.locator].filter(Boolean).join(' · '))}</p><p>${esc(d.msc.map(s=>s.priority+' '+s.code+' · '+s.status).join('、')||'MSC 待核实')}</p></details></div>
 <div class="paper-actions">${course}<a class="source" target="_blank" rel="noreferrer" href="${esc(d.url)}">原文入口 ↗</a></div></aside>`;
}
function renderMenu(){
 const q=norm($('problemSearch').value),p=ps[pid];
 $('menu').innerHTML=Object.values(ps).filter(a=>!q||a.aliases.some(t=>norm(t.label).includes(q))).map(a=>`<button class="problem-btn ${p===a?'active':''}" data-p="${esc(a.id)}"><span class="dot"></span><span><strong>${esc(a.name)}</strong><small>${a.representative?'已选 A 代表':'暂无代表'} · ${esc(a.coverage)}</small></span></button>`).join('')||'<small class="muted">未找到数学问题</small>';
}
function visible(d){
 const q=norm($('q').value),g=$('grade').value,st=$('state').value;
 return (!pid||match(d,pid))&&(!g||d.grade===g||(g==='B-S'&&d.bs))&&(!st||d.state===st)&&(d.search.includes(q)||noteHits(d,q).length);
}
function render(){
 const p=ps[pid];
 $('home').classList.toggle('active',!!p);
 $('all').classList.toggle('active',!p);
 $('title').textContent=p?'数学问题':'全部文献';
 renderMenu();
 $('history').classList.toggle('active',courseMode);
 $('refresh').hidden=courseMode;
 document.querySelector('.toolbar').hidden=courseMode||!!managePage;
 if(managePage)return renderManage();
 document.querySelector('.subtitle').textContent=courseMode?'按问题回顾结论、方法和知识边界':'按规范问题查阅代表文献与关联成果';
 if(courseMode)return renderCourses();
 switchScope(pid);
 document.querySelector('label[for=q]').textContent=p?'当前问题内搜索':'全库搜索';
 const list=docs.filter(visible);
 if(!list.some(d=>d.id===selected))selected=list[0]?.id;
 $('results').innerHTML=`${p?hero(p)+progressPanel(p):''}<div class="stats">${['A','B','C'].map(c=>`<div class="stat ${c}"><small>${c} 级文献</small><b>${list.filter(d=>d.grade===c).length}</b></div>`).join('')}</div>
 <div class="content"><section><div class="section-head"><h3>${p?'关联文献':'文献列表'}</h3><span>${list.length} 条 · 按文献去重</span></div>
 <div class="paper-list">${list.map(card).join('')||'<div class="empty">暂无符合条件的文献。</div>'}</div></section>${detail(doc(selected))}</div>
 `;
}
document.addEventListener('click',e=>{
 const jump=e.target.closest('[data-paper]');
 if(jump){e.preventDefault();showPaper(jump.dataset.paper);return}
 const b=e.target.closest('[data-p],[data-doc]');
 if(!b)return;
 if('p' in b.dataset){choose(b.dataset.p);$('title').scrollIntoView({block:'nearest'});}
 else{exitManage();selected=b.dataset.doc;render();$('detail')?.scrollIntoView({block:'start'});}
});
$('problemSearch').oninput=renderMenu;
$('all').onclick=()=>choose('');
$('q').oninput=render;
$('grade').onchange=$('state').onchange=render;

async function get(path){
 const r=await fetch(path);if(!r.ok)throw Error(r.status);return r.json();
}
async function load(){
 try{
   const data=await get(prefix+'/data');
   ps=data.problems;docs=data.papers.sort(paperOrder);
   initStudy(data);
   initManage(data);
   const st=$('state').value;
   $('state').replaceChildren(new Option('全部状态',''),...Array.from(new Set(docs.map(d=>d.state)),s=>new Option(s,s,false,s===st)));
   if(!ps[pid])pid='';
   if(location.hash.startsWith('#paper/')&&doc(location.hash.slice(7)))showPaper(location.hash.slice(7));
   else render();
 }catch(err){$('results').textContent='读取失败，请检查本机服务。'+err;throw err}
}
$('refresh').onclick=load;
bindStudy();
bindManage();
load();

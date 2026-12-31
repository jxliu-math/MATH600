'use strict';
const $=s=>document.getElementById(s);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const role={main:'主要问题',other:'其他已关联的覆盖问题',tool:'证明工具 / 相关问题'};
const chip=(v,c='')=>'<span class="chip '+c+'">'+esc(v)+'</span>';
const tag=(id,label,cls='problem')=>'<button class="chip '+cls+'" data-p="'+esc(id)+'">'+esc(label)+'</button>';
const badge=d=>'<span class="grade '+d.grade+'">'+d.grade+'</span>'+(d.bs?'<span class="grade BS">B-S</span>':'');
const mscTags=p=>p.msc.map(s=>'<button class="chip msc" data-msc="'+esc(s.code)+'">'+esc(s.priority+' MSC '+s.code+' · '+s.status)+'</button>').join('')||chip('MSC 待核实','msc');
let ps={},docs=[],codes=[],pid,selected='',msc='';
const doc=id=>docs.find(d=>d.id===id);
const match=(d,p)=>d.links.some(r=>r.problem===p);
const label=s=>s.code+' · '+(s.zh?s.zh+' / ':'')+s.en;
function tree(){
 const q=$('code').value.trim().toLowerCase();
 const list=codes.filter(s=>q?label(s).toLowerCase().includes(q):(s.parent||'')===msc);
 const button=(c,t)=>`<button data-msc="${esc(c)}">${esc(t)}</button>`;
 const cur=codes.find(s=>s.code===msc);
 $('branches').innerHTML=(cur?button(cur.parent||'','‹ 上一级')+button('','全部学科'):'')+
 (list.map(s=>button(s.code,label(s))).join('')||'<small>没有下级或匹配项</small>');
}
function choose(id){
 exitManage();
 courseMode=false;
 pid=id; selected=msc=$('q').value=$('grade').value=$('state').value=$('code').value='';
 tree(); render();
}
function hero(p){
 const rep=doc(p.representative);
 return `<section class="hero"><div><div class="eyebrow">规范数学问题 · ${esc(p.aliases.find(a=>a.relation==='alias')?.label||p.id)}</div>
 <h2>${esc(p.name)}</h2><p class="hero-desc">${esc(p.statement)}</p><p class="hero-desc">${esc(p.scope)}</p>
 <div class="chips">${mscTags(p)}</div></div><div class="hero-side"><span class="label-sm">有效 A 代表</span>
 <strong>${rep?esc(rep.title):'暂无代表'}</strong>${rep?chip(rep.state,'status'):''}
 <span class="label-sm">覆盖状态 · ${esc(p.coverage)}</span>${esc(p.evidence)}</div></section>`;
}
function card(d){
 const main=d.links.find(r=>r.role==='main');
 return `<article class="paper ${d.id===selected?'selected':''}" data-doc="${esc(d.id)}"><div class="paper-line">${badge(d)}
 <div class="paper-body"><div class="chips problem-tag-line">${main?tag(main.problem,'所属问题 · '+ps[main.problem].name):chip('所属问题待归类','status')}</div>
 <h4><button>${esc(d.title)}</button></h4><div class="author">${esc(d.authors)} · ${d.year}</div>
 <div class="chips">${d.links.filter(r=>r!==main).map(r=>tag(r.problem,role[r.role]+' · '+ps[r.problem].name,r.role)).join('')}</div>
 <p class="desc">${esc(d.summary)}</p><div class="chips meta">${chip(d.state,'status')}${mscTags(d)}</div></div><span class="arrow">›</span></div></article>`;
}
function detail(d){
 if(!d)return '';
 return `<aside id="detail" class="detail"><div class="section-title">文献详情 · ${esc(d.id)}</div>
 <div class="chips">${badge(d)}${chip(d.state,'status')}</div><h3>${esc(d.title)}</h3><p class="author">${esc(d.authors)} · ${d.year}</p>
 <div class="detail-block"><h4>所属数学问题</h4>${d.links.map(r=>`<button class="problem-ref ${r.role==='tool'?'secondary':r.role}" data-p="${esc(r.problem)}"><b>${esc(ps[r.problem].name)}</b>
 <span>${role[r.role]} · ${esc(r.coverage)}${ps[r.problem].representative===d.id?' · 有效 A 代表':''}</span>${esc(r.evidence)}</button>`).join('')||'所属问题待归类'}</div>
 <div class="detail-block"><h4>评级依据</h4><p>${esc(d.reason||d.summary)}</p><span class="muted">初评 ${esc(d.initial)} · 固有 ${esc(d.intrinsic)} · 最终 ${d.grade}</span></div>
 <div class="detail-block"><h4>文献 MSC</h4><div class="chips">${mscTags(d)}</div></div>
 ${noteList(d.notes||[])}
 <a class="source" target="_blank" rel="noreferrer" href="${esc(d.url)}">原文入口 ↗</a></aside>`;
}
function render(){
 const q=$('q').value.normalize('NFKC').trim().toLowerCase(), g=$('grade').value, st=$('state').value;
 const p=ps[pid];
 $('home').classList.toggle('active',!!p);
 $('all').classList.toggle('active',!p);
 $('title').textContent=p?'数学知识库':'全部文献';
 $('menu').innerHTML=Object.values(ps).map(a=>`<button class="problem-btn ${p===a?'active':''}" data-p="${esc(a.id)}"><span class="dot"></span><span><strong>${esc(a.name)}</strong><small>${a.representative?'已选 A 代表':'暂无代表'} · ${esc(a.coverage)}</small></span></button>`).join('');
 $('history').classList.toggle('active',courseMode);
 document.querySelector('.toolbar').hidden=courseMode||!!managePage;
 if(managePage)return renderManage();
 document.querySelector('.subtitle').textContent=courseMode?'复习小课记录、验收依据与知识缺口':'按规范问题查阅代表文献与关联成果';
 if(courseMode)return renderCourses();
 const list=docs.filter(d=>(!p||match(d,pid))&&(!msc||d.codes.some(c=>c.startsWith(msc)))&&(!g||d.grade===g||(g==='B-S'&&d.bs))&&(!st||d.state===st)&&d.search.includes(q));
 if(p)list.sort((a,b)=>Number(b.links[0]?.problem===pid)-Number(a.links[0]?.problem===pid));
 if(!list.some(d=>d.id===selected))selected=list[0]?.id;
 const relevant=Object.values(ps).filter(a=>(msc||q)&&(!msc||a.msc.some(s=>s.code.startsWith(msc))||list.some(d=>match(d,a.id)))&&(!q||a.aliases.some(t=>t.label.toLowerCase().includes(q))));
 $('results').innerHTML=`<div class="filters">${msc?'<button data-msc="" class="chip status">'+esc(label(codes.find(s=>s.code===msc)))+' ×</button>':''}${relevant.map(a=>tag(a.id,a.name)).join('')}</div>
 ${p?hero(p)+progressPanel(p):''}<div class="stats">${['A','B','C'].map(c=>`<div class="stat ${c}"><small>${c} 级文献</small><b>${list.filter(d=>d.grade===c).length}</b></div>`).join('')}</div>
 <div class="content"><section><div class="section-head"><h3>${p?'关联文献':'文献列表'}</h3><span>${list.length} 条 · 按文献去重</span></div>
 <div class="paper-list">${list.map(card).join('')||'<div class="empty">暂无符合条件的文献。</div>'}</div></section>${detail(doc(selected))}</div>
 <p class="footer-note">MSC 筛选包括文献及关联问题的索引。中文译名仅供辅助检索。B-S 按原等级统计。</p>`;
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-p],[data-msc],[data-doc]');
 if(!b)return;
 if('p' in b.dataset){choose(b.dataset.p);$('title').scrollIntoView({block:'nearest'});}
 else if('msc' in b.dataset){
   exitManage();courseMode=false;msc=b.dataset.msc; pid=selected=$('code').value=''; tree(); render();
 }else{selected=b.dataset.doc;render();if(innerWidth<=900)$('detail').scrollIntoView();}
});
$('home').onclick=()=>choose(Object.keys(ps)[0]);
$('all').onclick=()=>choose('');
$('q').oninput=()=>{pid='';render()};
$('grade').onchange=$('state').onchange=render;
$('code').oninput=tree;
async function get(path){
 const r=await fetch(path);if(!r.ok)throw Error(r.status);return r.json();
}
async function load(){
 try{
   const [data,mscData]=await Promise.all([get(prefix+'/data'),codes.length?codes:get('/msc')]);
   initStudy(data);
   initManage(data);
   ps=data.problems;docs=data.papers;codes=mscData;
   const st=$('state').value;
   $('state').replaceChildren(new Option('全部状态',''),...Array.from(new Set(docs.map(d=>d.state)),s=>new Option(s,s,false,s===st)));
   pid??=Object.keys(ps)[0];tree();render();
 }catch(err){$('results').textContent='读取失败，请检查本机服务。'+err;throw err}
}
$('refresh').onclick=load;
bindStudy();
bindManage();
load();

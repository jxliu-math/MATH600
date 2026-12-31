'use strict';
let managePage='',service,notice='',busy=false;
const copyMode=prefix.includes('/copy/');
const clock=t=>t?esc(t.replace('T',' ').replace('Z','')):'尚无';
function initManage(data){
 service=data;
 if(copyMode){
  $('switch').innerHTML=`<div class="demo"><strong>恢复副本 · ${data.simulation?'模拟资料':'只读核对'}</strong><a href="${prefix.split('/copy/')[0]||'/'}#backup">返回原库 →</a></div>`;
 }else if(data.simulation&&!prefix){
  $('switch').innerHTML='<div class="demo">独立模拟库 · 不计入真实学习</div>';
 }
}
function exitManage(){
 if(managePage||location.hash==='#history')history.replaceState(null,'',location.pathname);
 managePage=notice='';
 $('queue').classList.remove('active');
 $('backup').classList.remove('active');
}
function navManage(page){
 exitManage();courseMode=false;pid='';managePage=page;
 history.replaceState(null,'','#'+page);
 if(service)render();
}
function taskPanel(w){
 const latest=service.frontier.history.find(h=>h.problem===w.problem);
 const canTest=service.simulation&&!copyMode;
 return `<article class="monitor"><div class="section-head"><h3>${tag(w.problem,w.name)}</h3>
 ${chip(!w.enabled?'已暂停':w.ready?'可检索':'等待下一轮',w.ready?'status':'msc')}</div>
 <div class="dates"><div>上次成功<b>${clock(w.success)}</b></div><div>下次计划<b>${clock(w.due)}</b></div></div>
 <p class="muted">检索起点 · ${clock(w.since)}　间隔 ${w.interval_days} 天</p>
 <details><summary>关键词与学科范围</summary><p>${esc(w.keywords.join(' · '))}</p>MSC · ${esc(w.codes.join(' · ')||'不限')}</details>
 ${latest?`<p class="muted">最近一次${latest.ok?'成功':'失败'} · ${esc(latest.detail)}</p>`:''}
 ${canTest?`<div class="actions" data-item="${esc(w.problem)}" data-revision="${w.revision}">${w.ready?'<button data-op="failure">模拟失败</button><button data-op="success">模拟成功</button>':''}<button data-op="toggle" data-enable="${w.enabled?'no':'yes'}">${w.enabled?'暂停':'启用'}</button></div>`:''}</article>`;
}
function frontierPage(){
 const f=service.frontier;
 return `<section class="hero"><div><div class="eyebrow">检索任务 · UTC</div>
 <h2>${f.tasks.length?'本轮 '+f.tasks.length+' 个问题':'当前没有到期任务'}</h2>
 <p class="hero-desc">${service.simulation?'模拟操作只更新验收库，不会发起网络请求。':'只有完成学习、充分覆盖且适合持续关注的问题才会入队。'}</p>
 ${f.tasks.map(t=>`<p class="window">${tag(t.problem,t.name)} ${clock(t.since)} → ${clock(t.until)}</p>`).join('')}
 </div><div class="hero-side"><strong>${f.queue.filter(w=>w.enabled).length} 个已启用</strong><span class="muted">共 ${f.history.length} 次记录</span></div></section>
 <section class="monitors">${f.queue.map(taskPanel).join('')||'<div class="empty">尚未建立监控问题。文献评级和工具关联不会自动触发检索。</div>'}</section>
 <div class="section-head"><h3>检索历史</h3><span>失败保留原检索起点</span></div>
 ${f.history.map(h=>`<article class="record"><div class="chips">${chip(h.ok?'成功':'失败',h.ok?'problem':'status')}${tag(h.problem,ps[h.problem].name)}<span class="muted">${clock(h.since)} → ${clock(h.until_time)}</span></div>
 <p>${esc(h.detail)}</p>${h.results.map(r=>`<p>${esc(r.candidate?'候选 '+r.candidate:r.grade)} · ${esc(r.title)} ${esc(r.guidance||'')} ${r.version?'v'+r.version:''}</p>`).join('')}</article>`).join('')||'<div class="empty">暂无检索记录</div>'}`;
}
function githubPanel(){
 const s=service.sync;
 if(!s)return '';
 if(s.error)return '<div class="record">GitHub 同步不可用 · '+esc(s.error)+'</div>';
 return '<article class="monitor" style="margin-bottom:18px;overflow-wrap:anywhere"><div class="eyebrow">GITHUB · 仅程序版本</div>'+
 '<h2><a href="https://github.com/'+esc(s.repo)+'" target="_blank" rel="noreferrer">'+esc(s.repo)+' ↗</a></h2>'+
 '<p>仅允许私有仓库 · main 分支。同步源码、测试和说明。课程、笔记、PDF、数据库、备份及个人进度留在本机。</p>'+
 '<details><summary>查看全部 '+s.files.length+' 个文件 · '+Math.ceil(s.size/1024)+' KB</summary><p style="overflow-wrap:anywhere">'+s.files.map(esc).join(' · ')+'</p></details>'+
 '<div class="actions"><button class="save" data-op="github" '+(busy?'disabled':'')+'>一键同步到 GitHub</button></div></article>';
}
function archivePage(){
 if(copyMode)return '<div class="empty">此处为恢复副本，核对后可返回原库管理备份。</div>';
 return githubPanel()+`<div class="monitors">
 <article class="monitor"><div class="eyebrow">DATA · 本机</div><h2>数据备份</h2><p>保存数据库快照、课程、笔记、已登记 PDF、分类规则、MSC 和轮询记录。</p><button class="save" data-op="data">生成数据 ZIP</button></article>
 <article class="monitor"><div class="eyebrow">PROJECT · 迁移</div><h2>完整项目</h2><p>包含数据备份、应用源码、离线渲染依赖、手册与启动脚本。新电脑需安装 Python。</p><button class="save" data-op="project">生成迁移 ZIP</button></article></div>
 <p class="muted">仅保存至本机 ${esc(service.storage)}。恢复时先校验，再写入全新目录，原库保持不变。</p>
 ${service.copies?.length?'<details class="plan"><summary>已恢复的只读副本 · '+service.copies.length+'</summary>'+service.copies.map(id=>`<p><a href="${prefix}/copy/${esc(id)}#queue">${esc(id)} →</a></p>`).join('')+'</details>':''}
 <div class="section-head"><h3>本地备份</h3><span>${service.archives.length} 个文件</span></div>
 ${service.archives.map(a=>`<article class="record archive"><div><b>${esc(a.name)}</b><p class="muted">${(a.size/1048576).toFixed(2)} MB</p></div>
 <div class="actions" data-name="${esc(a.name)}"><button data-op="verify">校验</button><button data-op="restore">恢复到新目录</button></div></article>`).join('')||'<div class="empty">暂无本地 ZIP。首次导出完成后可在此校验和恢复。</div>'}`;
}
function renderManage(){
 const q=managePage==='queue';
 $('home').classList.remove('active');$('all').classList.remove('active');
 $('queue').classList.toggle('active',q);$('backup').classList.toggle('active',!q);
 $('title').textContent=q?'前沿轮询':'备份与恢复';
 document.querySelector('.subtitle').textContent=q?'按规范问题轮换，分别保存每次检索的时间范围。':'程序同步与本地备份分开操作 · 不自动上传';
 $('results').innerHTML=`<div class="notice" role="status">${notice}</div>${q?frontierPage():archivePage()}`;
}
async function operate(b){
 if(busy||copyMode)return;
 const op=b.dataset.op,ctx=b.parentElement.dataset;
 if(op==='github'&&!confirm('确认同步 '+service.sync.files.length+' 个程序文件到私有仓库 '+service.sync.repo+' / main？学习数据不上传。'))return;
 busy=true;
 const x=op==='github'?{op,digest:service.sync.digest,confirm:true}:['data','project'].includes(op)?{op:'backup',kind:op}:['restore','verify'].includes(op)?{op,name:ctx.name}:
 op==='toggle'?{op,problem:ctx.item,enabled:b.dataset.enable==='yes'}:
 {op:'simulate',problem:ctx.item,revision:Number(ctx.revision),ok:op==='success'};
 notice='正在处理…';renderManage();
 try{
  const response=await fetch(prefix+'/manage',{method:'POST',headers:{'Content-Type':'application/json','X-Math600':'local'},body:JSON.stringify(x)});
  const data=await response.json();if(!data.ok)throw Error(data.error);
  const r=data.result;
  if(op==='github'){
   notice=(r.changed?'已推送并核实':'远端已是相同版本，无需推送')+' · <a target="_blank" rel="noreferrer" href="https://github.com/'+esc(r.repo)+'/commit/'+esc(r.commit)+'">查看提交 '+esc(r.commit.slice(0,10))+' ↗</a> · 学习数据未上传';
   busy=false;
  }else if(r.restored)notice=`已校验并恢复到 ${esc(r.restored)}　<a id="openCopy" href="${prefix}/copy/${r.restored.split('/').pop()}#queue">查看恢复副本 →</a>`;
  else if(r.verified)notice=(r.path?'已生成 '+esc(r.path)+' · ':'')+r.count+' 个文件通过校验';
  else notice=op==='failure'?'已记录模拟失败，成功时间未推进。':'模拟库已更新。';
  busy=false;await load();
 }catch(e){busy=false;notice='操作失败 · '+esc(e.message);if(managePage)renderManage()}
 finally{busy=false}
}
function bindManage(){
 for(const id of ['queue','backup'])$(id).onclick=()=>navManage(id);
 document.addEventListener('click',e=>{const b=e.target.closest('[data-op]');if(b)operate(b)});
 function fromHash(){
  const id=location.hash.slice(1);
  if(['queue','backup'].includes(id))navManage(id);
 }
 fromHash();window.addEventListener('hashchange',fromHash);
}

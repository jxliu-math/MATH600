'use strict';
let managePage='',service,notice='',busy=false;
const copyMode=prefix.includes('/copy/')||['/demo/before','/demo/after'].includes(prefix);
const clock=t=>t?esc(t.replace('T',' ').replace('Z','')):'尚无';
function initManage(data){
 service=data;
 if(data.comparison||data.hasComparison){
  const before=data.comparison==='before';
  $('switch').innerHTML=`<div class="demo compare"><strong>模拟结课 · ${data.comparison?'只读对照':'原模拟库'}</strong>
  <nav aria-label="结课对照"><a href="/demo/before#history" ${before?'aria-current="page"':''}>清理前</a><a href="/demo/after#history" ${data.comparison==='after'?'aria-current="page"':''}>清理后</a></nav>
  <a href="${data.comparison?'/demo#history':'/'}">${data.comparison?'返回模拟库':'返回主库'} →</a></div>`;
 }else if(copyMode){
  $('switch').innerHTML=`<div class="demo"><strong>恢复副本 · ${data.simulation?'模拟资料':'只读核对'}</strong><a href="${prefix.split('/copy/')[0]||'/'}#backup">返回原库 →</a></div>`;
 }else if(data.simulation&&!prefix){
  $('switch').innerHTML='<div class="demo">独立模拟库 · 不计入真实学习</div>';
 }
}
function exitManage(){
 if(managePage||location.hash==='#history'||location.hash.startsWith('#paper/'))history.replaceState(null,'',location.pathname);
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
 const link=name=>'<a target="_blank" rel="noreferrer" href="https://github.com/'+esc(name)+'">'+esc(name)+' ↗</a>';
 const button=(op,label)=>'<div class="actions"><button class="save" data-op="'+op+'" '+(busy?'disabled':'')+'>'+label+'</button></div>';
 return '<div class="monitors" style="overflow-wrap:anywhere">'+
 '<article class="monitor"><div class="eyebrow">GITHUB · 私有</div><h2>学习数据</h2>'+
 (s.dataRepo?link(s.dataRepo)+'<p>阅读状态、课程、笔记、旧版附件（如有）、分类、MSC、轮询、交接手册、进度文件和上课指令。自动校验，保留本地 ZIP 和远端历史。</p>'+
 '<details><summary>备份范围与限制</summary><p>主库快照 latest.zip 未额外加密，最大 95 MiB。请确认有权保存旧版附件和交流资料。</p></details>'+
 button('github-data','一键备份数据到 GitHub'):'<p>本机尚未绑定私有数据仓库。</p>')+'</article>'+
 '<article class="monitor"><div class="eyebrow">GITHUB · 公开</div><h2>系统程序</h2>'+link(s.repo)+
 '<p>源码、界面、测试、分类样例与说明。任何人都能查看。排除个人学习数据、备份和本机配置。</p>'+
 '<details><summary>查看全部 '+s.files.length+' 个文件 · '+Math.ceil(s.size/1024)+' KB</summary><p>'+s.files.map(esc).join(' · ')+'</p></details>'+
 button('github','一键更新系统到 GitHub')+'</article></div>';
}
function archivePage(){
 if(copyMode)return '<div class="empty">此处为恢复副本，核对后可返回原库管理备份。</div>';
 return githubPanel()+`<div class="monitors">
 <article class="monitor"><div class="eyebrow">DATA · 本机</div><h2>数据备份</h2><p>保存数据库快照、课程、笔记、旧版附件（如有）、分类规则、MSC 和轮询记录。主库还会备份已有的交接手册、进度文件和上课指令。</p><button class="save" data-op="data">生成数据 ZIP</button></article>
 <article class="monitor"><div class="eyebrow">PROJECT · 迁移</div><h2>完整项目</h2><p>包含数据备份、应用源码、离线渲染依赖、手册与启动脚本。新电脑需安装 Python。</p><button class="save" data-op="project">生成迁移 ZIP</button></article></div>
 <p class="muted">仅保存至本机 ${esc(service.storage)}。数据包和迁移包各保留最新一份，新包校验成功才替换同类旧包。恢复到全新目录。</p>
 ${service.copies?.length?'<details class="plan"><summary>已恢复的只读副本 · '+service.copies.length+'</summary>'+service.copies.map(id=>`<p><a href="${prefix}/copy/${esc(id)}#queue">${esc(id)} →</a></p>`).join('')+'</details>':''}
 <div class="section-head"><h3>本地备份</h3><span>${service.archives.length} 个文件</span></div>
 ${service.archives.map(a=>`<article class="record archive"><div><b>${esc(a.name)}</b><p class="muted">${new Date(a.updated).toLocaleString("zh-CN")} · ${(a.size/1048576).toFixed(2)} MB</p></div>
 <div class="actions" data-name="${esc(a.name)}"><button data-op="verify">校验</button><button data-op="restore">恢复到新目录</button></div></article>`).join('')||'<div class="empty">暂无本地 ZIP。首次导出完成后可在此校验和恢复。</div>'}`;
}
function renderManage(){
 const q=managePage==='queue';
 $('home').classList.remove('active');$('all').classList.remove('active');
 $('queue').classList.toggle('active',q);$('backup').classList.toggle('active',!q);
 $('title').textContent=q?'前沿轮询':'备份与恢复';
 document.querySelector('.subtitle').textContent=q?'按规范问题轮换，分别保存每次检索的时间范围。':'GitHub 同步与本地 ZIP · 仅在确认后上传';
 $('results').innerHTML=`<div class="notice" role="status">${notice}</div>${q?frontierPage():archivePage()}`;
}
async function operate(b){
 if(busy||copyMode)return;
 const op=b.dataset.op,ctx=b.parentElement.dataset;
 if(op==='github'&&!confirm('确认同步 '+service.sync.files.length+' 个程序文件到公开仓库 '+service.sync.repo+' / main？学习数据不上传。'))return;
 if(op==='github-data'&&!confirm('确认上传主库数据快照到私有仓库 '+service.sync.dataRepo+'？包含阅读记录、课程、笔记、旧版附件（如有）、分类、MSC、轮询、交接手册、进度文件和上课指令。ZIP 未额外加密，历史版本将保留。'))return;
 busy=true;
 const x=op==='github-data'?{op,repo:service.sync.dataRepo,confirm:true}:op==='github'?{op,digest:service.sync.digest,confirm:true}:['data','project'].includes(op)?{op:'backup',kind:op}:['restore','verify'].includes(op)?{op,name:ctx.name}:
 op==='toggle'?{op,problem:ctx.item,enabled:b.dataset.enable==='yes'}:
 {op:'simulate',problem:ctx.item,revision:Number(ctx.revision),ok:op==='success'};
 notice='正在处理…';renderManage();
 try{
  const response=await fetch(prefix+'/manage',{method:'POST',headers:{'Content-Type':'application/json','X-Math600':'local'},body:JSON.stringify(x)});
  const data=await response.json();if(!data.ok)throw Error(data.error);
  const r=data.result;
  if(op==='github'||op==='github-data'){
   notice=(r.changed?'已推送并核实':'远端已是相同版本，无需推送')+' · <a target="_blank" rel="noreferrer" href="https://github.com/'+esc(r.repo)+'/commit/'+esc(r.commit)+'">查看提交 '+esc(r.commit.slice(0,10))+' ↗</a> · '+(op==='github'?'仅系统程序，学习数据未上传':'私有数据备份 · 本地副本 '+esc(r.local));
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
  else if(service&&id.startsWith('paper/'))showPaper(id.slice(6));
 }
 fromHash();window.addEventListener('hashchange',fromHash);
}

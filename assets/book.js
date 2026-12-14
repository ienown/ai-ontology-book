'use strict';
const $=id=>document.getElementById(id),app=$('app'),pad=n=>String(n).padStart(2,'0');
const times=[40,45,40,40,50,55,55,50,60,55,50,55,60,60];
const sections=['为什么人工智能需要本体','建立第一个企业本体','从资料到企业业务知识','开发 AI 智能问数系统'];
const group=n=>n<4?0:n<8?1:n<11?2:3;
const hints=['从三份车流简报发现歧义','分类、框架与共享概念','概念、实例、属性与关系','一份台账的三种表达','从 20 个问题划定建模范围','把路网事实写成三元组','从知识图谱里查错','访谈、资料清单与口径冲突','用查询对账，识别重复计算','把业务规则写进指标','让模型生成查询条件','检索制度，调用计算工具','运行本地项目，选接通义千问','完成风雪天气专题分析'];
const chev='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 5 7 7-7 7"/></svg>';
const arrow='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12h17m-7-7 7 7-7 7"/></svg>';
const moon='<svg viewBox="0 0 24 24"><path d="M20.6 14A9 9 0 0 1 10 3.4 8.8 8.8 0 1 0 20.6 14Z"/></svg>';
const sun='<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2m0-16-2 2M6 18l-2 2"/></svg>';
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
let state={done:[],size:18,last:0,dark:false},timer,goBack='home',scrollLast=0,lastBreak=0;
try{Object.assign(state,JSON.parse(localStorage.getItem('qh-ai-v1')||'{}'))}catch{}
const notice=s=>{clearTimeout(timer);$('notice').textContent=s;timer=setTimeout(()=>$('notice').textContent='',2400)};
function save(){try{localStorage.setItem('qh-ai-v1',JSON.stringify(state))}catch{notice('当前浏览器无法持久保存，本次阅读仍可使用。')}}
function style(){
  document.documentElement.classList.toggle('dark',state.dark);
  $('theme').innerHTML=state.dark?sun:moon;
  document.documentElement.style.setProperty('--size',state.size+'px');
  $('textsize').value=state.size;$('fontsize').value=state.size+' px';
}
$('theme').onclick=()=>{state.dark=!state.dark;style();save()};
$('textsize').oninput=e=>{state.size=+e.target.value;style();save()};
const breakPoint=()=>innerWidth<=820?2:innerWidth<=1150?1:0;
function sideDefault(){
 const bp=breakPoint();if(bp===lastBreak)return;lastBreak=bp;
 document.body.classList.toggle('toc-folded',bp===2);
 document.body.classList.toggle('local-folded',bp>=1);
 syncToggle();
}
function syncToggle(){
 for(const [id,cls] of [['sideToggleL','toc-folded'],['sideToggleR','local-folded']]){
  const b=$(id);b.setAttribute('aria-expanded',String(!document.body.classList.contains(cls)));
 }
}
function bindToggle(id,cls){
 $(id).onclick=()=>{document.body.classList.toggle(cls);syncToggle();
  const key=cls==='toc-folded'?'全章目录':'本章内容';
  notice(document.body.classList.contains(cls)?'已折叠'+key:'已展开'+key);
 };
}
bindToggle('sideToggleL','toc-folded');bindToggle('sideToggleR','local-folded');
addEventListener('resize',sideDefault,{passive:true});
function fontBox(hide){$('fontbox').hidden=hide;$('font').setAttribute('aria-expanded',String(!hide))}
$('font').onclick=()=>fontBox(!$('fontbox').hidden);
document.addEventListener('click',e=>{if(!e.target.closest('#fontbox,#font'))fontBox(true)});
$('print').onclick=()=>{fontBox(true);print()};
$('printall').onclick=()=>{fontBox(true);goBack=location.hash.slice(1)||'home';location.hash='print'};
let opened=[];
addEventListener('beforeprint',()=>{opened=[...app.querySelectorAll('details:not([open])')];opened.forEach(x=>x.open=true)});
addEventListener('afterprint',()=>opened.forEach(x=>x.open=false));
function progress(){return `<div class="progress"><span>学习进度</span><progress aria-label="已完成章节" value="${state.done.length}" max="14"></progress><b>${state.done.length} / 14</b></div>`}
const finish=n=>state.done.includes(n)?'✓':pad(n);
function catalog(side=0){
  return sections.map((t,p)=>`<section class="unit"><h3><small>第${'一二三四'[p]}篇</small>${t}</h3>${chapters.map(({title},i)=>group(i+1)===p?`<a class="row ${side===i+1?'active':''} ${state.done.includes(i+1)?'done':''}" href="#ch${i+1}"><b>${finish(i+1)}</b><div>${esc(title)}${side?'':'<small>'+hints[i]+'</small>'}</div>${side?'':'<span>'+times[i]+' 分钟</span>'+chev}</a>`:'').join('')}</section>`).join('')
}
function home(){
 const last=state.last>0,go=last&&state.done.includes(state.last)?(chapters.findIndex((_,i)=>!state.done.includes(i+1))+1||state.last):state.last||1;
 return `<div class="wrap home"><section class="hero">
 <div class="eyebrow"><span></span>青海收费公路 · 案例教材</div>
 <h1>AI 本体应用入门</h1>
 <p>从知识表示到企业智能问数</p>
 <div class="meta"><span>14 章</span><span>14 个交互实验</span><span>84 道练习</span></div>
 <a class="primary" href="#ch${go}">${last?'继续学习':'开始学习'}<i></i>第 ${go} 章 ${arrow}</a></section>
 <div class="under"><div class="catalog"><div class="headline"><h2>学习目录</h2>${progress()}</div>${catalog()}</div>
 <aside class="intro"><div class="coverQuiz"><div class="kicker">导入题 &nbsp; / &nbsp; 01</div><h3>“昨天有多少车？”</h3>
 <p>给收费站出口安排班次，下面哪份数据最有用？</p>
 <div id="fast">${['出口通行 12 万车次','沿线断面累计 28 万车次','去重后共 10 万辆'].map((s,i)=>`<button data-option="${i}"><b>${'ABC'[i]}</b>${s}</button>`).join('')}</div>
 <div id="reason" aria-live="polite"></div></div>
 <div class="how"><h3>第一次打开这本书</h3><p>没有写过代码也可以从第一章读起。先动手试图解，再展开习题答案。到第九章，用随书数据库核对第一条 SQL。</p>
 <p>全书可离线阅读。第十三章的本地实验需要 Python 3.10 或更新版本。云模型为选修。</p>
 <a href="#files">查看客户资料与代码 ${arrow}</a></div>
 <div class="how"><h3>本书的客户是谁？</h3><p>一家管理青海省域收费公路的虚构企业。你将用四条路线的样本研究养护、收费、运营、车流和天气。</p><a href="#docs">打开客户交接记录 ${arrow}</a></div>
 </aside></div></div>`
}
function page(n,all=false){
 let c=chapters[n-1];
 return `<article class="prose"><div class="kicker">第 ${pad(n)} 章 &nbsp; / &nbsp; ${sections[group(n)]} &nbsp; · &nbsp; ${times[n-1]} 分钟</div><h1>${esc(c.title)}</h1><div class="lead">${c.lead}</div>
 ${c.parts.map((p,i)=>`<h2 id="sec${n}-${i}">${p.h}</h2>${p.html.replace('class="lab"','class="lab" data-lab="'+n+'"')}`).join('')}
 <h2 id="sec${n}-quiz">课后练习</h2>
 <div class="answerbar"><span>先写下判断依据，再对照解析。</span><button class="outline" data-expand>展开全部答案</button></div>
 ${c.tests.map(x=>`<details class="test" ${all?'open':''}><summary>${x.q}</summary><div><b>参考答案</b>${x.a}</div></details>`).join('')}
 ${all?'':`<div class="footnav"><a href="${n>1?'#ch'+(n-1):'#home'}">← ${n>1?'上一章':'目录'}</a><button class="outline" id="done" data-id="${n}">${state.done.includes(n)?'✓ 已完成 · 撤销':'标为已完成'}</button><a class="primary" href="${n===14?'#files':'#ch'+(n+1)}">${n===14?'配套资料':'下一章'} ${arrow}</a></div>`}</article>`
}
function reader(n){
 state.last=n;save();
 return `<div class="reading"><aside class="toc"><a class="contents" href="#home">← 全书目录</a>${catalog(n)}</aside>
 <div class="readingMain"><a class="crumb" href="#home">← 目录</a>${page(n)}</div>
 <aside class="local"><b>本章内容</b>${chapters[n-1].parts.concat([{h:'课后练习'}]).map((s,i)=>`<a href="#ch${n}/${i===chapters[n-1].parts.length?'quiz':i}">${s.h}</a>`).join('')}<a href="#ch${n}/lab" class="toLab">↳ 随堂实验</a><a href="#ch${n}" class="toTop">↑ 本章开头</a></aside></div>`
}
function labs(){
 return `<div class="wrap library"><div class="kicker">边学边做 &nbsp; / &nbsp; 14 个实验</div><h1>交互实验</h1><p>每个实验都可以反复操作。点击卡片进入对应章节，在实验下方继续阅读。</p><div class="labgrid">${labNames.map((l,i)=>`<a href="#ch${i+1}/lab"><span>实验 ${pad(i+1)} ${arrow}</span><h3>${l}</h3><p>${hints[i]}</p></a>`).join('')}</div></div>`
}
function files(){
 const rows=[
 ['01','接收资料','从台账和会议纪要整理资产，确认哪些问题有数据可答。',[['#docs','交接记录与制度摘录'],['customer-data/客户台账.xlsx','原始台账 · Excel'],['#guide','数据库字段字典']]],
 ['02','建立本体','先读小规模图谱，再对应到原型使用的业务词典。',[['ontology/example.ttl','示例图谱 · Turtle'],['ontology/shapes.ttl','校验规则 · SHACL'],['ontology/model.json','业务模型 · JSON']]],
 ['03','核对数据','从完整的 2025 年样本库查询数字。所需软件和第一条命令都在 SQL 实验里。',[['#sql','SQL 跟做实验'],['database/schema.sql','建表语句'],['database/qinghai.db','SQLite 数据库 · 约 32 MB']]],
 ['04','运行问数项目','打开本地文件夹中的 project，按指南操作。Python 程序需要整套教材目录。',[['#help','项目运行指南'],['project/ask.py','问数程序 · Python'],['project/test.py','验收测试 · Python']]],
 ['05','提交毕业报告','先用空白工作表自测，再打开参考结果。所有金额与路况均为教学数据。',[['templates/项目工作簿.xlsx','调研至验收 · Excel 模板'],['#ch14','评分细则与复盘'],['project/report.html','风雪专题报告 · 参考答案']]]
 ];
 return `<div class="wrap library"><div class="kicker">青海收费公路 &nbsp; / &nbsp; 2025 模拟数据</div><h1>项目资料</h1><p>材料已保存在教材文件夹内。建议先读交接记录，记下需要向客户确认的事项。</p><p>情境中的单位与经营数据均为虚构。样本库包含四条路线的八个有向路段，只用于练习。</p>${rows.map(([no,t,d,links])=>`<section class="fileRow"><b>${no}</b><div><h3>${t}</h3><p>${d}</p></div><div>${links.map(([u,l])=>`<a href="${u}" ${u.startsWith('#')?'':u.endsWith('.html')?'target="_blank" rel="noopener"':'download'}>${l} <span>${u.startsWith('#')?'→':u.endsWith('.html')?'↗':'↓'}</span></a>`).join('')}</div></section>`).join('')}</div>`
}
function render(){
 const [key='',dest]=location.hash.slice(1).split('/'),n=/^ch([1-9]|1[0-4])$/.test(key)?Number(key.slice(2)):0;
 document.body.classList.toggle('has-reading',!!n);
 if(n){const bp=breakPoint();document.body.classList.toggle('toc-folded',bp===2);document.body.classList.toggle('local-folded',bp>=1);syncToggle()}
 const cat=n?'home':key==='labs'||key==='refs'?key:key==='files'||extra[key]?'files':'home';
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+cat));
 if(n)app.innerHTML=reader(n);
 else if(key==='labs')app.innerHTML=labs();
 else if(key==='files')app.innerHTML=files();
 else if(key==='print')app.innerHTML=`<div class="single"><div class="footnav"><a href="#${esc(goBack)}">← 返回阅读</a><button class="primary" onclick="window.print()">打印 / 另存为 PDF</button></div>${chapters.map((_,i)=>page(i+1,true)).join('')}</div>`;
 else if(Object.hasOwn(extra,key))app.innerHTML=`<div class="single"><a href="#${key==='refs'?'home':'files'}">← ${key==='refs'?'学习目录':'项目资料'}</a><article class="prose">${extra[key]}</article></div>`;
 else app.innerHTML=home();
 app.insertAdjacentHTML('beforeend','<footer class="wrap"><span>AI 本体应用入门　·　青海收费公路教学案例</span><a href="#home">返回目录 ↑</a></footer>');
 document.title=(n?pad(n)+' · ':'')+(app.querySelector('h1')?.innerText||'配套资料')+' ｜ 本体与智能问数';
 app.querySelectorAll('.lab').forEach(el=>mountLab(el,+el.dataset.lab));
 app.querySelectorAll('pre').forEach(pre=>{let b=document.createElement('button');b.className='copy';b.textContent='复制';b.onclick=async()=>{const code=pre.querySelector('code')?.textContent||'';try{await navigator.clipboard.writeText(code);notice('已复制')}catch{let t=document.createElement('textarea');t.value=code;document.body.append(t);t.select();let ok=document.execCommand('copy');t.remove();notice(ok?'已复制':'请手动选择代码复制')}};pre.prepend(b)});
 app.focus({preventScroll:true});
 const tab=app.querySelector('.toc .active');if(tab)tab.closest('.toc').scrollTop=tab.offsetTop-190;
 const el=dest==='lab'?app.querySelector('.lab'):$('sec'+n+'-'+dest);
 if(el)el.scrollIntoView();else window.scrollTo(0,0);
 scrollLast=window.scrollY;
 track();
}
app.addEventListener('click',e=>{
 let btn=e.target.closest('button');if(!btn)return;
 if(btn.hasAttribute('data-option')){
 const i=+btn.dataset.option;document.querySelectorAll('#fast button').forEach(b=>b.classList.toggle('chosen',b===btn));
 $('reason').textContent=['选对了。每次出口通行都可能带来工作量。再按站点和小时拆开，就能看见客流高峰。','一辆车会经过多个断面。安排收费员班次，更需要关注出口的工作量。','一辆车可能在一天里多次驶出。去重后，这些重复的工作量就消失了。'][i];
 }
 if(btn.hasAttribute('data-expand')){
 let list=[...btn.closest('article').querySelectorAll('details')],flag=list.some(d=>!d.open);
 list.forEach(x=>x.open=flag);btn.textContent=flag?'收起全部答案':'展开全部答案';
 }
 if(btn.id==='done'){const i=+btn.dataset.id,was=state.done.includes(i);state.done=was?state.done.filter(n=>n!==i):state.done.concat(i);save();
 btn.textContent=was?'标为已完成':'✓ 已完成 · 撤销';const row=app.querySelector('.toc .active');row.classList.toggle('done',!was);row.querySelector('b').textContent=finish(i);notice('已完成 '+state.done.length+' / 14 章')}
});
function track(){
 let y=window.scrollY,h=document.documentElement.scrollHeight-innerHeight;
 const down=y>scrollLast+2,up=y<scrollLast-2;
 if(down&&y>110){$('mast').classList.add('mast-hidden');document.body.classList.add('mast-hidden')}
 else if(up||y<60){$('mast').classList.remove('mast-hidden');document.body.classList.remove('mast-hidden')}
 scrollLast=y;
 $('bar').style.width=(h>0?100*y/h:0)+'%';
 const titles=[...app.querySelectorAll('.readingMain h2')],current=titles.filter(t=>t.getBoundingClientRect().top<=155).pop();
 app.querySelectorAll('.local a').forEach((a,i)=>a.classList.toggle('hot',!!current&&titles[i]===current));
}
function plain(html){let t=document.createElement('template');t.innerHTML=html;return t.content.textContent.replace(/\s+/g,' ')}
const idx=[];
for(const [i,c] of chapters.entries()){
 const base='#ch'+(i+1);
 idx.push([base,c.title,plain(c.lead)]);
 c.parts.forEach((p,j)=>idx.push([base+'/'+j,pad(i+1)+' · '+p.h,plain(p.html)]));
 idx.push([base+'/lab','实验 '+pad(i+1),labNames[i]]);
 idx.push([base+'/quiz',pad(i+1)+' · 练习和答案',plain(c.tests.map(x=>x.q+' '+x.a).join(' '))])
}
for(const [k,v] of Object.entries(extra))idx.push(['#'+k,plain(v).split(' ').slice(0,2).join(' '),plain(v)])
function search(){
 const v=$('query').value.trim().toLowerCase(),list=[];
 if(v)for(const [href,title,body] of idx){
 let i=body.toLowerCase().indexOf(v);if(i<0&&!title.toLowerCase().includes(v))continue;
 const snippet=i<0?esc(body.slice(0,72)):esc(body.slice(Math.max(0,i-22),i))+'<mark>'+esc(body.slice(i,i+v.length))+'</mark>'+esc(body.slice(i+v.length,i+v.length+54));
 list.push(`<a href="${href}"><b>${esc(title)}</b><small>${snippet}</small></a>`)
 }
 $('hits').innerHTML=v?list.join('')||'<p>没有匹配结果，请换一个关键词。</p>':'<p>搜索 14 章正文、练习解析与配套指南。</p>';
}
$('search').onclick=()=>{$('find').showModal();search();$('query').focus();$('query').select()};
$('query').oninput=search;
$('query').onkeydown=e=>{if(e.key==='Escape'){$('find').close();e.preventDefault()}if(e.key==='Enter'&&!e.isComposing){e.preventDefault();$('hits').querySelector('a')?.click()}};
$('hits').onclick=e=>{if(e.target.closest('a'))$('find').close()};
document.addEventListener('keydown',e=>{if(e.key==='Escape')fontBox(true);if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();$('search').click()}});
document.addEventListener('click',e=>{const a=e.target.closest('a');if(a&&a.getAttribute('href')?.startsWith('#')&&a.hash===location.hash){e.preventDefault();render()}});
addEventListener('scroll',track,{passive:true});addEventListener('hashchange',render);style();sideDefault();render();

'use strict';
const labNames=['同一批车，三个数字','四张知识表示的时间卡','把一条观测拆成概念','一段公路的关系图','为什么要保留这个字段？','搭出一条有意义的三元组','信息未知，数据合格吗？','给客户表头找归宿','一笔车流为何出现两次','两本账，两个日期','拆解一句自然语言','检索制度还是执行查询？','试着问一天的数','两条预警，一段重叠时间'];
function mountLab(el,n){
 el.innerHTML=`<div class="labhead"><b>随堂实验 ${pad(n)}</b><button>重置 ↺</button></div><h3>${labNames[n-1]}</h3><div class="controls"></div><div class="result" aria-live="polite"></div>`;
 const c=el.querySelector('.controls'),out=el.querySelector('.result');
 el.querySelector('button').onclick=()=>mountLab(el,n);
 const info=t=>c.insertAdjacentHTML('beforeend','<p>'+t+'</p>');
 const output=(big,text)=>out.innerHTML=`<strong>${big}</strong><div>${text}</div>`;
 const fmt=v=>v.toLocaleString('zh-CN');
 const line=(t,d)=>`<div class="pair"><span>${t}</span><b>${d}</b></div>`;
 function choose(items,fn,initial=0){
   let holder=document.createElement('div');holder.className='choices';c.append(holder);
   items.forEach((s,i)=>{let b=document.createElement('button');b.textContent=s;b.onclick=()=>{[...holder.children].forEach(x=>x.setAttribute('aria-pressed',String(b===x)));fn(i)};holder.append(b)});holder.children[initial].click()
 }
 function selects(groups,fn){
   const panel=document.createElement('div');panel.className='pick';
   panel.innerHTML=groups.map(([title,...items])=>`<label>${title}<select>${items.map(x=>`<option>${x}</option>`).join('')}</select></label>`).join('');c.append(panel);
   const redraw=()=>fn(...[...panel.querySelectorAll('select')].map(s=>s.selectedIndex));
   panel.onchange=redraw;redraw();
 }
 if(n===1){
  info('复用本章六次微型行程。甲在下午又来了一次。缩短时间范围，看哪种算法对重复通行敏感。');
  selects([['时间','全天','12 点前','12 点后'],['问题','出口工作量','断面计次','不同车辆']],(t,i)=>{
   const rows=[['甲',3],['乙',2],['丙',2],['丁',3],['甲',2],['戊',2]].slice(t===2?4:0,t===1?4:6);
   let vals=[rows.length,rows.reduce((s,r)=>s+r[1],0),new Set(rows.map(r=>r[0])).size];
   output(vals[i]+(i===2?' 辆':' 车次'),[rows.map(r=>r[0]).join('、')+'，每次驶出都算一次。',rows.map(r=>r[1]).join(' + ')+'，同车经过多条计数线。',[...new Set(rows.map(r=>r[0]))].join('、')+'，相同标识只留下一个。仅此微型样本具备标识。'][i]);
  })
 }else if(n===2){
  info('先猜哪项工作出现得更早。选择一张卡，看看它补上了什么。');
  const cards=[['1967 · 词义与语义记忆','Quillian 用概念之间的联系探索词义。先追踪“交调站 → 站点”。'],['1974 · 框架','Minsky 给典型情境设置可填写的槽。拿到一份观测，先问它发生在何时何地。'],['1993 · 共享本体','Gruber 关注系统间的知识复用。例如让两个单位共同说清“断面”的含义。'],['2012 · 搜索中的知识图谱','Google 公开介绍知识图谱在搜索中的应用。输入同名地名时，要能分辨具体对象。']];
  choose(['知识图谱搜索','框架','共享本体','语义记忆'],i=>{
   const j=[3,1,2,0][i];output(...cards[j]);out.insertAdjacentHTML('beforeend','<div class="era">'+cards.map(([l],k)=>`<span class="${j===k?'hit':''}">${l.slice(0,4)}</span>`).join('')+'</div>')
  })
 }else if(n===3){
  info('选取档案里的一段文字，辨别它在模型里的角色。');
  choose(['交调站','D01','观测到','0 车次','缺报'],i=>output(...[['类','一组对象共用的概念。还能有哪些交调站？'],['实例标识','D01 标识一个具体的断面观测点。它可以有多次观测。'],['关系','连接观测点与一次观测。关系两端分别是什么对象？'],['带单位的值','计数成功、读数为零。零可以参与求和。'],['数据质量状态','没有得到可信读数。缺报不能自动填成 0。']][i]))
 }else if(n===4){
info('选择一条线路，再点选路段、断面或站点。实色是当前对象，描边是有直接关联的对象。这里显示业务拓扑，不按地理比例。');
  const roads=[['G6','青岚','东部',43],['G0612','星盐','西部',101],['G0613','云源','南部',66],['G0611','河谷','东部',23]];
  const map=document.createElement('div');map.className='graph';
  choose(roads.map(a=>a[1]+'段'),j=>{
   c.append(map);
   const [road,name,branch,km]=roads[j],up=pad(2*j+1),dn=pad(2*j+2),no=pad(j+1);
   map.innerHTML=`<div class="linktext">${branch}分公司 · 路线 ${road} · 教学桩号 K${km} 至 K${km+18}</div>
    <div class="nodeRow"><button>${road}　${name}段</button></div>
    <div class="linktext">↓ 区分行驶方向</div><div class="nodeRow"><button>S${up} 上行</button><button>S${dn} 下行</button></div>
    <svg class="wires" viewBox="0 0 400 43" preserveAspectRatio="none" aria-hidden="true"><path d="M100 0v9L50 33v10M100 9l50 24v10M100 9l150 24v10M300 0v9l50 24v10M300 9 150 33v10M300 9l-50 24v10" /></svg>
    <div class="nodeRow"><button>D${up}<br>上行断面</button><button>T${no}<br>${name}站</button><button>W${no}<br>气象站</button><button>D${dn}<br>下行断面</button></div>`;
   const bs=[...map.querySelectorAll('button')],paths=[[1,2],[0,3,4,5],[0,4,5,6],[1],[1,2],[1,2],[2]];
   const txt=[`本例把${name}段拆成两个有向路段，各有独立编号。`,`S${up} 的断面是 D${up}，代表出口 T${no}，天气来源 W${no}。`,`S${dn} 的断面是 D${dn}，代表出口 T${no}，天气来源 W${no}。`,'只统计上行这一断面的过车次数。','同一个出口站对应两个方向。按站查询要确认方向范围。','气象站可被两段路共同引用。同一条预警只按编号计一次。',`D${dn} 的观测对应下行。上、下行同名不能混用。`];
   bs.forEach((b,i)=>b.onclick=()=>{bs.forEach((x,k)=>{x.classList.toggle('linked',paths[i].includes(k));x.setAttribute('aria-pressed',String(k===i))});output(b.innerText.replace(/\n/g,' ')+' 的相邻对象',txt[i])});bs[1].click()
  })
 }else if(n===5){
  info('点选客户问题，比较需要采集的信息。在纸上划掉一项，看看问题还能不能回答。');
  choose(['哪段路重复报修？','钱归哪个公司？','预警中车流变了吗？'],i=>{
   let [name,values,why]=[['病害 → 巡查 → 工单',['病害编号','设施编号','工单编号','时间'],'没有病害编号，无法区分同一处复核和两处损坏。'],['交易 → 清分 → 业主',['交易号','归属方','分配份额','记账日'],'汇总日账不能回推单笔去向。随书库没有完整的交易与业主明细。'],['预警 → 覆盖路段 → 观测',['覆盖映射','有效时段','断面计数','基期'],'必须保留时空对应关系和同口径基期，才能比较。']][i];
   output(name,values.map(v=>'「'+v+'」').join(' ')+'<br>'+why)
  })
 }else if(n===6){
  info('给 D01 补一条事实。以下按本课约定判断，RDF 语法本身允许表达不合业务规范的组合。');
  selects([['主语','ex:D01'],['谓语','ex:onSection','rdf:type'],['宾语','ex:S01','ex:Counter','ex:W01']],(_,p,o)=>{
   const ok=p===o;output('ex:D01 '+['ex:onSection','rdf:type'][p]+' '+['ex:S01','ex:Counter','ex:W01'][o]+' .',ok?(p?'成立。沿着子类关系，还能推出 D01 属于 Station。':'成立。D01 位于上行路段 S01。'):(p?'此处要填类别，例如 ex:Counter。':'此处要填路段实例。请换成 ex:S01。'))
  })
 }else if(n===7){
  info('形状要求路段方向恰好一个，允许“上行”或“下行”。交调站必须至少关联一个已声明为路段的对象。');
  selects([['S01 的方向','缺失','上行','上行和下行','往西'],['D01 关联','S01','未提供','W01']],(d,x)=>{
   const issue=[['缺少方向，最少 1 个。','','方向过多，最多 1 个。','方向值不在允许列表内。'][d],['','缺少所在路段。','W01 未声明为路段。'][x]].filter(Boolean);
   output(issue.length?'发现 '+issue.length+' 项问题':'通过两项教学检查',issue.join(' ')+' 缺少事实时，开放世界推理可以保留未知；本批次验收仍可以要求补齐资料。<br><a href="ontology/shapes.ttl" download>下载 SHACL 规则</a> · <a href="ontology/example.ttl" download>下载示例图</a>')
  })
 }else if(n===8){
  info('一份表只有“站名、时间、数量”。选中补充材料，查看如何确定它的去向。');
  choose(['仅写“青岚”','D01 · 货车','T01 · 小客出口','W01 · 风速'],i=>output(...[['暂缓入库','先确认站点类型、编号、单位和时间粒度。“青岚”可以指收费站、路段或气象站。'],['flow.trucks','用 section.detector_id 匹配 D01，取到 S01。每 15 分钟独立核对完整车型。'],['toll.exits','要有方向或路段键、窗口起点和车型。单凭 T01，不能判断归 S01 还是 S02。'],['weather.wind_ms','按 W01 与小时匹配。确认是米/秒，且记录的是该小时样本。']][i]))
 }else if(n===9){
  info('2025-12-18 青岚段上行 08:00 至 12:00。每格代表 15 分钟的断面车次，滚动查看各格。');
  let data=[96,89,108,101,96,90,85,78,69,68,57,58,54,50,53,54];
  choose(['原始断面','直接关联收费','按数值去重','先按窗口汇总'],i=>{
   let nums=i===1?data.flatMap(a=>[a,a]):i===2?[...new Set(data)]:data;
   output(fmt(nums.reduce((a,b)=>a+b))+' 车次 · '+nums.length+' 行','<div class="values">'+nums.map(a=>'<span>'+a+'</span>').join('')+'</div>'+['每个观测窗口贡献一个值。','每格匹配两条收费记录，同一个观测被抄了两遍。','两个 96 和两个 54 分属不同窗口，误删了 150 车次。','收费按路段和时间汇总到一行后再关联。前提是两侧键唯一、没有缺报。'][i])
  })
 }else if(n===10){
  info('S01 日账。下拉选择假设增加的退费，对照两个口径。不会修改数据库。');
  selects([['记账日','2025-12-11','2025-12-18'],['假设额外退费','0 元','5 元','100 元']],(d,r)=>{
   const a=[11644290,11496366][d],b=[3200,0][d]+[0,500,10000][r];
   output('清分净额 '+((a-b)/100).toFixed(2)+' 元',line('归属份额（分）',fmt(a))+line('归属退费（分）',fmt(b))+line('同日通行费实收（元）',['135,897.50','122,604.00'][d])+'实收按出口时刻统计，本次改变清分日账不会改变实收。')
  })
 }else if(n===11){
  info('模拟对一条问句逐项澄清。此处离线演示，不调用大模型。');
  selects([['日期','昨天','2025年12月18日'],['对象','青岚段','S01'],['想问','车流量','断面流量','出口车次']],(d,s,m)=>{
   const when=d?'2025-12-18':'2025-12-31';
   if(!m)return output('需要追问','您要看监测断面通过量，还是收费站出口通行车次？本库没有车辆去重标识。');
   output('等待程序校验的查询计划',line('metric',['','flow','exit'][m])+line('section_ids',s?'[S01]':'[S01, S02]')+line('start',when+' 00:00')+line('end',(d?'2025-12-19':'2026-01-01')+' 00:00')+line('vehicle_type','全部')+'课程时钟固定为 2026 年 1 月 1 日。')
  })
 }else if(n===12){
  info('先选问题，再选择第一步动作，检查证据是否合适。');
  selects([['问题','工单完成率怎么算？','12月青岚段新增多少工单？','一定是暴雪导致的吗？'],['第一步','找指标制度','查已确认的工单指标','说明证据边界']],(q,a)=>{
   output(q===a?'这一步合适':'再考虑证据类型',['公式以核准的指标定义为准，先检索建单与关单口径。','口径明确后应查询 work_order，按 opened_at 筛选，避免从制度正文猜数字。','同期变化无法单独识别因果关系。还需核实预警与实况、施工、出行需求和可比对照。'][q])
  })
 }else if(n===13){
  info('输入日期、路段和指标。这个离线读数器使用由 SQLite 导出的 2025 年日汇总，只识别下方固定格式。');
  const labels=['断面流量','货车断面流量','出口车次','通行费实收','工单数','事件数','最大风速','最低路温'];
  let form=document.createElement('form');
  form.innerHTML=`<input type="text" aria-label="模拟问数" value="2025-12-18 S01 断面流量"><button class="primary">查询</button>`;c.append(form);
  let box=form.querySelector('input');
  function run(){
   let [date='',sid='',metric='',...rest]=box.value.trim().split(/\s+/);
   let i=labels.indexOf(metric); sid=sid.toUpperCase();
   if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||!days[date]||!/^S0[1-8]$/.test(sid)||rest.length)return output('请检查问句','格式为 2025-12-18 S01 断面流量。日期限 2025 年，路段 S01 至 S08，请用空格分隔。');
   if(i<0)return output('请指定明确指标','可选 '+labels.join('、')+'。');
   const v=days[date][sid][i];
   if(v===null)return output('观测不完整','当天缺失一个 15 分钟的记录。应有 96 个窗口，实际仅 95 个。');
   output((i===3?(v/100).toFixed(2):fmt(v))+' '+['车次','车次','车次','元','单','起','米/秒','℃'][i],line('对象',date+' · '+sid+' · '+metric)+line('来源',['flow','flow','toll','toll','work_order','incident','weather','weather'][i])+'汇总区间为当日零点至次日零点。可用 Python 项目复核。')
  }
  form.onsubmit=e=>{e.preventDefault();run()};
  choose(['断面流量','通行费实收','最低路温','缺报样本','含糊问法'],i=>{box.value=['2025-12-18 S01 断面流量','2025-12-18 S02 通行费实收','2025-12-18 S01 最低路温','2025-07-08 S06 断面流量','2025-12-18 S01 车流量'][i];run()})
 }else{
  info('2025-12-18 青岚段双向。降雪预警覆盖 08–11 时，大风预警覆盖 10–12 时。与 12 月 11 日同一时段比较。');
  choose(['合并时段','只看降雪','只看大风','两条直接加'],i=>{
   let hours=[[0,1,2,3],[0,1,2],[2,3],[0,1,2,2,3]][i],cur=[729,739,639,553],base=[1262,1374,1228,1016];
   let sum=a=>hours.reduce((s,j)=>s+a[j],0),a=sum(cur),b=sum(base);
   output(fmt(a)+' 车次'+(i===3?' · 重复统计':' · 较基期 '+((a/b-1)*100).toFixed(2)+'%'),'<div class="bars">'+hours.map(j=>`<div><span>${pad(j+8)} 时</span><div><i style="width:${base[j]/14}%"></i><i style="width:${cur[j]/14}%"></i></div><small>${base[j]} / ${cur[j]}</small></div>`).join('')+'</div>上条为 12 月 11 日，下条为 18 日，单位为车次。'+(i===3?'10 时的 639 车次被算了两次。':'同段、同向、同窗只计一次。')+line('基期合计',fmt(b)))
  })
 }
}

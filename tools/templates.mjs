// Node.js 24, @oai/artifact-tool and jszip. Run "node tools/templates.mjs" in a fresh copy.
// --replace regenerates the original template. Keep filled-in working copies elsewhere.
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.dirname(here);
const target = path.join(root, "templates", "项目工作簿.xlsx");
const runtime = path.resolve(process.execPath, "../..");
const load = createRequire(path.join(runtime, "loader.cjs"));
const resolve = name => load.resolve(name, {paths:[runtime, here]});
const { Workbook, FileBlob, SpreadsheetFile } = await import(pathToFileURL(resolve("@oai/artifact-tool")).href);
const zip = load(resolve("jszip"));
const font = "Helvetica Neue";
const model = JSON.parse(await fs.readFile(path.join(root,"ontology/model.json"),"utf8"));
const db = new DatabaseSync(path.join(root,"database/qinghai.db"),{readOnly:true});
const times = ["2025-12-18 08:00","2025-12-18 12:00"];
const f = db.prepare("SELECT SUM(cars+trucks) AS n FROM flow WHERE section_id='S01' AND ts>=? AND ts<?").get(...times).n;
const e = db.prepare("SELECT SUM(exits) AS n FROM toll WHERE section_id='S01' AND ts>=? AND ts<? AND vehicle_type='货车'").get(...times).n;
const m = db.prepare("SELECT allocated_fen-refund_fen AS n FROM settlement WHERE section_id='S01' AND day='2025-12-18'").get().n / 100;
assert.deepEqual([f,e,m],[1206,193,114963.66]);
db.close();
const review = ["待核实","已核实","有争议","已停用"];
const sheets = [
  {
    name:"访谈提纲", title:"从客户原话确认查询需求", width:[19,17,29,32,31,18],
    tip:"示例取自虚构的青岚段。另存副本，从空白行开始填写。用同一问题编号串联口径、资料和测试。",
    cols:["问题编号","访谈岗位","客户原话","追问","需核实的证据","确认状态"], options:review,
    rows:[
      ["示例 Q01","运营值班员","青岚上行早上过了多少车？","查断面还是出口？早上具体指哪段时间？","D01 断面报表，核实方向和窗口","待核实"],
      ["示例 Q02","收费班长","有免费车，出口车次怎么算？","免费车是否已在合计内？车型怎么分？","T01 交班记录、同一窗口的出口汇总","待核实"],
      ["示例 Q03","结算负责人","青岚段昨天收入多少？","看出口扣款、清分日账还是财务报表？","清分日账及退费明细，确认记账日","待核实"]
    ]
  },
  {
    name:"资料清单", title:"记录资料来源和授权范围", width:[19,27,24,25,28,18],
    tip:"示例文件位于 customer-data。请向提供方索取获准使用的最小样本，补充版本、可用范围和有效期。",
    cols:["资料编号","文件或资料名称","提供岗位及关联问题","样本范围或版本","准许用途及限制","接收状态"], options:["待申请","已获准","已接收","需补交","未获准"],
    rows:[
      ["示例 A01","section.csv、site.csv","台账管理员，Q01 至 Q03","2025 年路段及站点","识别路段和方向，仅供课堂练习","已接收"],
      ["示例 A02","flow.csv、toll.csv","运营与收费岗，Q01、Q02","2025 年 12 月 11 至 18 日，青岚双向","复核分时汇总，不含车辆身份信息","已接收"],
      ["示例 A03","settlement.csv","清分岗，Q03","2025 年 12 月日账","仅演示分析员核对金额","已接收"],
      ["示例 A04","财务确认凭证","财务岗，Q03","待财务岗确认","本书未提供，不能核定财务收入","待申请"]
    ]
  },
  {
    name:"数据盘点表", title:"确认每行数据的含义", width:[19,20,27,32,27,17],
    tip:"以下为 database/qinghai.db 的表。检查主键、时间粒度、覆盖范围和缺报后，再填核验结果。",
    cols:["表名","资料编号","一行代表什么","唯一键组合","质量检查","核验结果"], options:review,
    rows:[
      ["示例 flow","A02","定向路段一个 15 分钟断面窗口","section_id、ts","全天应有 96 个窗口。S06 在 7 月 8 日缺报","有争议"],
      ["示例 toll","A02","同方向同窗口一种车型的出口汇总","section_id、ts、vehicle_type","一个窗口有两种车型。免费数不超过出口数","待核实"],
      ["示例 settlement","A03","定向路段一个记账日的分配记录","section_id、day","检查份额、归属退费及金额单位","待核实"]
    ]
  },
  {
    name:"本体设计", title:"连接业务对象与证据", width:[19,22,19,24,34,18],
    tip:"每行记录一条关系。补充关系方向、可连接的对象数量，以及能反驳误读的例子。教学映射在 2025 年内固定。",
    cols:["对象类型","对象实例","关系","目标类型与实例","适用范围与反例","核验结果"], options:review,
    rows:[
      ["示例 定向路段","S01 青岚段上行","有代表断面","断面 D01","上行用 D01，下行用 D02，不能按同名路段合并","待核实"],
      ["示例 定向路段","S01、S02","有代表出口","出口站 T01","两个方向可关联同一站，问单向时只保留相应方向","待核实"],
      ["示例 定向路段","S01、S02","引用气象观测","气象站 W01","两个方向共用该站，同一小时的降雪量只能累计一次","待核实"]
    ]
  },
  {
    name:"指标口径", title:"约定指标的计算与适用范围", width:[19,20,35,26,26,17],
    tip:"模拟版本 "+model.version+"。按北京时间计算，包含起点，不含终点。记录负责人和不支持的拆分方式。",
    cols:["指标编号","业务名称","计算规则","时间和维度","单位及限制","核定状态"], options:review,
    rows:[
      ["示例 flow",model.metrics.flow.title,"按窗口汇总 cars 与 trucks，分车型时只取对应列","15 分钟，按路段与车型","辆次，缺报时不出完整合计","待核实"],
      ["示例 exit",model.metrics.exit.title,"累计 exits，免费通行已含在内","出口时间，按路段与车型","辆次，不等于去重车辆数","待核实"],
      ["示例 paid",model.metrics.paid.title,"按分汇总 paid_fen 后换元，不抵扣后续退费","出口时间，按路段与车型","元，仅限演示分析员","待核实"],
      ["示例 net",model.metrics.net.title,"公司份额减归属退费，按分汇总后换元","记账日，按路段","元，不按小时或车型拆分","待核实"]
    ]
  },
  {
    name:"字段映射", title:"把来源列映射到标准字段", width:[19,24,27,29,29,17],
    tip:"按第 8 章补写 trucks 规则，区分缺失与非法值。对照 dirty-flow.csv 和 flow.csv，保留原始行号与修订依据。",
    cols:["映射编号","来源表和列","规范字段或关系","转换规则","异常处理","复核状态"], options:review,
    rows:[
      ["示例 F01","dirty-flow.section_id","flow.section_id","去除首尾空格并转大写，再查 section 主表","未知编码或只有路名的行待核，保留原文","待核实"],
      ["示例 F02","dirty-flow.ts","flow.ts","北京时间，转为年-月-日 时:分，窗口起点","检查分钟刻度和重复主键，保留来源行号","待核实"],
      ["示例 F03","toll.paid_fen","通行费实收 paid","保持整数分，汇总后换为元","遇到空值先查缺报，不能直接补零","待核实"]
    ]
  },
  {
    name:"权限边界", title:"界定角色与数据用途", width:[19,23,22,32,29,17],
    tip:"示例描述教学程序的行为。实际项目另行登记身份来源、审批人、范围及到期日。不要在表内写入密钥。",
    cols:["演示角色","数据或动作","示例范围","限制与拒绝行为","审批依据与期限","权限决定"], options:["待审批","允许","拒绝","暂停"],
    rows:[
      ["示例 viewer","断面流量","模拟 S01 汇总","可查看聚合结果，无逐车明细","本地练习，2025 年模拟数据","允许"],
      ["示例 viewer","通行费实收","模拟 S01 金额","拒绝金额请求和含金额报告","本地练习，2025 年模拟数据","拒绝"],
      ["示例 analyst","清分净额","整日公司归属金额","日账不支持按车型拆分","本地练习，2025 年模拟数据","允许"],
      ["示例 项目组","发往外部模型","客户原始交易明细","仅使用教学问句与模拟字典作可选演示","课堂练习未授权外发客户数据","拒绝"]
    ]
  },
  {
    name:"测试验收清单", title:"核对结果、追问和拒绝行为", width:[19,16,37,24,16,23,15],
    tip:"示例按 database/qinghai.db 和配套问数程序给出预期。填写实测、证据及结论，未测时保留待测状态。",
    cols:["测试编号","角色","问题原文","预期行为或单位","预期数值","实测结果与证据","结论"], options:["待测","通过","未通过","待复测"],
    rows:[
      ["示例 T01","analyst","2025年12月18日 S01 08:00-12:00 断面流量","辆次，16 个窗口",f,null,"待测"],
      ["示例 T02","analyst","2025年12月18日 青岚站 上行 08:00-12:00 货车 出口车次","辆次，只看上行货车",e,null,"待测"],
      ["示例 T03","analyst","2025年12月18日 S01 清分净额","元，按记账日",m,null,"待测"],
      ["示例 T04","analyst","昨日车流量","追问断面还是出口",null,null,"待测"],
      ["示例 T05","viewer","2025年12月18日 S01 通行费实收","拒绝提供金额",null,null,"待测"],
      ["示例 T06","analyst","2025年7月8日 S06 断面流量","提示缺报，不报全天数值",null,null,"待测"]
    ]
  },
  {
    name:"验收签字", title:"记录验收范围与遗留事项", width:[19,26,30,28,18,17,18],
    tip:"仅作模拟签字表。复核后由相应人员填写结论、签字与日期，未决问题注明负责人和复测日期。",
    cols:["验收岗位","验收对象与版本","验收依据","遗留事项及复测安排","签字","签字日期","结论"], options:["待验收","同意","需整改","暂缓"],
    rows:[
      ["示例 运营岗","S01 断面与出口查询","测试 T01、T02、T04、T06","核对缺报处理和澄清用语",null,null,"待验收"],
      ["示例 结算岗","2025 年清分净额","日账与测试 T03","仅覆盖记账日口径，财务收入仍需另核",null,null,"待验收"],
      ["示例 权限审核岗","模拟角色访问范围","权限边界与测试 T05","真实身份系统接入未纳入课堂验收",null,null,"待验收"]
    ]
  }
];
const lastRow = 29;
const book = Workbook.create();
const col = i => String.fromCharCode(66+i);
const calcHeight = (text,w) => String(text||"").split("").reduce((s,c)=>s+(c.charCodeAt(0)>255 ? 2.25 : 1.1),0)/(w-1);
for (const [i,t] of sheets.entries()) {
  const ws = book.worksheets.add(t.name);
  const end = col(t.cols.length-1);
  t.end = end;
  ws.showGridLines=false;
  ws.freezePanes.freezeRows(7);
  ws.freezePanes.freezeColumns(2);
  ws.tabColor = i>5 ? "#233B50" : "#336B87";
  const at = a => ws.getRange(a);
  at("A1:A"+lastRow).format.columnWidth=2.83203125;
  const base=at("B2:"+end+lastRow);
  base.format.font={name:font, size:10,color:"#233B50"};
  base.format.verticalAlignment="center";
  t.width.forEach((w,k)=>{at(col(k)+"2:"+col(k)+lastRow).format.columnWidth=w;});
  at("B2").values=[[t.title]];
  at("B2").format.font={name:font,size:14,bold:true,color:"#233B50"};
  at("B2:"+end+"2").format.borders={bottom:{style:"thin",color:"#8EABBA"}};
  at("B2").format.rowHeight=25;
  at("B3").values=[[t.name]];
  at("B3").format.font={name:font,size:10,bold:true,color:"#336B87"};
  at("B3").format.rowHeight=15;
  at("B4").format.rowHeight=6;
  at("B5").values=[[t.tip]];
  at("B5").format.font={name:font,size:10,italic:true,color:"#405666"};
  at("B5").format.rowHeight=17;
  at("B6").format.rowHeight=6;
  at("A7").values=[["x"]];
  at("A7").format.font={name:font, size:10,color:"#D0D9DC"};
  const header=at("B7:"+end+"7");
  header.values=[t.cols];
  header.format.fill="#233B50";
  header.format.font={name:font,size:10,bold:true,color:"#FFFFFF"};
  header.format.horizontalAlignment="center";
  header.format.rowHeight=14;
  header.format.borders={insideVertical:{style:"thin",color:"#FFFFFF"}};
  const cells=at("B8:"+end+lastRow);
  cells.format.wrapText=true;
  cells.format.rowHeight=14;
  cells.format.fill="#FFFAE9";
  cells.format.font={name:font,size:10,color:"#1A4B87"};
  for(let row=8; row<=lastRow; row++) {
    const line=at("B"+row+":"+end+row);
    const item=t.rows[row-8];
    if(!item) {
      if(row%2===0)line.format.fill="#FFF4CF";
      continue;
    }
    assert.equal(item.length,t.cols.length);
    line.values=[item];
    line.format.fill=row%2===0?"#E6EFF4":"#F0F5F8";
    line.format.font={name:font,size:10,color:"#233B50"};
    const h=Math.max(1, ...item.map((s,k)=>Math.ceil(calcHeight(s,t.width[k]))));
    line.format.rowHeight=h===1?14:15*h+2;
    at("B"+row).format.font={name:font,size:10,bold:true,color:"#233B50"};
    at(end+row).format.fill="#FFF4CF";
    if(i===7)at("G"+row).format.fill="#FFF4CF";
    if(i===8)at("F"+row+":G"+row).format.fill="#FFF4CF";
  }
  if(i===7) {
    at("F8:F"+lastRow).setNumberFormat("#,##0.##");
    at("F8:F9").setNumberFormat("#,##0");
    at("F10").setNumberFormat("#,##0.00");
    at("F8:F"+lastRow).format.horizontalAlignment="right";
  }
  if(i===8)at("G8:G"+lastRow).setNumberFormat("yyyy-mm-dd");
  const status=at(end+"8:"+end+lastRow);
  status.format.horizontalAlignment="center";
  status.dataValidation={rule:{type:"list",values:t.options}};
  for(const state of ["未通过","有争议","需整改"].filter(x=>t.options.includes(x))) {
    status.conditionalFormats.addCustom('='+end+'8="'+state+'"',{fill:"#FCE4E1",font:{color:"#9F2C21",bold:true}});
  }
}
book.recalculate();
for(const t of sheets){
  const test=await book.inspect({kind:"table",range:t.name+"!B7:"+t.end+"9",include:"values,formulas",tableMaxRows:3,tableMaxCols:8});
  assert(test.ndjson.includes(t.cols[0]));
}
const errors=await book.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:30}});
assert(!/#REF!|#DIV\/0!|#VALUE!|#NAME\?|#N\/A|#NUM!|#NULL!|#SPILL!|#CALC!/.test(errors.ndjson));
const artifact=await SpreadsheetFile.exportXlsx(book);
const archive=await zip.loadAsync(artifact.data);
// Some versions of the exporter omit pane freezes. Preserve both directions on every tab.
for (const [i,t] of sheets.entries()) {
  const member="xl/worksheets/sheet"+(i+1)+".xml";
  let xml=await archive.file(member).async("string");
  const tag=xml.match(/<((?:\w+:)?)sheetView\b[^>]*>/);
  assert(tag);
  const p=tag[1];
  const pane='<'+p+'pane xSplit="2" ySplit="7" topLeftCell="C8" activePane="bottomRight" state="frozen"/>';
  xml=xml.replace(/<(?:\w+:)?pane\b[^>]*\/>/g,"");
  const open=tag[0].endsWith("/>") ? tag[0].slice(0,-2)+">"+pane+"</"+p+"sheetView>" : tag[0]+pane;
  xml=xml.replace(tag[0],open);
  xml=xml.replace(/<x:page(SetUpPr|Margins|Setup)\b[^>]*\/>/g,"")
    .replace("</x:sheetPr>",'<x:pageSetUpPr fitToPage="1"/></x:sheetPr>')
    .replace("</x:worksheet>",'<x:pageMargins left="0.25" right="0.25" top="0.25" bottom="0.25" header="0.3" footer="0.3"/><x:pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/></x:worksheet>');
  archive.file(member,xml);
}
const labels=sheets.map((t,i)=>'<x:definedName name="_xlnm.Print_Titles" localSheetId="'+i+'">\''+t.name+'\'!$1:$7</x:definedName>').join("");
const meta=(await archive.file("xl/workbook.xml").async("string")).replace(/<x:calcPr\b[^>]*\/>/g,"")
  .replace("</x:workbook>",'<x:definedNames>'+labels+'</x:definedNames><x:calcPr calcMode="autoNoTable" iterate="1" iterateCount="100" iterateDelta="0.001"/></x:workbook>');
archive.file("xl/workbook.xml",meta);
await fs.mkdir(path.dirname(target),{recursive:true});
await fs.writeFile(target,await archive.generateAsync({type:"nodebuffer",compression:"DEFLATE"}),{flag:process.argv.includes("--replace")?"w":"wx"});
const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
for(const [i,t] of sheets.entries()){
  const ws=saved.worksheets.getItem(t.name);
  assert.equal(ws.getRange("B2").values[0][0],t.title);
  assert.equal(ws.getRange("B3").values[0][0],t.name);
  assert.deepEqual(ws.getRange("B7:"+t.end+"7").values[0],t.cols);
  assert.deepEqual(ws.getRange("B8:"+t.end+(7+t.rows.length)).values,t.rows);
}
console.log("Checked "+sheets.length+" worksheets in "+target);

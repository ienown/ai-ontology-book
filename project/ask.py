"""教材实例。把有限句式的中文问句还原成可复核的业务查询。默认离线。"""
import argparse
from contextlib import closing
from datetime import datetime, timedelta
import json
import os
import re
import sqlite3
import urllib.request
import sys

from engine import METRICS, MODEL, ROLES, STAMP, Clarify, connect, display_value, query, validate

DAY = timedelta(days=1)
CLOCK = datetime.fromisoformat(MODEL["reference_day"])


def time_range(text):
    """仅接受一次日期限定。按自然日/月或单日时段解释。"""
    days = {"昨天":(CLOCK-DAY,CLOCK), "昨日":(CLOCK-DAY,CLOCK),
            "上月":(datetime(2025,12,1),CLOCK), "上个月":(datetime(2025,12,1),CLOCK),
            "上周":(datetime(2025,12,22),datetime(2025,12,29)),
            "全年":(datetime(2025,1,1),CLOCK), "2025年":(datetime(2025,1,1),CLOCK)}
    pattern = r"(?<!\d)(\d{4})[-年](\d{1,2})(?:[-月](\d{1,2})日?|月)?(?!\d)"
    match = re.search(pattern,text)
    if match:
        y,m,d = match.groups()
        start = datetime(int(y),int(m),int(d or 1))
        end = start + DAY if d else (start+timedelta(days=32)).replace(day=1)
        text = text[:match.start()] + " " + text[match.end():]
    else:
        token = next((t for t in days if t in text),None)
        if not token:
            raise Clarify("请说明日期，如 2025年12月18日、2025年12月、上周或昨天。")
        start,end = days[token]
        text = text.replace(token," ",1)
    match = re.search(r"(\d{1,2}):(\d{2})\s*[-—–至到]\s*(\d{1,2}):(\d{2})",text)
    if match:
        if end-start != DAY:
            raise Clarify("小时范围请配合一个具体日期。")
        a,b,c,d = map(int,match.groups())
        end = end if (c,d)==(24,0) else start.replace(hour=c,minute=d)
        start = start.replace(hour=a,minute=b)
        text = text[:match.start()] + " " + text[match.end():]
    return start.strftime(STAMP),end.strftime(STAMP),text


def local_plan(db, question):
    """认可的同义词和维度全部来自教学模型及主数据。余下的内容不能默默忽略。"""
    text = question.upper().replace("：",":").replace("收费站","站").replace("分公司","")
    text = re.sub(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日",r"\1年\2月\3日",text)
    aliases = {}
    for k, info in METRICS.items():
        for name in [info["title"], *info["aliases"]]:
            aliases.setdefault(name, set()).add(k)
    label = next((a for a in sorted(aliases,key=len,reverse=True) if a in text),None)
    if label is None:
        if "流量" in text or "车次" in text:
            raise Clarify("您想问断面流量还是出口车次？本库不提供全省去重车辆数。")
        if any(s in text for s in ["钱","收入","收费","通行费"]):
            raise Clarify("请指定通行费实收或按记账日统计的清分净额。")
        raise Clarify("没有匹配的指标，请运行 --list 查看支持的问法。")
    if len(aliases[label]) != 1:
        raise Clarify("该叫法对应多个指标，请核对词典或改用唯一的完整指标名。")
    key = next(iter(aliases[label]))
    text = text.replace(label," ",1)
    start,end,text = time_range(text)
    rows = db.execute("""SELECT s.*,t.name toll,w.name met,d.name detector FROM section s
                       JOIN site t ON s.station_id=t.site_id JOIN site w ON s.weather_id=w.site_id
                       JOIN site d ON s.detector_id=d.site_id ORDER BY s.section_id""").fetchall()
    names = {}
    for row in rows:
        for token in [row[c] for c in ["route","name","direction","branch","toll","met","detector",
                                       "section_id","station_id","weather_id","detector_id"]]+[row["name"][:-1]]:
            names.setdefault(token,set()).add(row["section_id"])
    options = {r["section_id"] for r in rows}
    for token in sorted(names,key=len, reverse=True):
        if token in text:
            options &= names[token]
            text = text.replace(token," ",1)
    if not options:
        raise Clarify("路段范围互相矛盾。若要两个方向，请使用站名或路段名称。")
    if "双向" in text and len({r["direction"] for r in rows if r["section_id"] in options}) < 2:
        raise Clarify("单个有向路段与双向范围冲突，请确认要统计哪一侧。")
    vehicle = next((v for v in ["货车","小客车","全部"] if v in text),"全部")
    text = text.replace(vehicle," ",1)
    residue = re.sub(r"请问|请查|查询|统计|全省|全网|全样本|路段|双向|全部|一共|总计|合计|共有|多少|[的有是为共了吗？?，。,\s]","",text)
    if residue:
        raise Clarify(f"还有未识别或不支持的条件「{residue[:22]}」。请使用单个指标、单一范围，示例见 --help。")
    return {"metric":key,"section_ids":sorted(options),"start":start,"end":end,"vehicle_type":vehicle}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Clarify("云端请求被重定向，已停止。")


def cloud_plan(db,question,local,role):
    """仅在 --cloud 且本地规则能完整解析时发起。用独立结果演示两条路径的差异。"""
    key = os.getenv("DASHSCOPE_API_KEY")
    workspace = os.getenv("QH_WORKSPACE_ID","")
    if not key or not re.fullmatch(r"[a-zA-Z0-9-]{1,90}",workspace):
        raise Clarify("未配置 DASHSCOPE_API_KEY 或 QH_WORKSPACE_ID。可去掉 --cloud 离线练习。")
    url = f"https://{workspace}.cn-beijing.maas.aliyuncs.com/compatible-mode/v1/chat/completions"
    dictionary = {k:m["title"] for k,m in METRICS.items() if role=="analyst" or not m.get("restricted")}
    sections = [list(r) for r in db.execute("""SELECT s.section_id, route, s.name, direction, branch,
                       station_id, t.name, detector_id, weather_id FROM section s JOIN site t
                       ON s.station_id=t.site_id ORDER BY s.section_id""")]
    prompt = (
        "仅将教学中文问题转换为 JSON 对象。只返回 metric（选择字典英文键）、section_ids"
        "（匹配的所有路段ID数组，按编号升序）、start 和 end（YYYY-MM-DD HH:MM，左闭右开）、"
        "vehicle_type（全部、货车或小客车）。北京时间，今天是2026-01-01。未限定时覆盖全部路段。"
        "不能确定请返回空对象。指标：" + json.dumps(dictionary,ensure_ascii=False) +
        "，路段[ID,路线,名称,方向,分公司,收费站ID,站名,断面ID,气象站ID]：" + json.dumps(sections,ensure_ascii=False))
    data = {"model":"qwen-plus","messages":[{"role":"system","content":prompt},
             {"role":"user","content":question}],"response_format":{"type":"json_object"},
             "enable_thinking":False,"temperature":0}
    req = urllib.request.Request(url,json.dumps(data).encode(),
           {"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    try:
        with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as resp:
            payload = json.load(resp)
            plan = json.loads(payload["choices"][0]["message"]["content"])
    except (OSError,ValueError,KeyError,IndexError,TypeError) as exc:
        raise Clarify("云接口无法返回有效 JSON。请检查地域、密钥、网络或模型权限。未执行查询。") from exc
    validate(db,plan,role)
    if plan != local:
        raise Clarify("模型理解与本地规则有分歧。请检查指标、对象、车型、时段后重述，未执行查询。")
    return plan


def answer(db,question,role="analyst",cloud=False):
    plan = local_plan(db,question)
    validate(db,plan,role)
    if cloud:
        plan = cloud_plan(db,question,plan,role)
    return query(db,plan,role)


def main():
    parser = argparse.ArgumentParser(description=__doc__,epilog="""例：python project/ask.py "2025年12月18日 S01 08:00-12:00 断面流量"
范围：地点、路线、方向、分公司或监测点，缺省为全部样本。时间：2025-12-18、2025年12月、上月、上周、昨日、全年。
每次一个指标。先用 --list 浏览词典。明细、去重车辆、归因及任意 SQL 不在支持范围。""",formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("question",nargs="?",help="中文问题（含空格时用双引号包住）")
    parser.add_argument("--role",choices=ROLES,default="analyst",help="模拟角色，viewer 无金额权限")
    parser.add_argument("--report",action="store_true",help="重新生成毕业报告，仅 analyst")
    parser.add_argument("--list",action="store_true",help="查看指标字典和样例范围")
    parser.add_argument("--explain",action="store_true",help="显示完整 SQL、参数和计划")
    parser.add_argument("--cloud",action="store_true",help="将受限教学问句与样例字典发往通义千问，可能收费")
    args = parser.parse_args()
    if sum(bool(a) for a in (args.report,args.list,args.question))>1 or (args.cloud and not args.question):
        parser.error("请单独选择 --list、--report 或一个问题。--cloud 仅配合教学问句。")
    if not args.question and not args.list and not args.report:
        parser.print_help()
        return 0
    try:
        with closing(connect()) as db:
            if args.list:
                for k,m in METRICS.items():
                    print(k,m["title"],"·",m["definition"],"【金额权限】" if m.get("restricted") else "")
                for row in db.execute("SELECT section_id,route,name,direction,branch,station_id,detector_id,weather_id FROM section"):
                    print(*tuple(row))
                return 0
            if args.report:
                if args.role != "analyst":
                    raise PermissionError("报告含金额，此演示角色无权生成。")
                from report import generate
                generate(db)
                return 0
            result = answer(db,args.question,args.role,args.cloud)
            p = result["plan"]
            print("模拟数据 ·", "云模型与本地规则已核对" if args.cloud else "本地规则解析", "·",args.role)
            print(result["title"],"→",display_value(result))
            print("期间", p["start"],"至",p["end"],"（北京时间，不含结束时刻）")
            print("样本",",".join(p["section_ids"]),"· 车型",p["vehicle_type"])
            print("来源",result["source"],"·", MODEL["version"],"·",result["definition"])
            if args.explain:
                print("计划",json.dumps(p,ensure_ascii=False))
                print("SQL",result["sql"])
                print("参数",result["params"])
            return 0
    except PermissionError as exc:
        print("拒绝。",exc,file=sys.stderr)
        return 3
    except Clarify as exc:
        print("需澄清。",exc,file=sys.stderr)
        return 2
    except ValueError:
        print("日期、时间或数值格式有误。请使用 --help 中的示例。",file=sys.stderr)
        return 2
    except (sqlite3.Error,OSError):
        print("请核对数据库文件、报告写入权限与路径。",file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

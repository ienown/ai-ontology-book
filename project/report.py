"""毕业作业的参考实现。仅用于固定教学快照，不外推到实时监测。"""
from datetime import datetime, timedelta
from pathlib import Path
from html import escape

from engine import query, display_value, STAMP, METRICS, Clarify

THIS_WEEK = ("2025-12-15 00:00","2025-12-22 00:00")


def previous(bounds):
    return tuple((datetime.strptime(s,STAMP)-timedelta(days=7)).strftime(STAMP) for s in bounds)


def change(before, after):
    if before is None or after is None:
        return "缺数据"
    if before == 0:
        return f"净增 {after:,}，基期为零" if after else "均为零"
    return f"{100*(after-before)/before:+.2f}%"


def merge(spans):
    """同一范围内，先合并重叠或首尾相接的时段，再查事实。"""
    result = []
    for a,b in sorted(spans):
        if result and a<=result[-1][1]:
            result[-1] = (result[-1][0],max(result[-1][1],b))
        else:
            result.append((a,b))
    return result


def scope(db):
    alerts = db.execute("""SELECT * FROM warning
                           WHERE kind IN ('降雪','大风') AND start_ts<? AND end_ts>?
                           ORDER BY start_ts""",THIS_WEEK[::-1]).fetchall()
    windows = merge((max(a["start_ts"],THIS_WEEK[0]),min(a["end_ts"],THIS_WEEK[1])) for a in alerts)
    sites = {a["weather_id"] for a in alerts}
    if len(sites)!=1 or len(windows)!=1:
        raise Clarify("本报告只适用于一个气象站、一个合并时段的教学样本。请先按站分组。")
    sections = db.execute("SELECT * FROM section WHERE weather_id=? ORDER BY section_id",tuple(sites)).fetchall()
    ids = [r["section_id"] for r in sections]
    if ids != ["S01","S02"] or windows[0]!=("2025-12-18 08:00","2025-12-18 12:00"):
        raise Clarify("教学样本已改变，请先更新报告的地理和时间说明。")
    return alerts,ids,windows[0]


def generate(db):
    alerts,ids,window = scope(db)

    def get(metric,bounds,vehicle="全部",sections=ids):
        plan = {"metric":metric, "section_ids":sections, "start":bounds[0],
                "end":bounds[1],"vehicle_type":vehicle}
        result = query(db,plan,"analyst")
        if result["value"] is None:
            raise Clarify(result["reason"])
        return result

    def comparisons(bounds,split=False):
        rows = []
        for k in (("flow","exit","paid") if split else ("flow","exit","paid","events","jobs")):
            for v in (["小客车","货车"] if split else ["全部"]):
                old,new = get(k,previous(bounds),v),get(k,bounds,v)
                label = (v+" · " if split else "")+METRICS[k]["title"]
                rows.append(f"<tr><th>{label}</th><td>{display_value(old)}</td><td>{display_value(new)}</td>"
                            f"<td>{change(old['value'],new['value'])}</td></tr>")
        return """<div class="table"><table><thead><tr><th>指标</th><th>前一周同期</th><th>观察期</th>
          <th>较前一周</th></tr></thead><tbody>"""+"".join(rows)+"</tbody></table></div>"

    def hourly():
        rows = []
        for h in range(8,12):
            hours = tuple(f"2025-12-18 {t:02}:00" for t in (h,h+1))
            before = get("flow",previous(hours))["value"]
            after = get("flow",hours)["value"]
            rows.append((h,before,after))
        scale = max(max(a,b) for _,a,b in rows) or 1
        entries = []
        for h,a,b in rows:
            pair = "".join(f'<div class="row"><i class="{cls}" style="width:{n*82/scale:.2f}%"></i>{n:,}</div>'
                           for cls,n in [("prior",a),("current",b)])
            entries.append(f'<div class="bar"><b>{h:02}:00</b><div>{pair}</div></div>')
        return "".join(entries)

    def event_table():
        rows = []
        for table,code,time in [("incident","incident_id","start_ts"),("work_order","order_id","opened_at")]:
            sql = f"""SELECT {code},section_id,kind,{time} FROM {table}
                      WHERE section_id IN (?,?) AND {time}>=? AND {time}<? ORDER BY {time},1"""
            for row in db.execute(sql,(*ids,*window)):
                rows.append("<tr>"+"".join("<td>"+escape(value)+"</td>" for value in row)+"</tr>")
        return """<div class="table"><table><thead><tr><th>事件或工单号</th><th>路段</th><th>类型</th>
            <th>发生或建单时刻</th></tr></thead><tbody>"""+"".join(rows)+"</tbody></table></div>"

    def trend(metric,period):
        old,new = get(metric,previous(period)),get(metric,period)
        return change(old["value"],new["value"])

    warnings = "；".join(escape(f'{a["warning_id"]} {a["kind"]} {a["start_ts"][-5:]}–{a["end_ts"][-5:]}') for a in alerts)
    per_site = "，".join(f"{sid} {display_value(get('flow',window,sections=[sid]))}" for sid in ids)
    snow,wind = (display_value(get(k,window)) for k in ("snow","wind"))
    h = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>风雪预警期间，青岚段的运营数据如何变化？｜毕业作业参考报告</title>
    <style>
    *{{box-sizing:border-box}} html{{background:#eef2f1;color:#182f3b;font-family:system-ui,"Microsoft YaHei",sans-serif}}
    body{{max-width:890px;margin:auto;background:#fff;padding:clamp(20px,5vw,64px);line-height:1.8}}
    a{{color:#00685d}} h1,h2{{line-height:1.45;text-wrap:balance}}
    h1{{font-size:clamp(25px,4vw,35px);margin:14px 0 0}}
    h2{{margin:2em 0 .35em;border-top:1px solid #d9e3e3;padding-top:1em;font-size:21px}}
    p{{margin:.8em 0}} small{{font-size:14px;color:#526976}}
    .intro{{padding:16px 20px;background:#ebf7f4;border-left:4px solid #0b7469}}
    table{{width:100%;font-size:14px;border-collapse:collapse;white-space:nowrap;font-variant-numeric:tabular-nums}}
    .table{{overflow-x:auto;margin:16px 0}} td,th{{padding:10px;text-align:right;border-bottom:1px solid #d9e3e3}}
    th:first-child,td:first-child{{text-align:left}} thead{{background:#edf3f4}} b{{color:#075d51}}
    .bar{{display:grid;grid-template-columns:68px 1fr;align-items:center;font-size:13px;margin-bottom:12px}}
    .row{{display:flex;align-items:center;gap:6px}}
    i{{display:inline-block;height:11px}} .prior{{background:#9bb1c4}} .current{{background:#087769}}
    small i{{width:18px;margin:0 5px}} code{{overflow-wrap:anywhere;font-size:14px}}
    @media print{{body{{padding:0}}h2{{break-after:avoid}} table,.chart{{break-inside:avoid}} .table{{overflow:visible}} 
    *{{print-color-adjust:exact}} td,th{{padding:6px}}}}
    </style><body>
    <small>QH / 2025.12 &nbsp; · &nbsp; 毕业作业参考报告 &nbsp; · &nbsp; 纯模拟数据</small>
    <h1>风雪预警期间，青岚段的运营数据如何变化？</h1>
    <p>G6 青岚段双向 &nbsp; / &nbsp; S01、S02 &nbsp; / &nbsp; 2025 年 12 月 15—21 日</p>
    <p class="intro">12 月 18 日 08:00–12:00 的预警覆盖时段内，和前一周同一天、同一时段相比，
    断面流量变化 <b>{trend("flow",window)}</b>，通行费实收变化 <b>{trend("paid",window)}</b>。
    将观察期扩至全周，断面流量变化为 <b>{trend("flow",THIS_WEEK)}</b>。4 小时的差异不能代表一整周。</p>
    <h2>01 &nbsp; 确定观察范围</h2>
    <p>以 W01 覆盖关系找到青岚段上行和下行。12 月 18 日的预警有两条。{warnings}。
    将相交区间取并集，实际覆盖 4 小时。10:00–11:00 的观测只计一次。路段、收费站 T01 和气象站的对应关系采用教学假设。</p>
    <p>站点观测显示，这 4 小时累计降雪水当量 {snow}，小时风速样本最高 {wind}。
    不重复计算共用气象站的两个方向。预警、天气实测和通行状态分别取自独立表。</p>
    <h2>02 &nbsp; 比较同一星期的相同时段</h2>
    <p>对照期为 12 月 11 日 08:00–12:00。两天均为周四。观察期双向断面分别为 {per_site}。</p>
    {comparisons(window)}
    <div class="chart"><p><strong>逐小时断面流量</strong>　<small>单位为辆次，横条从零起算。<i class="prior"></i>12 月 11 日　<i class="current"></i>12 月 18 日</small></p>
    {hourly()}</div>
    <p>断面统计经过监测位置的车辆，出口统计从站点驶出的车辆。两者的差额不能解释为漏收或未缴费车辆。</p>
    <h2>03 &nbsp; 分车型核对出口与收费</h2>
    {comparisons(window,True)}
    <p>通行费实收按过站时钟汇总。用车型分别求和，可以复核总金额。后续退费与业主清分请按记账日另做核对。</p>
    <h2>04 &nbsp; 对照当周与前一周</h2>
    <p>观察周为 12 月 15—21 日，对照周为 12 月 8—14 日。每周都覆盖 7 个完整自然日。</p>
    {comparisons(THIS_WEEK)}
    <h2>05 &nbsp; 核查并发事件与新建工单</h2>
    {event_table()}
    <p>这里的工作量以新建工单数衡量，不能推断实际工时。管制、维修计划、出行需求及车型结构均可能影响观察结果。
    若要分析原因，还需查对照路段、更多同类时段及事件记录。当前数据只能说明同时发生。</p>
    <h2>06 &nbsp; 复核方法</h2>
    <p>所有边界按北京时间，含开始、不含结束。各事实表先独立汇总，按通行时刻或建单时刻计数。
    变化率为（观察值－对照值）÷ 对照值。对照值为零时仅报告绝对变化。</p>
    <p>以两个方向、每小时四条为例，4 小时需有 32 条断面记录，按两类车拆开的收费记录应有 64 条。缺少记录时程序停止生成报告。运营事件与工单属于非定期记录，另需业务方确认完整性。</p>
    <p>在教材根目录执行 <code>python project/ask.py "2025年12月18日 青岚段 08:00-12:00 断面流量" --explain</code>。
    将日期改为 12 月 11 日复算基期，再用 <code>python project/ask.py --report</code> 重新生成本页。</p>
    <small>数据来自随书 qinghai.db 的 section、warning、weather、flow、toll、incident、work_order 表。
    仅作教学演练。<a href="../index.html">返回教材</a></small></body></html>"""
    target = Path(__file__).with_name("report.html")
    target.write_text(h,encoding="utf8")
    print("模拟数据 · 2025-12-18 08:00–12:00 对比 12-11 同时段，青岚段双向。")
    for k in ["flow","exit","paid","events","jobs"]:
        print(METRICS[k]["title"],display_value(get(k,previous(window))),"→",
              display_value(get(k,window)),trend(k,window))
    print("已生成",target)

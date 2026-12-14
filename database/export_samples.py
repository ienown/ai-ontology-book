"""可选的资料制作用脚本，仅重导出教材配套 CSV 与 Excel 时需要 openpyxl。"""
import csv
from contextlib import closing
from pathlib import Path
import sqlite3

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "customer-data"
CD = "section_id IN ('S01','S02') AND ts>='2025-12-11 00:00' AND ts<'2025-12-19 00:00'"
PAGES = [
    ("有向路段","section","1", "路段编码 路线 路段名称 方向 起桩km 讫桩km 分公司 出口站 断面 气象站"),
    ("站点字典","site","1","站点编码 名称 类型"),
    ("设施设备","asset","1","资产编码 路段编码 名称 类别 桩号km"),
    ("巡查记录","inspection","ts>='2025-12-01'","记录编码 病害编码 巡查时刻 说明"),
    ("病害清单","defect","first_seen>='2025-12-01'","病害编码 资产编码 病害类型 首次发现"),
    ("养护工单","work_order","opened_at>='2025-12-01'","工单编码 路段编码 病害编码 工单类型 开单时刻 完结时刻 费用分"),
    ("运营事件","incident","start_ts>='2025-12-01'","事件编码 路段编码 设备编码 类型 开始时间 结束时间 影响"),
    ("断面流量","flow",CD,"路段编码 时间窗起点 小客车辆次 货车辆次 样本速度km/h"),
    ("出口分时","toll",CD,"路段编码 时间窗起点 车型 出口车次 实收分 免费车次"),
    ("清分日账","settlement","day>='2025-12-01'","路段编码 记账日 业主分得额分 退费分"),
    ("气象观测","weather","weather_id='W01' AND ts>='2025-12-11' AND ts<'2025-12-19'",
        "气象站 时间窗起点 气温℃ 路温℃ 风速m/s 能见度m 降雪水当量mm"),
    ("预警","warning","1","预警编号 气象站 类型 发布时间 生效时间 结束时间"),
]
DIRTY = [
    ["S01","2025-12-18 08:00",75,21,44],
    ["S01","2025-12-18 08:00",75,21,44],
    [" s01 ","2025/12/18 08:15",67,22,48],
    ["青岚段","2025-12-18 08:30",86,22,50],
    ["S01","2025-12-18 08:45",79,None,47],
    ["S01","2025-12-18 08:45",79,-2,47],
    ["S09","2025-12-18 08:45",79,22,47],
]
TRIPS = []
for code,n,unit in [("小客车",67,1450),("货车",14,4500)]:
    for j in range(n):
        TRIPS.append([f"X{len(TRIPS)+1:03}","S01",f"2025-12-18 08:{j%15:02}",code,
                      "人工" if j%5==0 else "ETC",unit])
assert sum(r[-1] for r in TRIPS) == 160150
EXTRA = [
    ("待核原表","dirty-flow","section_id ts cars trucks speed","路段标记 时间 小客车辆次 货车辆次 速度km/h", DIRTY),
    ("交易抽样","transactions","tx_id section_id exit_ts vehicle_type channel paid_fen",
     "交易号 路段编码 出口时刻 车型 通道 实收分",TRIPS),
    ("清分跟踪举例","reconciliation","tx_id day kind company_fen other_fen",
     "交易号 记账日 事项 本公司分 其他业主分",
     [["X001","2025-12-20","初次分配",1218,232],["X001","2026-01-03","次月冲退",-1218,-232]]),
]


def write_page(book,title,filename,keys,labels,rows):
    path = OUT/(filename+".csv")
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(keys)
        writer.writerows(rows)
    ws = book.create_sheet(title)
    ws.append(labels.split())
    assert len(keys) == len(labels.split())
    for row in rows:
        ws.append(list(row))
    ws.freeze_panes = "B2"
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.sheet_properties.tabColor = "AB6628" if filename=="dirty-flow" else "126F70"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height=29
    dark = Font(name="Microsoft YaHei",size=10,color="FFFFFF",bold=True)
    normal = Font(name="Microsoft YaHei",size=10,color="173348")
    accent = PatternFill("solid",fgColor="153D51")
    band = PatternFill("solid",fgColor="EFF6F5")
    for j,column in enumerate(ws.columns,1):
        width = max(len(str(c.value or "").encode("gb18030")) for c in column)
        ws.column_dimensions[get_column_letter(j)].width=max(14,width+5)
        for i,cell in enumerate(column):
            cell.font = dark if i==0 else normal
            if i==0:
                cell.fill=accent
            elif i%2==0:
                cell.fill=band
    return path.name


def main():
    book=Workbook()
    cover=book.active
    cover.title="先读我"
    cover.sheet_view.showGridLines=False
    cover.column_dimensions["A"].width=25
    cover.column_dimensions["B"].width=94
    intro = [
        ("青海路网 · 教学资料","虚构公司 / 2025 年度模拟台账 / 所有金额单位为分"),
        ("数据范围","完整数据在 database/qinghai.db。Excel 和 CSV 都是节选，不能用节选计算年度总量。"),
        ("基础设施","八个有方向的样本路段，四条路线。桩号、站点和所属机构均为教学设定。"),
        ("断面与收费","12 月 11 日至 18 日，S01 和 S02，含首尾两日。每个时间戳代表 15 分钟区间的起点。"),
        ("养护与运营","12 月新增病害、巡查记录、工单、事件及当月清分账。空白请依据字段说明判断。"),
        ("气象","预警全年，W01 逐时实测取 12 月 11 日至 18 日。预警与实测不可互换。"),
        ("待核原表","包含重复、缺失和非法值。此表是独立清洗练习，尚未写入正式样本。"),
        ("交易抽样","S01 在 12 月 18 日 08:00 至 08:15 的分时记录拆成 81 笔。仅这个微型算例有通道明细。"),
        ("清分跟踪举例","X001 为单笔分账练习。次年冲退是延伸假设，不写入 2025 年模拟总账。"),
        ("操作提示","每张表首行有筛选。对应 CSV 用英文字段，字段含义见 field-guide.md。")
    ]
    with closing(sqlite3.connect((ROOT/"database/qinghai.db").as_uri()+"?mode=ro",uri=True)) as db:
        for title,table,where,labels in PAGES:
            cur = db.execute(f"SELECT * FROM {table} WHERE {where}")
            path = write_page(book,title,table,[d[0] for d in cur.description],labels,cur.fetchall())
            intro.append((title,path))
    for title,name,keys,labels,rows in EXTRA:
        intro.append((title,write_page(book,title,name,keys.split(),labels,rows)))
    for i,row in enumerate(intro,1):
        cover.append(row)
        cover.row_dimensions[i].height=46 if i==1 else 31
        for c in cover[i]:
            c.font=Font(name="Microsoft YaHei",size=13 if i==1 else 10,
                        bold=c.column==1 or i==1,color="FFFFFF" if i==1 else "133549")
            c.alignment=Alignment(wrap_text=True,vertical="center")
            c.fill=PatternFill("solid",fgColor="145C5C" if i==1 else ("EAF4F4" if i%2==0 else "FFFFFF"))
    book.save(OUT/"客户台账.xlsx")


if __name__=="__main__":
    main()

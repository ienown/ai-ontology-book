"""四个只读 SQL 实验。用法示例：python labs/sql.py 2 --show-sql"""
import argparse
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
import sqlite3

DB = Path(__file__).resolve().parents[1] / "database" / "qinghai.db"


def show(db, sql, params, verbose):
    """名称来自本地 SQL，参数通过 sqlite3 单独传入。"""
    if verbose:
        print("\n" + sql.strip() + "\n参数", params)
    result = db.execute(sql, params)
    rows = result.fetchall()
    print(" | ".join(col[0] for col in result.description))
    for row in rows:
        print(" | ".join("未知" if x is None else str(x) for x in row))
    return rows


def month_bounds(month):
    start = date(2025, month, 1)
    end = (start + timedelta(days=32)).replace(day=1)
    return (f"{start} 00:00", f"{end} 00:00")


def defects(db, args):
    print(f"\n1 · {args.month} 月哪些设施有多次同类病害登记？")
    # 先将每项病害的巡查日志计成一行，再按设施和病害种类计数。
    rows = show(db, """
WITH logs AS (
    SELECT defect_id, COUNT(*) AS visits
    FROM inspection
    GROUP BY defect_id
)
SELECT d.asset_id AS 设施, d.kind AS 病害类别,
       COUNT(*) AS 首次登记数, SUM(COALESCE(l.visits, 0)) AS 关联日志数,
       MIN(d.first_seen) AS 最早登记, MAX(d.first_seen) AS 最晚登记
FROM defect AS d
LEFT JOIN logs AS l ON l.defect_id = d.defect_id
WHERE d.first_seen >= ? AND d.first_seen < ?
GROUP BY d.asset_id, d.kind
HAVING COUNT(*) >= 2
ORDER BY 首次登记数 DESC, 设施, 病害类别
""", month_bounds(args.month), args.show_sql)
    print(f"共 {len(rows)} 组候选。缺少同位置、同一病害修复与复发证据，不能下复发结论。")


def fee(db, args):
    print("\n2 · 模拟减免期与前七天对照")
    params = ("2025-09-24 00:00", "2025-10-01 00:00", "2025-10-08 00:00")
    rows = show(db, """
WITH periods(label,lo,hi) AS (
    VALUES ('A 前七天', ?1, ?2), ('B 减免期', ?2, ?3)
), by_type AS (
    SELECT p.label, t.vehicle_type AS kind, COUNT(*) AS n,
           SUM(exits) AS qty, SUM(free_count) AS free, SUM(paid_fen) AS fen
    FROM periods AS p
    JOIN toll AS t ON t.ts >= p.lo AND t.ts < p.hi
    GROUP BY p.label, t.vehicle_type
), summary AS (
    SELECT * FROM by_type
    UNION ALL
    SELECT label, '合计', SUM(n), SUM(qty), SUM(free), SUM(fen)
    FROM by_type GROUP BY label
)
SELECT label AS 期间, kind AS 车型, n AS 窗口行数, qty AS 出口车次,
       free AS 免费车次, printf('%.2f', fen / 100.0) AS 实收元
FROM summary
ORDER BY label, kind='合计', kind
""", params, args.show_sql)
    totals = [r for r in rows if r[1] == "合计"]
    if len(totals) != 2 or any(r[2] != 8*7*96*2 for r in totals):
        print("每期应有八个路段、七天、每天 96 个窗口、两类车。行数不全时先查缺报。")
        return
    for label, index in [("出口车次", 3), ("通行费实收", 5)]:
        before, after = (float(r[index]) for r in totals)
        print(label, f"{(after-before)/before:+.2%}" if before else "基期为零，无可比百分比")


def devices(db, args):
    print(f"\n3 · {args.month} 月分公司设备故障率")
    # 把时间边界放在 ON 中，保留整月没有发生故障的设备。
    rows = show(db, """
SELECT s.branch AS 分公司,
       COUNT(i.incident_id) AS 故障起数,
       COUNT(DISTINCT i.asset_id) AS 故障设备台数,
       COUNT(DISTINCT a.asset_id) AS 在册设备台数,
       ROUND(100.0 * COUNT(DISTINCT i.asset_id)
             / NULLIF(COUNT(DISTINCT a.asset_id), 0), 2) AS "故障率(%)"
FROM asset AS a
JOIN section AS s ON s.section_id = a.section_id
LEFT JOIN incident AS i ON i.asset_id = a.asset_id
   AND i.kind = '设备故障' AND i.start_ts >= ? AND i.start_ts < ?
WHERE a.kind IN ('通信设备','照明设备')
GROUP BY s.branch
ORDER BY "故障率(%)" DESC, s.branch
""", month_bounds(args.month), args.show_sql)
    if rows and len({r[-1] for r in rows}) == 1:
        print("本月各分公司按此口径并列。不能据故障事件总数推断故障设备比例。")


def snowy(db, args):
    print("\n4 · 青岚段风雪预警覆盖期与前一周同一时段")
    bounds = ("2025-12-18 08:00", "2025-12-18 12:00", "W01")
    print("先故意保留一条流量可匹配两条预警的错误做法。")
    show(db, """
SELECT COUNT(*) AS 错误行数, SUM(f.cars+f.trucks) AS 错误车次
FROM flow AS f JOIN section AS s ON s.section_id=f.section_id
JOIN warning AS w ON w.weather_id=s.weather_id
   AND f.ts >= w.start_ts AND f.ts < w.end_ts
WHERE f.ts>=? AND f.ts<? AND s.weather_id=? AND w.kind IN ('降雪','大风')
""", bounds, args.show_sql)
    print("改用 EXISTS，每条观察窗只问一次“是否至少有一条有效预警”。")
    # 教学快照中预警均落在整刻钟，站点映射全年固定。对照期沿用观察期的窗口清单。
    rows = show(db, """
WITH covered AS (
    SELECT f.section_id, f.ts, f.cars + f.trucks AS qty
    FROM flow AS f JOIN section AS s ON s.section_id = f.section_id
    WHERE f.ts >= ? AND f.ts < ? AND s.weather_id = ?
      AND EXISTS (
          SELECT 1 FROM warning AS w
          WHERE w.weather_id = s.weather_id AND w.kind IN ('降雪','大风')
            AND f.ts >= w.start_ts AND f.ts < w.end_ts
      )
)
SELECT c.section_id AS 路段, COUNT(*) AS 观察行数, COUNT(b.ts) AS 对照行数,
       SUM(c.qty) AS 观察车次, SUM(b.cars+b.trucks) AS 对照车次
FROM covered AS c
LEFT JOIN flow AS b ON b.section_id = c.section_id
   AND b.ts = strftime('%Y-%m-%d %H:%M', c.ts, '-7 days')
GROUP BY c.section_id ORDER BY c.section_id
""", bounds, args.show_sql)
    if [r[0] for r in rows] != ["S01", "S02"] or any(r[1:3]!=(16,16) for r in rows):
        print("本题每个方向应有 16 对窗口。请核查预警覆盖、站点映射及缺报。")
        return
    now = sum(r[3] for r in rows)
    old = sum(r[4] for r in rows)
    print(f"双向合计 {old:,} → {now:,} 辆次。", f"变化 {(now-old)/old:+.2%}" if old else "基期为零。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", nargs="?", type=int, choices=(1, 2, 3, 4),
                        help="选一个实验，省略则全部运行")
    parser.add_argument("--show-sql", action="store_true", help="打印每条 SQL 和绑定的参数")
    parser.add_argument("--month", type=int, choices=range(1, 13), default=12,
                        help="练习 1 和 3 的月份，默认 2025 年 12 月")
    args = parser.parse_args()
    if not DB.is_file():
        parser.error("找不到随书的 database/qinghai.db。请保留完整教材目录。")
    with closing(sqlite3.connect(DB.as_uri()+"?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        print("青海收费公路模拟库 · 2025 年 · 北京时间，左闭右开")
        for n, fn in enumerate((defects,fee,devices,snowy), 1):
            if args.lesson is None or args.lesson == n:
                fn(db, args)


if __name__ == "__main__":
    main()

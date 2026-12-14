"""第13章的最小问数器，仅支持规定窗口的两个指标。"""
from pathlib import Path
from contextlib import closing
import json
import sqlite3
import sys

root = Path(__file__).resolve().parents[1]
book = json.loads((root / "ontology/model.json").read_text(encoding="utf-8"))
metrics = book["metrics"]
queries = {
    "flow": ("SELECT SUM(cars + trucks), COUNT(*) FROM flow", 16),
    "exit": ("SELECT SUM(exits), COUNT(*) FROM toll", 32)
}


def ask(label, direction):
    match = [k for k in queries if label in [metrics[k]["title"], *metrics[k]["aliases"]]]
    if len(match) != 1 or direction not in ("上行", "下行"):
        return "请说明上行或下行，并选择断面流量或出口车次。"
    key = match[0]
    sql, expected = queries[key]
    with closing(sqlite3.connect((root / "database/qinghai.db").as_uri()+"?mode=ro", uri=True)) as db:
        ids = db.execute("SELECT section_id FROM section WHERE route=? AND name=? AND direction=?",
                         ("G6", "青岚段", direction)).fetchall()
        if len(ids) != 1:
            return "请复核主数据，只能命中一个路段。"
        sid = ids[0][0]
        args = (sid, "2025-12-18 08:00", "2025-12-18 12:00")
        total, count = db.execute(sql+" WHERE section_id=? AND ts>=? AND ts<?", args).fetchone()
    if count != expected:
        return f"样本不完整，预期 {expected} 行，实得 {count} 行。"
    note = metrics[key]
    return (f"2025-12-18 08:00–12:00 青岚段{direction} {sid} · {note['title']} "
            f"{total} {note['unit']} · {note['source']} 表 {count} 行\n{note['definition']}")


if __name__ == "__main__":
    print(ask(*sys.argv[1:]) if len(sys.argv) == 3 else "用法 python labs/start.py 断面流量 上行")

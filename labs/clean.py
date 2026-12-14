"""对随书 CSV 脏样本做可复核的体检。只在内存中处理，不把错误记录写进问数库。"""
import csv
from datetime import datetime
from pathlib import Path
from collections import defaultdict

folder = Path(__file__).resolve().parents[1] / 'customer-data'


def rows(name):
    with (folder / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def audit():
    sections = {r['section_id'] for r in rows("section.csv")}
    by_key = defaultdict(list)
    for line, row in enumerate(rows("dirty-flow.csv"), 2):
        sid = row["section_id"].strip().upper()
        try:
            ts = datetime.strptime(row["ts"].replace("/", "-"), "%Y-%m-%d %H:%M")
            if ts.minute % 15 != 0:
                raise ValueError()
        except ValueError:
            print(line, "隔离，时间不合规")
            continue
        if sid not in sections:
            print(line, "退回确认路段及方向", sid)
            continue
        by_key[sid, ts].append((line, row))
    accepted = []
    for key, batch in sorted(by_key.items()):
        values, issues = set(), []
        for line, row in batch:
            for col in ("cars", "trucks", "speed"):
                if not row[col].strip().isdecimal():
                    issues.append(f"第{line}行 {col} 缺失或非自然数")
            values.add(tuple(row[c].strip() for c in ("cars", "trucks", "speed")))
        label = f"{key[0]} {key[1]:%Y-%m-%d %H:%M}"
        if issues or len(values) != 1:
            print(label, "保留原件，整组待核", "；".join(issues) or "同键不同值")
            continue
        cars, trucks, _ = values.pop()
        total = int(cars) + int(trucks)
        accepted.append(total)
        print(label, "候选", total, "车次，原始行", [line for line, _ in batch])
    print("去重后的合格候选窗口", len(accepted), "个。候选小计", sum(accepted), "车次，不可作为完整一小时发布。")


if __name__ == "__main__":
    audit()

"""由已核准指标编译查询。仅使用项目内受信的指标名和固定 SQL 模板。"""
from datetime import datetime, timedelta
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
MODEL = json.loads((ROOT / "ontology/model.json").read_text(encoding="utf8"))
METRICS = MODEL["metrics"]
STAMP = "%Y-%m-%d %H:%M"
ROLES = ("analyst", "viewer")
FIELDS = {"metric", "section_ids", "start", "end", "vehicle_type"}


class Clarify(ValueError):
    """停止执行。给用户可操作的澄清问题。"""


def connect():
    uri = (ROOT / "database/qinghai.db").as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only = ON")
    return db


def validate(db, plan, role):
    if type(plan) is not dict or set(plan) != FIELDS:
        raise Clarify("查询计划字段不完整或含多余字段。")
    metric = plan["metric"]
    if type(metric) is not str or metric not in METRICS:
        raise Clarify("请选择指标字典中已定义的一个指标。")
    if role not in ROLES or (role == "viewer" and METRICS[metric].get("restricted")):
        raise PermissionError("此演示角色不能查询金额。")
    vehicle = plan["vehicle_type"]
    if vehicle not in ("货车","小客车","全部"):
        raise Clarify("车型只能是小客车、货车或全部。")
    if vehicle != "全部" and not METRICS[metric].get("vehicle"):
        raise Clarify("该指标没有车型维度。请取消车型筛选。")
    ids = plan["section_ids"]
    valid = {r[0] for r in db.execute("SELECT section_id FROM section")}
    if (type(ids) is not list or not ids or any(type(i) is not str for i in ids)
            or not set(ids) <= valid or len(set(ids)) != len(ids)):
        raise Clarify("请核对路段编码，需唯一且存在。")
    try:
        start, end = (datetime.strptime(plan[key],STAMP) for key in ["start","end"])
    except (TypeError, ValueError) as exc:
        raise Clarify("时间需为 YYYY-MM-DD HH:MM。") from exc
    if not (datetime(2025,1,1) <= start < end <= datetime(2026,1,1)):
        raise Clarify("请在 2025 年样本期内选连续时段，起点须早于终点。")
    granularity = {"weather":60, "settlement":1440}.get(METRICS[metric]["source"],15)
    if any((dt.hour*60+dt.minute)%granularity or dt.strftime(STAMP)!=plan[k]
           for k,dt in (("start",start),("end",end))):
        raise Clarify(f"本指标起止时间须对齐 {granularity} 分钟边界。")
    return (end-start) // timedelta(minutes=15)


def query(db, plan, role):
    """返回数值、单位、查询条件、口径、SQL 和独立参数；不接受用户提交的 SQL。"""
    slots = validate(db,plan,role)
    key, ids, v = plan["metric"], plan["section_ids"], plan["vehicle_type"]
    lo, hi = plan["start"], plan["end"]
    info = METRICS[key]
    marks = ",".join("?" for _ in ids)
    params = [*ids,lo,hi]
    predicate = f"section_id IN ({marks}) AND ts >= ? AND ts < ?"
    expected, missing = None, None
    if key == "flow":
        term = {"小客车":"cars","货车":"trucks","全部":"cars + trucks"}[v]
        sql = f"SELECT SUM({term}), COUNT(*) FROM flow WHERE {predicate}"
        expected = len(ids)*slots
    elif key in ("exit","paid","free"):
        term = {"exit":"exits","paid":"paid_fen","free":"free_count"}[key]
        sql = f"SELECT SUM({term}), COUNT(*) FROM toll WHERE {predicate}"
        expected = len(ids)*slots*2
        if v != "全部":
            sql += " AND vehicle_type = ?"
            params.append(v)
            expected //= 2
    elif key == "net":
        sql = f"""SELECT SUM(allocated_fen - refund_fen), COUNT(*)
                  FROM settlement WHERE section_id IN ({marks}) AND day >= ? AND day < ?"""
        params = [*ids,lo[:10],hi[:10]]
        expected = len(ids)*slots//96
    elif key in ("jobs","done"):
        term = "COUNT(*)"
        if key == "done":
            term = "100.0 * SUM(CASE WHEN closed_at < ? THEN 1 ELSE 0 END) / NULLIF(COUNT(*),0)"
            params.insert(0,hi)
        sql = f"""SELECT {term} FROM work_order WHERE section_id IN ({marks})
                  AND opened_at >= ? AND opened_at < ?"""
    elif key == "damage":
        sql = f"""SELECT COUNT(DISTINCT defect_id) FROM defect JOIN asset USING(asset_id)
                  WHERE section_id IN ({marks}) AND first_seen >= ? AND first_seen < ?"""
    elif key in ("events","faults"):
        sql = f"""SELECT COUNT(*) FROM incident WHERE section_id IN ({marks})
                  AND start_ts >= ? AND start_ts < ?"""
        if key == "faults":
            sql += " AND kind = '设备故障'"
    elif key == "failure_rate":
        sql = f"""SELECT 100.0*COUNT(DISTINCT i.asset_id)/NULLIF(COUNT(DISTINCT a.asset_id),0)
                  FROM asset a LEFT JOIN incident i
                  ON a.asset_id=i.asset_id AND i.kind='设备故障' AND i.start_ts>=? AND i.start_ts<?
                  WHERE a.section_id IN ({marks}) AND a.kind IN ('通信设备','照明设备')"""
        params = [lo,hi,*ids]
    elif key == "warnings":
        sql = f"""SELECT COUNT(DISTINCT warning_id) FROM warning
                  WHERE weather_id IN (SELECT weather_id FROM section WHERE section_id IN ({marks}))
                  AND end_ts > ? AND start_ts < ?"""
    else:
        # 同一气象站可覆盖双向。先取唯一气象站，再汇总观测。
        sites = db.execute(f"SELECT DISTINCT weather_id FROM section WHERE section_id IN ({marks})",ids).fetchall()
        if key == "snow" and len(sites)>1:
            raise Clarify("降雪量不能跨气象站累加，请选择一个站点或一组同站路段。")
        term = {"wind":"MAX(wind_ms)","temp":"MIN(road_c)","snow":"SUM(snow_mm)",
                "visibility":"MIN(visibility_m)"}[key]
        sql = f"""SELECT {term}, COUNT(*) FROM weather
                  WHERE weather_id IN (SELECT weather_id FROM section WHERE section_id IN ({marks}))
                  AND ts >= ? AND ts < ?"""
        expected = len(sites)*slots//4

    row = db.execute(sql,params).fetchone()
    value = row[0]
    if expected is not None and row[1] != expected:
        value = None
        missing = f"观测不完整，应有 {expected} 行，实际 {row[1]} 行。请先核对缺报。"
    if value is not None:
        if key in ("paid","net"):
            value /= 100
        value = round(value,2)
    return {"plan":plan,"value":value, "reason":missing or ("分母为零或未观测。" if value is None else ""),
            "unit":info["unit"],"definition":info["definition"],"source":info["source"],
            "title":info["title"],"sql":" ".join(sql.split()),"params":params}


def display_value(result):
    value, unit = result["value"], result["unit"]
    if value is None:
        return "暂无可报告的值。" + result["reason"]
    if unit in ("元","%"):
        return f"{value:,.2f} {unit}"
    return f"{value:,} {unit}"

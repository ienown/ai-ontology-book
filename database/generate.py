"""仅生成教学样本。Python 3.10+ 标准库。默认生成旁路副本，保留随书的原始库。"""
from datetime import datetime, timedelta
from pathlib import Path
import argparse
import math
import random
import sqlite3

HERE = Path(__file__).resolve().parent
STAMP = "%Y-%m-%d %H:%M"
START = datetime(2025, 1, 1)
END = datetime(2026, 1, 1)
ROADS = [
    ("G6", "青岚", 43, "东部", 1.25),
    ("G0612", "星盐", 101, "西部", .59),
    ("G0613", "云源", 66, "南部", .41),
    ("G0611", "河谷", 23, "东部", .88),
]
WARNINGS = [
    ("A01","W01","降雪","2025-12-18 06:35","2025-12-18 08:00","2025-12-18 11:00"),
    ("A02","W01","大风","2025-12-18 09:25","2025-12-18 10:00","2025-12-18 12:00"),
    ("A03","W02","大风","2025-03-05 09:02","2025-03-05 10:00","2025-03-05 13:00"),
    ("A04","W03","道路结冰","2025-01-27 20:00","2025-01-27 23:00","2025-01-28 08:00"),
    ("A05","W04","低能见度","2025-10-11 05:12","2025-10-11 06:00","2025-10-11 10:00"),
    ("A06","W03","降雪","2025-11-12 06:00","2025-11-12 08:00","2025-11-12 11:00"),
]


def geography(db):
    for i, (route, prefix, km, branch, size) in enumerate(ROADS, 1):
        toll, met = f"T{i:02}", f"W{i:02}"
        db.execute("INSERT INTO site VALUES (?,?,?)", (toll, prefix+"站", "出口站"))
        db.execute("INSERT INTO site VALUES (?,?,?)", (met, prefix+"气象站", "气象站"))
        for j, direct in enumerate(["上行", "下行"]):
            n = 2*i-1+j
            sid, det = f"S{n:02}", f"D{n:02}"
            db.execute("INSERT INTO site VALUES (?,?,?)", (det, prefix+direct+"断面", "断面"))
            db.execute("INSERT INTO section VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (sid,route,prefix+"段",direct,km,km+18,branch,toll,det,met))
            for offset, kind in enumerate(["桥梁","隧道","服务区","通信设备","照明设备"], 1):
                db.execute("INSERT INTO asset VALUES (?,?,?,?,?)",
                           (f"{sid}-{offset}",sid,prefix+direct+kind,kind,km+offset*3))
    db.executemany("INSERT INTO warning VALUES (?,?,?,?,?,?)", WARNINGS)


def weather(db, day, season, rng):
    rows = []
    for i in range(1, 5):
        for hour in range(24):
            ts = (day+timedelta(hours=hour)).strftime(STAMP)
            baseline = -10 + season*23 - i*1.3 + 4*math.cos((hour-14)*math.pi/12)
            air = baseline + rng.uniform(-2.4,2.4)
            wind = rng.uniform(1,5)
            visibility = rng.randint(4700,14000)
            snow = 0.0
            for _, wid, kind, _, a, b in WARNINGS:
                if wid != f"W{i:02}" or not (a <= ts < b):
                    continue
                if kind == "降雪":
                    snow, visibility = rng.uniform(.5,1.6), rng.randint(500,1600)
                elif kind == "大风":
                    wind = rng.uniform(13,18)
                elif kind == "低能见度":
                    visibility = rng.randint(80,200)
            rows.append((f"W{i:02}",ts,round(air,1),round(air+rng.uniform(-2,2),1),
                         round(wind,1),visibility,round(snow,1)))
    db.executemany("INSERT INTO weather VALUES (?,?,?,?,?,?,?)",rows)


def traffic(db, day, season, rng, ledger):
    date = str(day.date())
    for n in range(1,9):
        sid = f"S{n:02}"
        size = ROADS[(n-1)//2][4]
        total = 0
        flow, toll = [], []
        for k in range(96):
            hour = k/4
            ts = f"{date} {k//4:02}:{k%4*15:02}"
            # 情景故意将风雪、流量下滑、事件安排在同一时间，不能据此作因果推断。
            snow_scene = n <= 2 and date=="2025-12-18" and 8 <= hour < 12
            holiday = "2025-10-01" <= date <= "2025-10-07"
            am = math.exp(-((hour-(8 if n%2 else 10))/2.5)**2)
            pm = math.exp(-((hour-(18 if not n%2 else 17))/3.3)**2)
            base = (.22+1.15*am+1.05*pm+(.55 if 7<=hour<21 else .05))*size
            cars = int(62*base*(1+season*.41)*rng.uniform(.86,1.14)
                       * (1.37 if holiday else (1.15 if day.weekday()>=5 else 1))
                       * (.52 if snow_scene else 1))
            trucks = int((12*base+4)*rng.uniform(.9,1.1)*(.71 if snow_scene else 1))
            # S06 单条交调样本缺报。不要自动补零。
            if not (sid=="S06" and ts=="2025-07-08 09:00"):
                flow.append((sid,ts,cars,trucks,rng.randint(42,58) if snow_scene else rng.randint(75,94)))
            for v, count, unit in [("小客车",cars,1400+n*50),("货车",trucks,4450+n*50)]:
                exits = int(count*rng.uniform(.56,.92))
                free = exits if holiday and v=="小客车" else int(exits*rng.uniform(.01,.05))
                paid = (exits-free)*unit
                toll.append((sid,ts,v,exits,paid,free))
                total += paid
        db.executemany("INSERT INTO flow VALUES (?,?,?,?,?)",flow)
        db.executemany("INSERT INTO toll VALUES (?,?,?,?,?,?)",toll)
        # 教学账本：前两天通行的部分实收归入今天，月底可能有跨月退费。
        amount = ledger.pop((sid,date), 2200000 + 15000*n)
        ledger[(sid,str((day+timedelta(days=2)).date()))] = total*84//100
        db.execute("INSERT INTO settlement VALUES (?,?,?,?)",
                   (sid,date,amount, 3200 if day.day in (1,11) else 0))


def activities(db,day,k,rng):
    def stamp(hour):
        dt = day + timedelta(hours=hour)
        return dt.strftime(STAMP) if dt < END else None

    def order(code,sid,defect,kind,hours,duration,cost):
        db.execute("INSERT INTO work_order VALUES (?,?,?,?,?,?,?)",
                   (code,sid,defect,kind,stamp(hours),stamp(hours+duration),cost))

    def incident(code,sid,kind,hours,duration,asset=None):
        db.execute("INSERT INTO incident VALUES (?,?,?,?,?,?,?)",
                   (code,sid,asset,kind,stamp(hours),stamp(hours+duration),
                    "部分通道不可用" if asset else "通行受限"))

    for n in range(1,9):
        sid = f"S{n:02}"
        key = f"{k+1:03}-{sid}"
        if (k+3*n)%7 == 0:
            defect = "P"+key
            a = 1 + (k//7)%2
            db.execute("INSERT INTO defect VALUES (?,?,?,?)",
                       (defect,f"{sid}-{a}",["伸缩缝缺损","渗水"][a-1],stamp(6)))
            for suffix,hour,note in [("a",6,"首次发现"),("b",7,"同一病害复核")]:
                db.execute("INSERT INTO inspection VALUES (?,?,?,?)",
                           ("L"+key+suffix,defect,stamp(hour),note))
            order("O"+key,sid,defect,"设施维修",9,rng.choice([8,36,92,216]),rng.randint(58,200)*1000)
        if (k+2*n)%9 == 0:
            incident("I"+key,sid,"设备故障",13,rng.randint(1,13),f"{sid}-{4+n%2}")
        if (k+5*n)%17 == 0:
            incident("R"+key,sid,"临时管制",7,rng.randint(1,5))
        if str(day.date())=="2025-12-18" and n<=2:
            incident("W"+key,sid,"临时管制",9,1)
            order("Y"+key,sid,None,"除雪",8,4,108000)
            order("Z"+key,sid,None,"路面复查",11,3,19000)


def create(target):
    # 文件独占创建。显式指定新名字才能再次运行。
    target.touch(exist_ok=False)
    db = sqlite3.connect(target)
    try:
        db.executescript((HERE/"schema.sql").read_text(encoding="utf8"))
        rng, ledger = random.Random(20251218), {}
        with db:
            geography(db)
            for k in range(365):
                day = START+timedelta(days=k)
                season = (1-math.cos(2*math.pi*k/365))/2
                traffic(db,day,season,rng,ledger)
                weather(db,day,season,rng)
                activities(db,day,k,rng)
        db.execute("VACUUM")
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        db.close()
    print(f"已生成 {target.name}，{target.stat().st_size/1024**2:.1f} MiB。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default="practice.db",help="database/ 下新建的 .db 文件名")
    name = parser.parse_args().name
    if Path(name).name != name or Path(name).suffix != ".db":
        parser.error("只接受 .db 文件名")
    if (HERE/name).exists():
        parser.error("文件已存在，请指定其他文件名")
    create(HERE/name)

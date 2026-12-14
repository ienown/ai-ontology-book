"""Rebuild the browser's daily teaching extract from the bundled SQLite sample."""
from pathlib import Path
import sqlite3, json
root = Path(__file__).resolve().parents[1]
db = sqlite3.connect((root/'database/qinghai.db').as_uri()+'?mode=ro',uri=True)
daily={}
for sid,day,rows,flow,trucks in db.execute("SELECT section_id, substr(ts,1,10), count(*),sum(cars+trucks),sum(trucks) FROM flow GROUP BY 1,2"):
    daily.setdefault(day,{})[sid]=[flow if rows==96 else None,trucks if rows==96 else None]
for sid,day,n,exits,paid in db.execute("SELECT section_id,substr(ts,1,10),count(*),sum(exits),sum(paid_fen) FROM toll GROUP BY 1,2"):
    assert n==192
    daily[day][sid].extend([exits,paid,0,0,0,0])
for t,field,i in [('work_order','opened_at',4),('incident','start_ts',5)]:
    for sid,day,n in db.execute(f'SELECT section_id,substr({field},1,10),count(*) FROM {t} GROUP BY 1,2'):
        daily[day][sid][i]=n
for sid,day,wind,road in db.execute('SELECT section_id,substr(ts,1,10), max(wind_ms),min(road_c) FROM section JOIN weather USING(weather_id) GROUP BY 1,2'):
    daily[day][sid][6:]=[wind,road]
assert len(daily)==365 and daily["2025-12-18"]["S01"][:4:2]==[8416,6031]
(root/'labs/days.js').write_text('const days='+json.dumps(daily,separators=(',',':'))+';',encoding='utf-8')
db.close()

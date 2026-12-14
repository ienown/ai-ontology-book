-- 模拟 2025 年路网。时间 uniform YYYY-MM-DD HH:MM，北京时间，左闭右开。
-- 只在新库中运行。金额一律以整数分存储。
PRAGMA foreign_keys = ON;
CREATE TABLE site(
    site_id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('出口站','气象站','断面'))
) WITHOUT ROWID;
CREATE TABLE section(
    section_id TEXT PRIMARY KEY, route TEXT NOT NULL, name TEXT NOT NULL,
    direction TEXT CHECK(direction IN ('上行','下行')) NOT NULL,
    km_start INTEGER NOT NULL, km_end INTEGER NOT NULL CHECK(km_end>km_start),
    branch TEXT NOT NULL, station_id TEXT NOT NULL REFERENCES site,
    detector_id TEXT UNIQUE NOT NULL REFERENCES site,
    weather_id TEXT NOT NULL REFERENCES site,
    UNIQUE(route,km_start,km_end,direction)
) WITHOUT ROWID;
CREATE TABLE asset(
    asset_id TEXT PRIMARY KEY, section_id TEXT NOT NULL REFERENCES section,
    name TEXT NOT NULL, kind TEXT NOT NULL,
    km INTEGER NOT NULL
) WITHOUT ROWID;
CREATE TABLE flow(
    section_id TEXT REFERENCES section, ts TEXT,
    cars INTEGER CHECK(cars>=0) NOT NULL, trucks INTEGER CHECK(trucks>=0) NOT NULL,
    speed INTEGER CHECK(speed>=0), PRIMARY KEY(section_id,ts)
) WITHOUT ROWID;
CREATE TABLE toll(
    section_id TEXT REFERENCES section, ts TEXT,
    vehicle_type TEXT CHECK(vehicle_type IN ('小客车','货车')),
    exits INTEGER NOT NULL CHECK(exits>=0),
    paid_fen INTEGER NOT NULL CHECK(paid_fen>=0),
    free_count INTEGER NOT NULL CHECK(free_count BETWEEN 0 AND exits),
    PRIMARY KEY(section_id,ts,vehicle_type)
) WITHOUT ROWID;
CREATE TABLE settlement(
    section_id TEXT REFERENCES section, day TEXT,
    allocated_fen INTEGER NOT NULL CHECK(allocated_fen>=0),
    refund_fen INTEGER NOT NULL CHECK(refund_fen>=0),
    PRIMARY KEY(section_id,day)
) WITHOUT ROWID;
CREATE TABLE weather(
    weather_id TEXT REFERENCES site, ts TEXT, air_c REAL NOT NULL,
    road_c REAL NOT NULL, wind_ms REAL NOT NULL,
    visibility_m INTEGER NOT NULL, snow_mm REAL NOT NULL,
    PRIMARY KEY(weather_id,ts)
) WITHOUT ROWID;
CREATE TABLE warning(
    warning_id TEXT PRIMARY KEY, weather_id TEXT NOT NULL REFERENCES site,
    kind TEXT NOT NULL, issued_at TEXT NOT NULL, start_ts TEXT NOT NULL,
    end_ts TEXT NOT NULL CHECK(end_ts>start_ts)
) WITHOUT ROWID;
CREATE TABLE defect(
    defect_id TEXT PRIMARY KEY, asset_id TEXT NOT NULL REFERENCES asset,
    kind TEXT NOT NULL, first_seen TEXT NOT NULL
) WITHOUT ROWID;
CREATE TABLE inspection(
    log_id TEXT PRIMARY KEY, defect_id TEXT NOT NULL REFERENCES defect,
    ts TEXT NOT NULL, note TEXT NOT NULL
) WITHOUT ROWID;
CREATE TABLE work_order(
    order_id TEXT PRIMARY KEY, section_id TEXT NOT NULL REFERENCES section,
    defect_id TEXT REFERENCES defect, kind TEXT NOT NULL,
    opened_at TEXT NOT NULL, closed_at TEXT CHECK(closed_at>=opened_at),
    cost_fen INTEGER NOT NULL CHECK(cost_fen>=0)
) WITHOUT ROWID;
CREATE TABLE incident(
    incident_id TEXT PRIMARY KEY, section_id TEXT NOT NULL REFERENCES section,
    asset_id TEXT REFERENCES asset, kind TEXT NOT NULL, start_ts TEXT NOT NULL,
    end_ts TEXT CHECK(end_ts>start_ts), state TEXT NOT NULL
) WITHOUT ROWID;

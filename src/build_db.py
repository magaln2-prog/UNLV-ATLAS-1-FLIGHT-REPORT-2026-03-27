"""Build the SQLite flight database from the raw JSONL telemetry.

Usage (from anywhere):
    python3 src/build_db.py
    python3 src/build_db.py --jsonl data/raw/OTHER.jsonl --db data/OTHER.db

Safe to rerun: every table has a UNIQUE constraint, so records that are
already in the database are skipped instead of being inserted twice.
"""
import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_JSONL = ROOT / "data" / "raw" / "ATLAS1_Flight_Raw_20260327.jsonl"
DEFAULT_DB = ROOT / "data" / "ATLAS1_Flight_20260327.db"

# Number of records averaged to get the launch-site ground pressure.
P0_SAMPLE_SIZE = 10

TABLES = {
    # flight_meta holds values computed at build time (e.g. launch pressure)
    # so the report reads them instead of recalculating them differently.
    "flight_meta": """
        key   TEXT PRIMARY KEY,
        value TEXT
    """,
    "environment": """
        id              INTEGER PRIMARY KEY,
        sequence_id     INTEGER UNIQUE,
        timestamp_utc   TEXT,
        temperature_c   REAL,
        humidity_pct    REAL,
        pressure_hpa    REAL,
        altitude_m_est  REAL  -- barometric estimate above launch site (NOT GPS)
    """,
    "light": """
        id                INTEGER PRIMARY KEY,
        sequence_id       INTEGER UNIQUE,
        timestamp_utc     TEXT,
        lux               REAL,
        infrared          REAL,
        visible           REAL,
        uv_raw            REAL,
        ambient_light_raw REAL
    """,
    "imu": """
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER UNIQUE,
        timestamp_utc TEXT,
        accel_x       REAL,
        accel_y       REAL,
        accel_z       REAL,
        gyro_x        REAL,
        gyro_y        REAL,
        gyro_z        REAL
    """,
    "power": """
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER UNIQUE,
        timestamp_utc TEXT,
        battery_v     REAL,
        battery_a     REAL,
        battery_pct   INTEGER,
        remaining_mah INTEGER,
        remaining_min INTEGER
    """,
    "pi_health": """
        id               INTEGER PRIMARY KEY,
        sequence_id      INTEGER UNIQUE,
        timestamp_utc    TEXT,
        cpu_temp_c       REAL,
        uptime_s         REAL,
        mem_total_mb     REAL,
        mem_free_mb      REAL,
        mem_available_mb REAL,
        disk_free_mb     REAL,
        undervoltage_now INTEGER,
        throttled_now    INTEGER
    """,
    "radio": """
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER UNIQUE,
        timestamp_utc TEXT,
        enabled       INTEGER,
        tx_success    INTEGER,
        msg_id        INTEGER,
        frags_total   INTEGER,
        frags_sent    INTEGER
    """,
    # one record can have several errors, so uniqueness is per (record, type)
    "errors": """
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER,
        timestamp_utc TEXT,
        error_type    TEXT,
        error_message TEXT,
        UNIQUE (sequence_id, error_type)
    """,
    "images": """
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER UNIQUE,
        timestamp_utc TEXT,
        captured      INTEGER,
        path          TEXT,
        error         TEXT
    """,
}

SENSOR_TABLES = [t for t in TABLES if t != "flight_meta"]


def load_records(jsonl_path):
    with open(jsonl_path) as f:
        return [json.loads(line) for line in f if line.strip()]


def launch_pressure(records):
    """Average pressure of the first records, used as the altitude baseline.

    Using the real launch-site pressure instead of the standard 1013.25 hPa
    makes altitude relative to the launch site, not sea level.
    """
    first = sorted(records, key=lambda r: r["sequence_id"])[:P0_SAMPLE_SIZE]
    return sum(r["environment"]["pressure_hpa"] for r in first) / len(first)


def pressure_to_alt(p_hpa, p0_hpa):
    """Barometric altitude estimate above the launch site, in metres."""
    return 44330 * (1 - (p_hpa / p0_hpa) ** 0.1903)


def create_tables(cursor):
    for name, columns in TABLES.items():
        cursor.execute(f"CREATE TABLE IF NOT EXISTS {name} ({columns})")


def insert_record(cursor, r, p0):
    sid = r["sequence_id"]
    ts = r["timestamp_utc"]
    env = r["environment"]

    cursor.execute("""
        INSERT OR IGNORE INTO environment
            (sequence_id, timestamp_utc, temperature_c, humidity_pct, pressure_hpa, altitude_m_est)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (sid, ts, env["temperature_c"], env["humidity_pct"], env["pressure_hpa"],
          round(pressure_to_alt(env["pressure_hpa"], p0), 1)))

    cursor.execute("""
        INSERT OR IGNORE INTO light
            (sequence_id, timestamp_utc, lux, infrared, visible, uv_raw, ambient_light_raw)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts,
          r["light"]["lux"], r["light"]["infrared"], r["light"]["visible"],
          r["uv_light"]["uv_raw"], r["uv_light"]["ambient_light_raw"]))

    accel, gyro = r["imu"]["accel_mps2"], r["imu"]["gyro_rps"]
    cursor.execute("""
        INSERT OR IGNORE INTO imu
            (sequence_id, timestamp_utc, accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts, *accel[:3], *gyro[:3]))

    pw = r["power"]
    cursor.execute("""
        INSERT OR IGNORE INTO power
            (sequence_id, timestamp_utc, battery_v, battery_a, battery_pct, remaining_mah, remaining_min)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts, pw["battery_v"], pw["battery_a"], pw["battery_pct"],
          pw["remaining_mah"], pw["remaining_min"]))

    ph = r["pi_health"]
    cursor.execute("""
        INSERT OR IGNORE INTO pi_health
            (sequence_id, timestamp_utc, cpu_temp_c, uptime_s, mem_total_mb, mem_free_mb,
             mem_available_mb, disk_free_mb, undervoltage_now, throttled_now)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts, ph["cpu_temp_c"], ph["uptime_s"], ph["mem_total_mb"], ph["mem_free_mb"],
          ph["mem_available_mb"], ph["disk_free_mb"],
          int(ph["pi_power"]["undervoltage_now"]), int(ph["pi_power"]["throttled_now"])))

    rd = r["radio"]
    cursor.execute("""
        INSERT OR IGNORE INTO radio
            (sequence_id, timestamp_utc, enabled, tx_success, msg_id, frags_total, frags_sent)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts, int(rd["enabled"]), int(rd["tx_success"]), rd["msg_id"],
          rd["frags_total"], rd["frags_sent"]))

    for error_type, error_message in (r.get("errors") or {}).items():
        cursor.execute("""
            INSERT OR IGNORE INTO errors (sequence_id, timestamp_utc, error_type, error_message)
            VALUES (?, ?, ?, ?)
        """, (sid, ts, error_type, str(error_message)))

    img = r["image"]
    cursor.execute("""
        INSERT OR IGNORE INTO images (sequence_id, timestamp_utc, captured, path, error)
        VALUES (?, ?, ?, ?, ?)
    """, (sid, ts, int(img["captured"]), img["path"], img.get("error")))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--jsonl", type=Path, default=DEFAULT_JSONL, help="raw telemetry file")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite database to create or update")
    args = parser.parse_args()

    records = load_records(args.jsonl)
    p0 = launch_pressure(records)
    print(f"Launch ground pressure (P0): {p0:.2f} hPa (avg of first {P0_SAMPLE_SIZE} records)")

    # The 'alerts' field is not stored. Warn if a flight ever has any.
    alert_count = sum(len(r.get("alerts") or []) for r in records)
    if alert_count:
        print(f"WARNING: {alert_count} alerts found in the raw data; they are not stored in the database.")

    conn = sqlite3.connect(args.db)
    cursor = conn.cursor()
    create_tables(cursor)

    cursor.executemany("INSERT OR REPLACE INTO flight_meta (key, value) VALUES (?, ?)", [
        ("p0_launch_hpa", str(p0)),
        ("p0_sample_size", str(P0_SAMPLE_SIZE)),
        ("source_file", args.jsonl.name),
    ])
    for r in records:
        insert_record(cursor, r, p0)
    conn.commit()

    print("\nTable row counts:")
    for table in SENSOR_TABLES:
        count = cursor.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table}: {count} rows")

    alt_min, alt_max = cursor.execute(
        "SELECT MIN(altitude_m_est), MAX(altitude_m_est) FROM environment").fetchone()
    print(f"\nAltitude estimate range: {alt_min:.0f} m to {alt_max:.0f} m above launch site"
          f" ({alt_max * 3.28084:.0f} ft peak)")
    print("Note: altitude_m_est is a barometric estimate, not GPS. Accuracy degrades above ~11,000 m.")

    conn.close()


if __name__ == "__main__":
    main()

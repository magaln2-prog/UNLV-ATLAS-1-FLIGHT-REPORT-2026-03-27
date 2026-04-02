import sqlite3 #SQL library
import json #json library

#establishing dayabase
conn = sqlite3.connect("ATLAS1_Flight_20260327.db")
cursor = conn.cursor() #creating cursor to sort

# ── Readinf the JSONL file ──────────────────────────────────────────
records = []
with open("ATLAS1_Flight_Raw_20260327.jsonl") as f:
    for line in f:
        records.append(json.loads(line))

# ── Create tables ────────────────────────────────────────────────
#the following code creates table to sort into environemnt, light, imu, power, pi health,
#radio, errors, images
#note first launch no images were succesfully taken
#environment table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS environment (
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER,
        timestamp_utc TEXT,
        temperature_c REAL,
        humidity_pct  REAL,
        pressure_hpa  REAL
    )
""")
#light table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS light (
        id                INTEGER PRIMARY KEY,
        sequence_id       INTEGER,
        timestamp_utc     TEXT,
        lux               REAL,
        infrared          REAL,
        visible           REAL,
        uv_raw            REAL,
        ambient_light_raw REAL
    )
""")
#imu table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS imu (
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER,
        timestamp_utc TEXT,
        accel_x       REAL,
        accel_y       REAL,
        accel_z       REAL,
        gyro_x        REAL,
        gyro_y        REAL,
        gyro_z        REAL
    )
""")
#power table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS power (
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER,
        timestamp_utc TEXT,
        battery_v     REAL,
        battery_a     REAL,
        battery_pct   INTEGER,
        remaining_mah INTEGER,
        remaining_min INTEGER
    )
""")
#pi_health table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS pi_health (
        id               INTEGER PRIMARY KEY,
        sequence_id      INTEGER,
        timestamp_utc    TEXT,
        cpu_temp_c       REAL,
        uptime_s         REAL,
        mem_total_mb     REAL,
        mem_free_mb      REAL,
        mem_available_mb REAL,
        disk_free_mb     REAL,
        undervoltage_now INTEGER,
        throttled_now    INTEGER
    )
""")
#radio table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS radio (
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER,
        timestamp_utc TEXT,
        enabled       INTEGER,
        tx_success    INTEGER,
        msg_id        INTEGER,
        frags_total   INTEGER,
        frags_sent    INTEGER
    )
""")
#errors table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS errors (
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER,
        timestamp_utc TEXT,
        error_type    TEXT,
        error_message TEXT
    )
""")
#images table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS images (
        id            INTEGER PRIMARY KEY,
        sequence_id   INTEGER,
        timestamp_utc TEXT,
        captured      INTEGER,
        path          TEXT,
        error         TEXT
    )
""")

# ── Insert data ──────────────────────────────────────────────────
#inserting data to database

for r in records:
    sid = r["sequence_id"]
    ts  = r["timestamp_utc"]

    # environment (already exists, skip if populated)
    cursor.execute("""
        INSERT OR IGNORE INTO environment (sequence_id, timestamp_utc, temperature_c, humidity_pct, pressure_hpa)
        VALUES (?, ?, ?, ?, ?)
    """, (sid, ts,
          r["environment"]["temperature_c"],
          r["environment"]["humidity_pct"],
          r["environment"]["pressure_hpa"]))

    # light
    cursor.execute("""
        INSERT INTO light (sequence_id, timestamp_utc, lux, infrared, visible, uv_raw, ambient_light_raw)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts,
          r["light"]["lux"],
          r["light"]["infrared"],
          r["light"]["visible"],
          r["uv_light"]["uv_raw"],
          r["uv_light"]["ambient_light_raw"]))

    # imu
    cursor.execute("""
        INSERT INTO imu (sequence_id, timestamp_utc, accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts,
          r["imu"]["accel_mps2"][0],
          r["imu"]["accel_mps2"][1],
          r["imu"]["accel_mps2"][2],
          r["imu"]["gyro_rps"][0],
          r["imu"]["gyro_rps"][1],
          r["imu"]["gyro_rps"][2]))

    # power
    cursor.execute("""
        INSERT INTO power (sequence_id, timestamp_utc, battery_v, battery_a, battery_pct, remaining_mah, remaining_min)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts,
          r["power"]["battery_v"],
          r["power"]["battery_a"],
          r["power"]["battery_pct"],
          r["power"]["remaining_mah"],
          r["power"]["remaining_min"]))

    # pi_health
    pp = r["pi_health"]["pi_power"]
    cursor.execute("""
        INSERT INTO pi_health (sequence_id, timestamp_utc, cpu_temp_c, uptime_s, mem_total_mb, mem_free_mb, mem_available_mb, disk_free_mb, undervoltage_now, throttled_now)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts,
          r["pi_health"]["cpu_temp_c"],
          r["pi_health"]["uptime_s"],
          r["pi_health"]["mem_total_mb"],
          r["pi_health"]["mem_free_mb"],
          r["pi_health"]["mem_available_mb"],
          r["pi_health"]["disk_free_mb"],
          int(pp["undervoltage_now"]),
          int(pp["throttled_now"])))

    # radio
    cursor.execute("""
        INSERT INTO radio (sequence_id, timestamp_utc, enabled, tx_success, msg_id, frags_total, frags_sent)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (sid, ts,
          int(r["radio"]["enabled"]),
          int(r["radio"]["tx_success"]),
          r["radio"]["msg_id"],
          r["radio"]["frags_total"],
          r["radio"]["frags_sent"]))

    # errors — only insert if there were any
    for error_type, error_message in (r.get("errors") or {}).items():
        cursor.execute("""
            INSERT INTO errors (sequence_id, timestamp_utc, error_type, error_message)
            VALUES (?, ?, ?, ?)
        """, (sid, ts, error_type, str(error_message)))

    # images
    cursor.execute("""
        INSERT INTO images (sequence_id, timestamp_utc, captured, path, error)
        VALUES (?, ?, ?, ?, ?)
    """, (sid, ts,
          int(r["image"]["captured"]),
          r["image"]["path"],
          r["image"].get("error")))

conn.commit()

#Verifying everything was inserted
print("Table row counts:")
for table in ["environment", "light", "imu", "power", "pi_health", "radio", "errors", "images"]:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    print(f"  {table}: {count} rows")

conn.close()
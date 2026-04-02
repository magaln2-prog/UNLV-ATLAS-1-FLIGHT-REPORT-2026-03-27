import sqlite3
import json

#estanlish connection
conn = sqlite3.connect("ATLAS1_Flight_20260327.db")
cursor = conn.cursor() #cursor responsible for executing commands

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

# Read the JSONL file
records = []
with open("ATLAS1_Flight_Raw_20260327.jsonl") as f:
    for line in f:
        records.append(json.loads(line))

# Insert each record into the table
for r in records:
    cursor.execute("""
        INSERT INTO environment (sequence_id, timestamp_utc, temperature_c, humidity_pct, pressure_hpa)
        VALUES (?, ?, ?, ?, ?)
    """, (
        r["sequence_id"],
        r["timestamp_utc"],
        r["environment"]["temperature_c"],
        r["environment"]["humidity_pct"],
        r["environment"]["pressure_hpa"]
    ))

conn.commit()
print(f"Inserted {len(records)} rows into environment.")
conn.close()
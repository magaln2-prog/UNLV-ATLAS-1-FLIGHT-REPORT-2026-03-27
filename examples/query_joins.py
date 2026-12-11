#this query file is capable of joining inputs and displaying based on command
import sqlite3
from pathlib import Path

# The database lives in data/, one folder up from examples/.
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "ATLAS1_Flight_20260327.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

print("--- Pressure, Temperature, and Battery Voltage ---")
#notice the JOIN, will combine similar inputs limit of 10 here but can be changed
cursor.execute("""
    SELECT
        e.sequence_id,
        e.timestamp_utc,
        e.pressure_hpa,
        e.temperature_c,
        p.battery_v
    FROM environment e
    JOIN power p ON e.sequence_id = p.sequence_id
    LIMIT 10
""")

for row in cursor.fetchall():
    print(row)

print("\n--- Frames where pressure dropped below 200 hPa ---")
cursor.execute("""
    SELECT
        e.sequence_id,
        e.timestamp_utc,
        e.pressure_hpa,
        e.temperature_c,
        p.battery_v,
        h.cpu_temp_c
    FROM environment e
    JOIN power   p ON e.sequence_id = p.sequence_id
    JOIN pi_health h ON e.sequence_id = h.sequence_id
    WHERE e.pressure_hpa < 200
    ORDER BY e.pressure_hpa ASC
    LIMIT 10
""")
#Where is the variable, with a limit of 10 (can be changed)

for row in cursor.fetchall():
    print(row)

conn.close()
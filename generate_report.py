import sqlite3
import json

conn = sqlite3.connect("ATLAS1_Flight_20260327.db")
cursor = conn.cursor()

# ── Summary stats ────────────────────────────────────────────────

cursor.execute("SELECT COUNT(*) FROM environment")
total_frames = cursor.fetchone()[0]

cursor.execute("SELECT MIN(timestamp_utc), MAX(timestamp_utc) FROM environment")
time_start, time_end = cursor.fetchone()

cursor.execute("SELECT MIN(temperature_c), MAX(temperature_c), AVG(temperature_c) FROM environment")
temp_min, temp_max, temp_avg = cursor.fetchone()

cursor.execute("SELECT MIN(pressure_hpa), MAX(pressure_hpa) FROM environment")
pres_min, pres_max = cursor.fetchone()

cursor.execute("SELECT MIN(humidity_pct), MAX(humidity_pct) FROM environment")
hum_min, hum_max = cursor.fetchone()

cursor.execute("SELECT MIN(battery_v), MAX(battery_v) FROM power")
batt_min, batt_max = cursor.fetchone()

cursor.execute("SELECT MIN(battery_pct), MAX(battery_pct) FROM power")
batt_pct_min, batt_pct_max = cursor.fetchone()

cursor.execute("SELECT MIN(cpu_temp_c), MAX(cpu_temp_c) FROM pi_health")
cpu_min, cpu_max = cursor.fetchone()

cursor.execute("SELECT COUNT(*) FROM radio WHERE tx_success = 1")
tx_success = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM errors")
total_errors = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(DISTINCT error_type) FROM errors")
error_types = cursor.fetchone()[0]

print("Stats gathered successfully!")
print(f"  Frames: {total_frames}")
print(f"  Temp range: {temp_min:.1f} to {temp_max:.1f} C")
print(f"  Pressure range: {pres_min:.1f} to {pres_max:.1f} hPa")
print(f"  Battery: {batt_max:.3f} to {batt_min:.3f} V")
print(f"  TX success: {tx_success}")
print(f"  Errors: {total_errors}")

# ── Time series data for charts ──────────────────────────────────

#quering what we currently have by power and pi health, based on every 5th sequence
#NOTE we are doing every 5th sequence if we wanted all 900 we can do that just this
#section would need change
cursor.execute("""
    SELECT
        e.sequence_id,
        e.timestamp_utc,
        e.pressure_hpa,
        e.temperature_c,
        e.humidity_pct,
        p.battery_v,
        h.cpu_temp_c
    FROM environment e
    JOIN power    p ON e.sequence_id = p.sequence_id
    JOIN pi_health h ON e.sequence_id = h.sequence_id
    WHERE e.sequence_id % 5 = 0
    ORDER BY e.sequence_id ASC
""")

chart_rows = cursor.fetchall()

# Split into individual lists, one per chart line
timestamps    = [row[1] for row in chart_rows]
pressure      = [round(row[2], 2) for row in chart_rows]
temperature   = [round(row[3], 2) for row in chart_rows]
humidity      = [round(row[4], 3) for row in chart_rows]
battery_v     = [round(row[5], 3) for row in chart_rows]
cpu_temp      = [round(row[6], 1) for row in chart_rows]

# Make timestamps readable — just keep the time part HH:MM:SS
labels = [t[11:19] for t in timestamps]

print(f"\nChart data gathered: {len(chart_rows)} points")
print(f"  First label: {labels[0]}")
print(f"  Last label:  {labels[-1]}")

# ── Error log data ───────────────────────────────────────────────

cursor.execute("""
    SELECT sequence_id, timestamp_utc, error_type, error_message
    FROM errors
    ORDER BY sequence_id ASC
""")

error_rows = cursor.fetchall()

# Pull just the time part from the timestamp for display
error_log = []
for row in error_rows:
    error_log.append({
        "seq":     row[0],
        "time":    row[1][11:19],
        "type":    row[2],
        "message": row[3][:80]
    })

print(f"\nError log gathered: {len(error_log)} entries")
print(f"  First error at seq {error_log[0]['seq']} ({error_log[0]['time']})")
print(f"  Last error at seq  {error_log[-1]['seq']} ({error_log[-1]['time']})")

conn.close()
import sqlite3
import json

# note line 43 if you'd like to change the amount of data we are sorting

# connect to database
conn = sqlite3.connect("ATLAS1_Flight_20260327.db")
cursor = conn.cursor()

# ── Stats ────────────────────────────────────────────────────────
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

# ── Altitude stats ───────────────────────────────────────────────
# altitude_m_est is populated by atlas_db.py using the barometric formula
# with actual launch-site pressure as baseline (NOT standard 1013.25 hPa).
# It represents height above the launch site, not sea level.
cursor.execute("SELECT MAX(altitude_m_est) FROM environment")
alt_max_m = cursor.fetchone()[0]
alt_max_ft = alt_max_m * 3.28084 if alt_max_m else None

# Ground pressure used as baseline (first record)
cursor.execute("SELECT pressure_hpa FROM environment ORDER BY sequence_id ASC LIMIT 1")
p0_launch = cursor.fetchone()[0]

# ── Chart data ───────────────────────────────────────────────────
# HERE we are doing every 5th sequence. If for whatever reason we needed
# all 972, we would change the % 5 to whatever you need.
cursor.execute("""
    SELECT e.sequence_id, e.timestamp_utc, e.pressure_hpa,
           e.temperature_c, e.humidity_pct, e.altitude_m_est,
           p.battery_v, h.cpu_temp_c
    FROM environment e
    JOIN power     p ON e.sequence_id = p.sequence_id
    JOIN pi_health h ON e.sequence_id = h.sequence_id
    WHERE e.sequence_id % 5 = 0
    ORDER BY e.sequence_id ASC
""")
chart_rows = cursor.fetchall()
labels   = [row[1][11:19] for row in chart_rows]
pressure = [round(row[2], 2) for row in chart_rows]
temp     = [round(row[3], 2) for row in chart_rows]
humidity = [round(row[4], 3) for row in chart_rows]
altitude = [round(row[5], 1) if row[5] is not None else None for row in chart_rows]
batt     = [round(row[6], 3) for row in chart_rows]
cpu      = [round(row[7], 1) for row in chart_rows]

# ── Error log HTML ───────────────────────────────────────────────
cursor.execute("""
    SELECT sequence_id, timestamp_utc, error_type, error_message
    FROM errors ORDER BY sequence_id ASC
""")
error_html = ""
for row in cursor.fetchall():
    error_html += f"""
    <div class="error-box">
      <div class="error-header">
        <div class="error-dot"></div>
        <div class="error-seq">SEQ {row[0]} · {row[2].upper()}</div>
        <div class="error-time">{row[1][11:19]} UTC</div>
      </div>
      <div class="error-msg">{str(row[3])[:80]}</div>
    </div>"""

conn.close()

# ── Load template and fill in placeholders ───────────────────────
with open("report_template.html") as f:
    template = f.read()

report = (template
    .replace("{{DATE}}",          time_start[0:10])
    .replace("{{TIME_START}}",    time_start[11:19])
    .replace("{{TIME_END}}",      time_end[11:19])
    .replace("{{TOTAL_FRAMES}}",  str(total_frames))
    .replace("{{TX_SUCCESS}}",    str(tx_success))
    .replace("{{TOTAL_ERRORS}}",  str(total_errors))
    .replace("{{ERROR_PCT}}",     str(round(total_errors / total_frames * 100, 1)))
    .replace("{{PRES_MIN}}",      str(round(pres_min, 0))[:-2])
    .replace("{{PRES_MAX}}",      str(round(pres_max, 0))[:-2])
    .replace("{{TEMP_MIN}}",      str(round(temp_min, 1)))
    .replace("{{TEMP_MAX}}",      str(round(temp_max, 1)))
    .replace("{{TEMP_AVG}}",      str(round(temp_avg, 1)))
    .replace("{{BATT_MIN}}",      str(round(batt_min, 2)))
    .replace("{{BATT_MAX}}",      str(round(batt_max, 2)))
    .replace("{{BATT_PCT_MIN}}",  str(batt_pct_min))
    .replace("{{BATT_PCT_MAX}}",  str(batt_pct_max))
    .replace("{{CPU_MIN}}",       str(round(cpu_min, 1)))
    .replace("{{CPU_MAX}}",       str(round(cpu_max, 1)))
    .replace("{{HUM_MIN}}",       str(round(hum_min, 2)))
    .replace("{{HUM_MAX}}",       str(round(hum_max, 2)))
    # altitude placeholders — add these to report_template.html
    .replace("{{ALT_MAX_M}}",     str(round(alt_max_m)) if alt_max_m else "N/A")
    .replace("{{ALT_MAX_FT}}",    str(round(alt_max_ft)) if alt_max_ft else "N/A")
    .replace("{{P0_LAUNCH}}",     str(round(p0_launch, 1)) if p0_launch else "N/A")
    .replace("{{ERROR_LOG_HTML}}", error_html)
    .replace("{{LABELS}}",        json.dumps(labels))
    .replace("{{PRESSURE}}",      json.dumps(pressure))
    .replace("{{TEMP}}",          json.dumps(temp))
    .replace("{{BATT}}",          json.dumps(batt))
    .replace("{{CPU}}",           json.dumps(cpu))
    .replace("{{HUMID}}",         json.dumps(humidity))
    .replace("{{ALTITUDE}}",      json.dumps(altitude))  # new chart dataset
)

with open("ATLAS1_Flight_Report.html", "w") as f:
    f.write(report)

print("Report written to ATLAS1_Flight_Report.html")
print("Open it in any web browser to view.")

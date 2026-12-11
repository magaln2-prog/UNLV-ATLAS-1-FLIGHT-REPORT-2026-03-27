"""Generate the HTML flight report from the SQLite database.

Usage (from anywhere):
    python3 src/generate_report.py
    python3 src/generate_report.py --db data/OTHER.db --out report/OTHER.html

The report page loads report/css/report.css and report/js/charts.js, so it
must stay in the report/ folder next to them.
"""
import argparse
import json
import re
import sqlite3
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "ATLAS1_Flight_20260327.db"
DEFAULT_TEMPLATE = ROOT / "templates" / "report_template.html"
DEFAULT_OUT = ROOT / "report" / "ATLAS1_Flight_Report.html"

# Plot every Nth record in the charts. Set to 1 to plot all of them.
CHART_STEP = 5
# Longest error message shown in the error log (the full text is in the database).
ERROR_MSG_CHARS = 80


def one(cursor, sql, *params):
    return cursor.execute(sql, params).fetchone()


def summary_rows(c):
    total = one(c, "SELECT COUNT(*) FROM environment")[0]
    t_start, t_end = one(c, "SELECT MIN(timestamp_utc), MAX(timestamp_utc) FROM environment")
    tx_ok = one(c, "SELECT COUNT(*) FROM radio WHERE tx_success = 1")[0]
    err_frames = one(c, "SELECT COUNT(DISTINCT sequence_id) FROM errors")[0]
    p_min, p_max = one(c, "SELECT MIN(pressure_hpa), MAX(pressure_hpa) FROM environment")
    t_min, t_max, t_avg = one(c, "SELECT MIN(temperature_c), MAX(temperature_c), AVG(temperature_c) FROM environment")
    h_min, h_max = one(c, "SELECT MIN(humidity_pct), MAX(humidity_pct) FROM environment")
    b_min, b_max = one(c, "SELECT MIN(battery_v), MAX(battery_v) FROM power")
    bp_min, bp_max = one(c, "SELECT MIN(battery_pct), MAX(battery_pct) FROM power")
    cpu_min, cpu_max = one(c, "SELECT MIN(cpu_temp_c), MAX(cpu_temp_c) FROM pi_health")
    alt_max = one(c, "SELECT MAX(altitude_m_est) FROM environment")[0]
    img_ok = one(c, "SELECT COUNT(*) FROM images WHERE captured = 1")[0]
    p0 = one(c, "SELECT value FROM flight_meta WHERE key = 'p0_launch_hpa'")
    p0_n = one(c, "SELECT value FROM flight_meta WHERE key = 'p0_sample_size'")

    if p0:
        p0_text = f"launch pressure {float(p0[0]):.1f} hPa (average of first {p0_n[0]} records)"
    else:
        p0_text = "launch pressure not recorded (rebuild the database)"

    rows = [
        ("Records", f"{total}", f"{t_start[11:19]} to {t_end[11:19]} UTC"),
        ("Radio transmissions sent", f"{tx_ok} of {total}", f"{tx_ok / total * 100:.0f}%"),
        ("Images captured", f"{img_ok} of {total}", ""),
        ("Records with errors", f"{err_frames}", f"{err_frames / total * 100:.1f}% of records"),
        ("Pressure", f"{p_min:.0f} to {p_max:.0f} hPa", ""),
        ("Temperature", f"{t_min:.1f} to {t_max:.1f} °C", f"average {round(t_avg, 1) + 0.0:.1f} °C"),
        ("Battery", f"{b_max:.2f} to {b_min:.2f} V", f"{bp_max}% to {bp_min}%"),
        ("CPU temperature", f"{cpu_min:.1f} to {cpu_max:.1f} °C", ""),
        ("Humidity", f"{h_min:.2f} to {h_max:.2f}%", ""),
    ]
    if alt_max is not None:
        rows.append(("Peak altitude (estimate)", f"{alt_max:,.0f} m",
                     f"about {alt_max * 3.28084:,.0f} ft above launch site; {p0_text}"))

    html = "\n".join(
        f"        <tr><th scope=\"row\">{escape(label)}</th><td>{escape(value)}</td><td>{escape(note)}</td></tr>"
        for label, value, note in rows)
    return html, dict(total=total, t_start=t_start, t_end=t_end, err_frames=err_frames)


def error_section(c):
    errors = c.execute("""
        SELECT sequence_id, timestamp_utc, error_type, error_message
        FROM errors ORDER BY sequence_id
    """).fetchall()
    types = [r[0] for r in c.execute(
        "SELECT error_type FROM errors GROUP BY error_type ORDER BY COUNT(*) DESC")]

    if not errors:
        return "No errors were recorded.", "<p>No errors were recorded during this flight.</p>"

    summary = f"{len(errors)} errors ({', '.join(types)})"
    rows = "\n".join(
        "          <tr>"
        f"<td>{seq}</td><td>{escape(ts[11:19])}</td><td>{escape(etype)}</td>"
        f"<td><code>{escape(str(msg)[:ERROR_MSG_CHARS])}</code></td>"
        "</tr>"
        for seq, ts, etype, msg in errors)
    table = f"""<table class="errors">
        <thead><tr><th>Record</th><th>Time (UTC)</th><th>Type</th><th>Message (first {ERROR_MSG_CHARS} characters)</th></tr></thead>
        <tbody>
{rows}
        </tbody>
      </table>"""
    return summary, table


def schema_rows(c):
    tables = [r[0] for r in c.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name != 'flight_meta' ORDER BY rowid")]
    out = []
    for t in tables:
        count = one(c, f"SELECT COUNT(*) FROM {t}")[0]
        cols = [(col[1], col[2]) for col in c.execute(f"PRAGMA table_info({t})") if col[1] != "id"]
        cols_html = ", ".join(f"{escape(n)} <span class=\"type\">{escape(ty)}</span>" for n, ty in cols)
        out.append(f"        <tr><th scope=\"row\"><code>{escape(t)}</code></th><td>{count}</td><td>{cols_html}</td></tr>")
    return "\n".join(out)


def chart_data(c):
    rows = c.execute(f"""
        SELECT e.timestamp_utc, e.pressure_hpa, e.temperature_c, e.humidity_pct,
               e.altitude_m_est, p.battery_v, h.cpu_temp_c
        FROM environment e
        JOIN power     p ON e.sequence_id = p.sequence_id
        JOIN pi_health h ON e.sequence_id = h.sequence_id
        WHERE e.sequence_id % {CHART_STEP} = 0
        ORDER BY e.sequence_id
    """).fetchall()

    def col(i, digits):
        return [round(r[i], digits) if r[i] is not None else None for r in rows]

    data = {
        "labels": [r[0][11:19] for r in rows],
        "pressure": col(1, 2),
        "temperature": col(2, 2),
        "humidity": col(3, 3),
        "altitude": col(4, 1),
        "battery": col(5, 3),
        "cpu": col(6, 1),
    }
    # "</" is escaped so the JSON can't close the <script> tag it sits in.
    return json.dumps(data).replace("</", "<\\/")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    conn = sqlite3.connect(args.db)
    c = conn.cursor()
    summary_html, info = summary_rows(c)
    error_summary, error_html = error_section(c)
    values = {
        "DATE": info["t_start"][:10],
        "TIME_START": info["t_start"][11:19],
        "TIME_END": info["t_end"][11:19],
        "TOTAL_RECORDS": str(info["total"]),
        "DB_NAME": args.db.name,
        "SUMMARY_ROWS": summary_html,
        "ERROR_SUMMARY": escape(error_summary),
        "ERROR_TABLE": error_html,
        "SCHEMA_ROWS": schema_rows(c),
        "CHART_STEP": str(CHART_STEP),
        "CHART_DATA": chart_data(c),
    }
    conn.close()

    report = args.template.read_text()
    missing = set(re.findall(r"{{(\w+)}}", report)) - values.keys()
    if missing:
        raise SystemExit(f"Template has placeholders with no value: {', '.join(sorted(missing))}")
    for key, value in values.items():
        report = report.replace("{{" + key + "}}", value)

    args.out.write_text(report)
    print(f"Report written to {args.out}")


if __name__ == "__main__":
    main()

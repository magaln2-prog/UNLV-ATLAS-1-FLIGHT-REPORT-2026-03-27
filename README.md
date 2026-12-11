# UNLV ATLAS-1 Flight Report (2026-03-27)

Telemetry from the UNLV ATLAS-1 high-altitude balloon flight (UNLVCUBE1), loaded into a SQLite database and summarized in an HTML report.

View the report online: https://magaln2-prog.github.io/UNLV-ATLAS-1-FLIGHT-REPORT-2026-03-27/

The flight lasted about 34 minutes (21:13 to 21:47 UTC). It produced 972 telemetry records and climbed to an estimated 15,500 m above the launch site.

## Folder layout

```
data/
  raw/ATLAS1_Flight_Raw_20260327.jsonl   raw telemetry from the flight (do not edit)
  ATLAS1_Flight_20260327.db              SQLite database built from the raw data
src/
  build_db.py                            builds the database from the raw data
  generate_report.py                     builds the HTML report from the database
templates/
  report_template.html                   report layout with {{PLACEHOLDERS}} for the data
report/
  ATLAS1_Flight_Report.html              the finished report: open this in a browser
  css/report.css                         report styles
  js/charts.js                           draws the report charts
examples/
  query_single_table.py                  example queries on one table
  query_joins.py                         example queries joining several tables
```

## Running it

You need Python 3. Nothing else needs to be installed. The scripts work from any folder.

Rebuild the database:

```
python3 src/build_db.py
```

You can rerun it safely. Records already in the database are skipped, not duplicated.

Rebuild the report:

```
python3 src/generate_report.py
```

Then open `report/ATLAS1_Flight_Report.html` in a browser. The charts load Chart.js from the internet, so viewing them needs a connection.

To change the report's text or layout, edit `templates/report_template.html`, then run the report script again. The report file itself is overwritten on every run.

To use a different flight's file, pass the paths:

```
python3 src/build_db.py --jsonl data/raw/OTHER.jsonl --db data/OTHER.db
python3 src/generate_report.py --db data/OTHER.db --out report/OTHER_Report.html
```

The online report updates automatically: when a change to `report/` is pushed to `main`, `.github/workflows/pages.yml` publishes it to GitHub Pages.

## Database

Each sensor has its own table. All tables share `sequence_id`, the record number from the raw file, so they can be joined on it.

| Table | Contents |
|---|---|
| `environment` | temperature, humidity, pressure, and estimated altitude |
| `light` | lux, infrared, visible, and UV readings |
| `imu` | acceleration and gyroscope readings (x, y, z) |
| `power` | battery voltage, current, and charge |
| `pi_health` | Raspberry Pi CPU temperature, memory, disk, and power flags |
| `radio` | radio transmission status |
| `errors` | one row per error; this flight had 81, all camera timeouts |
| `images` | camera capture attempts (none succeeded on this flight) |
| `flight_meta` | values computed during the build, such as the launch pressure |

Notes:

- `altitude_m_est` is a barometric estimate, not GPS. It uses the average pressure of the first 10 records as the ground level, so it is height above the launch site, not above sea level. Accuracy drops above about 11,000 m.
- The raw data's `alerts` field is not stored. It was empty for every record of this flight, and `build_db.py` prints a warning if a future flight has any alerts.

To browse the database visually, open the `.db` file in [DB Browser for SQLite](https://sqlitebrowser.org).

SQL database created, inconsideration of any potential future runs to add to this 
current data.

ATLAS-1 Flight Data · 2026-03-27
=================================

FILES
-----
ATLAS1_Flight_Raw_20260327.jsonl   Raw telemetry from the flight. Don't edit this.
ATLAS1_Flight_20260327.db          SQLite database with all flight data organized by sensor.
atlas_db.py                        Builds the database from the JSONL file.
generate_report.py                 Generates the HTML report from the database.
report_template.html               Template used by generate_report.py. Don't open directly.
ATLAS1_Flight_Report.html          The actual report. Open this in a browser.
query_db.py                        Example single-table queries.
query_join.py                      Example queries that combine multiple tables.


TO REBUILD THE DATABASE
-----------------------
rm ATLAS1_Flight_20260327.db     ---this clears database
python3 atlas_db.py


TO REGENERATE THE REPORT
------------------------
python3 generate_report.py

Then open ATLAS1_Flight_Report.html in a browser.
Do not open report_template.html — that one has no data in it.


REQUIREMENTS
------------
Python 3 (nothing extra to install)
Internet connection when viewing the report (loads charts from CDN)
Optional: DB Browser for SQLite at sqlitebrowser.org to browse the .db file visually

import sqlite3 #importing SQL library

conn = sqlite3.connect("ATLAS1_Flight_20260327.db") #connceting to SQL database
cursor = conn.cursor() #cursor to sort

#executing query? limit is only the 5 first rows, can be changed
cursor.execute("""
    SELECT sequence_id, timestamp_utc, temperature_c, pressure_hpa
    FROM environment
    LIMIT 5 
""")

rows = cursor.fetchall()#fetchall will return what the cursor got? (vector)

for row in rows:
    print(row)

print("\n--- Coldest 5 frames ---")
cursor.execute("""
    SELECT sequence_id, timestamp_utc, temperature_c
    FROM environment
    ORDER BY temperature_c ASC
    LIMIT 5
""")
for row in cursor.fetchall():
    print(row)

conn.close()
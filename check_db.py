from lectern.db import connect

conn = connect()
tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("tables:", tables)
conn.close()
import sqlite3
conn = sqlite3.connect('one2one.db')
cur = conn.cursor()
try:
    cur.execute('ALTER TABLE one_to_ones ADD COLUMN task_points TEXT')
    conn.commit()
    print('added column')
except Exception as e:
    print('error', e)
finally:
    conn.close()

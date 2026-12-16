import sqlite3,sys,csv
from pathlib import Path
path=Path(sys.argv[1])
if path.exists():raise ValueError('new database required')
with sqlite3.connect(path) as db,Path(__file__).with_name('source.csv').open(encoding='utf8') as f:
    db.execute('create table observations (id text primary key,arm text,time int,force real)')
    db.executemany('insert into observations values (?,?,?,?)',[(r['id'],r['arm'],r['time'],None if r['force']=='NA' else r['force']) for r in csv.DictReader(f)])

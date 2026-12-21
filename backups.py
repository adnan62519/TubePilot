"""Windows account protected snapshots. Deliberately exclude OAuth credentials."""
import json
from datetime import date
import time
import engine as e
import firstday

def path():
    return e.ROOT/"daily-backup.tpb"

def save(file):
    channel=e.get("channel")
    if not channel: raise ValueError("Connect a channel first")
    with e.database() as db:
        payload=dict(version=1,channel=channel["id"],reviews=firstday.read(),
            reports=db.execute("SELECT day,body FROM reports").fetchall(),
            history=db.execute("SELECT * FROM history").fetchall())
    target=e.Path(file)
    temp=target.with_suffix(".tpb.tmp")
    temp.write_bytes(e.protect(json.dumps(payload).encode()))
    temp.replace(target)

def daily():
    if e.get("backup_day")!=str(date.today()) or not path().is_file():
        save(path())
        e.put(backup_day=str(date.today()),backup_error=False)

def restore(file):
    payload=json.loads(e.protect(e.Path(file).read_bytes(),True))
    if payload["version"]!=1 or payload["channel"]!=e.get("channel")["id"]:
        raise ValueError("Wrong channel")
    now=int(time.time())
    items=firstday.read()
    for vid,v in payload["reviews"].items():
        if now-29*86400<v["published"]<=now:
            if vid not in items: items[vid]=v
            elif v["published"]==items[vid]["published"]:
                for k,sample in v["samples"].items():
                    if k not in items[vid]["samples"] or sample["at"]<items[vid]["samples"][k]["at"]:
                        items[vid]["samples"][k]=sample
                        if k=="24": items[vid]["base"]=v.get("base",{})
    with e.database() as db:
        cutoff=str(date.today()-28*e.DAY)
        db.executemany("INSERT OR IGNORE INTO reports VALUES(?,?)",
                       [r for r in payload["reports"] if r[0]>=cutoff])
        db.executemany("INSERT OR IGNORE INTO history VALUES(?,?,?)",
                       [r for r in payload["history"] if r[0]>=now-29*86400])
        values=dict(first_day=e.protect(json.dumps(items).encode()).hex(),
                    next_checkpoint=firstday.next_check(items,now))
        db.executemany("REPLACE INTO kv VALUES(?,?)",[(k,json.dumps(v)) for k,v in values.items()])

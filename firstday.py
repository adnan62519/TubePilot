"""First-day checkpoints for public uploads. All timestamps are UTC seconds."""
from datetime import datetime
from statistics import median
import json
import re
import time
import engine as e

HOUR = 3600
DAY = 24*HOUR
CHECKS = (1,6,24)
GRACE = 900

def read():
    blob=e.get("first_day")
    return json.loads(e.protect(bytes.fromhex(blob),True)) if blob else {}

def store(items,**more):
    e.put(first_day=e.protect(json.dumps(items).encode()).hex(),**more)

def seconds(duration):
    match=re.fullmatch(r"P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",duration)
    return sum(int(x or 0)*factor for x,factor in zip(match.groups(),(DAY,HOUR,60,1))) if match else 0

def next_check(items,now):
    due=[v["published"]+h*HOUR for v in items.values() for h in CHECKS
         if str(h) not in v["samples"] and (h==24 or v["published"]+h*HOUR+GRACE>=now)]
    return min(due,default=0)

def rate(row,k):
    return row[k]*100/row["views"] if row.get(k) is not None and row["views"] else None

def baseline(v,items):
    length=v["duration"]
    if not length: return {}
    peers=[]
    for other in sorted(items.values(),key=lambda x:x["published"],reverse=True):
        r=other["samples"].get("24")
        if not r or other["published"]>=v["published"] or r["late"]>GRACE: continue
        if not .5*length<=other["duration"]<=length*2: continue
        if (length<=180)!=(other["duration"]<=180): continue
        peers.append(r)
        if len(peers)==10: break
    result={"n":len(peers)}
    if len(peers)>=3:
        result["views"]=median(r["views"] for r in peers)
        for k in ("likes","comments"):
            values=[rate(r,k) for r in peers if r["views"]>=100 and r[k] is not None]
            if len(values)>=3: result[k]=median(values)
    return result

def record(items,video,now,channel_id):
    meta=video["snippet"]
    if meta["channelId"]!=channel_id or video["status"]["privacyStatus"]!="public": return False
    if meta.get("liveBroadcastContent","none")!="none" or video.get("liveStreamingDetails"): return False
    published=int(datetime.fromisoformat(meta["publishedAt"].replace("Z","+00:00")).timestamp())
    age=now-published
    vid=video["id"]
    if age<0 or (vid not in items and age>DAY+GRACE): return False
    stats=video["statistics"]
    if "viewCount" not in stats: return False
    if vid not in items or items[vid]["published"]!=published:
        items[vid]=dict(id=vid,published=published,samples={},duration=seconds(video["contentDetails"]["duration"]))
    v=items[vid]
    v["title"]=meta["title"]
    current=dict(at=now,views=int(stats["viewCount"]),
                 likes=int(stats["likeCount"]) if "likeCount" in stats else None,
                 comments=int(stats["commentCount"]) if "commentCount" in stats else None)
    for h in CHECKS:
        late=age-h*HOUR
        if late<0 or str(h) in v["samples"] or (h<24 and late>GRACE): continue
        v["samples"][str(h)]=dict(current,late=late)
        if h==24:
            v["base"]=baseline(v,items)
            return True
    return False

def retention(creds,v):
    # YouTube Analytics accepts PT dates, not an hourly window.
    pt=e.ZoneInfo("America/Los_Angeles")
    start=datetime.fromtimestamp(v["published"],pt).date()
    stop=datetime.fromtimestamp(v["published"]+DAY-1,pt).date()
    result=e.api(creds,"reports",ids="channel==MINE",startDate=str(start),endDate=str(stop),
                 dimensions="elapsedVideoTimeRatio",metrics="audienceWatchRatio",filters="video=="+v["id"])
    rows=result.get("rows",[])
    if rows and v["duration"]>=40:
        timepoint,ratio=min(rows,key=lambda r:abs(r[0]*v["duration"]-30))
        v["retention"]=dict(start=str(start),end=str(stop),sec=round(timepoint*v["duration"]),ratio=ratio*100)

def sync(creds,channel):
    playlist=channel.get("uploads_id")
    if not playlist: return
    now=int(time.time())
    items={i:v for i,v in read().items() if now-v["published"]<29*DAY}
    # Always poll known pending videos, even if they have left the uploads page.
    ids=[i for i,v in items.items() if "24" not in v["samples"]]
    recent=e.api(creds,"playlistItems",part="contentDetails",playlistId=playlist,maxResults=50)
    ids=list(dict.fromkeys(ids+[r["contentDetails"]["videoId"] for r in recent.get("items",[])]))
    seen=set()
    ready=0
    for start in range(0,len(ids),50):
        result=e.api(creds,"videos",part="snippet,statistics,status,contentDetails,liveStreamingDetails",
                     id=",".join(ids[start:start+50]),maxResults=50)
        now=int(time.time())
        for video in result.get("items",[]):
            if video["id"] in items and video["status"]["privacyStatus"]!="public":
                items.pop(video["id"])
                continue
            ready+=int(record(items,video,now,channel["id"]))
            seen.add(video["id"])
    # Unavailable videos must not trigger a tight retry loop. Keep their
    # previous snapshots so the normal schedule can recover a delayed result.
    active={i:v for i,v in items.items() if i in seen}
    deadline=next_check(active,now)
    store(items,next_checkpoint=deadline,review_error="",review_retry=now+120 if deadline and deadline<=now else 0,review_poll=now,
          review_event=e.get("review_event",0)+ready)
    # Optional delayed enrichment never blocks saving the first-day counters.
    for v in sorted(items.values(),key=lambda v:v["published"],reverse=True):
        if ("24" in v["samples"] and 2*DAY<=now-v["published"]<=7*DAY and
            v["duration"]>=40 and "retention" not in v and now-v.get("retried",0)>=12*HOUR):
            v["retried"]=now
            try:
                retention(creds,v)
            except Exception:
                v["curve_unavailable"]=True
            store(items)
            break

def label(v):
    sample=v["samples"].get("24")
    if not sample: return "Tracking"
    return "Late" if sample["late"]>GRACE else "Ready"

def age_text(sec):
    h,m=divmod(int(sec)//60,60)
    return f"{h}h {m:02d}m"

def findings(v,cfg):
    ur=cfg["language"]=="Roman Urdu"
    def say(a,b): return a if ur else b
    sample=v["samples"].get("24")
    if not sample:
        return [("Tracking",say("24 ghante poore hone par result yahan milega. PC on aur online rakhein.",
                                "Keep the PC awake and online for the 24-hour check."))]
    if sample["late"]>GRACE:
        return [("Late check",say("24h ka waqt miss hua. Neeche diye gaye counts check ke waqt ke hain. Inka first-day comparison nahi kiya.",
                                  "These totals were captured late. They are excluded from first-day comparisons."))]
    base=v.get("base",{})
    lines=[]
    def add(title,a,b):lines.append((title,say(a,b)))
    if base.get("views",0)>0:
        delta=100*(sample["views"]/base["views"]-1)
        head=f'Views  {delta:+.1f}%   ·   median {base["views"]:,.0f}   ·   {base["n"]} similar-length uploads'
        if delta<=-cfg["threshold"]:
            add(head,"Pehle Studio mein impressions aur traffic source dekhein. Impressions normal aur CTR kam ho to ek naya thumbnail test karein. Sirf views se wajah confirm nahi hoti.",
                "Check impressions and traffic sources in Studio. If impressions held up but CTR dropped, test one different thumbnail. Views alone cannot explain why.")
        elif delta>=cfg["threshold"]:
            add(head,"Reach behtar rahi. Traffic source dekhein aur isi topic par follow-up test karein.",
                "Reach was stronger. Check where traffic came from and test a follow-up on this topic.")
        else:
            add(head,"Views normal range mein hain. Title badalne se pehle retention check karein.",
                "Views are within your threshold. Check retention before changing the title.")
    else:
        add("Baseline pending",f'{base.get("n",0)} comparable uploads. Kam az kam 3 waqt par record ki hui videos aur non-zero median chahiye. Abhi title ya thumbnail ko galti kehna mumkin nahi.',
            f'{base.get("n",0)} comparable uploads. Need three on-time earlier uploads and a non-zero median. No title or thumbnail verdict yet.')
    for k,name in [("likes","Like rate"),("comments","Comment rate")]:
        val=rate(sample,k)
        if val is None or sample["views"]<100 or not base.get(k): continue
        head=f'{name}  {val:.2f}%   ·   channel median {base[k]:.2f}%'
        if val<=base[k]*(1-cfg["threshold"]/100):
            if k=="likes":
                add(head,"Intro aur title ka wada compare karein. Agli video mein result pehle dikhayein.",
                    "Compare your opening with the title promise. Try showing the result earlier.")
            else:
                add(head,"Agli video ke end par topic se juda ek specific sawal pooch kar dekhein.",
                    "Try ending the next upload with one specific question about its topic.")
        else:
            add(head,"Yahan bari kami nazar nahi aayi.","No substantial drop on this measure.")
    early=v["samples"].get("6")
    if early and sample["views"]>=early["views"]:
        n=sample["views"]-early["views"]
        add("After the 6-hour check",f"Is dauran {n:,} mazeed views aaye.",f"{n:,} additional views were recorded.")
    if len(lines)==1:
        add("Next check","Studio mein pehle 30 seconds ka graph dekhein. Agar shuru mein girawat hai to intro chhota test karein.",
            "Inspect the first 30 seconds in Studio. If viewers leave early, try a shorter opening.")
    return lines

def report(v,cfg):
    result=[v["title"],"Published "+datetime.fromtimestamp(v["published"]).strftime("%d %b %Y %H:%M local")]
    for h,r in v["samples"].items():
        show=lambda k: str(r[k]) if r[k] is not None else "N/A"
        result.append(f'{age_text(r["at"]-v["published"])}    •    {r["views"]:,} views    /    {show("likes")} likes    /    {show("comments")} comments')
    for head,detail in findings(v,cfg):
        result.append(head+"\n"+detail)
    if "retention" in v:
        r=v["retention"]
        result.append(f'Extra context only • {r["start"]} to {r["end"]} PT\nWatch ratio at {r["sec"]}s: {r["ratio"]:.1f}%. This covers Pacific calendar days, not the exact first 24 hours.')
    result.append("Public counters at check time may update later. Suggestions are experiments, not proven causes.")
    return "\n\n".join(result)

def demo():
    items={}
    now=int(time.time())
    for i,n in enumerate([1520,1690,1600,1010,480]):
        pub=now-(105-i*24)*HOUR
        for h in CHECKS:
            if pub+h*HOUR>now: continue
            views=round(n*{1:.13,6:.54,24:1}[h])
            title=["Desk tour","Audio tips","Studio lights","Build a studio on a budget","Five editing shortcuts"][i]
            video=dict(id=str(i),snippet=dict(channelId="demo",title=title,publishedAt=datetime.fromtimestamp(pub,e.ZoneInfo("UTC")).isoformat()),
                       contentDetails=dict(duration="PT7M10S"),status=dict(privacyStatus="public"),
                       statistics=dict(viewCount=views,likeCount=round(views*(.025 if i==3 else .06)),commentCount=views//100))
            record(items,video,pub+h*HOUR,"demo")
    return items

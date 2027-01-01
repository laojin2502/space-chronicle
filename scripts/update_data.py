"""Refresh structured astronaut data using The Space Devs Launch Library 2.
Run manually before publishing. Fail without changing the previous snapshot.
"""
from pathlib import Path
import json, re, urllib.request, urllib.parse, datetime, time, os, tempfile
from country_history import fetch_history

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"data"/"snapshot.js"
BASE="https://ll.thespacedevs.com/2.3.0/astronauts/"
UTC=datetime.timezone.utc
def duration(value):
    if not isinstance(value,str): raise ValueError("Missing duration")
    m=re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?",value)
    if not m: raise ValueError(f"Invalid ISO duration {value}")
    d,h,mn,s=(float(x or 0) for x in m.groups())
    return round(d*86400+h*3600+mn*60+s)

def iso(value):
    z=datetime.datetime.fromisoformat(value.replace("Z","+00:00"))
    if z.tzinfo is None: raise ValueError("Timestamp lacks timezone")
    return z.astimezone(UTC)

def fetch(url):
    u=urllib.parse.urlparse(url)
    if u.scheme!="https" or u.netloc!="ll.thespacedevs.com" or u.path!="/2.3.0/astronauts/":
        raise ValueError("Unexpected API pagination URL")
    req=urllib.request.Request(url,headers={"User-Agent":"SpaceChronicle/1.0 (public astronaut data)","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=45) as response:
        return json.load(response)

def paginate():
    url=BASE+"?"+urllib.parse.urlencode({"format":"json","has_flown":"true","is_human":"true","limit":100,"ordering":"id"})
    seen=set(); raw=[]; expected=None
    while url:
        if url in seen or len(seen)>=12: raise ValueError("Excessive/repeating pagination")
        seen.add(url)
        page=fetch(url)
        if expected is None: expected=page["count"]
        elif expected!=page["count"]: raise ValueError("Count changed during refresh")
        raw.extend(page["results"]);url=page.get("next")
        if url: time.sleep(1)
    if len(raw)!=expected or len({x["id"] for x in raw})!=len(raw) or len(raw)<500: raise ValueError("Incomplete astronaut database")
    return raw

def load_previous():
    txt=OUT.read_text(encoding="utf-8-sig").strip()
    return json.loads(txt.removeprefix("window.SPACE_DATA = ").removesuffix(";"))

CHINA={"chen dong":"陈冬","zhang lu":"张陆","zhu yangzhu":"朱杨柱","tang hongbo":"汤洪波","yang liwei":"杨利伟","fei junlong":"费俊龙","nie haisheng":"聂海胜","jing haipeng":"景海鹏","liu boming":"刘伯明","zhai zhigang":"翟志刚","liu wang":"刘旺","liu yang":"刘洋","wang yaping":"王亚平","zhang xiaoguang":"张晓光","chen quan":"陈全","cai xuzhe":"蔡旭哲","ye guangfu":"叶光富","tang shengjie":"唐胜杰","jiang xinlin":"江新林","li guangsu":"李广苏","li cong":"李聪","song lingdong":"宋令东","wang haoze":"王浩泽"}

def key(name): return re.sub(r"[^a-z0-9]","",name.lower())
def transform(raw,previous,now):
    hints={key(a["name"]):a for a in previous["astronauts"]+previous["current"]}
    cn={key(k):v for k,v in CHINA.items()}
    people=[];current=[]
    for item in raw:
        if item.get("type",{}).get("name")=="Non-Human": raise ValueError("Non-human in human feed")
        name=item["name"]; prior=hints.get(key(name),{})
        nat=item.get("nationality") or []
        nation=nat[0]["name"] if nat else "Unknown"
        seconds=duration(item["time_in_space"])
        if not 0<=seconds<=1200*86400: raise ValueError(f"Implausible duration for {name}")
        e=duration(item["eva_time"]) if item.get("eva_time") else 0
        status=(item.get("status") or {}).get("name") or "Unknown"
        in_space=item.get("in_space") is True
        a={"id":str(item["id"]),"name":name,"zh":cn.get(key(name),prior.get("zh","")),"nation":nation,"seconds":seconds,"flights":int(item["flights_count"]),"inSpace":in_space,"status":status,"evaSeconds":e,"evaCount":int(item.get("spacewalks_count") or 0)}
        if a["flights"]<1: raise ValueError(f"Unexpected unflown astronaut: {name}")
        people.append(a)
        if in_space:
            start=iso(item["last_flight"])
            running=(now-start).total_seconds()
            if running<0 or running>500*86400 or seconds<running-2*86400: raise ValueError(f"Inconsistent current mission for {name}")
            current.append({"name":name,"zh":a["zh"],"nation":nation,"start":start.isoformat().replace("+00:00","Z"),"mission":prior.get("mission","任务信息待补充") if prior.get("start","")[:10]==start.isoformat()[:10] else "任务信息待补充","station":prior.get("station","") if prior.get("start","")[:10]==start.isoformat()[:10] else ""})
    if not 1<=len(current)<=30: raise ValueError("Unexpected number of people in space")
    people.sort(key=lambda x:x["seconds"],reverse=True)
    current.sort(key=lambda x:x["start"])
    return {"updated":now.isoformat().replace("+00:00","Z"),"kind":"api","coverage":"已飞行人类航天员（API）","sources":[{"name":"The Space Devs · Launch Library 2","url":"https://thespacedevs.com/llapi"},{"name":"World Space Flight（静态单次纪录及初始任务信息）","url":"https://www.worldspaceflight.com/bios/stats.php"},{"name":"World Space Flight（在轨人员交叉核验）","url":"https://www.worldspaceflight.com/bios/currentlyinspace.php"}],"astronauts":people,"current":current,"flights":previous["flights"],"flightUpdated":previous["flightUpdated"]}

def main():
    previous=load_previous()
    raw=paginate()
    now=datetime.datetime.now(UTC)
    snapshot=transform(raw,previous,now)
    # Independent full historical series, never sum the personal Top 50 or silently switch source.
    country=fetch_history(previous.get("countryHistory",{}))
    people=country.pop("astronauts")
    # Keep the country and personal rankings on the same complete historical source.
    previous_by_id={a["id"]:a for a in previous["astronauts"]}
    for a in people:
        if not a["zh"]:
            a["zh"]=previous_by_id.get(a["id"],{}).get("zh","")
    snapshot["astronauts"]=people
    snapshot["personalUpdated"]=country["updated"]
    snapshot["personalVerified"]=country["updated"]
    snapshot["countryHistory"]=country
    snapshot["sources"].append({"name":country["source"],"url":country["sourceUrl"]})
    text="window.SPACE_DATA = "+json.dumps(snapshot,ensure_ascii=False,separators=(",",":"))+";\n"
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=OUT.parent,delete=False) as tmp:
        tmp.write(text); temp=tmp.name
    os.replace(temp,OUT)
    print("Updated:",len(snapshot["astronauts"]),"astronauts,",len(snapshot["current"]),"in space")
if __name__=="__main__": main()

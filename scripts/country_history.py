import json, re, datetime, urllib.request
from html.parser import HTMLParser
from pathlib import Path
SOURCE="https://planet4589.org/space/astro/lists/astro.html"
CODE={"RU":"Russia","SU":"Russia","USSR":"Russia","US":"United States","UA":"Ukraine","CSSR":"Czechoslovakia","PL":"Poland","DD":"East Germany","BG":"Bulgaria","HU":"Hungary","VN":"Vietnam","CU":"Cuba","MN":"Mongolia","RO":"Romania","F":"France","D":"Germany","IN":"India","CA":"Canada","SA":"Saudi Arabia","NL":"Netherlands","MX":"Mexico","SY":"Syria","AF":"Afghanistan","J":"Japan","UK":"United Kingdom","KZ":"Kazakhstan","AT":"Austria","B":"Belgium","CH":"Switzerland","I":"Italy","E":"Spain","SK":"Slovakia","ZA":"South Africa","IL":"Israel","CN":"China","BR":"Brazil","S":"Sweden","MY":"Malaysia","KR":"South Korea","BY":"Belarus","DK":"Denmark","UAE":"United Arab Emirates","AU":"Australia","EG":"Egypt","PT":"Portugal","AG":"Antigua and Barbuda","PK":"Pakistan","TR":"Turkey","US?":"United States (unconfirmed)","MT":"Malta","N":"Norway","PAR":"Paraguay","NZ":"New Zealand","NG":"Nigeria","KN":"Saint Kitts and Nevis","CY":"Cyprus"}
SOVIET_ONLY={"AS-00060","AS-00086","AS-00255","AS-00263"}
class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
    def handle_data(self,data): self.parts.append(data)
    def handle_starttag(self,tag,attrs):
        if tag in {"br","p","h1","h2","h3","pre","tr"}: self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag in {"pre","tr","p","h1","h2","h3"}: self.parts.append("\n")
def parse_history(plain,minimum_count=500):
    m=re.search(r"Updated\s+(\d{4} [A-Z][a-z]{2} \d{1,2} \d{4}:\d{2})",plain)
    if not m: raise ValueError("Country source timestamp missing")
    updated=datetime.datetime.strptime(m.group(1),"%Y %b %d %H%M:%S").replace(tzinfo=datetime.timezone.utc)
    rows={}; seen=set(); people=[]
    for raw in plain.splitlines():
        s=raw.strip()
        if not re.match(r"^AS-\d{5}\s",s): continue
        ident=s[:8]
        if ident in seen: raise ValueError(f"Duplicate row {ident}")
        seen.add(ident)
        code=s[95:104].strip()
        if code not in CODE: raise ValueError("Unknown citizenship code: "+code)
        token=s[124:141].strip()
        m=re.fullmatch(r"(\d+):(\d+):(\d+):(\d+)(\*)?",token)
        if not m: raise ValueError("Duration parse error: "+ident)
        day,hr,mn,sec=(int(v) for v in m.groups()[:4])
        if hr>=24 or mn>=60 or sec>=60: raise ValueError("Invalid duration")
        seconds=day*86400+hr*3600+mn*60+sec
        nation="Russia" if ident in SOVIET_ONLY else CODE[code]
        a=rows.setdefault(nation,{"nation":nation,"count":0,"seconds":0,"flights":0,"active":0,"suborbital":0})
        a["count"]+=1
        a["seconds"]+=seconds
        a["flights"]+=int(s[114:120].strip())
        a["active"]+=int(bool(m[5]))
        a["suborbital"]+=int(s[152:158].strip()=="SO")
        name=s[9:50].strip()
        # The public table gives native Chinese names in the final column.
        zh=re.split(r"\s{2,}",s)[-1].strip() if nation=="China" else ""
        zh=zh.translate(str.maketrans({"飛":"飞","張":"张","國":"国","楊":"杨","劉":"刘","聶":"聂","鄧":"邓"}))
        if not name or (nation=="China" and not re.search(r"[\u3400-\u9fff]",zh)):
            raise ValueError("Missing astronaut name: "+ident)
        status={"A":"Active","R":"Retired","D":"Deceased"}.get(s[113:114],"Unknown")
        people.append({"id":ident,"name":name,"zh":zh,"nation":nation,
                       "seconds":seconds,"flights":int(s[114:120].strip()),
                       "inSpace":bool(m[5]),"status":status,
                       "evaSeconds":None,"evaCount":None})
    expected={f"AS-{i:05}" for i in range(1,len(seen)+1)}
    if len(seen)<minimum_count or seen!=expected: raise ValueError("Missing or incomplete historical rows")
    return {"updated":updated.isoformat().replace("+00:00","Z"),"source":"Jonathan's Space Report · Human Spaceflight","sourceUrl":SOURCE,"definition":"自1961年起全部已飞行人员（含80公里及以上亚轨道飞行）；按源表国籍归属，苏联时期已飞行的苏联公民并入俄罗斯（含四位后来归属乌克兰与哈萨克斯坦的苏联航天员）。其他国家独立统计。","rows":list(rows.values()),"astronauts":people}
def fetch_history(previous):
    req=urllib.request.Request(SOURCE,headers={"User-Agent":"SpaceChronicle/1.1 (country historical statistics)"})
    with urllib.request.urlopen(req,timeout=45) as r:
        html=r.read().decode("utf-8")
    p=TextParser()
    p.feed(html)
    minimum=sum(a["count"] for a in previous.get("rows",[])) or 500
    data=parse_history("".join(p.parts),minimum)
    if data["updated"]<previous.get("updated",""): raise ValueError("Country source regressed")
    return data

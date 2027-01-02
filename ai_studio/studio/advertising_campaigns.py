"""Brouillons propriétaires, persistés dans le même store que les projets Studio."""
import json
import re
from .models import Conflict, Missing, fields, integer, require
from .repository import stamp

UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\Z")
LIMITS = {"product":80,"audience":160,"benefit":180,"cta":80,"brand":80,"notes":800}
CHOICES = {"objective":("presentation","clients","offer","awareness"),"format":("9:16","16:9","1:1"),
           "language":("fr","en"),"duration":(15,30)}
KEYS = ("draft","revision","prepared","reviewed","requestId","raw","imported","approved","projectStatus")


def uuid(value):
    require(isinstance(value,str) and UUID.fullmatch(value), "Identifiant campagne invalide")
    return value


def validate(data, cid):
    fields(data, KEYS)
    integer(data["revision"],1,2**53-1)
    draft=data["draft"]
    fields(draft, (*LIMITS,*CHOICES))
    for k,n in LIMITS.items():
        v=draft[k]
        require(isinstance(v,str) and len(v)<=n and all(ord(c)>=32 or c in "\t\r\n" for c in v)
                and "\x7f" not in v, "Champ du brief invalide")
    for k,options in CHOICES.items():
        require(draft[k] in options and (k!="duration" or type(draft[k]) is int), "Choix du brief invalide")
    for k in ("prepared","reviewed","imported","approved"):
        require(type(data[k]) is bool, "État de campagne invalide")
    if data["prepared"]:
        require(all(draft[k].strip() for k in ("product","audience","benefit","cta")), "Brief incomplet")
    require(not data["reviewed"] or data["prepared"], "Revue sans storyboard")
    rid=data["requestId"]
    require(isinstance(rid,str) and (rid=="" or bool(UUID.fullmatch(rid)) and data["reviewed"]), "Demande non liée")
    require(isinstance(data["raw"],str) and len(data["raw"])<=12000 and (rid or not data["raw"]), "Réponse invalide")
    require(not data["imported"] or bool(rid and data["raw"]), "Import absent")
    if data["imported"]:
        try:
            response=json.loads(data["raw"])
        except (ValueError,RecursionError):
            require(False,"Réponse JSON invalide")
        fields(response,("schema","request_id","brief_id","revision","scenes"))
        require(type(response["schema"]) is int and response["schema"]==1 and response["request_id"]==rid
                and response["brief_id"]==cid and response["revision"]==data["revision"]
                and type(response["revision"]) is int,"Réponse non liée")
        slots=(("hook",0,3),("benefit",3,8),("cta",11,4)) if draft["duration"]==15 else (
               ("hook",0,5),("benefit",5,12),("detail",17,7),("cta",24,6))
        scenes=response["scenes"]
        require(isinstance(scenes,list) and len(scenes)==len(slots),"Scènes invalides")
        for scene,slot in zip(scenes,slots):
            fields(scene,("role","start","duration","screen","narration","visual"))
            require((scene["role"],scene["start"],scene["duration"])==slot and
                    type(scene["start"]) is int and type(scene["duration"]) is int,"Découpage invalide")
            for key,limit in (("screen",120),("narration",240),("visual",500)):
                v=scene[key]
                require(isinstance(v,str) and v.strip() and len(v)<=limit
                        and all(ord(c)>=32 and ord(c)!=127 for c in v),"Texte de scène invalide")
    require(not data["approved"] or data["imported"], "Validation sans réponse")
    require(data["projectStatus"] in ("none","created","uncertain") and
            (data["projectStatus"]=="none" or data["approved"]), "État du projet invalide")
    return json.dumps(data,ensure_ascii=True,allow_nan=False,separators=(",",":"),sort_keys=True)


def schema(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS studio_advertising_campaigns(
        id TEXT PRIMARY KEY, version INTEGER NOT NULL, document TEXT NOT NULL, updated TEXT NOT NULL)""")


def row(conn, cid):
    r=conn.execute("SELECT * FROM studio_advertising_campaigns WHERE id=?", (uuid(cid),)).fetchone()
    if r is None:
        raise Missing("Campagne introuvable")
    return {"id":r["id"],"version":r["version"],"data":json.loads(r["document"]),"updated":r["updated"]}


def list_campaigns(store):
    with store.transaction(True) as conn:
        schema(conn)
        result=[]
        for r in conn.execute("SELECT id,version,document,updated FROM studio_advertising_campaigns ORDER BY updated DESC,id"):
            d=json.loads(r["document"])
            result.append({"id":r["id"],"version":r["version"],"updated":r["updated"],
                           "name":d["draft"]["product"],"approved":d["approved"]})
        return result


def get(store,cid):
    with store.transaction(True) as conn:
        schema(conn)
        return row(conn,cid)


def save(store,cid,payload):
    uuid(cid)
    fields(payload,("expected_version","data"))
    expected=integer(payload["expected_version"],0,2**53-2)
    raw=validate(payload["data"],cid)
    with store.transaction(True) as conn:
        schema(conn)
        r=conn.execute("SELECT version,document FROM studio_advertising_campaigns WHERE id=?", (cid,)).fetchone()
        if (r["version"] if r else 0)!=expected:
            raise Conflict("Campagne modifiée ailleurs : recharge avant de sauvegarder")
        if r and r["document"]==raw:
            return row(conn,cid)
        if r:
            conn.execute("UPDATE studio_advertising_campaigns SET version=?,document=?,updated=? WHERE id=?",
                         (expected+1,raw,stamp(),cid))
        else:
            require(conn.execute("SELECT COUNT(*) FROM studio_advertising_campaigns").fetchone()[0]<200, "Limite de 200 campagnes")
            conn.execute("INSERT INTO studio_advertising_campaigns VALUES(?,?,?,?)",(cid,1,raw,stamp()))
        return row(conn,cid)

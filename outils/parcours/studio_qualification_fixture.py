"""Médias synthétiques de qualification ; profil de test uniquement."""
import shutil
import time
from copy import deepcopy
from threading import Event

from ai_studio.studio import media
from ai_studio.studio.models import TICKS, require
from ai_studio.studio.repository import Store
from ai_studio.studio.project_proxies import run


SCENARIOS={"long120":(120,3),"long300":(300,3),"layers6":(30,6)}


def create_fixture(cfg, *, motion=False, stress=False, scenario=None):
    """Créer le montage de référence ou le stress test dans un profil neuf."""
    require(scenario is None or scenario in SCENARIOS,"Scénario de qualification invalide")
    require(not (scenario and stress),"Scénarios de qualification exclusifs")
    store=Store(cfg)
    require(not store.list() and not store.media_list(), "Profil de qualification non vide")
    binary=shutil.which("ffmpeg")
    require(binary and shutil.which("ffprobe"), "FFmpeg et FFprobe requis")
    root=cfg.root/"qualification-fixtures"
    root.mkdir()
    deadline=time.monotonic()+120
    cancel=Event()
    imported={}
    # Sources 720p, proxies 960x540 réels. Changement de couleur à l'image 60
    # pour contrôler la position source, et pas seulement l'identité du fichier.
    for name,first,second,with_audio in (
            ("rouge","red","yellow",True),("bleu","blue","cyan",False),
            ("vert","lime","magenta",False)):
        target=root/(name+".mp4")
        args=[binary,"-nostdin","-v","error","-n","-f","lavfi","-i",
              f"color=c={first}:s=1280x720:r=30:d=4,drawbox=x=0:y=0:w=iw:h=ih:color={second}:t=fill:enable='gte(n,60)'"]
        if motion:
            # Motif animé dans une bande haute, sans modifier la couleur centrale.
            args[-1]+="[bg];testsrc2=size=160x90:rate=30:duration=4[mark];[bg][mark]overlay=x=\x27mod(t*240,main_w-overlay_w)\x27:y=40"
        if with_audio:
            args+=["-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=4",
                   "-map","0:v:0","-map","1:a:0","-c:a","aac","-b:a","192k","-ac","2"]
        else:
            args+=["-map","0:v:0","-an"]
        args+=["-t","4","-c:v","libx264","-preset","ultrafast","-g","30",
               "-threads","2","-pix_fmt","yuv420p",str(target)]
        run(args,cancel,deadline,target=target,limit=32*1024*1024)
        with target.open("rb") as source:
            imported[name]=media.import_stream(cfg,store,source,target.name,target.stat().st_size)
    for freq in (660,880):
        target=root/(str(freq)+".wav")
        run([binary,"-nostdin","-v","error","-n","-f","lavfi","-i",
             f"sine=frequency={freq}:sample_rate=48000:duration=4",
             "-ac","2","-c:a","pcm_s16le",str(target)],cancel,deadline,
            target=target,limit=1024*1024)
        with target.open("rb") as source:
            imported[str(freq)]=media.import_stream(cfg,store,source,target.name,target.stat().st_size)

    if scenario:
        # Source de 31 s pour couper 30 s exactes, même si les durées conteneur
        # sont arrondies. Une seule source longue, réutilisée sur la timeline.
        target=root/"fond-long.mp4"
        run([binary,"-nostdin","-v","error","-n","-f","lavfi","-i",
             "color=c=red:s=1280x720:r=30:d=31[bg];testsrc2=size=160x90:rate=30:duration=31[mark];[bg][mark]overlay=x='mod(t*240,main_w-overlay_w)':y=40",
             "-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=31",
             "-map","0:v:0","-map","1:a:0","-t","31","-c:v","libx264","-preset","ultrafast",
             "-g","30","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-ac","2",str(target)],
            cancel,time.monotonic()+120,target=target,limit=64*1024*1024)
        with target.open("rb") as source:
            imported["fond-long"]=media.import_stream(cfg,store,source,target.name,target.stat().st_size)
        return create_extended_project(store,imported,scenario),imported

    if stress:
        return create_stress_project(store, imported), imported

    step=TICKS//30
    def clip(n,name,start,source,length):
        return {"id":f"{n:032x}","asset_id":imported[name]["id"],
                "start":start*step,"source_in":source*step,"duration":length*step}
    def track(n,kind,name,clips,muted=False,hidden=False):
        return {"id":f"{n:032x}","type":kind,"name":name,"locked":False,
                "muted":muted,"hidden":hidden,"clips":clips}
    p=store.create("Qualification MLT 30 images")
    doc=deepcopy(p["document"])
    doc["asset_ids"]=[a["id"] for a in imported.values()]
    doc["tracks"]=[
        track(101,"video","V1",[clip(1,"rouge",15,45,30),clip(2,"vert",120,60,45),
                                clip(3,"bleu",240,60,45)]),
        track(102,"video","V2",[clip(4,"bleu",60,0,45),clip(5,"rouge",180,0,45),
                                clip(6,"vert",300,0,45)]),
        track(103,"audio","A1",[clip(7,"660",15,15,60)]),
        track(104,"audio","A2",[clip(8,"880",30,0,60)]),
        track(105,"audio","Muette",[clip(9,"880",120,0,30)],muted=True),
        track(106,"video","Masquée",[clip(10,"rouge",120,0,30)],hidden=True)]
    p=store.change(p["id"],p["revision"],"save",doc)
    return p, imported


def create_stress_project(store, imported):
    """30 s, 16 couches vidéo actives, 6 clips audio et 2 clips de contrôle."""
    from ai_studio.studio.automation_persistence import save, monitor_curves

    step=TICKS//30

    def clip(n,name,start,source,length,**effects):
        return {"id":f"{n:032x}","asset_id":imported[name]["id"],
                "start":start*step,"source_in":source*step,"duration":length*step,
                **({"effects":effects} if effects else {})}

    def track(n,kind,name,clips,*,muted=False,hidden=False):
        return {"id":f"{n:032x}","type":kind,"name":name,"locked":False,
                "muted":muted,"hidden":hidden,"clips":clips}

    # Clips de 3 s issus de sources de 4 s, à entrées source variables.
    names=("rouge","bleu","vert")
    base=[clip(i+1,names[i%3],90*i,15*(i%3),90) for i in range(10)]
    middle=[clip(21+i,"bleu",start,15,75,scale=60,x=-16,opacity=75)
            for i,start in enumerate((30,210,390,630))]
    top=[clip(31+i,"vert",start,30,60,scale=40,x=20,y=15,opacity=85)
         for i,start in enumerate((60,660))]
    a1=[clip(41+i,"660",start,15,90,volume=65)
        for i,start in enumerate((0,210,420,630))]
    a2=[clip(51+i,"880",start,0,90,volume=45)
        for i,start in enumerate((30,450))]
    p=store.create("Qualification MLT stress 30 secondes")
    doc=deepcopy(p["document"])
    doc["schema_version"]=2
    doc["asset_ids"]=[a["id"] for a in imported.values()]
    doc["tracks"]=[
        track(101,"video","V1 · Fond",base),
        track(102,"video","V2 · Incrustations",middle),
        track(103,"video","V3 · Médaillons",top),
        track(104,"audio","A1 · 660 Hz",a1),
        track(105,"audio","A2 · 880 Hz",a2),
        track(106,"audio","Muette",[clip(61,"880",60,0,60)],muted=True),
        track(107,"video","Masquée",[clip(71,"rouge",60,0,60)],hidden=True)]
    p=store.change(p["id"],p["revision"],"save",doc)
    doc=p["document"]

    def curve(duration,values,mode):
        offsets=(0,duration//2,duration)
        points=[]
        for offset,value in zip(offsets,values):
            point={"offset":offset,"value":value*1000}
            if mode=="bezier":
                point.update(in_value=value*1000,out_value=value*1000)
            points.append(point)
        return {"interpolation":mode,"points":points}

    # Un seul clip par sidecar, même révision v2, via le vrai contrat SQLite.
    def persist(target,curves):
        draft=deepcopy(doc)
        draft["schema_version"]=3
        for t in draft["tracks"]:
            for c in t["clips"]:
                if c["id"]==target["id"]:
                    c["automation"]=curves
        save(store,p["id"],p["revision"],target["id"],0,draft)

    for c in middle+top:
        duration=c["duration"]
        fx=c["effects"]
        persist(c,{"x":curve(duration,(fx["x"],0,fx["x"]), "bezier"),
                   "scale":curve(duration,(fx["scale"],fx["scale"]+15,fx["scale"]), "bezier"),
                   "opacity":curve(duration,(fx["opacity"],35,fx["opacity"]), "linear")})
    for c in a1+a2:
        duration=c["duration"]
        persist(c,{"volume":curve(duration,(0,c["effects"]["volume"],0),"linear"),
                   "gain_db":curve(duration,(-6,0,-6),"bezier")})

    require(len(monitor_curves(store,p["id"],p["revision"]))==12,
            "Automations de qualification incomplètes")
    return store.get(p["id"])


def extended_tracks(imported,scenario):
    """Plan exact, borné à 24 clips visuels et 300 s, sans dépendance FFmpeg."""
    seconds,layers=SCENARIOS[scenario]
    serial=0
    def clip(name,start,length,**effects):
        nonlocal serial
        serial+=1
        return {"id":f"{serial:032x}","asset_id":imported[name]["id"],
                "start":start*TICKS,"source_in":0,"duration":length*TICKS,
                **({"effects":effects} if effects else {})}
    def track(n,name,clips):
        return {"id":f"{100+n:032x}","type":"video","name":name,
                "locked":False,"muted":False,"hidden":False,"clips":clips}
    tracks=[track(1,"V1 · Fond et audio",
                  [clip("fond-long",start,30) for start in range(0,seconds,30)])]
    # Trois zones synchronisées de 3 s : début, milieu, fin.
    for index in range(1,layers):
        tracks.append(track(index+1,f"V{index+1} · Superposition",
            [clip("bleu" if index%2 else "vert",start,3,
                  scale=35+index*5,x=(-1)**index*(10+index*5),
                  y=-18+index*7,opacity=75)
             for start in (5,seconds//2,seconds-5)]))
    return tracks


def create_extended_project(store,imported,scenario):
    seconds,layers=SCENARIOS[scenario]
    p=store.create(f"Qualification MLT {seconds} secondes · {layers} couches")
    doc=deepcopy(p["document"])
    doc["schema_version"]=2
    doc["asset_ids"]=[a["id"] for a in imported.values()]
    doc["tracks"]=extended_tracks(imported,scenario)
    return store.change(p["id"],p["revision"],"save",doc)

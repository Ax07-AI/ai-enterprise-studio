"""08F.3.6.2 : Desktop réel sur montage synthétique et profil éphémère."""
import argparse
import json
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=18766)
    scenarios=parser.add_mutually_exclusive_group()
    scenarios.add_argument("--stress",action="store_true",help="Montage de 30 secondes, superpositions et automations")
    scenarios.add_argument("--scenario",choices=("long120","long300","layers6"),help="Recette étendue : 120 s, 300 s, ou six couches")
    resolution=parser.add_mutually_exclusive_group()
    resolution.add_argument("--preview-resolution",choices=("640x360","480x270"),help="Résolution expérimentale du rendu MLT dynamique (défaut : inchangé)")
    resolution.add_argument("--proxy-resolution",choices=("640x360","480x270"),help="Proxies vidéo expérimentaux, moniteur dynamique 960 × 540 inchangé")
    parser.add_argument("--measure-mlt",action="store_true",help="Mesurer les phases des appels MLT internes (opt-in)")
    parser.add_argument("--measure-resources",action="store_true",help="Échantillonner CPU/RAM du processus et de ses descendants Windows")
    parser.add_argument("--keepalive-rgb",action="store_true",help="Expérience HTTP persistante pour les samples RGB uniquement")
    anticipation=parser.add_mutually_exclusive_group()
    anticipation.add_argument("--prefetch-rgb",action="store_true",help="RGB 3 : anticipation d’une image RGB pendant la lecture")
    anticipation.add_argument("--adaptive-rgb",action="store_true",help="RGB 4 : anticipation adaptative pendant la lecture")
    anticipation.add_argument("--adaptive-rgb-41",action="store_true",help="RGB 4.1 : seuils adaptatifs ajustés")
    args=parser.parse_args()
    adaptive=args.adaptive_rgb or args.adaptive_rgb_41
    profile="4.1" if args.adaptive_rgb_41 else "4"
    from ai_studio.studio import desktop_launch
    # Pas de .env réel, ni clés fournisseur héritées de l'environnement.
    for key in list(os.environ):
        if key.upper() not in desktop_launch.ENV_KEYS:
            os.environ.pop(key,None)
    from ai_studio.config import load_config
    from ai_studio.server import serve_in_thread
    from outils.parcours.studio_qualification_fixture import create_fixture
    if sys.platform!="win32" or importlib.util.find_spec("mlt7") is None or not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        parser.error("Python Windows UCRT64, MLT 7, FFmpeg et FFprobe requis")
    def emit(message):
        print(message,flush=True)
    def start(cfg,port,_browser):
        server=serve_in_thread(cfg,port)
        if args.preview_resolution:
            server.native_preview_resolution=args.preview_resolution
            emit(f"Aperçu MLT expérimental : {args.preview_resolution} (composition native, proxies inchangés).")
        if args.proxy_resolution:
            server.native_proxy_resolution=args.proxy_resolution
            emit(f"Proxies vidéo expérimentaux : maximum {args.proxy_resolution} (moniteur 960x540 inchangé).")
        if args.measure_mlt:
            from ai_studio.studio.mlt_profile import MLTProfile
            server.native_mlt_profile=MLTProfile()
            emit("Profil MLT : instrumentation interne activée.")
        if args.keepalive_rgb:
            server.native_rgb_keepalive=True
            server.native_rgb_keepalive_stats={"persistent_responses":0,"reused_responses":0}
            emit("RGB 2 expérimental : connexions persistantes activées sur sample uniquement.")
        if args.prefetch_rgb or adaptive:
            server.native_rgb_prefetch=True
            server.native_rgb_prefetch_stats={"miss":0,"ready":0,"pending":0}
            if adaptive:
                server.native_rgb_adaptive=True
                server.native_rgb_adaptive_profile=profile
                server.native_rgb_prefetch_stats["bypass"]=0
                server.native_rgb_adaptive_stats={"scheduled":0,"suppressed":0,"obsolete":0,"resumed":0}
                from ai_studio.studio.rgb_adaptive import PROFILES
                stop,resume=PROFILES[profile]
                emit(f"RGB {profile} expérimental : anticipation adaptative (arrêt {stop:.0%}, reprise {resume:.0%} du budget image).")
            else:
                emit("RGB 3 expérimental : anticipation d'une seule image pendant la lecture.")
        if args.measure_resources:
            from outils.parcours.studio_qualification_resources import ResourceMonitor
            server.qualification_resources=ResourceMonitor(lambda:sum(getattr(server,"native_rgb_prefetch_stats",{}).values()))
            server.qualification_resources.start()
        return server
    def stop(server):
        resources=getattr(server,"qualification_resources",None)
        if resources is not None:
            emit("Ressources qualification : "+resources.finish())
        try:
            server.shutdown()
        finally:
            server.server_close()
            if args.measure_mlt:
                emit("MLT profil : "+json.dumps(server.native_mlt_profile.report(),ensure_ascii=False))
            if args.keepalive_rgb:
                emit(f"RGB 2 : {server.native_rgb_keepalive_stats}")
            if adaptive:
                emit(f"RGB {profile} : {server.native_rgb_prefetch_stats}")
                emit(f"RGB {profile} décisions : {server.native_rgb_adaptive_stats}")
            elif args.prefetch_rgb:
                emit(f"RGB 3 : {server.native_rgb_prefetch_stats}")
    with tempfile.TemporaryDirectory(prefix="hq-studio-qualification-") as directory:
        cfg=load_config(Path(directory))
        cfg.data["security"]["daily_review"]=False
        cfg.data["finance"]={"daily_review":False}
        desktop_launch.preflight(cfg,args.port)
        emit("Profil temporaire de qualification : génération des médias synthétiques…")
        project,_=create_fixture(cfg,motion=True,stress=args.stress,scenario=args.scenario)
        emit("Ouvre Studio > "+project["document"]["name"]+". Aucun projet personnel utilisé.")
        desktop_launch.run(cfg,args.port,start,stop,emit)
        emit("Session de qualification terminée ; nettoyage du profil temporaire.")

if __name__=="__main__":
    main()

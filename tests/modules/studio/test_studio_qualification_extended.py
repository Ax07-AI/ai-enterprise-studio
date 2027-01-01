"""Qualification étendue : plans réels et agrégation de ressources simulée."""
import unittest
from ai_studio.studio import project_mlt,project_audio
from ai_studio.studio.models import TICKS
from outils.parcours.studio_qualification_fixture import SCENARIOS,extended_tracks
from outils.parcours.studio_qualification_resources import descendants,interval,summarize


class ExtendedQualificationTest(unittest.TestCase):
    def test_scenarios_fit_real_monitor_contract(self):
        names=("fond-long","bleu","vert")
        imported={name:{"id":f"{n+200:032x}"} for n,name in enumerate(names)}
        assets={a["id"]:{"kind":"video","filename":name+".mp4",
                            "duration_ticks":(31 if name=="fond-long" else 4)*TICKS}
                for name,a in imported.items()}
        for scenario,(seconds,layers) in SCENARIOS.items():
            with self.subTest(scenario=scenario):
                tracks=extended_tracks(imported,scenario)
                doc={"schema_version":2,"name":scenario,"archived":False,
                     "settings":{"width":1920,"height":1080,"fps_num":30,"fps_den":1},
                     "asset_ids":list(assets),"tracks":tracks}
                layout=project_mlt.plan({"schema":1,"id":"f"*32,"revision":2,
                                         "document":doc,"assets":assets})
                self.assertEqual(layout["total"],seconds*30)
                self.assertEqual((layout["width"],layout["height"]),(960,540))
                self.assertLessEqual(len(layout["segments"]),24)
                for pos in (5*30,seconds//2*30,(seconds-5)*30):
                    self.assertEqual(sum(c["start"]<=pos<c["start"]+c["duration"]
                                         for c in layout["segments"]),layers)
                self.assertEqual(sum(c["duration"] for c in tracks[0]["clips"]),seconds*TICKS)
                proxies={a["id"]:{"kind":"video","audio":name=="fond-long"}
                         for name,a in imported.items()}
                layout["audio"]=project_audio.audio_plan({"document":doc},proxies)
                self.assertEqual(len(layout["audio"]),seconds//30)
                self.assertEqual(project_audio.total_samples(layout),seconds*48000)
                self.assertLessEqual(project_audio.total_samples(layout)*4,project_audio.MAX_PCM)


class ResourceSummaryTest(unittest.TestCase):
    def test_scope_and_cpu_delta(self):
        self.assertEqual(descendants({2:1,3:2,4:7,5:4},1),{1,2,3})
        before={(1,1):(2,2**20,2**20),(2,2):(1,2**20,2**20)}
        after={(1,1):(3,2**20,2**20),(2,9):(100,2**20,2**20)}
        # PID réutilisé : aucun temps CPU attribué au nouveau processus.
        row=interval(before,after,2,4)
        self.assertEqual(row["cpu_machine_pct"],12.5)
        self.assertEqual(row["working_set_mib"],2)
        self.assertEqual(row["cpu_processes"],1)
        self.assertEqual(summarize([row])["private_mib"]["max"],2)
        self.assertEqual(summarize([]),{"samples":0})


if __name__=="__main__":
    unittest.main()

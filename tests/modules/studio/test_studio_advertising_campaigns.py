import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from ai_studio.studio.advertising_campaigns import save,get,list_campaigns
from ai_studio.studio.repository import Store
from ai_studio.studio.models import Conflict,StudioError

CID="c0000000-0000-4000-8000-000000000001"
RID="c0000000-0000-4000-8000-000000000002"

def draft():
    return {"draft":{"product":"Hybrid Synth Pro","audience":"","benefit":"","cta":"","brand":"","notes":"",
                     "duration":15,"format":"9:16","language":"fr","objective":"presentation"},
            "revision":1,"prepared":False,"reviewed":False,"requestId":"","raw":"","imported":False,
            "approved":False,"projectStatus":"none"}

class CampaignsTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cfg=SimpleNamespace(data_dir=Path(tmp.name))
        self.store=Store(self.cfg)

    def test_partial_draft_reopens_and_stale_write_refused(self):
        self.assertEqual(list_campaigns(self.store),[])
        d=draft()
        a=save(self.store,CID,{"expected_version":0,"data":d})
        self.assertEqual(a["version"],1)
        self.assertEqual(get(Store(self.cfg),CID)["data"],d)
        self.assertEqual(list_campaigns(self.store)[0]["name"],"Hybrid Synth Pro")
        d["draft"]["audience"]="Producteurs"
        b=save(self.store,CID,{"expected_version":1,"data":d})
        self.assertEqual(b["version"],2)
        with self.assertRaises(Conflict):save(self.store,CID,{"expected_version":1,"data":d})
        self.assertEqual(get(self.store,CID)["data"],d)

    def test_storyboard_and_project_linkage_survive_reopen(self):
        d=draft()
        d["draft"].update(audience="Producteurs",benefit="Message",cta="Découvrir")
        d.update(prepared=True,reviewed=True,requestId=RID,imported=True,approved=True,projectStatus="created")
        d["raw"]=json.dumps({"schema":1,"brief_id":CID,"request_id":RID,"revision":1,
          "scenes":[{"role":role,"start":start,"duration":duration,"screen":"Titre","narration":"Voix","visual":"Plan"}
                    for role,start,duration in [("hook",0,3),("benefit",3,8),("cta",11,4)]]})
        save(self.store,CID,{"expected_version":0,"data":d})
        self.assertEqual(get(Store(self.cfg),CID)["data"],d)
        d["raw"]=d["raw"].replace(RID,CID)
        with self.assertRaises(StudioError):save(self.store,CID,{"expected_version":1,"data":d})
        self.assertEqual(get(self.store,CID)["version"],1)

    def test_incomplete_cannot_be_approved(self):
        d=draft();d["approved"]=True
        with self.assertRaises(StudioError):save(self.store,CID,{"expected_version":0,"data":d})
        self.assertEqual(list_campaigns(self.store),[])

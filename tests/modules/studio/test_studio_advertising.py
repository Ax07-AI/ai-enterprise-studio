import copy
import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path
from ai_studio.studio.advertising import create
from ai_studio.studio.models import Conflict, StudioError, TICKS, new_document
from ai_studio.studio.repository import Store


def payload(duration=30, preset="9:16"):
    slots = [(0, 3), (3, 8), (11, 4)] if duration == 15 else [(0, 5), (5, 12), (17, 7), (24, 6)]
    doc = new_document("Produit — publicité", preset)
    doc["schema_version"] = 2
    doc["tracks"] = [
        {"id": f"{n:032x}", "type": kind, "name": name, "locked": False,
         "muted": False, "hidden": False, "clips": []}
        for n, (kind, name) in enumerate([("video", "Visuels"), ("text", "Titres publicitaires"),
                                          ("narration", "Voix off")], 1)]
    doc["tracks"][1]["clips"] = [
        {"id": f"{n:032x}", "asset_id": None, "start": start*TICKS, "source_in": 0,
         "duration": length*TICKS, "text": "Titre "+str(n)}
        for n, (start, length) in enumerate(slots, 10)]
    return {"project_id": "a"*32, "document": doc}


class AdvertisingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(SimpleNamespace(data_dir=Path(self.tmp.name)))

    def test_create_atomic_and_duplicate_rejected(self):
        p = payload()
        result = create(self.store, p)
        self.assertEqual(result["id"], p["project_id"])
        self.assertEqual(result["revision"], 1)
        self.assertEqual(self.store.get(result["id"])["document"], p["document"])
        with self.assertRaises(Conflict):
            create(self.store, p)
        self.assertEqual(len(self.store.list()), 1)

    def test_supported_presets_and_durations(self):
        for i, (duration, preset) in enumerate((d, p) for d in (15, 30) for p in ("9:16", "16:9", "1:1")):
            p = payload(duration, preset)
            p["project_id"] = f"{i:032x}"
            result = create(self.store, p)
            clips = result["document"]["tracks"][1]["clips"]
            self.assertEqual(clips[-1]["start"]+clips[-1]["duration"], duration*TICKS)
        self.assertEqual(len(self.store.list()), 6)

    def test_bad_document_does_not_create_project(self):
        for mutate in [
            lambda d: d["tracks"][1]["clips"][0].update(start=1),
            lambda d: d["tracks"][1]["clips"][0].update(text="x"*121),
            lambda d: d["tracks"][1].update(hidden=True),
            lambda d: d["settings"].update(fps_num=25),
            lambda d: d["tracks"].pop(),
            lambda d: d.update(asset_ids=["b"*32]),
        ]:
            p = copy.deepcopy(payload())
            mutate(p["document"])
            with self.assertRaises(StudioError):
                create(self.store, p)
        self.assertEqual(self.store.list(), [])

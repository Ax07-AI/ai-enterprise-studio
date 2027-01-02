"""Reduced native preview: session plan only, no project or proxy mutation."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from ai_studio.studio import project_player as player, player_memory
from ai_studio.studio.models import StudioError
from ai_studio.studio.project_dynamic import rect


LAYOUT={"width":960,"height":540,"fps_num":30,"fps_den":1,"total":900,
        "dynamic":True,"segments":[{"start":0,"duration":900}],
        "clips":[{"id":"c","width":960,"height":540,"start":0,"duration":900,
                  "effects":{"x":20,"y":-10,"scale":50,"opacity":75},"native_rotation":True}],
        "audio":[{"asset_id":"a","start":0}]}


class PreviewResolutionTest(unittest.TestCase):
    def test_default_and_reduced_metadata(self):
        layout=deepcopy(LAYOUT)
        self.assertIs(player.preview_layout(layout,None),layout)
        for option,dimensions in player.PREVIEW_RESOLUTIONS.items():
            reduced=player.preview_layout(layout,option)
            self.assertEqual((reduced["width"],reduced["height"]),dimensions)
            self.assertEqual({k:v for k,v in reduced.items() if k not in ("width","height")},
                             {k:v for k,v in layout.items() if k not in ("width","height")})
            self.assertEqual(player_memory.capacity(reduced),dimensions[0]*dimensions[1]*3)
            self.assertEqual(layout,LAYOUT)

    def test_reject_unqualified_resolution_or_graph(self):
        for option in ("1920x1080","800x600","",True,[]):
            with self.assertRaises(StudioError):
                player.preview_layout(LAYOUT,option)
        for layout in ({**LAYOUT,"dynamic":False},{**LAYOUT,"width":720}):
            with self.assertRaises(StudioError):
                player.preview_layout(layout,"640x360")
            self.assertIs(player.preview_layout(layout,None),layout)

    def test_normalized_geometry_and_opacity(self):
        for clip in (LAYOUT["clips"][0],{**LAYOUT["clips"][0],"width":360,"height":540}):
            for override in (None,{"x":-17,"y":21,"scale":67,"opacity":43,"rotation":90}):
                base=[float(n) for n in rect(LAYOUT,clip,100,override).split()]
                for option,(w,h) in player.PREVIEW_RESOLUTIONS.items():
                    reduced=player.preview_layout(LAYOUT,option)
                    result=[float(n) for n in rect(reduced,clip,100,override).split()]
                    for i,dim in enumerate((w,h,w,h)):
                        reference=(960,540,960,540)[i]
                        # Even-pixel fitting and centering introduce at most a few pixels.
                        self.assertLessEqual(abs(result[i]-base[i]*dim/reference),3)
                    self.assertEqual(result[4],base[4])

    def test_worker_passes_reduced_plan_to_native_ipc(self):
        for resolution in (None,"640x360","480x270"):
            with self.subTest(resolution=resolution):
                original=deepcopy(LAYOUT)
                box=player.Mailbox(memory=True)
                box.preview_resolution=resolution
                box.profile_collector=object()
                expected=player.preview_layout(original,resolution)
                @contextmanager
                def sources(cancel):
                    yield original,Path("."),lambda:None
                @contextmanager
                def create(layout):
                    self.assertEqual(layout,{**expected,"profile_mlt":True})
                    yield type("Channel",(),{"name":"test"})()
                @contextmanager
                def process(args,*unused):
                    plan=json.loads((Path(args[4])/"plan.json").read_text(encoding="utf-8"))
                    self.assertEqual(plan,{**expected,"profile_mlt":True})
                    yield object()
                # Suppress the native dependencies but keep the real worker orchestration.
                with patch.object(player.importlib.util,"find_spec",return_value=object()), \
                     patch.object(player.pm,"prepare_black") as black, \
                     patch.object(player.audio,"mix",return_value=b"pcm"), \
                     patch.object(player_memory.Channel,"create",side_effect=create), \
                     patch.object(player,"managed_process",side_effect=process), \
                     patch.object(player_memory,"exchange") as exchange:
                    player.worker(box,sources)
                self.assertEqual(box.state,"closed",box.message)
                self.assertEqual(black.call_args.args[0],{**expected,"profile_mlt":True})
                self.assertEqual(exchange.call_args.args[2],{**expected,"profile_mlt":True})
                self.assertEqual(exchange.call_args.args[-1],b"pcm")
                if resolution is not None:
                    self.assertEqual(original,LAYOUT)

"""MLT phase accounting without installed MLT, plus protocol validation."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ai_studio.studio import mlt_profile as mp, player_memory as memory
from ai_studio.studio.models import StudioError
from ai_studio.studio.project_mlt import Graph
from ai_studio.studio.project_dynamic import DynamicGraph


class ProfileTest(unittest.TestCase):
    def test_graph_output_unchanged(self):
        for graph_type,producer_name in ((Graph,"playlist"),(DynamicGraph,"tractor")):
            with self.subTest(graph=graph_type):
                graph=graph_type.__new__(graph_type)
                graph.layout={"width":2,"height":2,"total":30}
                graph.mlt=SimpleNamespace(mlt_image_rgb=1)
                graph.transforms={}
                producer=Mock()
                producer.get_frame.return_value.is_valid.return_value=True
                producer.get_frame.return_value.get_image.return_value=bytearray(b"x"*12)
                setattr(graph,producer_name,producer)
                self.assertEqual(graph.frame(3),b"x"*12)
                self.assertFalse(hasattr(graph,"last_profile"))
                graph.layout["profile_mlt"]=True
                with patch.object(mp.time,"monotonic_ns",side_effect=range(0,100,10)):
                    self.assertEqual(graph.frame(3),b"x"*12)
                self.assertEqual(graph.last_profile,(10 if graph_type is DynamicGraph else 0,10,10,10,10))
                self.assertEqual(producer.seek.call_count,2)
                self.assertEqual(producer.get_frame.call_count,2)
                self.assertEqual(producer.get_frame.return_value.get_image.call_count,2)

    def test_trailer_contract(self):
        phases=(1,2,3,4,5)
        raw=memory.pack_profile(3,phases,20)
        self.assertEqual(memory.unpack_profile(raw,3,20),phases)
        for data,serial,decode in ((raw,2,20),(raw,3,14),(raw[:-1],3,20)):
            with self.assertRaises(StudioError):
                memory.unpack_profile(data,serial,decode)
        with self.assertRaises(StudioError):
            memory.pack_profile(3,(1,2,3,4,-5),20)
        self.assertEqual(memory.HEADER.size,40)

    def test_channel_payload_and_trailer(self):
        channel=memory.Channel.__new__(memory.Channel)
        channel.size=12
        channel.profile_enabled=True
        channel.profile_offset=memory.HEADER.size+memory.MAX_UPDATE
        channel.memory=SimpleNamespace(buf=bytearray(channel.profile_offset+memory.PROFILE.size))
        channel.write(memory.RESULT,2,4,b"x"*12,20,profile=(1,2,3,4,5))
        self.assertEqual(channel.header(),(memory.RESULT,2,4,12,20))
        self.assertEqual(channel.pixels(),b"x"*12)
        self.assertEqual(channel.profile(2,20),(1,2,3,4,5))
        with self.assertRaises(StudioError):
            channel.profile(3,20)

    def test_layer_grouping_and_limit(self):
        layout={"segments":[{"start":0,"duration":10},{"start":4,"duration":3}]}
        collector=mp.MLTProfile(limit=4)
        for pos,preview in ((0,False),(1,False),(4,False),(4,True),(5,False)):
            collector.record(layout,pos,(0,1000000,2000000,3000000,4000000),12000000,preview)
        report=collector.report()
        self.assertEqual((report["samples"],report["dropped"]),(4,1))
        self.assertEqual([(g["kind"],g["active_visual_clips"]) for g in report["groups"]],
                         [("preview",2),("sample",1),("sample",2)])
        group=report["groups"][1]
        self.assertEqual(group["get_image"],{"samples":2,"median_ms":3.0,"p95_ms":3.0,"max_ms":3.0})
        self.assertEqual(group["other"]["median_ms"],2.0)
        self.assertEqual(group["mlt_total"]["median_ms"],12.0)

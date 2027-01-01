"""Tests ciblés de RGB 4 : hystérésis, cadence et slot spéculatif unique."""
import unittest
from ai_studio.studio.rgb_adaptive import AdaptivePrefetch
from ai_studio.studio.project_player import Mailbox


class AdaptiveTest(unittest.TestCase):
    def test_slow_stops_three_fast_resume(self):
        p=AdaptivePrefetch()
        self.assertEqual(p.observe(0,(10000,500),30,1),(True,False,False))
        p.scheduled(1)
        self.assertEqual(p.observe(1,(31000,500),30,1),(False,False,False))
        self.assertTrue(p.suspended)
        for pos in (2,3):
            self.assertEqual(p.observe(pos,(10000,500),30,1),(False,False,False))
        # Une mesure entre les seuils casse la série de reprise.
        self.assertEqual(p.observe(4,(20000,0),30,1),(False,False,False))
        for pos in (5,6):
            self.assertFalse(p.observe(pos,(10000,500),30,1)[0])
        self.assertEqual(p.observe(7,(10000,500),30,1),(True,False,True))

    def test_obsolete_missing_timing_and_reset(self):
        p=AdaptivePrefetch()
        p.scheduled(4)
        self.assertEqual(p.observe(5,(1000,100),30,1),(False,True,False))
        self.assertIsNone(p.expected)
        p.reset()
        self.assertFalse(p.suspended)
        self.assertEqual(p.observe(0,None,30,1),(False,False,False))

    def test_budget_scales_with_rate(self):
        for fps,expected in ((24,True),(30,True),(60,False)):
            p=AdaptivePrefetch()
            self.assertEqual(p.observe(0,(16000,500),fps,1)[0],expected)
        p=AdaptivePrefetch()
        self.assertTrue(p.observe(0,(23000,0),30000,1001)[0])
        self.assertFalse(p.observe(1,(24000,0),30000,1001)[0])

    def test_adjusted_profile_keeps_three_layers_and_suppresses_six(self):
        old=AdaptivePrefetch()
        tuned=AdaptivePrefetch("4.1")
        # Pic de 24 ms puis composition normale à ~20 ms.
        self.assertFalse(old.observe(0,(24000,500),30,1)[0])
        self.assertTrue(tuned.observe(0,(24000,500),30,1)[0])
        for pos in range(1,4):
            self.assertFalse(old.observe(pos,(19500,600),30,1)[0])
            self.assertTrue(tuned.observe(pos,(19500,600),30,1)[0])
        # Six couches : 31-33 ms de décodage, toujours suspendues.
        self.assertEqual(tuned.observe(4,(31500,500),30,1),(False,False,False))
        for pos in (5,6):
            self.assertFalse(tuned.observe(pos,(32000,500),30,1)[0])
        for pos in (7,8):
            self.assertFalse(tuned.observe(pos,(24000,500),30,1)[0])
        self.assertEqual(tuned.observe(9,(24000,500),30,1),(True,False,True))

    def test_adjusted_profile_retains_stale_and_reset_controls(self):
        p=AdaptivePrefetch("4.1")
        p.scheduled(2)
        self.assertEqual(p.observe(3,(10000,500),30,1),(False,True,False))
        p.reset()
        self.assertTrue(p.observe(0,(27000,500),30,1)[0])
        self.assertFalse(p.observe(1,(28500,0),30,1)[0])
        # Cadence plus élevée : ne pas appliquer un seuil fixe en ms.
        p.reset()
        self.assertFalse(p.observe(0,(15000,0),60,1)[0])
        with self.assertRaises(KeyError):
            AdaptivePrefetch("unknown")

    def test_mailbox_no_new_speculation_after_slow_frame(self):
        box=Mailbox(memory=True)
        box.ready({"width":2,"height":2,"total":20,"fps_num":30,"fps_den":1})
        policy=AdaptivePrefetch()
        def deliver(pos,timing):
            request,mode=box.request_sample(pos,anticipate=True)
            self.assertEqual(box.take(),request)
            box.deliver(request,b"x"*12,timing)
            return mode
        for pos,timing in [(0,(31000,500)),(1,(10000,500)),(2,(10000,500)),(3,(10000,500))]:
            self.assertEqual(deliver(pos,timing),"miss")
            allowed,_,_=policy.observe(pos,timing,30,1)
            if allowed:
                self.assertEqual(pos,3)
                self.assertTrue(box.anticipate_next(box.view()[3]))
                policy.scheduled(pos+1)
            else:
                self.assertIsNone(box.take())
                self.assertIsNone(box.prefetch_request)
        future=box.take()
        box.deliver(future,b"y"*12,(10000,500))
        request,mode=box.request_sample(4,anticipate=True)
        self.assertEqual((request,mode),(future,"ready"))
        self.assertEqual(box.view()[3],(*future,b"y"*12))


if __name__=="__main__":
    unittest.main()

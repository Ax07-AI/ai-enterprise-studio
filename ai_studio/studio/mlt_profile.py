"""Opt-in qualification of MLT call phases; no claim of isolated native decode."""
import math
import time
from threading import Lock
from .models import require

PHASES=("prepare_transforms","seek","get_frame","get_image","rgb_bytes")


def read_profiled_rgb(graph,producer,pos,prep_ns,frame_error,size_error):
    start=time.monotonic_ns()
    producer.seek(pos)
    seek=time.monotonic_ns()
    frame=producer.get_frame()
    require(frame is not None and frame.is_valid(),frame_error)
    acquired=time.monotonic_ns()
    w,h=graph.layout["width"],graph.layout["height"]
    image=frame.get_image(graph.mlt.mlt_image_rgb,w,h)
    extracted=time.monotonic_ns()
    raw=bytes(image)
    require(len(raw)==w*h*3,size_error)
    copied=time.monotonic_ns()
    graph.last_profile=(prep_ns,seek-start,acquired-seek,extracted-acquired,copied-extracted)
    return raw


def validate_phases(phases,decode_ns):
    require(isinstance(phases,(tuple,list)) and len(phases)==len(PHASES)
            and all(type(v) is int and v>=0 for v in phases)
            and sum(phases)<=decode_ns,"Profil MLT divergent")
    return tuple(phases)


def stats(values):
    values=sorted(values)
    count=len(values)
    middle=(values[(count-1)//2]+values[count//2])/2
    return {"samples":count,"median_ms":round(middle/1e6,3),
            "p95_ms":round(values[math.ceil(count*.95)-1]/1e6,3),
            "max_ms":round(values[-1]/1e6,3)}


class MLTProfile:
    """Bounded, process-local qualification collector, separate from HTTP timings."""
    def __init__(self,limit=20000):
        self.limit=limit
        self.lock=Lock()
        self.groups={}
        self.samples=0
        self.dropped=0
        self.proxy_sizes=set()

    def register_proxy_sizes(self,sizes):
        with self.lock:
            self.proxy_sizes.update(tuple(size) for size in sizes)

    def record(self,layout,pos,phases,decode_ns,preview=False):
        phases=validate_phases(phases,decode_ns)
        layers=sum(c["start"]<=pos<c["start"]+c["duration"] for c in layout["segments"])
        row=(*phases,decode_ns-sum(phases),decode_ns)
        with self.lock:
            if self.samples>=self.limit:
                self.dropped+=1
                return
            self.groups.setdefault(("preview" if preview else "sample",layers),[]).append(row)
            self.samples+=1

    def report(self):
        with self.lock:
            groups={key:rows[:] for key,rows in self.groups.items()}
            samples,dropped=self.samples,self.dropped
            sizes=sorted(self.proxy_sizes)
        return {**({"video_proxy_sizes":[{"width":w,"height":h} for w,h in sizes]} if sizes else {}),"scope":"MLT Python call phases; decoded IPC results, including speculative or discarded frames; get_image may include lazy decode/composition/conversion",
                "samples":samples,"dropped":dropped,"groups":[
                    {"kind":kind,"active_visual_clips":layers,
                     **{name:stats([row[i] for row in rows]) for i,name in enumerate((*PHASES,"other","mlt_total"))}}
                    for (kind,layers),rows in sorted(groups.items())]}

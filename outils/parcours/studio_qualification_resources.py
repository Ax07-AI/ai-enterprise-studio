"""Mesures diagnostiques Windows, sans dépendance ni données utilisateur."""
import ctypes as C
from ctypes import wintypes as W
import json
import os
from threading import Event, Thread
import time

INTERVAL=2.0
LIMIT=1800


class ProcessEntry(C.Structure):
    _fields_=[("size",W.DWORD),("usage",W.DWORD),("pid",W.DWORD),
              ("heap",C.c_size_t),("module",W.DWORD),("threads",W.DWORD),
              ("parent",W.DWORD),("priority",W.LONG),("flags",W.DWORD),
              ("name",W.WCHAR*260)]


class Memory(C.Structure):
    _fields_=[("size",W.DWORD),("faults",W.DWORD)]+[(k,C.c_size_t) for k in
        ("peak_ws","ws","peak_paged","paged","peak_nonpaged","nonpaged",
         "pagefile","peak_pagefile","private")]


def _signature(dll,name,args,result):
    f=getattr(dll,name)
    f.argtypes=args
    f.restype=result
    return f


def descendants(parents,root):
    result={root}
    while True:
        added={pid for pid,parent in parents.items() if parent in result}-result
        if not added:
            return result
        result.update(added)


def _windows_snapshot(root):
    k=C.WinDLL("kernel32",use_last_error=True)
    p=C.WinDLL("psapi",use_last_error=True)
    snapshot=_signature(k,"CreateToolhelp32Snapshot",[W.DWORD,W.DWORD],W.HANDLE)
    first=_signature(k,"Process32FirstW",[W.HANDLE,C.POINTER(ProcessEntry)],W.BOOL)
    next_=_signature(k,"Process32NextW",[W.HANDLE,C.POINTER(ProcessEntry)],W.BOOL)
    close=_signature(k,"CloseHandle",[W.HANDLE],W.BOOL)
    open_=_signature(k,"OpenProcess",[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
    times=_signature(k,"GetProcessTimes",[W.HANDLE]+[C.POINTER(W.FILETIME)]*4,W.BOOL)
    memory=_signature(p,"GetProcessMemoryInfo",[W.HANDLE,C.POINTER(Memory),W.DWORD],W.BOOL)
    handle=snapshot(2,0)
    if handle==C.c_void_p(-1).value or not handle:
        raise OSError("Snapshot processus indisponible")
    parents={}
    entry=ProcessEntry()
    entry.size=C.sizeof(entry)
    try:
        if not first(handle,C.byref(entry)):
            raise OSError("Liste processus indisponible")
        while True:
            parents[entry.pid]=entry.parent
            if not next_(handle,C.byref(entry)):
                break
    finally:
        close(handle)
    result={}
    missing=0
    def ticks(ft):
        return (ft.dwHighDateTime<<32)|ft.dwLowDateTime
    for pid in descendants(parents,root):
        # Droits de lecture uniquement. Un processus peut disparaître entre
        # snapshot et interrogation ; aucun accès forcé ni relance.
        h=open_(0x1000|0x0010,False,pid)
        if not h:
            missing+=1
            continue
        try:
            created,exited,kernel,user=[W.FILETIME() for _ in range(4)]
            m=Memory()
            m.size=C.sizeof(m)
            if not times(h,*[C.byref(v) for v in (created,exited,kernel,user)]) or not memory(h,C.byref(m),m.size):
                missing+=1
                continue
            result[(pid,ticks(created))]=((ticks(kernel)+ticks(user))/10_000_000,m.ws,m.private)
        finally:
            close(h)
    return result,missing


def interval(previous,current,elapsed,cores):
    if elapsed<=0 or not current:
        return None
    shared=previous.keys()&current.keys()
    cpu=sum(max(0,current[k][0]-previous[k][0]) for k in shared)/elapsed*100
    return {"cpu_machine_pct":cpu/max(1,cores),"working_set_mib":sum(v[1] for v in current.values())/2**20,
            "private_mib":sum(v[2] for v in current.values())/2**20,
            "processes":len(current),"cpu_processes":len(shared)}


def summarize(rows):
    if not rows:
        return {"samples":0}
    result={"samples":len(rows)}
    for key in ("cpu_machine_pct","working_set_mib","private_mib","processes","cpu_processes"):
        values=sorted(r[key] for r in rows)
        result[key]={"mean":round(sum(values)/len(values),2),"max":round(values[-1],2)}
    return result


class ResourceMonitor:
    def __init__(self,frames,snapshot=_windows_snapshot):
        self.frames=frames
        self.snapshot=snapshot
        self.stop=Event()
        self.rows=[]
        self.active=[]
        self.errors=0
        self.missing=0
        self.thread=Thread(target=self._run,name="qualification-resource-sampler",daemon=True)

    def start(self):
        self.thread.start()

    def _run(self):
        prev=None
        while not self.stop.is_set() and len(self.rows)<LIMIT:
            try:
                now=time.monotonic()
                current,missing=self.snapshot(os.getpid())
                count=self.frames()
                self.missing+=missing
                if prev is not None:
                    old_at,old,old_count=prev
                    row=interval(old,current,now-old_at,os.cpu_count() or 1)
                    if row is not None:
                        self.rows.append(row)
                        if count-old_count>=10:
                            self.active.append(row)
                prev=(now,current,count)
            except Exception:
                self.errors+=1
                prev=None
            self.stop.wait(INTERVAL)

    def finish(self):
        self.stop.set()
        self.thread.join(5)
        return json.dumps({"scope":"sampled Python process tree; CPU delta over surviving processes; summed working set/private bytes",
                           "interval_seconds":INTERVAL,"logical_cpus":os.cpu_count(),
                           "errors":self.errors,"unreadable_process_samples":self.missing,
                           "sampler_stopped":not self.thread.is_alive(),
                           "session":summarize(self.rows),"active_prefetch":summarize(self.active)},ensure_ascii=True)

import sys
import os
import winreg
import msvcrt
import subprocess
from contextlib import contextmanager
import engine as e
import time
from pathlib import Path
from datetime import datetime

@contextmanager
def lock(name):
    e.ROOT.mkdir(exist_ok=True,parents=True)
    with open(e.ROOT/name,"a+b") as f:
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            yield False
            return
        yield True

def command():
    if getattr(sys,"frozen",False):
        return [sys.executable,"--monitor"]
    return [str(Path(sys.executable).with_name("pythonw.exe")),str(Path(__file__).with_name("app.py")),"--monitor"]

def start(mode="--monitor"):
    subprocess.Popen(command()[:-1]+[mode],creationflags=subprocess.CREATE_NO_WINDOW,
                     env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT="1"))

def startup(enabled):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
        if enabled:
            winreg.SetValueEx(key,"ChannelScopeMonitor",0,winreg.REG_SZ,subprocess.list2cmdline(command()))
        else:
            try:
                winreg.DeleteValue(key,"ChannelScopeMonitor")
            except FileNotFoundError:
                pass

def checkpoint_due():
    deadline=e.get("next_checkpoint",0)
    return bool(deadline and time.time()>=deadline and time.time()>=e.get("review_retry",0))

def tick(manual=False):
    with lock("sync.lock") as acquired:
        if not acquired or not e.get("auth"):
            return
        cfg=e.prefs()
        elapsed=time.time()-e.get("attempt",0)
        due=e.due(datetime.now(),cfg,e.get("done"))
        if manual or checkpoint_due() or elapsed>=cfg["interval"]*60 or (due and elapsed>=300):
            before=e.get("done")
            event=e.get("review_event",0)
            e.sync(manual)
            if e.get("error") and checkpoint_due():
                e.put(review_retry=int(time.time())+120)
            if e.get("review_event",0)>event and cfg.get("notify",True):
                start("--review-alert")
            elif e.get("done")!=before and cfg.get("notify",True):
                start("--alert")

def run():
    with lock("worker.lock") as acquired:
        if not acquired:
            return
        while e.prefs()["background"] and e.get("auth"):
            e.put(heartbeat=time.time())
            tick()
            time.sleep(20)
        e.put(heartbeat=0)

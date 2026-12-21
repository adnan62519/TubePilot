"""Per-user setup wizard. No elevation, credential access or network downloads."""
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

SOURCE=Path(__file__).with_name("Tube Pilot.exe")
DEST=Path(os.environ["LOCALAPPDATA"])/"Programs"/"Tube Pilot"
def install(source,folder):
    folder.mkdir(parents=True,exist_ok=True)
    final=folder/"Tube Pilot.exe"
    with tempfile.TemporaryDirectory(dir=folder) as stage:
        staged=Path(stage)/source.name
        shutil.copy2(source,staged)
        if staged.stat().st_size!=source.stat().st_size:
            raise IOError("Incomplete copy")
        staged.replace(final)
    return final

def shortcuts(app,desktop):
    ps=Path(os.environ["SystemRoot"])/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    script="""
$ErrorActionPreference='Stop'
$shell=New-Object -ComObject WScript.Shell
$dirs=@([Environment]::GetFolderPath('Programs'))
if ($env:TP_DESKTOP -eq '1') {$dirs+=[Environment]::GetFolderPath('DesktopDirectory')}
foreach($dir in $dirs){
    $lnk=$shell.CreateShortcut((Join-Path $dir 'Tube Pilot.lnk'))
    $lnk.TargetPath=$env:TP_PATH
    $lnk.Arguments=''
    $lnk.WorkingDirectory=Split-Path -Parent $env:TP_PATH
    $lnk.IconLocation=$env:TP_PATH+',0'
    $lnk.Save()
}
"""
    subprocess.run([str(ps),"-NonInteractive","-NoProfile","-Command",script],
                   env=dict(os.environ,TP_PATH=str(app),TP_DESKTOP=str(int(desktop))),
                   capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=30)

def wizard():
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    root=tk.Tk()
    root.title("Tube Pilot 2   /   Setup")
    root.iconbitmap(str(Path(__file__).with_name("logo.ico")))
    root.config(bg="white",padx=30,pady=24)
    root.resizable(False,False)
    def text(value,size=11):
        label=tk.Label(root,text=value,font=("Segoe UI",size),bg="white",fg="#161616",
                       anchor="w",justify="left",wraplength="330p")
        label.pack(fill="x",pady=5)
        return label
    text("Install Tube Pilot 2",20)
    text("First-day video reviews  /  Private desktop dashboard",10)
    text("Close Tube Pilot first. If an older monitor is active, disable it in Settings before upgrading. Enable it again in the new app.")
    text("Only this Windows user. Existing reports are kept.",10)
    text(str(DEST),9)
    desktop=tk.BooleanVar(value=True)
    tk.Checkbutton(root,text="Create desktop shortcut",variable=desktop,bg="white",font=("Segoe UI",10)).pack(anchor="w",pady=8)
    status=text("",10)
    def run():
        try:
            path=install(SOURCE,DEST)
        except OSError:
            messagebox.showerror("Setup","Close the existing copy and check disk space and folder permissions.")
            return
        try:
            shortcuts(path,desktop.get())
            status.config(text="Installed. Find Tube Pilot in the Start menu.")
        except Exception:
            status.config(text="Installed without all shortcuts. Open "+str(path))
        def launch():
            subprocess.Popen([str(path)],env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT="1"))
            root.destroy()
        action.config(text="Open Tube Pilot",command=launch)
    action=tk.Button(root,text="Install",command=run,bg="#161616",fg="white",cursor="hand2",
                     font=("Segoe UI",11,"bold"),bd=0,pady=10)
    action.pack(fill="x",pady=8)
    root.mainloop()

if __name__=="__main__":
    if "--smoke" in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            app=install(SOURCE,Path(tmp))
            assert app.read_bytes()==SOURCE.read_bytes()
            sys.exit(subprocess.run([str(app),"--smoke"],timeout=60,
                 env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT="1")).returncode)
    else:
        wizard()

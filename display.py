"""Device-pixel layout and Windows shell artwork."""
import ctypes as ct
from ctypes import wintypes as wt
from pathlib import Path
from PIL import Image, ImageDraw, ImageTk

user = ct.windll.user32
scale = 1.0
root = Path(__file__).parent

def enable():
    # Also cover running from source, where the EXE manifest is absent.
    try:
        user.SetProcessDpiAwarenessContext(ct.c_void_p(-4))
    except AttributeError:
        ct.windll.shcore.SetProcessDpiAwareness(2)
    ct.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TubePilot.Desktop")

def px(value):
    return round(scale * value)

def dpi(window):
    return user.GetDpiForWindow(window.winfo_id()) or 96

def setup(window, resolution):
    global scale
    scale = resolution / 96
    window.tk.call("tk", "scaling", resolution/72)
    window.resolution = resolution
    window.mark = ImageTk.PhotoImage(symbol(px(42)), master=window)
    window.iconbitmap(default=str(root/"logo.ico"))
    window.update_idletasks()
    install_icons(window)

def install_icons(window):
    user.GetAncestor.argtypes=[wt.HWND,wt.UINT]
    user.GetAncestor.restype=wt.HWND
    handle=user.GetAncestor(window.winfo_id(),2)
    user.LoadImageW.argtypes=[wt.HINSTANCE,wt.LPCWSTR,wt.UINT,ct.c_int,ct.c_int,wt.UINT]
    user.LoadImageW.restype=wt.HANDLE
    user.SendMessageW.argtypes=[wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM]
    user.SendMessageW.restype=ct.c_ssize_t
    icons=[]
    for kind,metric in ((0,49),(1,11)):
        size=user.GetSystemMetricsForDpi(metric,window.resolution)
        icon=user.LoadImageW(None,str(root/"logo.ico"),1,size,size,0x10)
        if not icon:
            raise ct.WinError()
        user.SendMessageW(handle,0x80,kind,icon)
        icons.append(icon)
    for previous in getattr(window,"icons",[]):
        user.DestroyIcon(wt.HANDLE(previous))
    window.icons=icons

def symbol(size):
    # Draw each size separately. Open the counter and simplify the trails
    # at taskbar sizes so the play symbol and plane stay distinct.
    n=8 if size<=64 else 4
    side=size*n
    im=Image.new("RGBA",(side,side))
    pen=ImageDraw.Draw(im)
    def q(v):
        return round(side*v/100)
    def points(coords):
        return [(q(x),q(y)) for x,y in coords]
    pen.rounded_rectangle((0,0,side-1,side-1),q(23),fill="black",
                          outline="white",width=max(n if size>=20 else n//2,q(2.6)))
    small=size<=32
    plane=[(10,42),(87,13),(59,88),(43,58)] if small else [(12,43),(86,15),(59,87),(44,58)]
    pen.polygon(points(plane),fill="white")
    triangle=[(46,31),(46,56),(68,43.5)] if small else [(46,33),(46,55),(65,44)]
    pen.polygon(points(triangle),fill="black")
    trails=[[(19,74),(32,61)]] if size<24 else [[(15,67),(26,56)],[(26,78),(37,67)]]
    for trail in trails:
        pen.line(points(trail),fill="white",width=q(6 if small else 5))
    return im.resize((size,size),Image.Resampling.LANCZOS)

def build_icons():
    sizes=[16,20,24,28,30,32,36,40,44,48,56,60,64,72,80,96,128,256]
    frames=[symbol(s) for s in sizes]
    frames[-1].save(root/"logo.ico",format="ICO",sizes=[x.size for x in frames],
                    append_images=frames[:-1])
    symbol(256).save(root/"mark.png")

if __name__=="__main__":
    build_icons()

import ctypes as c, tempfile,unittest
from ctypes import wintypes as wt
from PIL import Image
import app,display,engine as e

class IconInfo(c.Structure):
    _fields_=[("icon",wt.BOOL),("x",wt.DWORD),("y",wt.DWORD),("mask",wt.HBITMAP),("color",wt.HBITMAP)]

def icon_width(icon):
    data=IconInfo()
    assert display.user.GetIconInfo(wt.HICON(icon),c.byref(data))
    try:
        buff=(c.c_long*12)()
        assert c.windll.gdi32.GetObjectW(wt.HBITMAP(data.color),c.sizeof(buff),buff)
        return buff[1]
    finally:
        for obj in (data.color,data.mask):
            c.windll.gdi32.DeleteObject(wt.HBITMAP(obj))

class DisplayTest(unittest.TestCase):
    def test_sizes(self):
        with tempfile.TemporaryDirectory() as folder:
            original=e.ROOT
            e.ROOT=e.Path(folder)
            self.addCleanup(setattr,e,'ROOT',original)
            win=app.App()
            try:
                win.update()
                hwnd=display.user.GetAncestor(win.winfo_id(),2)
                with Image.open(display.root/'logo.ico') as source:
                    sizes=source.ico.sizes()
                for resolution in (96,120,144,168,192,240):
                    display.setup(win,resolution)
                    self.assertEqual(win.mark.width(),round(42*resolution/96))
                    for kind,base in enumerate((16,32)):
                        size=round(base*resolution/96)
                        self.assertIn((size,size),sizes)
                        loaded=display.user.SendMessageW(hwnd,0x7f,kind,0)
                        self.assertEqual(icon_width(loaded),size)
            finally:
                win.destroy()

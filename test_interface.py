"""Offline desktop interaction checks with a disposable local profile."""
import tempfile
import time
import unittest
from unittest.mock import patch
import tkinter as tk
from tkinter import ttk
import app
import engine as e
from widgets import Action

def descendants(w):
    for child in w.winfo_children():
        yield child
        yield from descendants(child)

class InterfaceTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(setattr,e,"ROOT",e.ROOT)
        e.ROOT=e.Path(tmp.name)
        self.win=app.App()
        self.addCleanup(self.win.destroy)
        self.errors=[]
        self.win.report_callback_exception=lambda *exc:self.errors.append(str(exc[1]))
        self.win.update()

    def click(self,title):
        widget=next(w for w in descendants(self.win) if isinstance(w,Action) and w.text==title)
        for event in ("<Button-1>","<ButtonRelease-1>"):
            widget.event_generate(event,x=6,y=6)
        self.win.update()

    def test_interactions(self):
        a=self.win
        self.click("7d")
        self.assertEqual(a.range,7)
        self.click("14d")
        self.assertEqual(a.range,14)
        item=next(w for w in descendants(a.body) if isinstance(w,tk.Label) and w["text"]=="Watch hours")
        item.event_generate("<Button-1>")
        a.update()
        self.assertEqual(a.metric,1)
        self.click("View all")
        self.assertEqual(a.page,2)
        tree=next(w for w in descendants(a.body) if isinstance(w,ttk.Treeview))
        self.assertEqual(len(tree.get_children()),4)
        tree.selection_set("1")
        a.update()
        self.click("AI coach")
        a.question.insert(0,"Draft")
        self.click("Dark")
        self.assertEqual(a.question.get(),"Draft")
        self.click("Settings")
        a.edits["threshold"].set("50")
        self.click("Light")
        self.assertEqual(a.edits["threshold"].get(),"50")
        self.click("Overview")
        self.click("Read brief")
        self.assertEqual(a.page,1)
        self.assertFalse(self.errors,self.errors)

    def test_connected_and_empty(self):
        a=self.win
        e.put(channel=dict(name="Offline test",uploads=7,subs=None,views=1400))
        a.render(0)
        a.update()
        self.click("View activity")
        self.assertEqual(a.page,3)
        data=e.sample()
        data["days"]=data["days"][-1:]
        data["videos"]=[]
        e.put(data=data)
        for page in range(6):
            a.render(page)
            a.update()
        self.assertFalse(self.errors,self.errors)

    def test_disconnect(self):
        a=self.win
        e.put(auth="fixture",channel=dict(name="Offline test",uploads=7,subs=None,views=1400),attempt=int(time.time()))
        backup=e.ROOT/"daily-backup.tpb"
        backup.write_bytes(b"fixture")
        a.render(5)
        a.update()
        with patch.object(app.messagebox,"askyesno",return_value=True),patch.object(app.messagebox,"showwarning") as warning,\
             patch.object(app.monitor,"startup") as startup,patch.object(e,"revoke",return_value=False):
            self.click("Disconnect & erase")
            limit=time.time()+10
            while a.busy and time.time()<limit:
                a.update()
                time.sleep(.02)
        startup.assert_called_once_with(False)
        warning.assert_called_once()
        self.assertIsNone(e.get("auth"))
        self.assertIsNone(a.channel)
        self.assertFalse(backup.exists())
        self.assertEqual(a.page,0)
        self.assertFalse(self.errors,self.errors)

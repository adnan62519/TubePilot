import tempfile
import unittest
from unittest.mock import patch
import engine as e
import monitor

class AgentTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old=e.ROOT
        self.addCleanup(setattr,e,"ROOT",old)
        e.ROOT=e.Path(tmp.name)

    def test_dpapi(self):
        encrypted=e.protect(b"private")
        self.assertNotEqual(encrypted,b"private")
        self.assertEqual(e.protect(encrypted,True),b"private")

    def test_ranges(self):
        sample=e.sample()
        a,b=e.windows(sample)
        self.assertEqual(len(b),7)
        self.assertEqual(e.totals(a)[0],21330)
        self.assertIn("Avg. duration -31.7%"," ".join(e.brief(sample,e.DEFAULT)))
        del sample["days"][-3]
        self.assertIn("Comparison pending"," ".join(e.brief(sample,e.DEFAULT)))

    def test_no_rows(self):
        self.assertEqual(e.windows({"days":[]}),([],[]))
        self.assertIn("No daily",e.brief({"days":[]},e.DEFAULT)[0])

    def test_due(self):
        now=e.datetime(2026,4,4,9)
        self.assertTrue(e.due(now,e.DEFAULT,None))
        self.assertFalse(e.due(now,e.DEFAULT,"2026-04-04"))
        self.assertFalse(e.due(now.replace(hour=8),e.DEFAULT,None))

    def test_monitor(self):
        ch=dict(id="a",name="Test",views=232,subs=None,uploads=1)
        e.put(auth="fixture",channel=ch,settings={"hour":0})
        data=e.sample()
        data["fetched"]=e.time.time()
        with patch.object(e,"credentials"),patch.object(e,"read_channel",return_value=ch),patch.object(e,"analytics",return_value=data) as query,patch.object(monitor,"start") as launch:
            monitor.tick()
            monitor.tick()
            self.assertEqual(e.get("error"),"")
            self.assertEqual(query.call_count,1)
            monitor.tick(True)
            launch.assert_called_once_with("--alert")
            with e.database() as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM reports").fetchone()[0],1)
        with patch.object(e,"credentials",side_effect=RuntimeError("secret")):
            e.sync(True)
        self.assertNotIn("secret",e.get("error"))
        self.assertEqual(e.get("data"),data)

    def test_youtube(self):
        def fake(token,endpoint,**p):
            if endpoint=="videos":
                return dict(items=[dict(id="abc",snippet=dict(title="Demo"))])
            fields=[p["dimensions"]]+p["metrics"].split(",")
            first="abc" if fields[0]=="video" else "2026-02-25"
            return dict(columnHeaders=[dict(name=x) for x in fields],rows=[[first]+[3]*(len(fields)-1)])
        with patch.object(e,"api",fake):
            self.assertEqual(e.analytics(None)["videos"][0]["title"],"Demo")

    def test_lock(self):
        with monitor.lock("test") as one,monitor.lock("test") as two:
            self.assertTrue(one)
            self.assertFalse(two)

if __name__=="__main__":
    unittest.main()

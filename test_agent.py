import sqlite3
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

class SecurityTest(unittest.TestCase):
    setUp=AgentTest.setUp

    def raw(self):
        return (e.ROOT/"channel.db").read_bytes()

    def test_encrypted_at_rest(self):
        e.put(channel=dict(name="PlainMarker"))
        e.save_report("2026-01-01","PlainMarker body")
        self.assertNotIn(b"PlainMarker",self.raw())
        self.assertEqual(e.get("channel")["name"],"PlainMarker")
        self.assertEqual(e.reports(),{"2026-01-01":"PlainMarker body"})

    def test_upgrade(self):
        db=sqlite3.connect(e.ROOT/"channel.db")
        db.executescript("""CREATE TABLE kv(k TEXT PRIMARY KEY,v BLOB);
            CREATE TABLE history(t INTEGER PRIMARY KEY,views INTEGER,subs INTEGER);
            CREATE TABLE reports(day TEXT PRIMARY KEY,body TEXT);
            INSERT INTO kv VALUES('channel','{"name": "PlainMarker"}');
            INSERT INTO history VALUES(5,10,NULL);
            INSERT INTO reports VALUES('2026-01-01','PlainMarker body');""")
        db.close()
        self.assertEqual(e.get("channel"),{"name":"PlainMarker"})
        self.assertEqual(e.reports(),{"2026-01-01":"PlainMarker body"})
        with e.database() as db:
            self.assertEqual(db.execute("SELECT * FROM history").fetchall(),[(5,10,None)])
        self.assertNotIn(b"PlainMarker",self.raw())

    def test_tampering(self):
        self.addCleanup(e.unreadable.clear)
        e.put(a=1,b=2)
        with e.database() as db:
            db.execute("UPDATE kv SET v=(SELECT v FROM kv WHERE k='a') WHERE k='b'")
            db.execute("UPDATE kv SET v='1' WHERE k='a'")
        self.assertIsNone(e.get("a"))
        self.assertIsNone(e.get("b"))
        self.assertEqual(e.unreadable,{"a","b"})

    def test_settings(self):
        e.put(settings=dict(interval=0,hour=99,threshold="x",language="?",model="gpt-oss:120b-cloud"))
        self.assertEqual(e.prefs(),e.DEFAULT)
        self.assertTrue(e.local_model("hf.co/user/model:Q4_K_M"))
        for bad in ("","a b","../x","qwen3:cloud"):
            self.assertFalse(e.local_model(bad),bad)

    def test_client_file(self):
        path=e.ROOT/"client.json"
        for body in ("[]","{}",'{"web":{}}','{"installed":{"client_id":"x.example.com","client_secret":"s"}}'," "*70000):
            path.write_text(body)
            with self.assertRaises(e.Notice):
                e.client_config(path)
        path.write_text('{"installed":{"client_id":"1.apps.googleusercontent.com","client_secret":"s"}}')
        self.assertEqual(e.client_config(path)["client_secret"],"s")

    def test_session(self):
        with patch.dict("os.environ",{"REQUESTS_CA_BUNDLE":"evil.pem"}),e.session() as s:
            self.assertIs(s.merge_environment_settings("https://www.googleapis.com",{},None,None,None)["verify"],True)

    def test_erase(self):
        auth=e.protect(b'{"refresh_token":"token-1"}').hex()
        for status,error,expected in ((200,"",True),(400,"invalid_token",True),(503,"",False)):
            e.put(auth=auth)
            with patch("requests.Session.post") as post:
                post.return_value.status_code=status
                post.return_value.json.return_value={"error":error}
                self.assertEqual(e.erase(),expected)
                self.assertEqual(post.call_args.kwargs["data"],{"token":"token-1"})
            self.assertIsNone(e.get("auth"))

    def test_remote_model(self):
        with patch("requests.Session.post") as post:
            post.return_value.status_code=200
            post.return_value.json.return_value={"remote_host":"https://ollama.com"}
            with self.assertRaises(e.Notice):
                e.ask("alias","English","Demo","private","question")
            self.assertEqual(post.call_count,1)
            self.assertNotIn("private",str(post.call_args))

if __name__=="__main__":
    unittest.main()

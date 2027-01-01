import tempfile
import time
import unittest
import json
from types import SimpleNamespace
from unittest.mock import patch
import firstday as fd
import engine as e
import monitor
import backups

class ReviewTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(setattr,e,"ROOT",e.ROOT)
        e.ROOT=e.Path(tmp.name)
        self.now=int(time.time())
        self.pub=self.now-fd.DAY
        self.channel=dict(id="mine",name="Sample",views=8800,subs=45,uploads=1,uploads_id="list")
        self.video=dict(id="one",snippet=dict(channelId="mine",title="Example",
            publishedAt=e.datetime.fromtimestamp(self.pub,e.ZoneInfo("UTC")).isoformat()),
            statistics=dict(viewCount="1000",likeCount="72"),contentDetails=dict(duration="PT7M"),
            status=dict(privacyStatus="public"))
        self.items={}

    def capture(self,age):
        return fd.record(self.items,self.video,self.pub+age,"mine")

    def test_exact_checkpoint_immutable(self):
        for age in [3600,21600,86399]:
            self.assertFalse(self.capture(age))
        self.assertEqual(fd.next_check(self.items,self.now-1),self.now)
        self.assertTrue(self.capture(86400))
        self.video["statistics"]["viewCount"]="2400"
        self.assertFalse(self.capture(90000))
        self.assertEqual(self.items["one"]["samples"]["24"]["views"],1000)
        self.assertIn("N/A",fd.report(self.items["one"],e.DEFAULT))

    def test_offline_missed(self):
        self.capture(10)
        self.capture(29*3600)
        self.assertEqual(fd.label(self.items["one"]),"Late")
        self.assertNotIn("6",self.items["one"]["samples"])
        self.assertNotIn("median",fd.report(self.items["one"],e.DEFAULT))

    def test_old_upload_not_backfilled(self):
        self.capture(86400+901)
        self.assertFalse(self.items)

    def test_visibility(self):
        for privacy in ["unlisted","private"]:
            self.video["status"]["privacyStatus"]=privacy
            self.capture(300)
        self.video["status"]["privacyStatus"]="public"
        self.video["snippet"]["liveBroadcastContent"]="upcoming"
        self.capture(120)
        self.assertFalse(self.items)

    def test_baseline_and_language(self):
        row=fd.demo()["3"]
        self.assertEqual(row["base"]["views"],1600)
        self.assertIn("-36.9%",fd.report(row,e.DEFAULT))
        self.assertIn("Check impressions",fd.report(row,dict(e.DEFAULT,language="English")))
        self.assertIn("CTR",fd.report(row,e.DEFAULT))

    def test_limited_history(self):
        self.capture(86400)
        self.assertIn("Baseline pending",fd.report(self.items["one"],e.DEFAULT))
        self.assertNotIn("Like rate",fd.report(self.items["one"],e.DEFAULT))

    def test_retention_context(self):
        self.capture(86400)
        row=self.items["one"]
        with patch.object(e,"api",return_value={"rows":[[.01,1.0],[.07,.72],[.95,.3]]}):
            fd.retention(None,row)
        self.assertIn("72.0%",fd.report(row,e.DEFAULT))
        self.assertIn("Pacific calendar",fd.report(row,e.DEFAULT))

    def test_checkpoint_worker_once(self):
        self.capture(100)
        fd.store(self.items,next_checkpoint=self.now)
        e.put(auth="mock",channel=self.channel,settings={"hour":0,"interval":360},attempt=self.now)
        def fake(creds,endpoint,**params):
            return {"items":[{"contentDetails":{"videoId":"one"}}] if endpoint=="playlistItems" else [self.video]}
        data=fd.e.sample()
        data["fetched"]=time.time()
        with patch.object(e,"credentials"),patch.object(e,"read_channel",return_value=self.channel),patch.object(e,"analytics",return_value=data),patch.object(e,"api",fake),patch.object(monitor,"start") as launch:
            monitor.tick()
            monitor.tick(True)
            launch.assert_called_once_with("--review-alert")
        self.assertEqual(e.get("review_event"),1)
        self.assertTrue(backups.path().exists())
        self.assertEqual(fd.label(fd.read()["one"]),"Ready")

    def test_backup_isolated(self):
        e.put(channel=self.channel,auth="example-token")
        self.capture(86400)
        fd.store(self.items)
        backups.save(backups.path())
        payload=backups.path().read_bytes()
        self.assertNotIn(b"Example",payload)
        self.assertNotIn(b"example-token",e.protect(payload,True))
        fd.store({})
        e.put(channel={"id":"other"})
        with self.assertRaises(ValueError):backups.restore(backups.path())
        e.put(channel=self.channel)
        backups.restore(backups.path())
        self.assertEqual(fd.read(),self.items)

    def test_backup_reports_stay_encrypted(self):
        day=str(e.date.today())
        e.put(channel=self.channel)
        e.save_report(day,"PlainMarker")
        backups.save(backups.path())
        with e.database() as db:db.execute("DELETE FROM reports")
        backups.restore(backups.path())
        self.assertEqual(e.reports(),{day:"PlainMarker"})
        self.assertNotIn(b"PlainMarker",(e.ROOT/"channel.db").read_bytes())

    def test_partial_data_keeps_backup(self):
        self.addCleanup(e.unreadable.clear)
        backups.path().write_bytes(b"last good copy")
        e.unreadable.add("report 2026-12-01")
        with self.assertRaises(ValueError):backups.daily()
        self.assertEqual(backups.path().read_bytes(),b"last good copy")

    def test_reconnect_keeps_reports(self):
        from google_auth_oauthlib.flow import InstalledAppFlow
        account=json.dumps(dict(client_id="mock",client_secret="local")).encode()
        e.put(channel=self.channel,auth=e.protect(account).hex())
        with e.database() as db:db.execute("INSERT INTO reports VALUES('2026-12-01','Keep me')")
        fake=SimpleNamespace(refresh_token="mock",to_json=lambda:account.decode())
        with patch.object(InstalledAppFlow,"run_local_server",return_value=fake),patch.object(e,"read_channel",return_value=self.channel):
            e.login()
        with patch.object(InstalledAppFlow,"run_local_server",return_value=fake),patch.object(e,"read_channel",return_value={"id":"other"}):
            with self.assertRaises(e.WrongChannel):e.login()
        self.assertEqual(e.get("channel"),self.channel)
        with e.database() as db:self.assertEqual(db.execute("SELECT body FROM reports").fetchone()[0],"Keep me")


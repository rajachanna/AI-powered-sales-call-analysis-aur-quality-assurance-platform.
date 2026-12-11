import tempfile, unittest, concurrent.futures
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from callaudit.core import analyze, Store
import callaudit.api as api

SAMPLE="Agent: Hello, how can I help?\nCustomer: The price is too expensive.\nAgent: I understand. We can provide an estimate. Let us schedule the next step. Thank you."
class CoreTests(unittest.TestCase):
    def test_full_score(self):self.assertEqual(analyze(SAMPLE)["score"],100)
    def test_objection(self):self.assertEqual(analyze(SAMPLE)["objections"][0]["type"],"price")
    def test_evidence(self):self.assertEqual(analyze(SAMPLE)["checks"][0]["evidence"][0]["line"],1)
    def test_role_isolation(self):self.assertEqual(analyze("Customer: Hello, thank you for calling.")["score"],None)
    def test_unknown_not_scored(self):self.assertIsNone(analyze("Hello, we can schedule a meeting.")["score"])
    def test_unknown_coverage(self):self.assertEqual(analyze("Agent: Hello\nUnknown statement")["speaker_coverage"],50)
    def test_customer_not_agent_evidence(self):self.assertEqual(analyze("Agent: Okay\nCustomer: Hello, we can schedule.")["score"],0)
    def test_agent_not_customer_objection(self):self.assertEqual(analyze("Agent: The price is too expensive.")["objections"],[])
    def test_risk(self):self.assertEqual(analyze("Agent: We offer guaranteed profit.")["flags"][0]["type"],"unsupported_promise")
    def test_sensitive(self):self.assertEqual(analyze("Agent: Tell me your password.")["flags"][0]["type"],"sensitive_request")
    def test_coaching(self):self.assertEqual(len(analyze("Agent: Okay, yes.")["coaching"]),6)
    def test_invalid(self):
        for v in ("", "tiny", "x"*50001, None):
            with self.subTest(v=str(v)[:10]),self.assertRaises(ValueError):analyze(v)
    def test_word_share(self):self.assertEqual(analyze("Agent: Hello there\nCustomer: Hi friend")["agent_word_share"],50)
    def test_review_required(self):self.assertTrue(analyze(SAMPLE)["review_required"])
class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Store(Path(self.tmp.name)/"test.db")
    def tearDown(self):self.tmp.cleanup()
    def test_save(self):
        c,dup=self.db.create("Call",SAMPLE);self.assertFalse(dup);self.assertEqual(self.db.get(c["id"])["transcript"],SAMPLE)
    def test_duplicate(self):
        a,_=self.db.create("Call",SAMPLE);b,dup=self.db.create("Another",SAMPLE);self.assertTrue(dup);self.assertEqual(a["id"],b["id"])
    def test_concurrent_duplicates(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:r=list(pool.map(lambda _:self.db.create("Test",SAMPLE),range(4)))
        self.assertEqual(sum(not x[1] for x in r),1)
    def test_delete(self):
        c,_=self.db.create("Call",SAMPLE);self.assertTrue(self.db.delete(c["id"]));self.assertEqual(self.db.list(),[])
    def test_title_validation(self):
        with self.assertRaises(ValueError):self.db.create(" ",SAMPLE)
class APITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();api.db=Store(Path(self.tmp.name)/"api.db");self.client=TestClient(api.app)
    def tearDown(self):self.client.close();self.tmp.cleanup()
    def test_assets(self):
        for p in ("/","/app.js","/styles.css","/rules.json","/api/health"):self.assertEqual(self.client.get(p).status_code,200)
    def test_roundtrip(self):
        r=self.client.post("/api/calls",json={"title":"Call","transcript":SAMPLE});self.assertEqual(r.status_code,200,r.text)
        id=r.json()["call"]["id"];self.assertEqual(self.client.get("/api/calls/"+id).json()["report"]["score"],100)
        self.assertEqual(len(self.client.get("/api/calls").json()["calls"]),1)
        self.assertEqual(self.client.delete("/api/calls/"+id).status_code,200);self.assertEqual(self.client.get("/api/calls/"+id).status_code,404)
    def test_invalid(self):self.assertEqual(self.client.post("/api/calls",json={"title":"Call","transcript":"x"}).status_code,422)
    def test_audio_disabled(self):
        with patch.dict("os.environ",{"CALLAUDIT_ENABLE_AUDIO":"0"}):
            self.assertEqual(self.client.post("/api/transcribe",files={"file":("x.wav",b"fake","audio/wav")}).status_code,503)
    def test_no_crm(self):self.assertFalse(self.client.get("/api/health").json()["external_crm_connected"])
if __name__=="__main__":unittest.main()

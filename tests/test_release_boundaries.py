import json,tempfile,threading,unittest
from pathlib import Path
from urllib.request import build_opener,HTTPCookieProcessor,Request,HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlsplit,parse_qs,urlencode
from http.cookiejar import CookieJar
from unittest.mock import patch
from nexusops.dashboard import create_server
from nexusops.google_auth import GoogleAuth

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

class ReleaseBoundaryTests(unittest.TestCase):
    def test_invalid_review_and_missing_metrics_return_json_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"manifest.json").write_text('[{"id":"case-001","cutoff":6}]')
            server=create_server(root,root/"incidents.sqlite",0)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            browser=build_opener()
            try:
                for path,body,status in [("/api/incidents/review",{"incident_id":[],"decision":"accepted","note":"x"},400),("/api/telemetry?case_id=case-001",None,503),("/api/investigate",{"case_id":"case-001"},503)]:
                    with self.subTest(path=path):
                        req=Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json","Origin":base})
                        with self.assertRaises(HTTPError) as err:browser.open(req,timeout=5)
                        self.assertEqual(err.exception.code,status)
                        self.assertIn("error",json.load(err.exception))
            finally:server.shutdown();server.server_close();thread.join()
    def test_google_callback_never_merges_existing_owner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"manifest.json").write_text('[{"id":"case-001","cutoff":6}]')
            (root/"case-001.csv").write_text("time,db_cpu\n"+"\n".join(f"{i},{1 if i<6 else 9}" for i in range(12)))
            google=GoogleAuth({"client_id":"fixture.apps.googleusercontent.com","client_secret":"fixture"})
            server=create_server(root,root/"incidents.sqlite",0,auth_db=root/"auth.sqlite",google=google)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            owner=build_opener(HTTPCookieProcessor(CookieJar()))
            visitor=build_opener(HTTPCookieProcessor(CookieJar()),NoRedirect())
            def post(path,obj):return json.load(owner.open(Request(base+path,data=json.dumps(obj).encode(),headers={"Origin":base,"Content-Type":"application/json"})))
            def redirect(path):
                with self.assertRaises(HTTPError) as err:visitor.open(base+path)
                self.assertEqual(err.exception.code,303)
                return err.exception.headers["Location"]
            try:
                post("/api/auth/setup",{"email":"same@example.test","password":"fixture-password-123"})
                post("/api/investigate",{"case_id":"case-001"})
                state=parse_qs(urlsplit(redirect("/api/auth/google/start")).query)["state"][0]
                cb="/api/auth/google/callback?"+urlencode({"state":state,"code":"fixture-code"})
                with patch.object(google,"exchange",return_value=("google-subject","same@example.test")) as exchange:
                    self.assertEqual(redirect(cb),"/")
                    self.assertEqual(json.load(visitor.open(base+"/api/incidents")),[])
                    self.assertEqual(redirect(cb),"/login?google_error=1")
                    exchange.assert_called_once()
                self.assertEqual(len(json.load(owner.open(base+"/api/incidents"))),1)
            finally:server.shutdown();server.server_close();thread.join()

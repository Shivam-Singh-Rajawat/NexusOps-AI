import json, tempfile, threading, unittest
from pathlib import Path
from urllib.request import build_opener, HTTPCookieProcessor, Request
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from nexusops.dashboard import create_server

class SignupTests(unittest.TestCase):
    def test_signup_is_separate_from_owner_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"manifest.json").write_text('[{"id":"case-001","cutoff":6}]')
            (root/"case-001.csv").write_text("time,db_cpu\n"+"\n".join(f"{i},{1 if i<6 else 9}" for i in range(12)))
            server=create_server(root,root/"incidents.sqlite",0,auth_db=root/"auth.sqlite")
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            owner=build_opener(HTTPCookieProcessor(CookieJar()))
            guest=build_opener(HTTPCookieProcessor(CookieJar()))
            def post(browser,path,obj):
                return json.load(browser.open(Request(base+path,data=json.dumps(obj).encode(),headers={"Content-Type":"application/json","Origin":base})))
            def get(browser,path):return json.load(browser.open(base+path))
            credentials={"email":"owner@example.test","password":"Test-only-password-123"}
            other={"email":"new@example.test","password":"Test-only-password-456"}
            try:
                post(owner,"/api/auth/setup",credentials)
                item=post(owner,"/api/investigate",{"case_id":"case-001"})
                post(guest,"/api/auth/signup",other)
                self.assertEqual(get(guest,"/api/incidents"),[])
                with self.assertRaises(HTTPError) as err:post(guest,"/api/incidents/review",{"incident_id":item["id"],"decision":"accepted","note":"test"})
                self.assertEqual(err.exception.code,400)
                post(guest,"/api/auth/logout",{})
                post(guest,"/api/auth/login",other)
                self.assertEqual(get(guest,"/api/incidents"),[])
                self.assertEqual(len(get(owner,"/api/incidents")),1)
                with self.assertRaises(HTTPError) as err:post(guest,"/api/auth/signup",credentials)
                self.assertEqual(err.exception.code,409)
                self.assertFalse(get(guest,"/api/auth/status")["google_enabled"])
            finally:server.shutdown();server.server_close();thread.join()

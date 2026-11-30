import json, tempfile, threading, unittest
from pathlib import Path
from urllib.request import build_opener, HTTPCookieProcessor, Request
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from nexusops.dashboard import create_server

class AuthTests(unittest.TestCase):
    def test_local_account_session_and_logout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"manifest.json").write_text('[{"id":"case-001","cutoff":6}]')
            server=create_server(root,root/"incidents.sqlite",0,auth_db=root/"auth.sqlite")
            worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            base=f"http://127.0.0.1:{server.server_port}"
            browser=build_opener(HTTPCookieProcessor(CookieJar()))
            def get(path): return browser.open(base+path)
            def post(path,data,origin=None):
                return browser.open(Request(base+path,data=json.dumps(data).encode(),headers={"Content-Type":"application/json","Origin":origin or base}))
            def denied(path,code):
                with self.assertRaises(HTTPError) as e: get(path)
                self.assertEqual(e.exception.code,code)
            try:
                self.assertIn(b"login-form",get("/").read())
                denied("/api/cases",401)
                self.assertTrue(json.load(get("/api/auth/status"))["setup"])
                credentials={"email":"local@example.test","password":"Test-only-password-123"}
                with self.assertRaises(HTTPError) as e: post("/api/auth/setup",credentials,"https://other.example")
                self.assertEqual(e.exception.code,403)
                self.assertEqual(post("/api/auth/setup",credentials).status,200)
                self.assertEqual(json.load(get("/api/cases")),["case-001"])
                self.assertIn(b"hero-console",get("/").read())
                self.assertEqual(post("/api/auth/logout",{}).status,200)
                denied("/api/cases",401)
                with self.assertRaises(HTTPError) as e: post("/api/auth/login",dict(credentials,password="wrong-password"))
                self.assertEqual(e.exception.code,401)
                self.assertEqual(post("/api/auth/login",credentials).status,200)
                self.assertFalse(json.load(get("/api/auth/status"))["setup"])
                with self.assertRaises(HTTPError) as e: post("/api/auth/setup",credentials)
                self.assertEqual(e.exception.code,409)
            finally:
                server.shutdown();server.server_close();worker.join()

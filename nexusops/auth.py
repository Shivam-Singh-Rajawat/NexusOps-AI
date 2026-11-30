"""Single-owner local workspace authentication; loopback HTTP only."""
import hashlib
import hmac
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from contextlib import closing
from http.cookies import SimpleCookie

class LocalAuth:
    def __init__(self,path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.lock=threading.Lock()
        self.sessions={}
        self.failures=[]
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS owner (id INTEGER PRIMARY KEY CHECK(id=1), email TEXT NOT NULL, salt BLOB NOT NULL, digest BLOB NOT NULL)")
    def owner(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT email,salt,digest FROM owner WHERE id=1").fetchone()
    @staticmethod
    def hash_password(password,salt):
        return hashlib.scrypt(password.encode("utf-8"),salt=salt,n=2**14,r=8,p=1,dklen=32)
    def setup(self,email,password):
        if not isinstance(email,str) or not isinstance(password,str) or not 3<=len(email)<=254 or "@" not in email or not 12<=len(password)<=256:
            raise ValueError("Use an email and a password of 12 to 256 characters")
        with self.lock:
            if self.owner(): return False
            salt=secrets.token_bytes(16)
            digest=self.hash_password(password,salt)
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("INSERT INTO owner VALUES (1,?,?,?)",(email.strip().casefold(),salt,digest))
            return True
    def login(self,email,password):
        with self.lock:
            now=time.monotonic()
            self.failures=[t for t in self.failures if now-t<60]
            if len(self.failures)>=5: return 429
            owner=self.owner()
            if not isinstance(email,str) or not isinstance(password,str) or len(email)>254 or len(password)>256:
                self.failures.append(now);return 401
            digest=self.hash_password(password,owner[1] if owner else bytes(16))
            if not owner or email.strip().casefold()!=owner[0] or not hmac.compare_digest(digest,owner[2]):
                self.failures.append(now);return 401
            self.failures.clear()
            return 200
    @staticmethod
    def token(header):
        try:
            cookie=SimpleCookie();cookie.load(header or "")
            return cookie["nexusops_session"].value if "nexusops_session" in cookie else ""
        except Exception:
            return ""
    def issue(self):
        token=secrets.token_urlsafe(32)
        with self.lock:
            now=time.monotonic()
            self.sessions={k:v for k,v in self.sessions.items() if v>now}
            self.sessions[token]=now+8*3600
        return token
    def valid(self,header):
        with self.lock:
            return self.sessions.get(self.token(header),0)>time.monotonic()
    def revoke(self,header):
        with self.lock:
            self.sessions.pop(self.token(header),None)

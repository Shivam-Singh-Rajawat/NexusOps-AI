"""Local workspace authentication with isolated accounts."""
import hashlib,hmac,secrets,sqlite3,threading,time,re
from pathlib import Path
from contextlib import closing
from http.cookies import SimpleCookie

class LocalAuth:
    def __init__(self,path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock()
        self.sessions={}
        self.failures=[]
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS owner (id INTEGER PRIMARY KEY CHECK(id=1), email TEXT NOT NULL, salt BLOB NOT NULL, digest BLOB NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, email TEXT NOT NULL, salt BLOB, digest BLOB, google_sub TEXT UNIQUE)")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS local_email ON accounts(email) WHERE google_sub IS NULL")
    def owner(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT email,salt,digest FROM owner WHERE id=1").fetchone()
    @staticmethod
    def hash_password(password,salt):
        return hashlib.scrypt(password.encode("utf-8"),salt=salt,n=2**14,r=8,p=1,dklen=32)
    @staticmethod
    def credentials(email,password):
        if not isinstance(email,str) or not isinstance(password,str) or len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+",email.strip()) or not 12<=len(password)<=256:
            raise ValueError("Use an email and a password of 12 to 256 characters")
        return email.strip().casefold()
    def setup(self,email,password):
        email=self.credentials(email,password)
        with self.lock:
            if self.owner():return False
            with closing(sqlite3.connect(self.path)) as db, db:
                if db.execute("SELECT id FROM accounts WHERE email=? AND google_sub IS NULL",(email,)).fetchone():return False
                salt=secrets.token_bytes(16)
                db.execute("INSERT INTO owner VALUES (1,?,?,?)",(email,salt,self.hash_password(password,salt)))
            return True
    def signup(self,email,password):
        email=self.credentials(email,password)
        with self.lock:
            if not self.owner():
                return "owner" if self.setup(email,password) else None
            if email==self.owner()[0]:return None
            with closing(sqlite3.connect(self.path)) as db, db:
                if db.execute("SELECT id FROM accounts WHERE email=? AND google_sub IS NULL",(email,)).fetchone():return None
                ident=secrets.token_hex(16);salt=secrets.token_bytes(16)
                db.execute("INSERT INTO accounts VALUES (?,?,?,?,NULL)",(ident,email,salt,self.hash_password(password,salt)))
                return ident
    def google_account(self,sub,email):
        if not isinstance(sub,str) or not 1<=len(sub)<=255 or not isinstance(email,str) or len(email)>254 or "@" not in email:raise ValueError("Invalid identity")
        with self.lock, closing(sqlite3.connect(self.path)) as db, db:
            row=db.execute("SELECT id FROM accounts WHERE google_sub=?",(sub,)).fetchone()
            if row:return row[0]
            ident=secrets.token_hex(16)
            # Never merge accounts based on a matching email address.
            db.execute("INSERT INTO accounts VALUES (?,?,NULL,NULL,?)",(ident,email.casefold(),sub))
            return ident
    def authenticate(self,email,password):
        with self.lock:
            now=time.monotonic()
            self.failures=[t for t in self.failures if now-t<60]
            if len(self.failures)>=5:return 429,None
            if not isinstance(email,str) or not isinstance(password,str) or len(email)>254 or len(password)>256:
                self.failures.append(now);return 401,None
            email=email.strip().casefold()
            owner=self.owner()
            if owner and email==owner[0]:row=("owner",owner[1],owner[2])
            else:
                with closing(sqlite3.connect(self.path)) as db:
                    row=db.execute("SELECT id,salt,digest FROM accounts WHERE email=? AND google_sub IS NULL",(email,)).fetchone()
            digest=self.hash_password(password,row[1] if row else bytes(16))
            if not row or not hmac.compare_digest(digest,row[2]):
                self.failures.append(now);return 401,None
            self.failures.clear()
            return 200,row[0]
    def login(self,email,password):
        return self.authenticate(email,password)[0]
    @staticmethod
    def token(header,name="nexusops_session"):
        try:
            cookie=SimpleCookie();cookie.load(header or "")
            return cookie[name].value if name in cookie else ""
        except Exception:return ""
    def issue(self,account="owner"):
        token=secrets.token_urlsafe(32)
        with self.lock:
            now=time.monotonic()
            self.sessions={k:v for k,v in self.sessions.items() if v[0]>now}
            self.sessions[token]=(now+8*3600,account)
        return token
    def identity(self,header):
        with self.lock:
            value=self.sessions.get(self.token(header))
            return value[1] if value and value[0]>time.monotonic() else None
    def valid(self,header):return self.identity(header) is not None
    def revoke(self,header):
        with self.lock:self.sessions.pop(self.token(header),None)

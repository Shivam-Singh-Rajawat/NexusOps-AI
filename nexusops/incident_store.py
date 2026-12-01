"""Durable incident history. Hypotheses remain unverified, not established facts."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

class IncidentStore:
    def __init__(self,path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, case_id TEXT NOT NULL, created TEXT NOT NULL, findings TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS reviews (incident_id TEXT PRIMARY KEY, decision TEXT NOT NULL, note TEXT NOT NULL, reviewed_at TEXT NOT NULL)")
    def create(self,case_id,findings):
        ident=uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO incidents VALUES (?,?,?,?)",(ident,case_id,datetime.now(timezone.utc).isoformat(),json.dumps(findings,allow_nan=False)))
        return ident
    @staticmethod
    def _decode(row):
        if row is None:
            return None
        return dict(zip(("id","case_id","created","findings"),(*row[:3],json.loads(row[3]))))
    def get(self,ident):
        with closing(sqlite3.connect(self.path)) as db:
            return self._decode(db.execute("SELECT * FROM incidents WHERE id=?",(ident,)).fetchone())
    def recent(self,limit=20):
        if not 1<=limit<=100:
            raise ValueError("Limit must be between 1 and 100")
        with closing(sqlite3.connect(self.path)) as db:
            return [self._decode(r) for r in db.execute("SELECT * FROM incidents ORDER BY created DESC LIMIT ?",(limit,))]


    def review(self,ident,decision,note):
        if not isinstance(ident,str) or not isinstance(decision,str) or decision not in {"accepted","rejected"} or not isinstance(note,str) or not 1<=len(note.strip())<=2000:
            raise ValueError("Invalid explicit review")
        with closing(sqlite3.connect(self.path)) as db, db:
            if db.execute("SELECT id FROM incidents WHERE id=?",(ident,)).fetchone() is None:
                raise ValueError("Unknown incident")
            db.execute("INSERT OR REPLACE INTO reviews VALUES (?,?,?,?)",(ident,decision,note.strip(),datetime.now(timezone.utc).isoformat()))

    def reviewed(self,case_id):
        with closing(sqlite3.connect(self.path)) as db:
            rows=db.execute("SELECT i.id,i.case_id,i.created,i.findings,r.decision,r.note,r.reviewed_at FROM incidents i JOIN reviews r ON r.incident_id=i.id WHERE i.case_id=? ORDER BY r.reviewed_at DESC LIMIT 20",(case_id,))
            result=[]
            for r in rows:
                item=self._decode(r[:4]);item["review"]=dict(zip(("decision","note","reviewed_at"),r[4:]));result.append(item)
            return result

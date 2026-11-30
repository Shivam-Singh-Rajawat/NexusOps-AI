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


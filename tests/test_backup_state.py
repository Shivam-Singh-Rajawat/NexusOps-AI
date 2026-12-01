import sqlite3,tempfile,unittest
from pathlib import Path
from contextlib import closing
from nexusops import deploy

class BackupTests(unittest.TestCase):
    def test_backup_includes_owner_and_separate_account_databases(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/"state";state.mkdir()
            for name in ["auth.sqlite","incidents.sqlite","incidents-accounts/abcdef.sqlite"]:
                file=state/name;file.parent.mkdir(exist_ok=True)
                with closing(sqlite3.connect(file)) as db,db:db.execute("CREATE TABLE test (x TEXT)");db.execute("INSERT INTO test VALUES ('fixture')")
            (state/"google-oauth.json").write_text("not copied")
            fn=getattr(deploy,"backup_state",None)
            self.assertTrue(callable(fn),"Account-aware backup is not implemented")
            out=fn(state)
            self.assertEqual({p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()},{"auth.sqlite","incidents.sqlite","incidents-accounts/abcdef.sqlite"})
            with closing(sqlite3.connect(out/"incidents-accounts/abcdef.sqlite")) as db:
                self.assertEqual(db.execute("SELECT x FROM test").fetchone()[0],"fixture")

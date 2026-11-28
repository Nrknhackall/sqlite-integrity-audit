from __future__ import annotations
import json,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlite_integrity_audit import audit
class SQLiteAuditTests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory(prefix="sqlite audit "); self.path=Path(self.tmp.name)/"data with spaces.db"
 def tearDown(self): self.tmp.cleanup()
 def create_valid(self):
  db=sqlite3.connect(self.path)
  try: db.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT)"); db.execute("INSERT INTO sample VALUES (1,'private value')"); db.commit()
  finally: db.close()
 def test_quick_check(self):
  self.create_valid(); r=audit(self.path); self.assertTrue(r["ok"]); self.assertEqual(r["check"],"quick_check")
 def test_full_integrity_check(self):
  self.create_valid(); r=audit(self.path,full=True); self.assertTrue(r["ok"]); self.assertEqual(r["check"],"integrity_check")
 def test_foreign_key_violation_reported(self):
  db=sqlite3.connect(self.path)
  try: db.execute("PRAGMA foreign_keys=OFF"); db.executescript("CREATE TABLE parent(id INTEGER PRIMARY KEY); CREATE TABLE child(parent_id INTEGER REFERENCES parent(id)); INSERT INTO child VALUES(7);")
  finally: db.close()
  r=audit(self.path,check_foreign_keys=True); self.assertFalse(r["ok"]); self.assertEqual(r["foreign_key_violations"][0]["table"],"child")
 def test_foreign_key_check_optional(self):
  self.create_valid(); self.assertFalse(audit(self.path)["foreign_keys_checked"]); self.assertTrue(audit(self.path,check_foreign_keys=True)["ok"])
 def test_read_only_preserves_database_and_creates_no_sidecars(self):
  self.create_valid(); before=self.path.read_bytes(); audit(self.path,full=True,check_foreign_keys=True)
  self.assertEqual(self.path.read_bytes(),before); self.assertFalse(Path(str(self.path)+"-wal").exists()); self.assertFalse(Path(str(self.path)+"-journal").exists())
 def test_missing_database_is_not_created(self):
  with self.assertRaises(ValueError): audit(self.path)
  self.assertFalse(self.path.exists())
 def test_non_sqlite_file(self):
  self.path.write_bytes(b"not sqlite")
  with self.assertRaises(ValueError): audit(self.path)
 def test_cli_json(self):
  self.create_valid(); script=str(Path(__file__).resolve().parents[1]/"sqlite_integrity_audit.py")
  p=subprocess.run([sys.executable,script,str(self.path),"--foreign-keys","--format","json"],capture_output=True,text=True,encoding="utf-8")
  self.assertEqual(p.returncode,0,p.stderr); self.assertTrue(json.loads(p.stdout)["ok"])
 def test_cli_bad_file_exit_two(self):
  script=str(Path(__file__).resolve().parents[1]/"sqlite_integrity_audit.py")
  p=subprocess.run([sys.executable,script,str(self.path)],capture_output=True,text=True,encoding="utf-8")
  self.assertEqual(p.returncode,2); self.assertFalse(self.path.exists())

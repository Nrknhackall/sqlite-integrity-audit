"""Run SQLite structural checks through a read-only connection."""
from __future__ import annotations
import argparse,json,sqlite3,sys
from pathlib import Path
from typing import Any

def audit(path:str|Path,*,full:bool=False,check_foreign_keys:bool=False)->dict[str,Any]:
    db=Path(path)
    if not db.is_file(): raise ValueError("database must be an existing file")
    uri=db.resolve().as_uri()+"?mode=ro"
    try:
        connection=sqlite3.connect(uri,uri=True,timeout=5.0)
    except sqlite3.Error as exc: raise ValueError(str(exc)) from exc
    try:
        connection.execute("PRAGMA query_only=ON")
        pragma="integrity_check" if full else "quick_check"
        structural=[str(row[0]) for row in connection.execute(f"PRAGMA {pragma}(100)").fetchall()]
        foreign=[]
        if check_foreign_keys:
            foreign=[{"table":row[0],"rowid":row[1],"parent":row[2],"constraint_index":row[3]} for row in connection.execute("PRAGMA foreign_key_check").fetchall()]
        return {"database":str(db.resolve()),"sqlite_version":sqlite3.sqlite_version,"check":pragma,"structural_ok":structural==["ok"],"structural_results":structural,"foreign_keys_checked":check_foreign_keys,"foreign_key_violations":foreign,"ok":structural==["ok"] and not foreign}
    except sqlite3.Error as exc: raise ValueError(str(exc)) from exc
    finally: connection.close()

def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(description="Check a SQLite database without opening it for writes.")
    p.add_argument("database"); p.add_argument("--full",action="store_true",help="run integrity_check instead of the faster quick_check")
    p.add_argument("--foreign-keys",action="store_true",help="also run PRAGMA foreign_key_check")
    p.add_argument("--format",choices=("text","json"),default="text")
    a=p.parse_args(argv)
    try: report=audit(a.database,full=a.full,check_foreign_keys=a.foreign_keys)
    except (OSError,ValueError) as exc:
        if a.format=="json": print(json.dumps({"database":a.database,"error":str(exc),"ok":False},ensure_ascii=True,indent=2))
        else: print(f"error: {exc}",file=sys.stderr)
        return 2
    if a.format=="json": print(json.dumps(report,ensure_ascii=True,indent=2))
    else:
        print(f"{report['check']}: {'ok' if report['structural_ok'] else 'issues found'}")
        for item in report["structural_results"]:
            if item!="ok": print(f"  {item}")
        if a.foreign_keys: print(f"foreign key violations: {len(report['foreign_key_violations'])}")
        for item in report["foreign_key_violations"]: print(f"  table={item['table']} rowid={item['rowid']} parent={item['parent']} constraint={item['constraint_index']}")
    return 0 if report["ok"] else 1
if __name__=="__main__": raise SystemExit(main())

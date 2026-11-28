# sqlite-integrity-audit

Run SQLite structural and optional foreign-key checks using a read-only connection. The tool never writes database content and does not create a missing database. It reports structural errors without returning table data.

```powershell
py .\sqlite_integrity_audit.py C:\data\app.db
py .\sqlite_integrity_audit.py C:\data\app.db --full --foreign-keys --format json
```

Default mode runs `PRAGMA quick_check`; `--full` runs `PRAGMA integrity_check`. Add `--foreign-keys` for `PRAGMA foreign_key_check`, which is separate because structural integrity checks do not test foreign key relationships. SQLite documents the read-only URI `mode=ro` and these pragmas at [URI filenames](https://www.sqlite.org/uri.html) and [PRAGMA statements](https://www.sqlite.org/pragma.html).

Exit codes: `0` checks pass, `1` database findings, `2` missing, invalid, or unreadable database. Requires Python 3.10+ with the standard-library SQLite module.

Test with:

```powershell
py -m unittest discover -s tests -v
```

MIT License. See [LICENSE](LICENSE).

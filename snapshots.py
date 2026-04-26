"""DuckDB connection helper.

Single source of truth for opening the database. UI and modules import from here.
On cloud deploys (Streamlit Cloud), the project dir is read-only, so we fall
back to a writable temp directory.
"""
import os
import tempfile
from pathlib import Path
import duckdb

PROJECT_ROOT = Path(__file__).parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "ig_forecaster.duckdb"
SCHEMA_PATH = PROJECT_ROOT / "data" / "schema.sql"
MIGRATIONS_PATH = PROJECT_ROOT / "data" / "schema_migrations.sql"


def _resolve_db_path() -> Path:
    """Use project dir if writable, else fall back to temp dir.

    Streamlit Cloud mounts the source as read-only, so we can't write to
    PROJECT_ROOT. The temp dir persists for the life of the container.
    """
    env_override = os.environ.get("IG_FORECASTER_DB")
    if env_override:
        return Path(env_override)

    try:
        test_file = PROJECT_ROOT / ".write_test"
        test_file.touch()
        test_file.unlink()
        return DEFAULT_DB_PATH
    except (OSError, PermissionError):
        return Path(tempfile.gettempdir()) / "ig_forecaster.duckdb"


DB_PATH = _resolve_db_path()


def _split_sql_statements(sql: str) -> list[str]:
    """Naive splitter on `;` at end of stripped lines. Skips comment-only lines."""
    out = []
    buf = []
    for line in sql.splitlines():
        stripped = line.strip()
        if stripped.startswith("--") or not stripped:
            continue
        buf.append(line)
        if stripped.endswith(";"):
            out.append("\n".join(buf))
            buf = []
    if buf:
        out.append("\n".join(buf))
    return out


def _apply_schema_files(conn):
    """Apply base schema then additive migrations. Both are idempotent."""
    with open(SCHEMA_PATH) as f:
        conn.execute(f.read())
    if MIGRATIONS_PATH.exists():
        with open(MIGRATIONS_PATH) as f:
            sql = f.read()
        for stmt in _split_sql_statements(sql):
            if not stmt.strip():
                continue
            try:
                conn.execute(stmt)
            except Exception as e:
                msg = str(e).lower()
                if "already exists" in msg or "duplicate column" in msg:
                    continue
                if "add column if not exists" in stmt.lower():
                    fixed = stmt.replace("ADD COLUMN IF NOT EXISTS", "ADD COLUMN")
                    fixed = fixed.replace("add column if not exists", "ADD COLUMN")
                    try:
                        conn.execute(fixed)
                    except Exception as e2:
                        m2 = str(e2).lower()
                        if "already exists" in m2 or "duplicate" in m2:
                            continue
                        raise
                else:
                    raise


def get_conn(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Open a connection. Creates DB and applies schema if missing.

    If the DB does not exist and we're being asked for a read-only connection,
    fall back to building it first (needed for cloud cold-start where the UI
    hits a query before any seed has been triggered).
    """
    new_db = not DB_PATH.exists()
    if new_db and read_only:
        _bootstrap()
        return duckdb.connect(str(DB_PATH), read_only=True)

    conn = duckdb.connect(str(DB_PATH), read_only=read_only)
    if new_db and not read_only:
        _apply_schema_files(conn)
    return conn


def init_schema():
    """Force-apply schema and migrations. Safe to call repeatedly."""
    conn = duckdb.connect(str(DB_PATH))
    _apply_schema_files(conn)
    conn.close()


def reset_db():
    """Drop the DB file. Used for clean reseeds."""
    if DB_PATH.exists():
        DB_PATH.unlink()


def _bootstrap():
    """Create DB and seed dummy data. Used on cloud cold-start."""
    from data import seed_dummy_data
    seed_dummy_data.main(reset=False)
    init_schema()


def db_exists() -> bool:
    return DB_PATH.exists()


def ensure_migrations():
    """Idempotent migration runner. Safe to call from UI startup."""
    if not DB_PATH.exists():
        return
    conn = duckdb.connect(str(DB_PATH))
    _apply_schema_files(conn)
    conn.close()

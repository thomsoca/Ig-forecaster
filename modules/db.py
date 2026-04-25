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


def _resolve_db_path() -> Path:
    """Use project dir if writable, else fall back to temp dir.

    Streamlit Cloud mounts the source as read-only, so we can't write to
    PROJECT_ROOT. The temp dir persists for the life of the container.
    """
    env_override = os.environ.get("IG_FORECASTER_DB")
    if env_override:
        return Path(env_override)

    # Test writability of the project dir
    try:
        test_file = PROJECT_ROOT / ".write_test"
        test_file.touch()
        test_file.unlink()
        return DEFAULT_DB_PATH
    except (OSError, PermissionError):
        return Path(tempfile.gettempdir()) / "ig_forecaster.duckdb"


DB_PATH = _resolve_db_path()


def get_conn(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Open a connection. Creates DB and applies schema if missing.

    If the DB does not exist and we're being asked for a read-only connection,
    fall back to building it first (needed for cloud cold-start where the UI
    hits a query before any seed has been triggered).
    """
    new_db = not DB_PATH.exists()
    if new_db and read_only:
        # need to create + seed before we can serve read-only queries
        _bootstrap()
        return duckdb.connect(str(DB_PATH), read_only=True)

    conn = duckdb.connect(str(DB_PATH), read_only=read_only)
    if new_db and not read_only:
        with open(SCHEMA_PATH) as f:
            conn.execute(f.read())
    return conn


def init_schema():
    """Force-apply schema. Safe to call repeatedly (CREATE TABLE IF NOT EXISTS)."""
    conn = duckdb.connect(str(DB_PATH))
    with open(SCHEMA_PATH) as f:
        conn.execute(f.read())
    conn.close()


def reset_db():
    """Drop the DB file. Used for clean reseeds."""
    if DB_PATH.exists():
        DB_PATH.unlink()


def _bootstrap():
    """Create DB and seed dummy data. Used on cloud cold-start."""
    # Local import to avoid circular dependency
    from data import seed_dummy_data
    seed_dummy_data.main(reset=False)


def db_exists() -> bool:
    return DB_PATH.exists()

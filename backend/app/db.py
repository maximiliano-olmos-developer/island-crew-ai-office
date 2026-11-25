"""Base de datos SQLite (una sola base primaria) con migraciones versionadas."""
import json
import sqlite3
import threading
import time
from typing import Any, Dict, Iterable, List, Optional

from . import config

_lock = threading.RLock()
_conn: Optional[sqlite3.Connection] = None

MIGRATIONS: List[str] = [
    # v1 — esquema inicial
    """
    CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);

    CREATE TABLE IF NOT EXISTS departments (
        code TEXT PRIMARY KEY, name TEXT NOT NULL, extension TEXT UNIQUE,
        description TEXT, emoji TEXT, manager_id TEXT, paused INTEGER NOT NULL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS agents (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, department TEXT NOT NULL REFERENCES departments(code),
        position TEXT NOT NULL, role TEXT NOT NULL, instructions TEXT NOT NULL DEFAULT '',
        personality TEXT, style TEXT, language TEXT NOT NULL DEFAULT 'es',
        model TEXT, temperature REAL NOT NULL DEFAULT 0.4, voice TEXT,
        tools TEXT NOT NULL DEFAULT '[]', permissions TEXT NOT NULL DEFAULT '{}',
        memory_access TEXT NOT NULL DEFAULT '["company","department","agent","project"]',
        manager_id TEXT, is_manager INTEGER NOT NULL DEFAULT 0, autonomy INTEGER NOT NULL DEFAULT 2,
        max_concurrent INTEGER NOT NULL DEFAULT 1, max_depth INTEGER NOT NULL DEFAULT 2,
        timeout_s INTEGER NOT NULL DEFAULT 240,
        status TEXT NOT NULL DEFAULT 'IDLE', activity TEXT, active INTEGER NOT NULL DEFAULT 1,
        paused INTEGER NOT NULL DEFAULT 0, config_version INTEGER NOT NULL DEFAULT 1,
        created_at REAL NOT NULL, updated_at REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS projects (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, objective TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'ACTIVE', milestones TEXT NOT NULL DEFAULT '[]',
        root_task_id TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS tasks (
        id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
        creator TEXT NOT NULL, department TEXT, agent_id TEXT, priority INTEGER NOT NULL DEFAULT 3,
        status TEXT NOT NULL, created_at REAL NOT NULL, updated_at REAL NOT NULL,
        started_at REAL, finished_at REAL, due_at REAL,
        depends_on TEXT NOT NULL DEFAULT '[]', parent_id TEXT, root_id TEXT, project_id TEXT,
        depth INTEGER NOT NULL DEFAULT 0, kind TEXT NOT NULL DEFAULT 'WORK',
        expected TEXT NOT NULL DEFAULT '[]', criteria TEXT NOT NULL DEFAULT '',
        deliverable TEXT, summary TEXT, review TEXT, failure TEXT, sources TEXT NOT NULL DEFAULT '[]',
        approval_status TEXT NOT NULL DEFAULT 'NOT_REQUIRED', approval_action TEXT,
        attempts INTEGER NOT NULL DEFAULT 0, model_calls INTEGER NOT NULL DEFAULT 0,
        chat_channel TEXT
    );
    CREATE INDEX IF NOT EXISTS ix_tasks_status ON tasks(status);
    CREATE INDEX IF NOT EXISTS ix_tasks_root ON tasks(root_id);
    CREATE INDEX IF NOT EXISTS ix_tasks_agent ON tasks(agent_id);

    CREATE TABLE IF NOT EXISTS task_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL, ts REAL NOT NULL,
        level TEXT NOT NULL, text TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS ix_task_logs ON task_logs(task_id);

    CREATE TABLE IF NOT EXISTS messages (
        id TEXT PRIMARY KEY, task_id TEXT, project_id TEXT, sender TEXT NOT NULL, recipient TEXT NOT NULL,
        department TEXT, type TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 3, ts REAL NOT NULL,
        subject TEXT, content TEXT NOT NULL, attachments TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'SENT', parent_id TEXT
    );
    CREATE INDEX IF NOT EXISTS ix_messages_task ON messages(task_id);
    CREATE INDEX IF NOT EXISTS ix_messages_recipient ON messages(recipient);

    CREATE TABLE IF NOT EXISTS chat (
        id INTEGER PRIMARY KEY AUTOINCREMENT, channel TEXT NOT NULL, author TEXT NOT NULL,
        content TEXT NOT NULL, ts REAL NOT NULL, task_id TEXT, pending INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX IF NOT EXISTS ix_chat_channel ON chat(channel);

    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, type TEXT NOT NULL, actor TEXT,
        department TEXT, agent TEXT, task_id TEXT, details TEXT, outcome TEXT
    );
    CREATE INDEX IF NOT EXISTS ix_events_ts ON events(ts);

    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, filename TEXT, department TEXT NOT NULL DEFAULT 'ALL',
        category TEXT, tags TEXT NOT NULL DEFAULT '[]', version INTEGER NOT NULL DEFAULT 1,
        chars INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL, updated_at REAL NOT NULL
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS doc_chunks USING fts5(doc_id UNINDEXED, chunk_no UNINDEXED, text, tokenize='unicode61 remove_diacritics 2');

    CREATE TABLE IF NOT EXISTS memories (
        id INTEGER PRIMARY KEY AUTOINCREMENT, scope TEXT NOT NULL, scope_ref TEXT, content TEXT NOT NULL,
        source TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL, expires_at REAL,
        superseded_by INTEGER
    );
    CREATE INDEX IF NOT EXISTS ix_memories_scope ON memories(scope, scope_ref);

    CREATE TABLE IF NOT EXISTS calls (
        id TEXT PRIMARY KEY, caller TEXT NOT NULL, extension TEXT NOT NULL, agent_id TEXT,
        status TEXT NOT NULL, started_at REAL NOT NULL, ended_at REAL, transcript TEXT NOT NULL DEFAULT '[]',
        transfers TEXT NOT NULL DEFAULT '[]', context TEXT, task_id TEXT, mode TEXT NOT NULL DEFAULT 'TEXT'
    );

    CREATE TABLE IF NOT EXISTS automations (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, trigger TEXT NOT NULL, schedule TEXT,
        enabled INTEGER NOT NULL DEFAULT 1, last_run REAL, last_result TEXT, runs INTEGER NOT NULL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS proposals (
        id INTEGER PRIMARY KEY AUTOINCREMENT, agent_id TEXT, kind TEXT NOT NULL, title TEXT NOT NULL,
        body TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PROPOSED', created_at REAL NOT NULL, decided_at REAL
    );

    CREATE TABLE IF NOT EXISTS counters (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
    """,
    # v2 — centralita real (Asterisk): datos de llamada ampliados, devoluciones, cuentas SIP
    """
    ALTER TABLE calls ADD COLUMN uuid TEXT;
    ALTER TABLE calls ADD COLUMN caller_number TEXT;
    ALTER TABLE calls ADD COLUMN caller_name TEXT;
    ALTER TABLE calls ADD COLUMN direction TEXT NOT NULL DEFAULT 'INTERNAL';
    ALTER TABLE calls ADD COLUMN answered_at REAL;
    ALTER TABLE calls ADD COLUMN outcome TEXT;
    ALTER TABLE calls ADD COLUMN summary TEXT;
    ALTER TABLE calls ADD COLUMN language TEXT;
    ALTER TABLE calls ADD COLUMN urgency TEXT;
    ALTER TABLE calls ADD COLUMN recording TEXT;
    ALTER TABLE calls ADD COLUMN queue_wait_s REAL NOT NULL DEFAULT 0;
    ALTER TABLE calls ADD COLUMN next_ext TEXT;
    ALTER TABLE calls ADD COLUMN channel TEXT;
    ALTER TABLE calls ADD COLUMN metrics TEXT NOT NULL DEFAULT '{}';
    CREATE UNIQUE INDEX IF NOT EXISTS ix_calls_uuid ON calls(uuid);
    CREATE INDEX IF NOT EXISTS ix_calls_started ON calls(started_at);

    CREATE TABLE IF NOT EXISTS callbacks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, call_id TEXT, task_id TEXT, department TEXT,
        caller_number TEXT, caller_name TEXT, reason TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 2,
        status TEXT NOT NULL DEFAULT 'REQUESTED', created_at REAL NOT NULL, updated_at REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS sip_accounts (
        username TEXT PRIMARY KEY, label TEXT NOT NULL, password TEXT NOT NULL,
        departments TEXT NOT NULL DEFAULT '[]', is_owner INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL
    );
    """,
    # v3 — centro de atención entrante: perfiles de voz por agente, registro de transferencias y equipo humano
    """
    ALTER TABLE agents ADD COLUMN voice_rate INTEGER NOT NULL DEFAULT 0;
    ALTER TABLE agents ADD COLUMN call_prompt TEXT NOT NULL DEFAULT '';
    ALTER TABLE agents ADD COLUMN agent_code TEXT NOT NULL DEFAULT '';
    ALTER TABLE agents ADD COLUMN transfer_targets TEXT NOT NULL DEFAULT '[]';
    ALTER TABLE calls ADD COLUMN intents TEXT NOT NULL DEFAULT '[]';
    CREATE TABLE IF NOT EXISTS staff (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, role TEXT NOT NULL DEFAULT '', department TEXT,
        sip_username TEXT, enabled INTEGER NOT NULL DEFAULT 1, hours TEXT NOT NULL DEFAULT '',
        can_callback INTEGER NOT NULL DEFAULT 1, created_at REAL NOT NULL, updated_at REAL NOT NULL
    );
    """,
]


def connect() -> sqlite3.Connection:
    global _conn
    with _lock:
        if _conn is None:
            config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            _conn = sqlite3.connect(str(config.DB_PATH), check_same_thread=False, isolation_level=None)
            _conn.row_factory = sqlite3.Row
            _conn.execute("PRAGMA journal_mode=WAL")
            _conn.execute("PRAGMA foreign_keys=ON")
            _conn.execute("PRAGMA busy_timeout=5000")
            migrate(_conn)
        return _conn


def close() -> None:
    global _conn
    with _lock:
        if _conn is not None:
            _conn.close()
            _conn = None


def migrate(conn: sqlite3.Connection) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)")
    row = conn.execute("SELECT version FROM schema_version").fetchone()
    current = row[0] if row else 0
    for i, sql in enumerate(MIGRATIONS, start=1):
        if i > current:
            conn.executescript(sql)
            if row:
                conn.execute("UPDATE schema_version SET version=?", (i,))
            else:
                conn.execute("INSERT INTO schema_version(version) VALUES (?)", (i,))
                row = (i,)


def execute(sql: str, params: Iterable[Any] = ()) -> sqlite3.Cursor:
    with _lock:
        return connect().execute(sql, tuple(params))


def query(sql: str, params: Iterable[Any] = ()) -> List[Dict[str, Any]]:
    with _lock:
        return [dict(r) for r in connect().execute(sql, tuple(params)).fetchall()]


def one(sql: str, params: Iterable[Any] = ()) -> Optional[Dict[str, Any]]:
    with _lock:
        r = connect().execute(sql, tuple(params)).fetchone()
        return dict(r) if r else None


def scalar(sql: str, params: Iterable[Any] = ()) -> Any:
    with _lock:
        r = connect().execute(sql, tuple(params)).fetchone()
        return r[0] if r else None


def transaction():
    """Uso: with db.transaction(): ... (bloqueo + BEGIN/COMMIT)."""
    class _Tx:
        def __enter__(self):
            _lock.acquire()
            connect().execute("BEGIN IMMEDIATE")
            return self

        def __exit__(self, exc_type, exc, tb):
            try:
                connect().execute("ROLLBACK" if exc_type else "COMMIT")
            finally:
                _lock.release()
            return False
    return _Tx()


def next_id(prefix: str, width: int = 5) -> str:
    year = time.strftime("%Y")
    name = f"{prefix}-{year}"
    with _lock:
        c = connect()
        row = c.execute("SELECT value FROM counters WHERE name=?", (name,)).fetchone()
        val = (row[0] if row else 0) + 1
        c.execute("INSERT INTO counters(name,value) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (name, val))
    return f"{prefix}-{year}-{val:0{width}d}"


def get_setting(key: str) -> str:
    r = one("SELECT value FROM settings WHERE key=?", (key,))
    if r:
        return r["value"]
    return config.DEFAULTS.get(key, "")


def set_setting(key: str, value: Any) -> None:
    execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))


def setting_int(key: str) -> int:
    try:
        return int(get_setting(key))
    except ValueError:
        return int(config.DEFAULTS.get(key, "0"))


def jload(s: Optional[str], default: Any = None) -> Any:
    if s is None or s == "":
        return default
    try:
        return json.loads(s)
    except (ValueError, TypeError):
        return default


def jdump(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False)

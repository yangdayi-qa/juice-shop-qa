import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from utils.config_loader import PROJECT_ROOT

DEFAULT_DB_PATH = PROJECT_ROOT / "logs" / "platform.db"


def _connect(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """初始化测试平台执行记录表"""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS test_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                marker TEXT NOT NULL,
                status TEXT NOT NULL,
                passed INTEGER DEFAULT 0,
                xfailed INTEGER DEFAULT 0,
                failed INTEGER DEFAULT 0,
                duration_sec REAL DEFAULT 0.0,
                created_at TEXT NOT NULL,
                log_output TEXT DEFAULT ''
            )
            """
        )
        conn.commit()


def create_run(marker: str, db_path: Path = DEFAULT_DB_PATH) -> int:
    """创建一条 running 状态的执行记录，返回自增 run_id"""
    init_db(db_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO test_runs (marker, status, created_at) VALUES (?, 'running', ?)",
            (marker, now),
        )
        conn.commit()
        return int(cur.lastrowid)


def finish_run(
    run_id: int,
    status: str,
    passed: int,
    xfailed: int,
    failed: int,
    duration_sec: float,
    log_output: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> None:
    """回写执行结果、各状态计数、耗时与完整日志"""
    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE test_runs
            SET status = ?, passed = ?, xfailed = ?, failed = ?, duration_sec = ?, log_output = ?
            WHERE id = ?
            """,
            (status, passed, xfailed, failed, round(duration_sec, 2), log_output, run_id),
        )
        conn.commit()


def list_runs(limit: int = 20, db_path: Path = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """按时间倒序查询历史执行列表（列表不返回大段日志，减小网络传输）"""
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, marker, status, passed, xfailed, failed, duration_sec, created_at
            FROM test_runs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_run(run_id: int, db_path: Path = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    """查询单次执行完整详情（含完整终端日志）"""
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM test_runs WHERE id = ?", (run_id,)).fetchone()
        return dict(row) if row else None

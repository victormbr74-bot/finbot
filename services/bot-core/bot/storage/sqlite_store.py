import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional


class SQLiteStore:
    def __init__(self, path: str) -> None:
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    status TEXT,
                    started_at TEXT,
                    ended_at TEXT,
                    capital REAL,
                    pnl REAL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER,
                    symbol TEXT,
                    side TEXT,
                    qty REAL,
                    price REAL,
                    pnl REAL,
                    created_at TEXT
                )
                """
            )
            conn.commit()

    def start_session(self, capital: float) -> int:
        with sqlite3.connect(self.path) as conn:
            cursor = conn.execute(
                "INSERT INTO sessions (status, started_at, capital, pnl) VALUES (?, ?, ?, ?)",
                ("RUNNING", datetime.utcnow().isoformat(), capital, 0.0),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def end_session(self, session_id: int, pnl: float) -> None:
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "UPDATE sessions SET status=?, ended_at=?, pnl=? WHERE id=?",
                ("STOPPED", datetime.utcnow().isoformat(), pnl, session_id),
            )
            conn.commit()

    def record_order(self, session_id: int, symbol: str, side: str, qty: float, price: float, pnl: float) -> None:
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "INSERT INTO orders (session_id, symbol, side, qty, price, pnl, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (session_id, symbol, side, qty, price, pnl, datetime.utcnow().isoformat()),
            )
            conn.commit()

    def latest_session(self) -> Optional[dict]:
        with sqlite3.connect(self.path) as conn:
            cursor = conn.execute("SELECT id, status, started_at, ended_at, capital, pnl FROM sessions ORDER BY id DESC LIMIT 1")
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "id": row[0],
                "status": row[1],
                "started_at": row[2],
                "ended_at": row[3],
                "capital": row[4],
                "pnl": row[5],
            }

"""
SQLite persistence layer for the mini-CRM.

Uses the standard library sqlite3 module only — no ORM. Kept deliberately
simple and explicit so the data flow is easy to audit, which matters for a
tool that's going to hold real client and deal data.
"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    company     TEXT,
    email       TEXT,
    phone       TEXT,
    status      TEXT NOT NULL DEFAULT 'active',   -- active | archived
    notes       TEXT,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS deals (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER REFERENCES clients(id) ON DELETE SET NULL,
    title       TEXT NOT NULL,
    amount      REAL NOT NULL DEFAULT 0,
    status      TEXT NOT NULL DEFAULT 'open',     -- open | won | lost
    close_date  TEXT,
    notes       TEXT,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER REFERENCES clients(id) ON DELETE SET NULL,
    deal_id     INTEGER REFERENCES deals(id) ON DELETE SET NULL,
    title       TEXT NOT NULL,
    due_date    TEXT,
    done        INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_deals_client ON deals(client_id);
CREATE INDEX IF NOT EXISTS idx_tasks_client ON tasks(client_id);
CREATE INDEX IF NOT EXISTS idx_tasks_deal ON tasks(deal_id);
"""


class CRM:
    """Owns one SQLite file and every CRUD operation against it."""

    def __init__(self, db_path: str = "data/crm.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def _rows(cur) -> list[dict]:
        return [dict(r) for r in cur.fetchall()]

    # ---------- clients ----------------------------------------------

    def create_client(self, **fields) -> dict:
        now = _now()
        with self._connect() as conn:
            cur = conn.execute(
                """INSERT INTO clients (name, company, email, phone, status, notes, created_at, updated_at)
                   VALUES (:name, :company, :email, :phone, :status, :notes, :created_at, :updated_at)""",
                {
                    "name": fields["name"],
                    "company": fields.get("company"),
                    "email": fields.get("email"),
                    "phone": fields.get("phone"),
                    "status": fields.get("status", "active"),
                    "notes": fields.get("notes"),
                    "created_at": now,
                    "updated_at": now,
                },
            )
            new_id = cur.lastrowid
        # get_client opens its own connection — it must run after the block
        # above exits (which commits), otherwise it can't see the insert yet.
        return self.get_client(new_id)

    def get_client(self, client_id: int) -> Optional[dict]:
        with self._connect() as conn:
            cur = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def list_clients(self, status: Optional[str] = None, search: Optional[str] = None) -> list[dict]:
        query = "SELECT * FROM clients WHERE 1=1"
        params: list = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if search:
            query += " AND (name LIKE ? OR company LIKE ? OR email LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like, like])
        query += " ORDER BY created_at DESC"
        with self._connect() as conn:
            return self._rows(conn.execute(query, params))

    def update_client(self, client_id: int, **fields) -> Optional[dict]:
        if not fields:
            return self.get_client(client_id)
        fields["updated_at"] = _now()
        set_clause = ", ".join(f"{k} = :{k}" for k in fields)
        with self._connect() as conn:
            conn.execute(f"UPDATE clients SET {set_clause} WHERE id = :id", {**fields, "id": client_id})
        return self.get_client(client_id)

    def archive_client(self, client_id: int) -> Optional[dict]:
        return self.update_client(client_id, status="archived")

    def delete_client(self, client_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
            return cur.rowcount > 0

    # ---------- deals --------------------------------------------------

    def create_deal(self, **fields) -> dict:
        now = _now()
        with self._connect() as conn:
            cur = conn.execute(
                """INSERT INTO deals (client_id, title, amount, status, close_date, notes, created_at, updated_at)
                   VALUES (:client_id, :title, :amount, :status, :close_date, :notes, :created_at, :updated_at)""",
                {
                    "client_id": fields.get("client_id"),
                    "title": fields["title"],
                    "amount": fields.get("amount", 0),
                    "status": fields.get("status", "open"),
                    "close_date": fields.get("close_date"),
                    "notes": fields.get("notes"),
                    "created_at": now,
                    "updated_at": now,
                },
            )
            new_id = cur.lastrowid
        return self.get_deal(new_id)

    def get_deal(self, deal_id: int) -> Optional[dict]:
        with self._connect() as conn:
            cur = conn.execute("SELECT * FROM deals WHERE id = ?", (deal_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def list_deals(self, client_id: Optional[int] = None, status: Optional[str] = None,
                    search: Optional[str] = None) -> list[dict]:
        query = "SELECT * FROM deals WHERE 1=1"
        params: list = []
        if client_id is not None:
            query += " AND client_id = ?"
            params.append(client_id)
        if status:
            query += " AND status = ?"
            params.append(status)
        if search:
            query += " AND title LIKE ?"
            params.append(f"%{search}%")
        query += " ORDER BY created_at DESC"
        with self._connect() as conn:
            return self._rows(conn.execute(query, params))

    def update_deal(self, deal_id: int, **fields) -> Optional[dict]:
        if not fields:
            return self.get_deal(deal_id)
        fields["updated_at"] = _now()
        set_clause = ", ".join(f"{k} = :{k}" for k in fields)
        with self._connect() as conn:
            conn.execute(f"UPDATE deals SET {set_clause} WHERE id = :id", {**fields, "id": deal_id})
        return self.get_deal(deal_id)

    def delete_deal(self, deal_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM deals WHERE id = ?", (deal_id,))
            return cur.rowcount > 0

    # ---------- tasks ---------------------------------------------------

    def create_task(self, **fields) -> dict:
        now = _now()
        with self._connect() as conn:
            cur = conn.execute(
                """INSERT INTO tasks (client_id, deal_id, title, due_date, done, created_at, updated_at)
                   VALUES (:client_id, :deal_id, :title, :due_date, :done, :created_at, :updated_at)""",
                {
                    "client_id": fields.get("client_id"),
                    "deal_id": fields.get("deal_id"),
                    "title": fields["title"],
                    "due_date": fields.get("due_date"),
                    "done": int(fields.get("done", False)),
                    "created_at": now,
                    "updated_at": now,
                },
            )
            new_id = cur.lastrowid
        return self.get_task(new_id)

    def get_task(self, task_id: int) -> Optional[dict]:
        with self._connect() as conn:
            cur = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def list_tasks(self, client_id: Optional[int] = None, deal_id: Optional[int] = None,
                    done: Optional[bool] = None) -> list[dict]:
        query = "SELECT * FROM tasks WHERE 1=1"
        params: list = []
        if client_id is not None:
            query += " AND client_id = ?"
            params.append(client_id)
        if deal_id is not None:
            query += " AND deal_id = ?"
            params.append(deal_id)
        if done is not None:
            query += " AND done = ?"
            params.append(int(done))
        query += " ORDER BY (due_date IS NULL), due_date ASC"
        with self._connect() as conn:
            return self._rows(conn.execute(query, params))

    def set_task_done(self, task_id: int, done: bool) -> Optional[dict]:
        with self._connect() as conn:
            conn.execute(
                "UPDATE tasks SET done = ?, updated_at = ? WHERE id = ?",
                (int(done), _now(), task_id),
            )
        return self.get_task(task_id)

    def delete_task(self, task_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cur.rowcount > 0

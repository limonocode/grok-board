"""Accounts, device binding and per-user storage. Every read is scoped by user_id."""
from __future__ import annotations

import secrets
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS devices (device_id TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id));
CREATE TABLE IF NOT EXISTS bind_codes (code TEXT PRIMARY KEY, device_id TEXT NOT NULL, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS facts (user_id INTEGER NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
    PRIMARY KEY (user_id, key));
CREATE TABLE IF NOT EXISTS history (user_id INTEGER NOT NULL, ts REAL NOT NULL, role TEXT NOT NULL, text TEXT NOT NULL);
"""


class BindError(Exception):
    pass


class Store:
    def __init__(self, path: str = ":memory:", code_ttl_s: float = 300.0):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)
        self.code_ttl_s = code_ttl_s

    # users and devices
    def create_user(self, name: str) -> int:
        cur = self.db.execute("INSERT INTO users(name, created) VALUES (?, ?)", (name, time.time()))
        self.db.commit()
        return int(cur.lastrowid)

    def issue_bind_code(self, device_id: str, now: float | None = None) -> str:
        now = time.time() if now is None else now
        code = f"{secrets.randbelow(10**6):06d}"
        self.db.execute("INSERT OR REPLACE INTO bind_codes VALUES (?, ?, ?)", (code, device_id, now + self.code_ttl_s))
        self.db.commit()
        return code

    def bind_device(self, user_id: int, code: str, now: float | None = None) -> str:
        now = time.time() if now is None else now
        row = self.db.execute("SELECT device_id, expires FROM bind_codes WHERE code = ?", (code,)).fetchone()
        if row is None:
            raise BindError("unknown code")
        device_id, expires = row
        self.db.execute("DELETE FROM bind_codes WHERE code = ?", (code,))
        if now > expires:
            self.db.commit()
            raise BindError("code expired")
        self.db.execute("INSERT OR REPLACE INTO devices VALUES (?, ?)", (device_id, user_id))
        self.db.commit()
        return device_id

    def user_for_device(self, device_id: str) -> int | None:
        row = self.db.execute("SELECT user_id FROM devices WHERE device_id = ?", (device_id,)).fetchone()
        return None if row is None else int(row[0])

    # per-user memory
    def remember(self, user_id: int, key: str, value: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO facts VALUES (?, ?, ?)", (user_id, key, value))
        self.db.commit()

    def facts(self, user_id: int) -> dict[str, str]:
        return dict(self.db.execute("SELECT key, value FROM facts WHERE user_id = ?", (user_id,)).fetchall())

    def forget(self, user_id: int, key: str | None = None) -> None:
        if key is None:
            self.db.execute("DELETE FROM facts WHERE user_id = ?", (user_id,))
        else:
            self.db.execute("DELETE FROM facts WHERE user_id = ? AND key = ?", (user_id, key))
        self.db.commit()

    def add_turn(self, user_id: int, role: str, text: str) -> None:
        self.db.execute("INSERT INTO history VALUES (?, ?, ?, ?)", (user_id, time.time(), role, text))
        self.db.commit()

    def history(self, user_id: int, limit: int = 20) -> list[tuple[str, str]]:
        rows = self.db.execute(
            "SELECT role, text FROM history WHERE user_id = ? ORDER BY ts DESC LIMIT ?", (user_id, limit)
        ).fetchall()
        return list(reversed(rows))

    def export(self, user_id: int) -> dict:
        return {"facts": self.facts(user_id), "history": self.history(user_id, limit=10**6)}

    def delete_user_data(self, user_id: int) -> None:
        for table in ("facts", "history"):
            self.db.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
        self.db.execute("UPDATE devices SET user_id = NULL WHERE user_id = ?", (user_id,))
        self.db.commit()

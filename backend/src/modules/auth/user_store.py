"""SQLite-backed users and revoked-token list (no other database exists yet)."""
import re
import sqlite3
import threading
import time
from dataclasses import dataclass

from modules.auth.security import hash_password

# Same alphabet SpiceDB accepts for object ids, since user_id becomes `user:<id>` there.
USER_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_|=+/\-]{1,64}$")


class UserExistsError(Exception):
    pass


@dataclass(frozen=True)
class User:
    user_id: str
    password_hash: str
    is_active: bool


class UserStore:
    def __init__(self, path: str = ":memory:"):
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock, self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    password_hash TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS revoked_tokens (
                    jti TEXT PRIMARY KEY,
                    expires_at INTEGER NOT NULL
                );
                """
            )

    def create_user(self, user_id: str, password: str) -> None:
        if not USER_ID_PATTERN.match(user_id):
            raise ValueError("user_id must be 1-64 characters from [a-zA-Z0-9_|=+/-]")
        password_hash = hash_password(password)
        try:
            with self._lock, self._conn:
                self._conn.execute(
                    "INSERT INTO users (user_id, password_hash) VALUES (?, ?)",
                    (user_id, password_hash),
                )
        except sqlite3.IntegrityError:
            raise UserExistsError(f"User '{user_id}' already exists")

    def get_user(self, user_id: str) -> User | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT user_id, password_hash, is_active FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return User(row[0], row[1], bool(row[2])) if row else None

    def list_users(self) -> list[User]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT user_id, password_hash, is_active FROM users ORDER BY user_id"
            ).fetchall()
        return [User(r[0], r[1], bool(r[2])) for r in rows]

    def set_active(self, user_id: str, active: bool) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE users SET is_active = ? WHERE user_id = ?", (int(active), user_id)
            )

    def revoke_token(self, jti: str, expires_at: int) -> None:
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM revoked_tokens WHERE expires_at < ?", (int(time.time()),))
            self._conn.execute(
                "INSERT OR IGNORE INTO revoked_tokens (jti, expires_at) VALUES (?, ?)",
                (jti, int(expires_at)),
            )

    def is_revoked(self, jti: str) -> bool:
        with self._lock:
            return (
                self._conn.execute(
                    "SELECT 1 FROM revoked_tokens WHERE jti = ?", (jti,)
                ).fetchone()
                is not None
            )

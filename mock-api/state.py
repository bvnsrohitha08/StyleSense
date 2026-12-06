"""In-memory temporary state for the standalone StyleSense mock API."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import secrets

from auth import hash_password

FIXTURES_PATH = Path(__file__).resolve().parent / "fixtures" / "users.json"


@dataclass
class MockUser:
    """In-memory user record (never persisted to disk)."""

    id: str
    full_name: str
    email: str
    password_hash: str


class MockAuthState:
    """Ephemeral in-memory store seeded from fictional JSON fixtures."""

    def __init__(self) -> None:
        self.users_by_id: dict[str, MockUser] = {}
        self.user_id_by_email: dict[str, str] = {}
        self.revoked_jtis: set[str] = set()
        self.reset_tokens: dict[str, str] = {}
        self._counter = 0
        self.reset()

    def reset(self) -> None:
        """Restore clean in-memory fixture state (used on startup and in tests)."""
        self.users_by_id.clear()
        self.user_id_by_email.clear()
        self.revoked_jtis.clear()
        self.reset_tokens.clear()
        self._counter = 0

        raw_users = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
        for entry in raw_users:
            email = str(entry["email"]).strip().lower()
            user = MockUser(
                id=str(entry["id"]),
                full_name=str(entry["full_name"]).strip(),
                email=email,
                password_hash=hash_password(str(entry["demo_key"])),
            )
            self.users_by_id[user.id] = user
            self.user_id_by_email[email] = user.id

    def get_by_email(self, email: str) -> MockUser | None:
        normalized = email.strip().lower()
        uid = self.user_id_by_email.get(normalized)
        return self.users_by_id.get(uid) if uid else None

    def get_by_id(self, user_id: str) -> MockUser | None:
        return self.users_by_id.get(user_id)

    def register_user(self, *, full_name: str, email: str, password: str) -> MockUser:
        normalized = email.strip().lower()
        if normalized in self.user_id_by_email:
            raise ValueError("An account with this email already exists.")
        self._counter += 1
        uid = f"mock-user-{self._counter}"
        user = MockUser(
            id=uid,
            full_name=full_name.strip(),
            email=normalized,
            password_hash=hash_password(password),
        )
        self.users_by_id[uid] = user
        self.user_id_by_email[normalized] = uid
        return user

    def issue_reset_token(self, email: str) -> str | None:
        user = self.get_by_email(email)
        if user is None:
            return None
        token = f"mock-reset-{secrets.token_hex(8)}"
        self.reset_tokens[token] = user.id
        return token

    def consume_reset_token(self, token: str, new_password: str) -> bool:
        uid = self.reset_tokens.pop(token, None)
        if uid is None:
            return False
        user = self.users_by_id.get(uid)
        if user is None:
            return False
        user.password_hash = hash_password(new_password)
        return True


mock_state = MockAuthState()

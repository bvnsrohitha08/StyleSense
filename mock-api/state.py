"""In-memory temporary state for the standalone StyleSense mock API."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import secrets
from typing import Any

from auth import hash_password

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
USERS_FIXTURES_PATH = FIXTURES_DIR / "users.json"
CATALOGS_FIXTURES_PATH = FIXTURES_DIR / "catalogs.json"


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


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

        self.aesthetics: dict[int, dict[str, Any]] = {}
        self.brands: dict[int, dict[str, Any]] = {}
        self.style_dna_by_user: dict[str, dict[str, Any]] = {}
        self.preferences_by_user: dict[str, dict[str, Any]] = {}
        self.closet_by_id: dict[int, dict[str, Any]] = {}
        self.outfits_by_id: dict[int, dict[str, Any]] = {}

        self._user_counter = 0
        self._closet_counter = 0
        self._outfit_counter = 0
        self.reset()

    def _default_style_dna(self) -> dict[str, Any]:
        return {
            "user_type": None,
            "preferred_colors": [],
            "style_description": None,
            "aesthetic_ids": [],
            "updated_at": _utc_iso(),
        }

    def _default_preferences(self) -> dict[str, Any]:
        return {
            "preferred_fabrics": [],
            "preferred_fit": None,
            "comfort_preferences": {},
            "budget_min": None,
            "budget_max": None,
            "currency": "INR",
            "brand_ids": [],
            "updated_at": _utc_iso(),
        }

    def reset(self) -> None:
        """Restore clean in-memory fixture state (used on startup and in tests)."""
        self.users_by_id.clear()
        self.user_id_by_email.clear()
        self.revoked_jtis.clear()
        self.reset_tokens.clear()
        self.aesthetics.clear()
        self.brands.clear()
        self.style_dna_by_user.clear()
        self.preferences_by_user.clear()
        self.closet_by_id.clear()
        self.outfits_by_id.clear()

        self._user_counter = 0
        self._closet_counter = 0
        self._outfit_counter = 0

        raw_users = json.loads(USERS_FIXTURES_PATH.read_text(encoding="utf-8"))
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
            self.style_dna_by_user[user.id] = self._default_style_dna()
            self.preferences_by_user[user.id] = self._default_preferences()

        catalogs = json.loads(CATALOGS_FIXTURES_PATH.read_text(encoding="utf-8"))
        for aes in catalogs.get("aesthetics", []):
            self.aesthetics[int(aes["id"])] = dict(aes)
        for brand in catalogs.get("brands", []):
            self.brands[int(brand["id"])] = dict(brand)

        for uid, dna in catalogs.get("style_dna", {}).items():
            if uid in self.users_by_id:
                self.style_dna_by_user[uid] = {
                    "user_type": dna.get("user_type"),
                    "preferred_colors": list(dna.get("preferred_colors", [])),
                    "style_description": dna.get("style_description"),
                    "aesthetic_ids": list(dna.get("aesthetic_ids", [])),
                    "updated_at": _utc_iso(),
                }

        for uid, pref in catalogs.get("preferences", {}).items():
            if uid in self.users_by_id:
                self.preferences_by_user[uid] = {
                    "preferred_fabrics": list(pref.get("preferred_fabrics", [])),
                    "preferred_fit": pref.get("preferred_fit"),
                    "comfort_preferences": dict(pref.get("comfort_preferences", {})),
                    "budget_min": pref.get("budget_min"),
                    "budget_max": pref.get("budget_max"),
                    "currency": pref.get("currency", "INR"),
                    "brand_ids": list(pref.get("brand_ids", [])),
                    "updated_at": _utc_iso(),
                }

        now = _utc_iso()
        for item in catalogs.get("closet_items", []):
            item_id = int(item["id"])
            self._closet_counter = max(self._closet_counter, item_id)
            self.closet_by_id[item_id] = {
                "id": item_id,
                "user_id": str(item["user_id"]),
                "name": str(item["name"]),
                "category": str(item["category"]),
                "color": item.get("color"),
                "fabric": item.get("fabric"),
                "brand_id": item.get("brand_id"),
                "size": item.get("size"),
                "image_url": item.get("image_url"),
                "tags": list(item.get("tags", [])),
                "is_active": bool(item.get("is_active", True)),
                "created_at": now,
                "updated_at": now,
            }

        for outfit in catalogs.get("outfits", []):
            outfit_id = int(outfit["id"])
            self._outfit_counter = max(self._outfit_counter, outfit_id)
            fb = outfit.get("feedback")
            self.outfits_by_id[outfit_id] = {
                "id": outfit_id,
                "user_id": str(outfit["user_id"]),
                "name": str(outfit["name"]),
                "occasion": outfit.get("occasion"),
                "clothing_item_ids": list(outfit.get("clothing_item_ids", [])),
                "ai_reasoning": outfit.get("ai_reasoning"),
                "is_saved": bool(outfit.get("is_saved", False)),
                "is_mock": True,
                "source": "mock-deterministic-engine",
                "feedback": (
                    {
                        "rating": int(fb["rating"]),
                        "comments": fb.get("comments"),
                        "updated_at": now,
                    }
                    if isinstance(fb, dict)
                    else None
                ),
                "created_at": now,
                "updated_at": now,
            }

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
        self._user_counter += 1
        uid = f"mock-user-{self._user_counter}"
        user = MockUser(
            id=uid,
            full_name=full_name.strip(),
            email=normalized,
            password_hash=hash_password(password),
        )
        self.users_by_id[uid] = user
        self.user_id_by_email[normalized] = uid
        self.style_dna_by_user[uid] = self._default_style_dna()
        self.preferences_by_user[uid] = self._default_preferences()
        return user

    def next_closet_id(self) -> int:
        self._closet_counter += 1
        return self._closet_counter

    def next_outfit_id(self) -> int:
        self._outfit_counter += 1
        return self._outfit_counter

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

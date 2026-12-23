"""Admin login. Only a salted password hash is stored, never the password."""

import hashlib
import hmac
import secrets
import time

from src.storage import load_json, save_json

SESSION_SECONDS = 60 * 60


def hash_password(password, salt):
    result = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000)
    return result.hex()


class Auth:
    def __init__(self, path):
        self.path = path
        self.sessions = {}        # token -> expiry time
        self.failures = 0
        self.locked_until = 0

    def is_set_up(self):
        return self.path.exists()

    def create_admin(self, user_id, password):
        salt = secrets.token_hex(16)
        save_json(self.path, {
            "user_id": user_id,
            "salt": salt,
            "password_hash": hash_password(password, salt),
        })

    def login(self, user_id, password):
        """Return a session token, or None. Locks for 60s after 5 failures."""
        if time.time() < self.locked_until:
            return None
        admin = load_json(self.path)
        if admin is None:
            return None
        good_user = hmac.compare_digest(user_id.encode(), admin["user_id"].encode())
        attempt = hash_password(password, admin["salt"])
        good_password = hmac.compare_digest(attempt, admin["password_hash"])
        if good_user and good_password:
            self.failures = 0
            token = secrets.token_urlsafe(32)
            self.sessions[token] = time.time() + SESSION_SECONDS
            return token
        self.failures += 1
        if self.failures >= 5:
            self.failures = 0
            self.locked_until = time.time() + 60
        return None

    def is_valid(self, token):
        return token is not None and self.sessions.get(token, 0) > time.time()

    def logout(self, token):
        self.sessions.pop(token, None)

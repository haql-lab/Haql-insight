from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64


_VAULT_DIR = Path.home() / ".config" / "haql-insight"
_VAULT_FILE = _VAULT_DIR / "vault.enc"
_KEY_FILE = _VAULT_DIR / "vault.key"


def _derive_key(master: str) -> bytes:
    salt = b"haql-insight-vault-salt-2024"
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=600000)
    return base64.urlsafe_b64encode(kdf.derive(master.encode()))


class KeyVault:
    def __init__(self, master_key: Optional[str] = None):
        self._vault_dir = _VAULT_DIR
        self._vault_dir.mkdir(parents=True, exist_ok=True)
        if master_key:
            self._key = _derive_key(master_key)
        elif _KEY_FILE.exists():
            self._key = _KEY_FILE.read_bytes()
        else:
            self._key = Fernet.generate_key()
            _KEY_FILE.write_bytes(self._key)
            _KEY_FILE.chmod(0o600)

    def _load(self) -> dict:
        if not _VAULT_FILE.exists():
            return {}
        try:
            f = Fernet(self._key)
            data = _VAULT_FILE.read_bytes()
            decrypted = f.decrypt(data)
            return json.loads(decrypted)
        except Exception:
            return {}

    def _save(self, data: dict):
        f = Fernet(self._key)
        encrypted = f.encrypt(json.dumps(data).encode())
        _VAULT_FILE.write_bytes(encrypted)

    def set(self, key: str, value: str):
        data = self._load()
        data[key] = value
        self._save(data)

    def get(self, key: str) -> Optional[str]:
        data = self._load()
        return data.get(key)

    def delete(self, key: str):
        data = self._load()
        data.pop(key, None)
        self._save(data)

    def list_keys(self) -> list[str]:
        return list(self._load().keys())

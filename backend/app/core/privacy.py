from __future__ import annotations

import hashlib


def hash_person_key(person_key: str, salt: str) -> str:
    payload = f"{salt}:{person_key}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

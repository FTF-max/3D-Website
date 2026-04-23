"""Thin wrapper around Emergent object storage. One session, many uploads."""
from __future__ import annotations

import os
import logging
import requests
from typing import Optional, Tuple

STORAGE_URL = "https://integrations.emergentagent.com/objstore/api/v1/storage"
EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY", "")
APP_NAME = os.environ.get("STORAGE_APP_NAME", "fromthefarmer")

logger = logging.getLogger(__name__)

_storage_key: Optional[str] = None


def init() -> Optional[str]:
    """Init once per process. Returns a session key, or None if unavailable."""
    global _storage_key
    if _storage_key:
        return _storage_key
    if not EMERGENT_KEY:
        logger.warning("[ftf-event] storage_init_skipped reason=no_emergent_key")
        return None
    try:
        resp = requests.post(
            f"{STORAGE_URL}/init",
            json={"emergent_key": EMERGENT_KEY},
            timeout=30,
        )
        resp.raise_for_status()
        _storage_key = resp.json()["storage_key"]
        logger.info("[ftf-event] storage_initialized app=%s", APP_NAME)
        return _storage_key
    except Exception as exc:  # noqa: BLE001
        logger.error("[ftf-event] storage_init_failed error=%s", exc)
        return None


def is_available() -> bool:
    return bool(_storage_key or init())


def put_object(path: str, data: bytes, content_type: str) -> dict:
    key = init()
    if not key:
        raise RuntimeError("Storage not available")
    resp = requests.put(
        f"{STORAGE_URL}/objects/{path}",
        headers={"X-Storage-Key": key, "Content-Type": content_type},
        data=data,
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()


def get_object(path: str) -> Tuple[bytes, str]:
    key = init()
    if not key:
        raise RuntimeError("Storage not available")
    resp = requests.get(
        f"{STORAGE_URL}/objects/{path}",
        headers={"X-Storage-Key": key},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.content, resp.headers.get("Content-Type", "application/octet-stream")

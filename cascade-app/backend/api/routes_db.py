from __future__ import annotations
import logging
import re
import uuid

from fastapi import APIRouter
from pydantic import BaseModel, Field, field_validator

from backend.config import settings
from backend.db.hana_client import HanaClient, HanaConnectionError

logger = logging.getLogger(__name__)
router = APIRouter(tags=["db"])

# In-memory connection store (single-user desktop app)
_client: HanaClient | None = None

# Hostname or IPv4 — reject URLs, paths, and shell metacharacters.
_HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.\-]{0,253}$")


class ConnectRequest(BaseModel):
    host: str
    port: int = Field(ge=1, le=65535)
    user: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("host")
    @classmethod
    def _check_host(cls, v: str) -> str:
        if not _HOST_RE.match(v):
            raise ValueError("invalid host (expected hostname or IPv4)")
        return v


class ConnectResponse(BaseModel):
    success: bool
    message: str


@router.post("/connect", response_model=ConnectResponse)
def connect_db(req: ConnectRequest):
    global _client
    try:
        client = HanaClient(host=req.host, port=req.port,
                            user=req.user, password=req.password,
                            ssl_validate=settings.hana_ssl_validate)
        client.connect()
        _client = client
        return ConnectResponse(success=True, message="Connected to HANA DB")
    except HanaConnectionError as e:
        # HanaConnectionError wraps the driver's own message; surface it
        # so users can act on typos / firewall issues.
        return ConnectResponse(success=False, message=str(e))
    except Exception:
        err_id = uuid.uuid4().hex[:8]
        logger.exception("unexpected DB connect failure [ref=%s]", err_id)
        return ConnectResponse(
            success=False,
            message=f"unexpected error (ref {err_id}) — see server log",
        )


@router.get("/test")
def test_connection():
    global _client
    if _client and _client.is_connected():
        try:
            df = _client.query("SELECT 1 AS OK FROM DUMMY")
            return {"connected": True, "result": int(df["OK"].iloc[0])}
        except Exception:
            err_id = uuid.uuid4().hex[:8]
            logger.exception("DB test query failed [ref=%s]", err_id)
            return {
                "connected": False,
                "error": f"query failed (ref {err_id}) — see server log",
            }
    return {"connected": False, "error": "No active connection"}


@router.post("/disconnect")
def disconnect_db():
    global _client
    if _client:
        _client.disconnect()
        _client = None
    return {"success": True}


def get_client() -> HanaClient | None:
    return _client

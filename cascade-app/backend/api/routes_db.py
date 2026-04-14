from __future__ import annotations
from fastapi import APIRouter
from pydantic import BaseModel
from backend.db.hana_client import HanaClient, HanaConnectionError

router = APIRouter(tags=["db"])

# In-memory connection store (single-user desktop app)
_client: HanaClient | None = None


class ConnectRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str


class ConnectResponse(BaseModel):
    success: bool
    message: str


@router.post("/connect", response_model=ConnectResponse)
def connect_db(req: ConnectRequest):
    global _client
    try:
        client = HanaClient(host=req.host, port=req.port,
                            user=req.user, password=req.password)
        client.connect()
        _client = client
        return ConnectResponse(success=True, message="Connected to HANA DB")
    except HanaConnectionError as e:
        return ConnectResponse(success=False, message=str(e))


@router.get("/test")
def test_connection():
    global _client
    if _client and _client.is_connected():
        try:
            df = _client.query("SELECT 1 AS OK FROM DUMMY")
            return {"connected": True, "result": int(df["OK"].iloc[0])}
        except Exception as e:
            return {"connected": False, "error": str(e)}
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

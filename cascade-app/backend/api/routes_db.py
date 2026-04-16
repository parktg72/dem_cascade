from __future__ import annotations
import logging
from fastapi import APIRouter
from pydantic import BaseModel, field_validator
from backend.db.hana_client import HanaClient, HanaConnectionError

router = APIRouter(tags=["db"])
logger = logging.getLogger(__name__)

_client: HanaClient | None = None


class ConnectRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str

    @field_validator("host")
    @classmethod
    def host_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("호스트 주소를 입력하세요.")
        return v.strip()

    @field_validator("port")
    @classmethod
    def port_range(cls, v: int) -> int:
        if not (1 <= v <= 65535):
            raise ValueError("포트 번호는 1~65535 범위여야 합니다.")
        return v

    @field_validator("user")
    @classmethod
    def user_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("사용자 이름을 입력하세요.")
        return v.strip()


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
        return ConnectResponse(success=True, message="DB 연결 성공")
    except HanaConnectionError as e:
        logger.error("HANA connection failed: %s", e)
        return ConnectResponse(
            success=False,
            message="DB 연결 실패: 호스트 주소, 포트, 인증 정보를 확인하세요.",
        )


@router.get("/test")
def test_connection():
    global _client
    if _client and _client.is_connected():
        try:
            df = _client.query("SELECT 1 AS OK FROM DUMMY")
            return {"connected": True, "result": int(df["OK"].iloc[0])}
        except Exception as e:
            logger.error("HANA test query failed: %s", e)
            return {"connected": False, "error": "연결 테스트 실패: DB 상태를 확인하세요."}
    return {"connected": False, "error": "DB에 연결되어 있지 않습니다."}


@router.post("/disconnect")
def disconnect_db():
    global _client
    if _client:
        _client.disconnect()
        _client = None
    return {"success": True}


def get_client() -> HanaClient | None:
    return _client

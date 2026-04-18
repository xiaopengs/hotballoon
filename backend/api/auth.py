"""
Mock WeChat mini-program auth endpoints.
TODO: Replace with real WeChat API calls (code2session) in production.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import uuid
import time

router = APIRouter()

# In-memory session store (use Redis in production)
_sessions: dict = {}


class LoginRequest(BaseModel):
    code: str = ""  # WeChat login code from wx.login()


class LoginResponseData(BaseModel):
    session_key: str
    openid: str
    token: str  # Custom session token for API auth


class LoginResponse(BaseModel):
    code: int = 0
    data: LoginResponseData


@router.post("/auth/login", response_model=LoginResponse)
async def wechat_login(req: LoginRequest):
    """
    Mock WeChat login endpoint.

    In production, exchange `code` for openid/session_key via:
      https://api.weixin.qq.com/sns/jscode2session?appid=APPID&secret=SECRET&js_code=CODE&grant_type=authorization_code

    For now, returns a mock session so the mini-program frontend can proceed with development.
    """
    if not req.code:
        raise HTTPException(status_code=400, detail="code is required")

    # --- Production implementation outline ---
    # async with httpx.AsyncClient() as client:
    #     resp = await client.get(
    #         "https://api.weixin.qq.com/sns/jscode2session",
    #         params={
    #             "appid": WECHAT_APP_ID,
    #             "secret": WECHAT_APP_SECRET,
    #             "js_code": req.code,
    #             "grant_type": "authorization_code",
    #         },
    #     )
    #     data = resp.json()
    #     openid = data.get("openid")
    #     session_key = data.get("session_key")
    # --- End production outline ---

    # Mock response for development
    openid = f"mock_openid_{uuid.uuid4().hex[:8]}"
    session_key = uuid.uuid4().hex
    token = f"tok_{uuid.uuid4().hex}"

    _sessions[token] = {
        "openid": openid,
        "session_key": session_key,
        "created_at": time.time(),
    }

    return LoginResponse(
        code=0,
        data=LoginResponseData(
            session_key=session_key,
            openid=openid,
            token=token,
        ),
    )


class AuthStatusResponse(BaseModel):
    code: int = 0
    data: dict


@router.get("/auth/status")
async def auth_status(token: str):
    """Check if a session token is valid."""
    session = _sessions.get(token)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    age_seconds = time.time() - session["created_at"]
    return {
        "code": 0,
        "data": {
            "openid": session["openid"],
            "age_seconds": round(age_seconds, 1),
        },
    }

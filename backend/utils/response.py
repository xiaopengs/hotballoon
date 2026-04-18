from typing import Any, Optional, Dict, TypeVar, Generic
from pydantic import BaseModel


class ApiResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = "success"
    data: Optional[Any] = None


def api_response(data: Any = None, code: int = 0, message: str = "success") -> Dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "data": data,
    }

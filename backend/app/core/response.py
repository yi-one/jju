"""统一响应结构：{code, message, data}。"""
from typing import Any


def ok(data: Any = None, message: str = "ok") -> dict:
    return {"code": 0, "message": message, "data": data}


def ok_page(items: list, page: int, page_size: int, total: int) -> dict:
    return ok(
        {
            "page": page,
            "page_size": page_size,
            "total": total,
            "list": items,
        }
    )


def fail(code: int, message: str) -> dict:
    return {"code": code, "message": message, "data": None}

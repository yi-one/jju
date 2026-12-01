"""IP 白名单中间件：请求链路最前端校验来源 IP。

规则：
- 优先解析 X-Forwarded-For 第一段（受 IP_TRUST_FORWARDED 控制），否则用直连地址；
- 支持单个 IP 与 CIDR 网段（127.0.0.1/32、192.168.0.0/16 这类写法）；
- 未命中返回 403，响应体与业务接口保持同一结构。
"""
import ipaddress

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings


class IPWhitelistMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.enabled = settings.IP_WHITELIST_ENABLED
        self.networks = []
        for item in settings.allowed_networks:
            try:
                self.networks.append(ipaddress.ip_network(item, strict=False))
            except ValueError:
                continue

    def _client_ip(self, request: Request) -> str:
        if settings.IP_TRUST_FORWARDED:
            forwarded = request.headers.get("x-forwarded-for")
            if forwarded:
                return forwarded.split(",")[0].strip()
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
        return request.client.host if request.client else "unknown"

    def _allowed(self, raw_ip: str) -> bool:
        if not self.networks:
            return True
        try:
            ip = ipaddress.ip_address(raw_ip)
        except ValueError:
            return False
        # IPv4 映射地址（::ffff:127.0.0.1）归一化
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        return any(ip in net for net in self.networks)

    async def dispatch(self, request: Request, call_next):
        if not self.enabled:
            request.state.client_ip = self._client_ip(request)
            return await call_next(request)

        client_ip = self._client_ip(request)
        request.state.client_ip = client_ip
        if not self._allowed(client_ip):
            return JSONResponse(
                status_code=403,
                content={
                    "code": 403,
                    "message": "当前网络不在校园网白名单内，无法访问本平台，请连接校园网后重试",
                    "data": {"ip": client_ip},
                },
            )
        return await call_next(request)

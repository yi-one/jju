"""Token 失效名单。

- 本地开发：内存实现（TOKEN_STORE=memory），进程重启后自动清空；
- 服务器部署：Redis 实现（TOKEN_STORE=redis），多进程 / 重启后仍生效。
"""
import hashlib
import logging
import threading
import time

from app.core.config import settings

logger = logging.getLogger("jju.token_store")

_lock = threading.Lock()
_revoked: dict[str, float] = {}  # token -> 过期时间戳
_redis_client = None
_redis_disabled = False


def _key(token: str) -> str:
    return "jju:token:revoked:" + hashlib.sha256(token.encode("utf-8")).hexdigest()


def _get_redis():
    global _redis_client, _redis_disabled
    if _redis_disabled:
        return None
    if _redis_client is None:
        try:
            import redis

            _redis_client = redis.Redis.from_url(
                settings.REDIS_URL, decode_responses=True, socket_timeout=1.5
            )
            _redis_client.ping()
        except Exception as exc:  # pragma: no cover - 依赖部署环境
            logger.warning("Redis 不可用，Token 失效名单降级为内存实现：%s", exc)
            _redis_client = None
            _redis_disabled = True
    return _redis_client


def _use_redis() -> bool:
    return settings.TOKEN_STORE == "redis" and _get_redis() is not None


def revoke(token: str, ttl_seconds: int) -> None:
    if ttl_seconds <= 0:
        return
    if _use_redis():
        try:
            _get_redis().setex(_key(token), ttl_seconds, "1")
            return
        except Exception as exc:  # pragma: no cover
            logger.warning("写入 Redis 失效名单失败，降级内存：%s", exc)
    with _lock:
        _revoked[token] = time.time() + ttl_seconds
        _cleanup_locked()


def is_revoked(token: str) -> bool:
    if _use_redis():
        try:
            return _get_redis().exists(_key(token)) == 1
        except Exception as exc:  # pragma: no cover
            logger.warning("查询 Redis 失效名单失败，降级内存：%s", exc)
    with _lock:
        _cleanup_locked()
        return token in _revoked


def _cleanup_locked() -> None:
    now = time.time()
    stale = [t for t, expire in _revoked.items() if expire <= now]
    for t in stale:
        _revoked.pop(t, None)


def store_name() -> str:
    return settings.TOKEN_STORE

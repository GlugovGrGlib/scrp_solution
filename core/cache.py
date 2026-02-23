"""Redis caching and rate limiting."""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING, Any

import redis

from core.config import settings

if TYPE_CHECKING:
    from redis import Redis

# Lua script for atomic rate limiting (incr + expire in one operation)
RATE_LIMIT_SCRIPT = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return current
"""


class RedisCache:
    """Redis client for caching and rate limiting."""

    def __init__(self, client: Redis[str] | None = None) -> None:
        """
        Initialize cache with optional client injection for testing.

        Args:
            client: Optional Redis client. If None, creates from settings.
        """
        self._client = client
        self._rate_limit_sha: str | None = None

    @property
    def client(self) -> Redis[str]:
        """Lazy connection initialization."""
        if self._client is None:
            self._client = redis.from_url(settings.redis_url, decode_responses=True)
        return self._client

    def get(self, key: str) -> dict[str, Any] | None:
        """Get cached JSON value."""
        data = self.client.get(key)
        return json.loads(data) if data else None

    def set(self, key: str, value: dict[str, Any], ttl: int | None = None) -> None:
        """Cache JSON value with optional TTL."""
        ttl = ttl or settings.cache_ttl_seconds
        self.client.setex(key, ttl, json.dumps(value))

    def rate_limit(self, key: str, limit: int, window_seconds: int | None = None) -> bool:
        """
        Check rate limit atomically. Returns True if within limit.

        Uses Lua script to ensure incr and expire are atomic.
        """
        window = window_seconds or settings.rate_limit_window_seconds
        if self._rate_limit_sha is None:
            self._rate_limit_sha = self.client.script_load(RATE_LIMIT_SCRIPT)
        current = self.client.evalsha(self._rate_limit_sha, 1, key, window)
        return int(current) <= limit

    def close(self) -> None:
        """Close Redis connection."""
        if self._client:
            self._client.close()
            self._client = None


def cache_key(prefix: str, identifier: str) -> str:
    """Generate cache key from prefix and identifier."""
    id_hash = hashlib.sha256(identifier.encode()).hexdigest()[:16]
    return f"{prefix}:{id_hash}"


# Module-level cache instance with proper lifecycle
_cache: RedisCache | None = None


def get_cache() -> RedisCache | None:
    """
    Get the module-level cache instance.

    Returns None if Redis is unavailable.
    """
    global _cache
    if _cache is None:
        try:
            _cache = RedisCache()
            _cache.client.ping()
        except redis.ConnectionError:
            _cache = None
    return _cache


def close_cache() -> None:
    """Close the module-level cache connection."""
    global _cache
    if _cache:
        _cache.close()
        _cache = None


# Backward compatibility alias
def create_cache() -> RedisCache | None:
    """Create cache instance. Alias for get_cache()."""
    return get_cache()

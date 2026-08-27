# Redis Client sozlamalari
import redis.asyncio as aioredis

REDIS_URL = "redis://localhost:6379"
CACHE_TTL = 300  # sekund

redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)


def product_cache_key(product_id: int) -> str:
    return f"product:{product_id}"

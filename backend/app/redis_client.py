import redis.asyncio as redis
from contextlib import asynccontextmanager
from fastapi import FastAPI

redis_client: redis.Redis | None = None

async def init_redis():
    global redis_client
    redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True)

async def close_redis():
    global redis_client
    if redis_client:
        await redis_client.aclose()
    redis_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_redis()
    yield
    await close_redis()
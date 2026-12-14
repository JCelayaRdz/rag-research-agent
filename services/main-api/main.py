import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import psycopg
from fastapi import APIRouter, FastAPI, Request, Response, status
from psycopg_pool import AsyncConnectionPool, PoolTimeout

from auth.router import router as auth_router
from auth.security import get_dummy_hash
from logger_config import setup_logging
from settings import get_settings

settings = get_settings()

setup_logging(log_level=settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

READY_TIMEOUT_SECONDS = 2.0


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    pool = AsyncConnectionPool(
        conninfo=settings.DATABASE_URL,
        min_size=2,
        max_size=8,
        check=AsyncConnectionPool.check_connection,
        open=False,
        kwargs={"autocommit": True},
    )
    await pool.open()
    await pool.wait()
    app.state.db_pool = pool

    # Computed here so the first failed login does not pay for it (timing).
    get_dummy_hash()

    try:
        yield
    finally:
        await pool.close()

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(auth_router)

app = FastAPI(
    version=settings.API_VERSION,
    lifespan=lifespan
)
app.include_router(api_v1)

@app.get(
    "/health",
    responses={
        status.HTTP_200_OK: {
            "description": "API is healthy",
            "content": {
                "application/json": {
                    "example": {"msg": "ok"}
                }
            }
        }
    }
)
def health() -> dict[str, str]:
    return {"msg": "ok"}

@app.get(
    "/ready",
    responses={
        status.HTTP_200_OK: {
            "description": "The database is reachable.",
            "content": {
                "application/json": {
                    "example": {"msg": "ready"}
                }
            }
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "description": "The database is not reachable.",
            "content": {
                "application/json": {
                    "example": {"msg": "not_ready"}
                }
            }
        }
    }
)
async def ready(request: Request, response: Response) -> dict[str, str]:
    # The connection is taken here, not through the get_db dependency: a
    # dependency failing would be a 500 before this code runs, not a 503.
    pool: AsyncConnectionPool = request.app.state.db_pool
    try:
        async with pool.connection(timeout=READY_TIMEOUT_SECONDS) as conn:
            await conn.execute("SELECT 1")
    except (PoolTimeout, psycopg.OperationalError) as e:
        logger.error("Database is not reachable: %s", e)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"msg": "not_ready"}
    return {"msg": "ready"}

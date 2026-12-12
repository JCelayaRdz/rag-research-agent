from collections.abc import AsyncIterator

import psycopg
from fastapi import Request
from psycopg_pool import AsyncConnectionPool


async def get_db(request: Request) -> AsyncIterator[psycopg.AsyncConnection]:
    pool: AsyncConnectionPool = request.app.state.db_pool
    async with pool.connection() as conn:
        yield conn

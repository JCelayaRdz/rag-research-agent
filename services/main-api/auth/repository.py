import psycopg
from psycopg import errors
from psycopg.rows import class_row

from .exceptions import EmailAlreadyExists
from .schemas import UserIn, UserOut


async def register(
    conn: psycopg.AsyncConnection,
    user: UserIn,
    password_hash: str
) -> UserOut:
    try:
        async with conn.transaction():
            async with conn.cursor(row_factory=class_row(UserOut)) as cur:
                await cur.execute(
                    '''
                    INSERT INTO users (email, password_hash)
                    VALUES (%s, %s)
                    RETURNING id, email, created_at, updated_at;
                    ''',
                    (user.email, password_hash)
                )
                row = await cur.fetchone()
                if row is None:
                    raise RuntimeError("INSERT ... RETURNING returned no row")
                return row
    except errors.UniqueViolation as e:
        if e.diag.constraint_name == "users_email_unique":
            raise EmailAlreadyExists("Email already in use") from e
        raise

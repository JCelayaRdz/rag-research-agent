import psycopg
from psycopg import errors
from psycopg.rows import class_row

from .exceptions import EmailAlreadyExists
from .schemas import SessionIn, SessionOutDB, UserAuthenticated, UserIn, UserOut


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

async def get_user(
    conn: psycopg.AsyncConnection,
    email: str
) -> UserAuthenticated | None:
    async with conn.cursor(row_factory=class_row(UserAuthenticated)) as cur:
        await cur.execute(
            '''
            SELECT id, email, password_hash
            FROM users
            WHERE email = %s
            ''',
            (email,)
        )
        row = await cur.fetchone()
        return row

async def create_session(
    conn: psycopg.AsyncConnection,
    session: SessionIn,
) -> SessionOutDB:
    async with conn.transaction():
        async with conn.cursor(row_factory=class_row(SessionOutDB)) as cur:
            await cur.execute(
                '''
                INSERT INTO sessions
                (user_id, refresh_token_hash, ip_address, user_agent, expires_at)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING user_id, id, expires_at
                ''',
                (
                    session.user_id,
                    session.refresh_token_hash,
                    session.ip_address,
                    session.user_agent,
                    session.expires_at
                )
            )
            row = await cur.fetchone()
            if row is None:
                raise RuntimeError(
                    f"Unable to create session for user {session.user_id}"
                )
            return row

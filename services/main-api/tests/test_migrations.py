"""Every migration can be rolled back and applied again.

Catches a downgrade() that forgets to drop something (the second upgrade then
fails with "already exists") or that fails on its own.
"""

import psycopg
from alembic import command
from alembic.config import Config


def app_objects(database_url: str) -> dict[str, list[str]]:
    """Tables and functions in the public schema, ignoring Alembic's own table."""
    with psycopg.connect(database_url) as conn:
        tables = conn.execute(
            """
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'public' AND table_name <> 'alembic_version'
            ORDER BY table_name
            """
        ).fetchall()
        functions = conn.execute(
            """
            SELECT p.proname FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public'
            ORDER BY p.proname
            """
        ).fetchall()
    return {
        "tables": [row[0] for row in tables],
        "functions": [row[0] for row in functions],
    }


def test_downgrade_to_base_then_upgrade_to_head(
    database_url: str, alembic_config: Config
) -> None:
    at_head = app_objects(database_url)

    try:
        command.downgrade(alembic_config, "base")
        assert app_objects(database_url) == {"tables": [], "functions": []}

        command.upgrade(alembic_config, "head")
        assert app_objects(database_url) == at_head
    finally:
        # The database is shared by the whole session: leave it at head even if
        # an assertion above failed, so the other tests still find their tables.
        command.upgrade(alembic_config, "head")

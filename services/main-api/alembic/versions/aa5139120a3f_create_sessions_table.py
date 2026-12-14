"""create sessions table

Revision ID: aa5139120a3f
Revises: f4458e1fd7b5
Create Date: 2026-12-13 18:36:31.194991

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'aa5139120a3f'
down_revision: str | Sequence[str] | None = 'f4458e1fd7b5'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sessions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()")
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("refresh_token_hash", sa.Text, nullable=False),
        sa.Column("ip_address", postgresql.INET, nullable=True),
        sa.Column("user_agent", sa.Text, nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now()
        ),
        sa.UniqueConstraint("refresh_token_hash", name="refresh_token_hash_unique")
    )

    op.create_foreign_key(
        constraint_name="fk_sessions_user_id_users",
        source_table="sessions",
        referent_table="users",
        local_cols=["user_id"],
        remote_cols=["id"],
        ondelete="CASCADE",
        onupdate="CASCADE"
    )

def downgrade() -> None:
    op.drop_constraint(
        constraint_name="fk_sessions_user_id_users",
        table_name="sessions",
        type_="foreignkey"
    )
    op.drop_table("sessions")

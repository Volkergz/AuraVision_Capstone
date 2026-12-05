"""añade tokens de restablecimiento de contraseña

Revision ID: e5f1a2b3c4d5
Revises: c3d7a1e9b2f4
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e5f1a2b3c4d5"
down_revision: Union[str, Sequence[str], None] = "c3d7a1e9b2f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "usuarios",
        sa.Column("password_reset_token_hash", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "usuarios",
        sa.Column("password_reset_expires_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("usuarios", "password_reset_expires_at")
    op.drop_column("usuarios", "password_reset_token_hash")

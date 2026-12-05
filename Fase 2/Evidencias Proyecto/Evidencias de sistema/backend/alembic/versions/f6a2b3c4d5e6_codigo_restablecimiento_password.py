"""añade autorización posterior a la validación del código

Revision ID: f6a2b3c4d5e6
Revises: e5f1a2b3c4d5
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f6a2b3c4d5e6"
down_revision: Union[str, Sequence[str], None] = "e5f1a2b3c4d5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "usuarios",
        sa.Column(
            "password_reset_verified_token_hash",
            sa.String(length=255),
            nullable=True,
        ),
    )
    op.add_column(
        "usuarios",
        sa.Column(
            "password_reset_verified_expires_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("usuarios", "password_reset_verified_expires_at")
    op.drop_column("usuarios", "password_reset_verified_token_hash")

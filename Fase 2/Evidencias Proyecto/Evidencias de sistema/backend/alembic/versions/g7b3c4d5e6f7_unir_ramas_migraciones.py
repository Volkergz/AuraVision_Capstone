"""une las ramas de migraciones existentes

Revision ID: g7b3c4d5e6f7
Revises: d4e8b2f0c6a1, f6a2b3c4d5e6
"""
from typing import Sequence, Union


revision: str = "g7b3c4d5e6f7"
down_revision: Union[str, Sequence[str], None] = (
    "d4e8b2f0c6a1",
    "f6a2b3c4d5e6",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

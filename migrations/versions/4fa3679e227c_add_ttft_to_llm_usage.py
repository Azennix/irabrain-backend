"""add ttft to llm usage

Revision ID: 4fa3679e227c
Revises: f8a9a5652178
Create Date: 2026-11-24 18:47:31.916321

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4fa3679e227c'
down_revision: Union[str, Sequence[str], None] = 'f8a9a5652178'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "llm_usage",
        sa.Column("ttft", sa.Float(), nullable=True)
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("llm_usage", "ttft")
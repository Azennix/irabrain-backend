"""add ttft to llm_usage

Revision ID: 2625d314e5f7
Revises: 4fa3679e227c
Create Date: 2026-11-27 22:52:13.142296

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2625d314e5f7'
down_revision: Union[str, Sequence[str], None] = '4fa3679e227c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('llm_usage', sa.Column('ttft', sa.Float(), nullable=True))

def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('llm_usage', 'ttft')

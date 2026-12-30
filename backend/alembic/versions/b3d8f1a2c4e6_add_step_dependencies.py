"""Add link_type and depends_on to attempt_steps (step dependency links)"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b3d8f1a2c4e6'
down_revision: Union[str, Sequence[str], None] = 'a7c1e5b3d9f2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('attempt_steps', sa.Column('link_type', sa.String(length=20), nullable=True))
    op.add_column('attempt_steps', sa.Column('depends_on', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('attempt_steps', 'depends_on')
    op.drop_column('attempt_steps', 'link_type')

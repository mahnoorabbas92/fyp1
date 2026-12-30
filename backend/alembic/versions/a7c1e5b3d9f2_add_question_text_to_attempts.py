"""Add question_text to attempts (student-written questions)"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a7c1e5b3d9f2'
down_revision: Union[str, Sequence[str], None] = 'df4459d5db8e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('attempts', sa.Column('question_text', sa.String(length=300), nullable=True))


def downgrade() -> None:
    op.drop_column('attempts', 'question_text')

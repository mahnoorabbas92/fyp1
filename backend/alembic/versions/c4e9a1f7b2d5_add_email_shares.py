"""Add email_shares table (log of every email share)"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c4e9a1f7b2d5'
down_revision: Union[str, Sequence[str], None] = 'b3d8f1a2c4e6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'email_shares',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('student_id', sa.Integer(), nullable=False),
        sa.Column('attempt_id', sa.Integer(), nullable=False),
        sa.Column('recipient', sa.String(length=254), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['attempt_id'], ['attempts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['student_id'], ['students.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_email_shares_attempt_id'), 'email_shares', ['attempt_id'], unique=False)
    op.create_index(op.f('ix_email_shares_student_id'), 'email_shares', ['student_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_email_shares_student_id'), table_name='email_shares')
    op.drop_index(op.f('ix_email_shares_attempt_id'), table_name='email_shares')
    op.drop_table('email_shares')

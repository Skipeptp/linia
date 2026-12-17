"""Фиксация завершения и результата списания."""
from alembic import op
import sqlalchemy as sa


revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('lessons', sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('lessons', sa.Column('debited', sa.Boolean(), nullable=True))
    op.add_column('lessons', sa.Column('balance_after', sa.Integer(), nullable=True))


def downgrade():
    op.drop_column('lessons', 'balance_after')
    op.drop_column('lessons', 'debited')
    op.drop_column('lessons', 'completed_at')

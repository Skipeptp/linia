"""Уведомления и отметка напоминания."""
from alembic import op
import sqlalchemy as sa


revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('notifications',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('recipient_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=30), nullable=False),
    sa.Column('text', sa.String(length=500), nullable=False),
    sa.Column('url', sa.String(length=240), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['recipient_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('notifications_owner_order', 'notifications', ['recipient_id', 'id'], unique=False)
    op.create_index('notifications_owner_unread', 'notifications', ['recipient_id'], unique=False, postgresql_where=sa.text('read_at IS NULL'))
    op.add_column('lessons', sa.Column('reminded_for', sa.DateTime(timezone=True), nullable=True))


def downgrade():
    op.drop_column('lessons', 'reminded_for')
    op.drop_index('notifications_owner_unread', table_name='notifications', postgresql_where=sa.text('read_at IS NULL'))
    op.drop_index('notifications_owner_order', table_name='notifications')
    op.drop_table('notifications')

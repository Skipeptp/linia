"""Личные сообщения и индексы диалогов."""
from alembic import op
import sqlalchemy as sa


revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('direct_messages',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('sender_id', sa.Integer(), nullable=False),
    sa.Column('recipient_id', sa.Integer(), nullable=False),
    sa.Column('text', sa.String(length=2000), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['recipient_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['sender_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('direct_messages_pair_order', 'direct_messages', ['sender_id', 'recipient_id', 'id'], unique=False)
    op.create_index('direct_messages_recipient_unread', 'direct_messages', ['recipient_id', 'sender_id'], unique=False, postgresql_where=sa.text('read_at IS NULL'))


def downgrade():
    op.drop_index('direct_messages_recipient_unread', table_name='direct_messages', postgresql_where=sa.text('read_at IS NULL'))
    op.drop_index('direct_messages_pair_order', table_name='direct_messages')
    op.drop_table('direct_messages')

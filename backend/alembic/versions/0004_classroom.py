"""Доска, файлы, библиотека и чат занятия."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('board_files',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=False),
    sa.Column('lesson_id', sa.Integer(), nullable=True),
    sa.Column('key', sa.String(length=80), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('mime', sa.String(length=40), nullable=False),
    sa.Column('pages', sa.Integer(), nullable=True),
    sa.Column('shared_page', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['lesson_id'], ['lessons.id'], ),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_board_files_lesson_id'), 'board_files', ['lesson_id'], unique=False)
    op.create_index(op.f('ix_board_files_owner_id'), 'board_files', ['owner_id'], unique=False)
    op.create_table('boards',
    sa.Column('lesson_id', sa.Integer(), nullable=False),
    sa.Column('background', sa.String(length=10), nullable=False),
    sa.Column('revision', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['lesson_id'], ['lessons.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('lesson_id')
    )
    op.create_table('chat_messages',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('lesson_id', sa.Integer(), nullable=False),
    sa.Column('sender_id', sa.Integer(), nullable=False),
    sa.Column('op_id', sa.Uuid(), nullable=False),
    sa.Column('text', sa.String(length=2000), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['lesson_id'], ['lessons.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sender_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('lesson_id', 'sender_id', 'op_id', name='lesson_message_once')
    )
    op.create_index('chat_messages_order', 'chat_messages', ['lesson_id', 'id'], unique=False)
    op.create_table('board_elements',
    sa.Column('lesson_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['lesson_id'], ['boards.lesson_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('lesson_id', 'id')
    )
    op.create_index('board_elements_order', 'board_elements', ['lesson_id', 'position'], unique=False)
    op.create_table('board_operations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('lesson_id', sa.Integer(), nullable=False),
    sa.Column('author_id', sa.Integer(), nullable=False),
    sa.Column('op_id', sa.Uuid(), nullable=False),
    sa.Column('action', sa.String(length=15), nullable=False),
    sa.Column('changes', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('state', sa.String(length=12), nullable=False),
    sa.Column('undone_at', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['lesson_id'], ['boards.lesson_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('lesson_id', 'author_id', 'op_id', name='board_op_once')
    )
    op.create_index(op.f('ix_board_operations_lesson_id'), 'board_operations', ['lesson_id'], unique=False)
    op.create_table('materials',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('text', sa.String(length=2000), nullable=False),
    sa.Column('tags', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('file_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['file_id'], ['board_files.id'], ),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_materials_owner_id'), 'materials', ['owner_id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_materials_owner_id'), table_name='materials')
    op.drop_table('materials')
    op.drop_index(op.f('ix_board_operations_lesson_id'), table_name='board_operations')
    op.drop_table('board_operations')
    op.drop_index('board_elements_order', table_name='board_elements')
    op.drop_table('board_elements')
    op.drop_index('chat_messages_order', table_name='chat_messages')
    op.drop_table('chat_messages')
    op.drop_table('boards')
    op.drop_index(op.f('ix_board_files_owner_id'), table_name='board_files')
    op.drop_index(op.f('ix_board_files_lesson_id'), table_name='board_files')
    op.drop_table('board_files')

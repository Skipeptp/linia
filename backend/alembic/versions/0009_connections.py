"""Предмет связи и приватные заметки."""
from alembic import op
import sqlalchemy as sa


revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('student_notes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('connection_id', sa.Integer(), nullable=False),
    sa.Column('author_id', sa.Integer(), nullable=False),
    sa.Column('text', sa.String(length=3000), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['connection_id'], ['tutor_students.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_student_notes_connection_id'), 'student_notes', ['connection_id'], unique=False)
    op.add_column('tutor_students', sa.Column('subject', sa.String(length=80), nullable=True))


def downgrade():
    op.drop_column('tutor_students', 'subject')
    op.drop_index(op.f('ix_student_notes_connection_id'), table_name='student_notes')
    op.drop_table('student_notes')

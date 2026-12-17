"""Домашние задания, ответы и вложения."""
from alembic import op
import sqlalchemy as sa


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('homeworks',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('tutor_id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('text', sa.String(length=6000), nullable=False),
    sa.Column('due_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['student_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['tutor_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_homeworks_student_id'), 'homeworks', ['student_id'], unique=False)
    op.create_index(op.f('ix_homeworks_tutor_id'), 'homeworks', ['tutor_id'], unique=False)
    op.create_table('homework_submissions',
    sa.Column('homework_id', sa.Integer(), nullable=False),
    sa.Column('text', sa.String(length=6000), nullable=False),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('passed', sa.Boolean(), nullable=True),
    sa.Column('grade', sa.Integer(), nullable=True),
    sa.Column('comment', sa.String(length=2000), nullable=True),
    sa.CheckConstraint('grade BETWEEN 1 AND 5', name='homework_grade'),
    sa.ForeignKeyConstraint(['homework_id'], ['homeworks.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('homework_id')
    )
    op.create_table('homework_files',
    sa.Column('homework_id', sa.Integer(), nullable=False),
    sa.Column('file_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['file_id'], ['board_files.id'], ),
    sa.ForeignKeyConstraint(['homework_id'], ['homeworks.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('homework_id', 'file_id')
    )
    op.create_index(op.f('ix_homework_files_file_id'), 'homework_files', ['file_id'], unique=False)
    op.create_table('submission_files',
    sa.Column('homework_id', sa.Integer(), nullable=False),
    sa.Column('file_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['file_id'], ['board_files.id'], ),
    sa.ForeignKeyConstraint(['homework_id'], ['homework_submissions.homework_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('homework_id', 'file_id')
    )
    op.create_index(op.f('ix_submission_files_file_id'), 'submission_files', ['file_id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_submission_files_file_id'), table_name='submission_files')
    op.drop_table('submission_files')
    op.drop_index(op.f('ix_homework_files_file_id'), table_name='homework_files')
    op.drop_table('homework_files')
    op.drop_table('homework_submissions')
    op.drop_index(op.f('ix_homeworks_tutor_id'), table_name='homeworks')
    op.drop_index(op.f('ix_homeworks_student_id'), table_name='homeworks')
    op.drop_table('homeworks')

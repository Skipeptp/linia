"""Слоты и участники занятий."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('slots',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('tutor_id', sa.Integer(), nullable=False),
    sa.Column('start_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('end_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('topic', sa.String(length=160), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    postgresql.ExcludeConstraint((sa.column('tutor_id'), '='), (sa.text("tstzrange(start_at, end_at, '[)')"), '&&'), where=sa.text('deleted_at IS NULL'), using='gist', name='tutor_slots_do_not_overlap'),
    sa.CheckConstraint('start_at < end_at', name='slot_positive_duration'),
    sa.ForeignKeyConstraint(['tutor_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_slots_start_at'), 'slots', ['start_at'], unique=False)
    op.create_index(op.f('ix_slots_tutor_id'), 'slots', ['tutor_id'], unique=False)
    op.create_table('lessons',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('slot_id', sa.Integer(), nullable=False),
    sa.Column('tutor_id', sa.Integer(), nullable=False),
    sa.Column('start_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('end_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('booked_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('topic', sa.String(length=160), nullable=False),
    sa.Column('status', sa.String(length=15), nullable=False),
    sa.CheckConstraint("status IN ('planned','in_progress','completed','cancelled')", name='lesson_status'),
    sa.ForeignKeyConstraint(['slot_id'], ['slots.id'], ),
    sa.ForeignKeyConstraint(['tutor_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_lessons_slot_id'), 'lessons', ['slot_id'], unique=False)
    op.create_index('lessons_tutor_start', 'lessons', ['tutor_id', 'start_at'], unique=False)
    op.create_index('one_active_booking_per_slot', 'lessons', ['slot_id'], unique=True, postgresql_where=sa.text("status IN ('planned','in_progress')"))
    op.create_table('lesson_participants',
    sa.Column('lesson_id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['lesson_id'], ['lessons.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('lesson_id', 'user_id')
    )
    op.create_index(op.f('ix_lesson_participants_user_id'), 'lesson_participants', ['user_id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_lesson_participants_user_id'), table_name='lesson_participants')
    op.drop_table('lesson_participants')
    op.drop_index('one_active_booking_per_slot', table_name='lessons', postgresql_where=sa.text("status IN ('planned','in_progress')"))
    op.drop_index('lessons_tutor_start', table_name='lessons')
    op.drop_index(op.f('ix_lessons_slot_id'), table_name='lessons')
    op.drop_table('lessons')
    op.drop_index(op.f('ix_slots_tutor_id'), table_name='slots')
    op.drop_index(op.f('ix_slots_start_at'), table_name='slots')
    op.drop_table('slots')

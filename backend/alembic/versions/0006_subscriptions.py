"""Абонементы, оплаты и остатки занятий."""
from alembic import op
import sqlalchemy as sa


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('subscriptions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('tutor_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('lessons', sa.Integer(), nullable=False),
    sa.Column('price', sa.Integer(), nullable=False),
    sa.CheckConstraint('lessons > 0', name='subscription_lesson_count'),
    sa.CheckConstraint('price > 0', name='subscription_price'),
    sa.ForeignKeyConstraint(['tutor_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_subscriptions_tutor_id'), 'subscriptions', ['tutor_id'], unique=False)
    op.create_table('payments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('subscription_id', sa.Integer(), nullable=False),
    sa.Column('tutor_id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('request_id', sa.Uuid(), nullable=False),
    sa.Column('provider_id', sa.String(length=160), nullable=False),
    sa.Column('amount', sa.Integer(), nullable=False),
    sa.Column('lessons', sa.Integer(), nullable=False),
    sa.Column('balance_after', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['student_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['subscription_id'], ['subscriptions.id'], ),
    sa.ForeignKeyConstraint(['tutor_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('student_id', 'request_id', name='one_payment_per_request')
    )
    op.create_table('student_balances',
    sa.Column('tutor_id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('balance', sa.Integer(), nullable=False),
    sa.CheckConstraint('balance >= 0', name='student_balance_non_negative'),
    sa.ForeignKeyConstraint(['tutor_id', 'student_id'], ['tutor_students.tutor_id', 'tutor_students.student_id'], ),
    sa.PrimaryKeyConstraint('tutor_id', 'student_id')
    )
    op.create_index(op.f('ix_student_balances_student_id'), 'student_balances', ['student_id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_student_balances_student_id'), table_name='student_balances')
    op.drop_table('student_balances')
    op.drop_table('payments')
    op.drop_index(op.f('ix_subscriptions_tutor_id'), table_name='subscriptions')
    op.drop_table('subscriptions')

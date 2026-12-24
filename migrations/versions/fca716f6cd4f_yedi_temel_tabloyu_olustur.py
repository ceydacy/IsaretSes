"""yedi temel tabloyu olustur

Revision ID: fca716f6cd4f
Revises: 
Create Date: 2026-12-24 22:13:50.868240

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = 'fca716f6cd4f'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('signs',
    sa.Column('id', mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
    sa.Column('word', sa.String(length=100), nullable=False),
    sa.Column('category', sa.String(length=100), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('media_url', sa.String(length=500), nullable=True),
    sa.Column('model_label', sa.String(length=100), nullable=True),
    sa.Column('is_recognizable', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('source_url', sa.String(length=500), nullable=True),
    sa.Column('license_info', sa.String(length=255), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=False),
    sa.CheckConstraint('is_recognizable = 0 OR model_label IS NOT NULL', name=op.f('ck_signs_recognizable_has_label')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_signs')),
    sa.UniqueConstraint('model_label', name=op.f('uq_signs_model_label')),
    sa.UniqueConstraint('word', 'category', name=op.f('uq_signs_word_category')),
    mysql_charset='utf8mb4',
    mysql_collate='utf8mb4_tr_0900_ai_ci',
    mysql_engine='InnoDB'
    )
    with op.batch_alter_table('signs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_signs_category'), ['category'], unique=False)

    op.create_table('users',
    sa.Column('id', mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
    sa.Column('full_name', sa.String(length=100), nullable=False),
    sa.Column('email', sa.String(length=254, collation='utf8mb4_0900_ai_ci'), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('role', sa.Enum('user', 'admin', name='user_role'), server_default='user', nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email')),
    mysql_charset='utf8mb4',
    mysql_collate='utf8mb4_tr_0900_ai_ci',
    mysql_engine='InnoDB'
    )
    op.create_table('events',
    sa.Column('id', mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
    sa.Column('title', sa.String(length=150), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('location', sa.String(length=255), nullable=True),
    sa.Column('event_date', sa.DateTime(), nullable=False),
    sa.Column('status', sa.Enum('planned', 'completed', 'cancelled', name='event_status'), server_default='planned', nullable=False),
    sa.Column('created_by', mysql.INTEGER(unsigned=True), nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=False),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_events_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_events')),
    mysql_charset='utf8mb4',
    mysql_collate='utf8mb4_tr_0900_ai_ci',
    mysql_engine='InnoDB'
    )
    with op.batch_alter_table('events', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_events_created_by'), ['created_by'], unique=False)
        batch_op.create_index(batch_op.f('ix_events_event_date'), ['event_date'], unique=False)

    op.create_table('feedback',
    sa.Column('id', mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
    sa.Column('user_id', mysql.INTEGER(unsigned=True), nullable=True),
    sa.Column('rating', mysql.TINYINT(unsigned=True), nullable=False),
    sa.Column('comment', sa.Text(), nullable=True),
    sa.Column('status', sa.Enum('pending', 'reviewed', name='feedback_status'), server_default='pending', nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.CheckConstraint('rating BETWEEN 1 AND 5', name=op.f('ck_feedback_rating_range')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_feedback_user_id_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback')),
    mysql_charset='utf8mb4',
    mysql_collate='utf8mb4_tr_0900_ai_ci',
    mysql_engine='InnoDB'
    )
    with op.batch_alter_table('feedback', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_feedback_status'), ['status'], unique=False)
        batch_op.create_index(batch_op.f('ix_feedback_user_id'), ['user_id'], unique=False)

    op.create_table('lessons',
    sa.Column('id', mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
    sa.Column('title', sa.String(length=150), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('content', sa.Text(), nullable=False),
    sa.Column('difficulty', sa.Enum('beginner', 'intermediate', 'advanced', name='lesson_difficulty'), server_default='beginner', nullable=False),
    sa.Column('media_url', sa.String(length=500), nullable=True),
    sa.Column('created_by', mysql.INTEGER(unsigned=True), nullable=False),
    sa.Column('is_published', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=False),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_lessons_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_lessons')),
    mysql_charset='utf8mb4',
    mysql_collate='utf8mb4_tr_0900_ai_ci',
    mysql_engine='InnoDB'
    )
    with op.batch_alter_table('lessons', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_lessons_created_by'), ['created_by'], unique=False)
        batch_op.create_index(batch_op.f('ix_lessons_is_published'), ['is_published'], unique=False)

    op.create_table('attempts',
    sa.Column('id', mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
    sa.Column('user_id', mysql.INTEGER(unsigned=True), nullable=False),
    sa.Column('lesson_id', mysql.INTEGER(unsigned=True), nullable=False),
    sa.Column('total_questions', mysql.SMALLINT(unsigned=True), nullable=False),
    sa.Column('correct_answers', mysql.SMALLINT(unsigned=True), nullable=False),
    sa.Column('score', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('completed_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.CheckConstraint('correct_answers <= total_questions', name=op.f('ck_attempts_correct_in_range')),
    sa.CheckConstraint('score BETWEEN 0 AND 100', name=op.f('ck_attempts_score_range')),
    sa.CheckConstraint('total_questions > 0', name=op.f('ck_attempts_total_positive')),
    sa.ForeignKeyConstraint(['lesson_id'], ['lessons.id'], name=op.f('fk_attempts_lesson_id_lessons'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_attempts_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_attempts')),
    mysql_charset='utf8mb4',
    mysql_collate='utf8mb4_tr_0900_ai_ci',
    mysql_engine='InnoDB'
    )
    with op.batch_alter_table('attempts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_attempts_lesson_id'), ['lesson_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attempts_user_id_completed_at'), ['user_id', 'completed_at'], unique=False)

    op.create_table('questions',
    sa.Column('id', mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
    sa.Column('lesson_id', mysql.INTEGER(unsigned=True), nullable=False),
    sa.Column('sign_id', mysql.INTEGER(unsigned=True), nullable=True),
    sa.Column('question_text', sa.Text(), nullable=False),
    sa.Column('option_a', sa.String(length=255), nullable=False),
    sa.Column('option_b', sa.String(length=255), nullable=False),
    sa.Column('option_c', sa.String(length=255), nullable=False),
    sa.Column('option_d', sa.String(length=255), nullable=False),
    sa.Column('correct_option', sa.Enum('A', 'B', 'C', 'D', name='question_option'), nullable=False),
    sa.Column('explanation', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.ForeignKeyConstraint(['lesson_id'], ['lessons.id'], name=op.f('fk_questions_lesson_id_lessons'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sign_id'], ['signs.id'], name=op.f('fk_questions_sign_id_signs'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_questions')),
    mysql_charset='utf8mb4',
    mysql_collate='utf8mb4_tr_0900_ai_ci',
    mysql_engine='InnoDB'
    )
    with op.batch_alter_table('questions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_questions_lesson_id'), ['lesson_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_questions_sign_id'), ['sign_id'], unique=False)



def downgrade():
    # İndeksler tabloyla birlikte silinir. Yabancı anahtarın kullandığı bir indeks
    # MySQL'de ayrıca silinemediği için yalnızca tablolar kaldırılır.
    for table in (
        "questions", "attempts", "lessons", "feedback", "events", "users", "signs"
    ):
        op.drop_table(table)

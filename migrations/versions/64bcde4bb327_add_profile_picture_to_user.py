"""Create initial user and expense tables.

Revision ID: 64bcde4bb327
Revises:
"""

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision = '64bcde4bb327'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Create the original user table.
    op.create_table(
        'user',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('username', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=120), nullable=False),
        sa.Column('password', sa.String(length=255), nullable=False),
        sa.Column('profile_picture', sa.String(length=255), nullable=True),
        sa.UniqueConstraint('username'),
        sa.UniqueConstraint('email')
    )

    # Create the expense table.
    op.create_table(
        'expense',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(length=100), nullable=False),
        sa.Column('amount', sa.Float(), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'])
    )


def downgrade():
    op.drop_table('expense')
    op.drop_table('user')

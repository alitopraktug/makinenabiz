"""work done under load"""
import sqlalchemy as sa
from alembic import op

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('readings', sa.Column('efficiency', sa.Float(), nullable=True))


def downgrade():
    op.drop_column('readings', 'efficiency')

"""temperature, motor current and downtime cost"""
import sqlalchemy as sa
from alembic import op

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('readings', sa.Column('temperature', sa.Float(), nullable=True))
    op.add_column('readings', sa.Column('motor_current', sa.Float(), nullable=True))
    op.add_column('readings', sa.Column('anomaly_signal', sa.String(20), nullable=True))
    op.add_column('machines', sa.Column('downtime_cost', sa.Float(), nullable=True))
    op.create_check_constraint('ck_machines_downtime_cost', 'machines', 'downtime_cost >= 0')


def downgrade():
    op.drop_constraint('ck_machines_downtime_cost', 'machines')
    op.drop_column('machines', 'downtime_cost')
    op.drop_column('readings', 'anomaly_signal')
    op.drop_column('readings', 'motor_current')
    op.drop_column('readings', 'temperature')

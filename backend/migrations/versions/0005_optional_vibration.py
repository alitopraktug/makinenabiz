"""optional vibration, pressure and the measure that limits apply to"""
import sqlalchemy as sa
from alembic import op

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None

VIBRATION = ('rms', 'kurtosis', 'skewness', 'peak', 'crest_factor')


def upgrade():
    op.add_column('readings', sa.Column('pressure', sa.Float(), nullable=True))
    for name in VIBRATION:
        op.alter_column('readings', name, nullable=True)
    op.add_column('sensors', sa.Column('measure', sa.String(20), server_default='rms', nullable=False))
    op.create_check_constraint('ck_sensors_measure', 'sensors', "measure IN ('rms', 'temperature', 'motor_current')")


def downgrade():
    # Titreşimsiz ölçüm varsa geri dönüş hata verir; veri sessizce silinmez.
    for name in VIBRATION:
        op.alter_column('readings', name, nullable=False)
    op.drop_constraint('ck_sensors_measure', 'sensors')
    op.drop_column('sensors', 'measure')
    op.drop_column('readings', 'pressure')

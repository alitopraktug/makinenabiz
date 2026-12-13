"""measurement that opened the alarm"""
import sqlalchemy as sa
from alembic import op

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None

# Erken uyarıdan açılan eski işlerde ölçüm yalnızca açıklama metninde yazılı.
EARLY = {
    'titreşim': 'rms', 'darbe belirtisi': 'kurtosis', 'sıcaklık': 'temperature', 'motor akımı': 'motor_current',
    'basınç': 'pressure', 'çalışma verimi': 'efficiency',
}


def upgrade():
    op.add_column('alarms', sa.Column('signal', sa.String(20), nullable=True))
    op.execute('UPDATE alarms SET signal = sensors.measure FROM sensors WHERE sensors.id = alarms.sensor_id')
    for name, signal in EARLY.items():
        op.execute(sa.text('UPDATE alarms SET signal = :signal WHERE reason LIKE :start')
                   .bindparams(signal=signal, start=f'Erken uyarı: {name}%'))
    op.alter_column('alarms', 'signal', nullable=False)


def downgrade():
    op.drop_column('alarms', 'signal')

from datetime import datetime, timedelta

import numpy as np
import pytest
from ml import compressor, compressor_load, early_warning
from ml.evaluate import FIELDS, METHODS, Run, choose_margin, measure
from ml.extract_gear import extract
from scipy.io import savemat
from simulator.features import features
from simulator.sources import ims, synthetic

from app import drift


def make_run(seed, healthy=False):
    rows = [(at, features(signal)) for at, signal in synthetic(120, seed, healthy)]
    return Run(str(seed), [at for at, _ in rows], np.array([[row[field] for field in FIELDS] for _, row in rows]))


@pytest.mark.parametrize("name", METHODS)
def test_margin_from_one_run_detects_fault_in_another(name):
    method, tune, test = METHODS[name], make_run(1), make_run(2)
    result = measure(test, method(test), choose_margin(tune, method(tune)))
    assert result["false_alarms"] == 0
    assert result["lead_hours"] > 1


def test_measure_counts_false_and_missed_alarms():
    run = make_run(3, healthy=True)
    score = np.zeros(120)
    score[10:15] = score[30:32] = 5
    assert measure(run, score, 3) == {"false_alarms": 1, "lead_hours": None}


def test_ims_files_are_read_in_time_order(tmp_path):
    for name, value in (("2004.02.12.10.42.39", 2), ("2004.02.12.10.32.39", 1)):
        (tmp_path / name).write_text(f"0\t{value}\n0\t{value}\n")
    (tmp_path / "notlar.txt").write_text("atlanır")
    assert [signal.tolist() for _, signal in ims(tmp_path, 2)] == [[1, 1], [2, 2]]


def test_early_warning_matches_the_live_rule():
    assert (early_warning.BASELINE, early_warning.MIN_SPREAD) == (drift.BASELINE, drift.MIN_SPREAD)
    values = np.full((120, len(FIELDS)), 3.0)
    values[:, 0] = 0.1
    values[40:, 0] = 0.15
    active = early_warning.warnings(values)
    assert not active[:42].any() and active[42:].all()
    assert not early_warning.warnings(values, (40,)).any()


def test_gear_records_are_split_in_running_order(tmp_path):
    for name, level, size in (("Dry_01h03m", 2, 250_000), ("Dry_00h06m", 1, 100_000)):
        savemat(tmp_path / f"{name}.mat", {"vib": np.full((size, 1), float(level))})
    rows = extract(tmp_path, "vib")
    assert [row["rms"] for row in rows] == [1, 2, 2]
    assert [row["measured_at"][11:19] for row in rows] == ["00:06:00", "01:03:00", "01:03:01"]
    with pytest.raises(KeyError, match="--list"):
        extract(tmp_path, "yok")


def test_compressor_failures_are_matched_fairly():
    """Haftalarca süren uyarı yakalama, uzaktaki uyarı da doğru uyarı sayılmaz."""
    day = datetime(2020, 5, 1)
    failures = [(day + timedelta(days=at), day + timedelta(days=at, hours=5)) for at in (10, 40, 60)]
    found = [
        compressor.Episode(day + timedelta(days=start), day + timedelta(days=end))
        for start, end in ((9, 10), (20, 41), (50, 51))
    ]
    caught, false = compressor.judge(found, failures)
    assert caught == [found[0], None, None]
    assert false == found[1:]


def test_compressor_rule_matches_the_live_rule():
    live = (drift.BASELINE, drift.MIN_SPREAD, drift.LIMIT, drift.CONSECUTIVE)
    assert (compressor.BASELINE, compressor.MIN_SPREAD, compressor.LIMIT, compressor.CONSECUTIVE) == live
    values = np.tile([1.0, 50, 9], (30, 1))
    values[24:, 2] = 6
    active, leading = compressor.warnings(values, 20)
    assert not active[:26].any() and active[26:].all() and leading[29] == 2


def test_busy_compressor_is_not_a_leak(tmp_path):
    """Çok çalışıp basıncı artıran kompresör normaldir; çalışıp artıramayan uyarı verir."""
    start, lines = datetime(2020, 2, 1), ["timestamp,TP3,Motor_current"]
    for hour in range(12):
        for step in range(60):
            # Normalde dakikada 1,2 bar artar; son 4 saatte yük altında yerinde sayar.
            pressure = 8 + (0.2 * (step % 10) if hour < 8 else 0)
            current = 0 if step % 10 == 0 and hour < 8 else 6
            lines.append(f"{start + timedelta(hours=hour, seconds=10 * step)},{pressure},{current}")
    path = tmp_path / "kayit.csv"
    path.write_text("\n".join(lines))
    times, rates = compressor_load.fill_rates(path, 60, datetime(2020, 3, 1))
    assert rates[:8] == pytest.approx(1.2) and rates[8:] == pytest.approx(0)
    active = compressor_load.warnings(times, rates, 5, 60)
    assert active.tolist() == [False] * 10 + [True] * 2

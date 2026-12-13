import numpy as np
import pytest
from ml.evaluate import FIELDS, METHODS, Run, choose_margin, measure
from simulator.features import features
from simulator.sources import ims, synthetic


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

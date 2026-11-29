from __future__ import annotations

import math

import numpy as np

from common import MU_EARTH, R_EARTH
import ix_01_launch as ix01


def test_simulate_ranger_launch_reaches_400km_circular_orbit() -> None:
    res = ix01.simulate_ranger_launch()
    required = {"t", "alt_km", "downrange_km", "speed", "accel_g", "pitch_deg", "stages"}
    assert required.issubset(res.keys())

    alt_final_km = float(res["alt_km"][-1])
    speed_final = float(res["speed"][-1])
    v_circ_400 = math.sqrt(MU_EARTH / (R_EARTH + 400_000.0))

    # Reaches ~400 km circular orbit within a few percent of 400 km and circular speed
    assert 380.0 <= alt_final_km <= 420.0
    assert abs(speed_final - v_circ_400) / v_circ_400 < 0.02
    assert float(res["downrange_km"][-1]) > 500.0
    assert 1.0 < float(np.max(res["accel_g"])) <= 4.0

    stages = res["stages"]
    assert len(stages) >= 3
    stage_times = [float(s["t"]) for s in stages]
    assert stage_times == sorted(stage_times)
    for s in stages:
        assert {"id", "t", "label"}.issubset(s.keys())


def test_simulate_endurance_rendezvous_docks_within_one_metre() -> None:
    rdv = ix01.simulate_endurance_rendezvous()
    required = {"t", "x_m", "y_m", "range_m", "range_rate", "marks"}
    assert required.issubset(rdv.keys())

    assert float(rdv["range_m"][0]) > 1_000.0
    assert float(rdv["range_m"][-1]) < 1.0
    assert abs(float(rdv["range_rate"][-1])) < 0.1

    marks = rdv["marks"]
    assert isinstance(marks, dict) and len(marks) >= 2
    assert list(marks.keys())[-1] == "docking"
    assert np.isclose(marks["docking"], float(rdv["t"][-1]))


def test_ix_01_main_writes_figure(tmp_path) -> None:
    ix01.main()
    assert (tmp_path / "ix_01_launch_and_rendezvous.png").exists()

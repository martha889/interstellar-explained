from __future__ import annotations

import math

import numpy as np
import pytest

from common import ENDURANCE_SPIN_RPM
import ix_06_mann as ix06


def test_spin_kinematics_68_rpm() -> None:
    kin = ix06.spin_kinematics(rpm=ENDURANCE_SPIN_RPM)
    expected_omega = 68.0 * 2.0 * math.pi / 60.0
    assert kin["omega"] == pytest.approx(expected_omega, rel=1e-12)
    assert round(kin["omega"], 2) == pytest.approx(7.12)
    assert kin["rim_speed"] == pytest.approx(kin["omega"] * kin["radius_m"])
    assert kin["centripetal_g"] > 10.0


def test_simulate_spin_docking_error_and_marks() -> None:
    sim = ix06.simulate_spin_docking()
    t = sim["t"]
    marks = sim["marks"]

    assert 0.0 < marks["match"] < marks["latch"] < marks["despin"] <= float(t[-1])

    # Before latch (between match and latch), angular error converges to ~0
    pre_latch_mask = (t >= marks["match"] + 0.5 * (marks["latch"] - marks["match"])) & (t <= marks["latch"])
    assert np.any(pre_latch_mask)
    assert float(np.max(np.abs(sim["error_deg"][pre_latch_mask]))) < 0.05
    assert float(np.max(np.abs(sim["ranger_rpm"][pre_latch_mask] - ENDURANCE_SPIN_RPM))) < 0.05

    # After latch, error stays zero and both craft despin to 0 RPM by marks["despin"]
    post_latch_mask = t >= marks["latch"]
    assert float(np.max(np.abs(sim["error_deg"][post_latch_mask]))) < 1e-6
    assert float(sim["endurance_rpm"][-1]) == pytest.approx(0.0, abs=1e-6)
    assert float(sim["ranger_rpm"][-1]) == pytest.approx(0.0, abs=1e-6)


def test_escape_from_mann_pullout() -> None:
    esc = ix06.escape_from_mann()
    assert esc["v_radial_m_s"][0] < 0.0
    assert esc["min_alt_m"] > 0.0
    assert esc["min_alt_m"] < esc["alt_m"][0]
    assert esc["alt_m"][-1] > esc["min_alt_m"]
    assert esc["v_radial_m_s"][-1] > 0.0

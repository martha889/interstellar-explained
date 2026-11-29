from __future__ import annotations

import numpy as np
import pytest

from common import MILLER_DILATION, ROMILLY_WAIT_S
import ix_05_miller as ix05


def test_excursion_profile_earth_time_and_peak_dilation() -> None:
    ex = ix05.excursion_profile()
    tau = ex["tau"]
    dil = ex["dil"]
    t_earth = ex["t_earth"]

    assert tau[0] == pytest.approx(0.0)
    assert t_earth[0] == pytest.approx(0.0)
    assert np.all(np.diff(tau) > 0.0)
    assert np.all(np.diff(t_earth) > 0.0)

    # Cumulative trapezoid integral of dil(tau) over the excursion equals ROMILLY_WAIT_S within 0.1%
    trapz_earth_s = float(np.sum(0.5 * (dil[1:] + dil[:-1]) * np.diff(tau)))
    assert trapz_earth_s == pytest.approx(ROMILLY_WAIT_S, rel=1e-3)
    assert float(t_earth[-1]) == pytest.approx(ROMILLY_WAIT_S, rel=1e-3)

    # Peak dilation equals MILLER_DILATION within 0.5%
    peak_dil = float(np.max(dil))
    assert peak_dil == pytest.approx(MILLER_DILATION, rel=5e-3)
    assert float(np.min(dil)) >= 1.0


def test_excursion_marks_strictly_ordered() -> None:
    ex = ix05.excursion_profile()
    marks = ex["marks"]
    ordered_keys = ["depart", "landing", "wave1", "doyle", "liftoff", "redock"]
    for key in ordered_keys:
        assert key in marks

    vals = [float(marks[k]) for k in ordered_keys]
    assert vals[0] == pytest.approx(0.0)
    assert vals[-1] == pytest.approx(float(ex["tau"][-1]))
    for a, b in zip(vals[:-1], vals[1:]):
        assert a < b


def test_tidal_estimate_and_wave_profile() -> None:
    td = ix05.tidal_estimate()
    assert td["surface_gravity_g"] == pytest.approx(1.30)
    assert td["tidal_accel_m_s2"] > 0.0
    assert 0.0 < td["tidal_to_gravity_ratio"] < 1.0
    assert td["planet_radius_m"] < td["roche_max_radius_m"]

    wp = ix05.wave_profile()
    assert float(np.max(wp["height_m"])) == pytest.approx(1200.0, rel=1e-2)
    assert float(np.max(wp["spatial_height_m"])) == pytest.approx(1200.0, rel=1e-2)
    assert wp["speed_m_s"] > 50.0

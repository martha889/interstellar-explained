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

    # On Miller's orbit the clock runs at exactly 61,362; the free fall passes faster, so its peak is higher
    assert ex["dil_surface"] == pytest.approx(MILLER_DILATION, rel=1e-6)
    assert float(np.max(dil)) > MILLER_DILATION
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


def test_transfer_needs_slingshots() -> None:
    tr = ix05.ranger_transfer()
    assert 5.0 < tr["coast_tau_s"] / 86400.0 < 8.0          # ~6.5 days of free fall each way
    b = tr["budget"]
    assert 0.25 < b["dv2_c"] < 0.35                          # about c/3 to match Miller's orbit
    assert 0.35 < b["energy_to_shed"] < 0.45
    a = tr["assist_arrive"]
    assert a["r_closest_m"] == pytest.approx(6.674e-11 * 1e4 * 1.98847e30 / (b["dv2_c"] * 299792458.0) ** 2, rel=1e-3)
    assert a["tidal_stretch_g"] < 5.0                        # survivable for the crew


def test_tidal_estimate_and_wave_profile() -> None:
    td = ix05.tidal_estimate()
    assert td["surface_gravity_g"] == pytest.approx(1.30)
    assert td["tidal_gradient_s2"] > td["newtonian_gradient_s2"]   # GR tides are stronger here
    assert td["min_density_kg_m3"] > 5 * 5514.0                    # far denser than Earth
    assert td["tidal_to_gravity_ratio"] == pytest.approx(1.0 / ix05.PLANET_DENSITY_FACTOR, rel=1e-9)
    assert td["equilibrium_bulge_m"] > 10 * ix05.WAVE_PEAK_HEIGHT_M

    rw = ix05.rocking_waves()
    ex = ix05.excursion_profile()
    assert rw["rocking_amplitude_deg"] < 1.0
    assert 1800.0 < rw["interval_s"] < 9000.0
    assert rw["crests_s"][0] == pytest.approx(ex["marks"]["doyle"])
    assert rw["crests_s"][-1] == pytest.approx(ex["marks"]["liftoff"])

    wp = ix05.wave_profile()
    assert float(np.max(wp["height_m"])) == pytest.approx(1200.0, rel=1e-2)
    assert float(np.max(wp["spatial_height_m"])) == pytest.approx(1200.0, rel=1e-2)
    assert wp["speed_m_s"] > 50.0

from __future__ import annotations

import math

import numpy as np

from common import A_EARTH, A_SATURN, AU, MU_SUN, SATURN_TRIP_S
import ix_02_saturn_transfer as ix02


def test_lambert_reproduces_hohmann_transfer() -> None:
    r1 = np.array([A_EARTH, 0.0, 0.0])
    r2 = np.array([-A_SATURN, 0.0, 0.0])
    a_hoh = 0.5 * (A_EARTH + A_SATURN)
    tof_hoh = math.pi * math.sqrt((a_hoh ** 3) / MU_SUN)

    sol = ix02.lambert(r1, r2, tof_hoh, MU_SUN, prograde=True)
    v1_expected = math.sqrt(2.0 * MU_SUN * A_SATURN / (A_EARTH * (A_EARTH + A_SATURN)))
    v2_expected = math.sqrt(2.0 * MU_SUN * A_EARTH / (A_SATURN * (A_EARTH + A_SATURN)))

    np.testing.assert_allclose(sol["v1"], [0.0, v1_expected, 0.0], rtol=1e-7, atol=1e-3)
    np.testing.assert_allclose(sol["v2"], [0.0, -v2_expected, 0.0], rtol=1e-7, atol=1e-3)
    assert np.isclose(sol["a"], a_hoh, rtol=1e-7)

    # Propagating (r1, v1) by tof_hoh lands at r2
    r_end, v_end = ix02._kepler_propagate_uv(r1, sol["v1"], tof_hoh, MU_SUN)
    np.testing.assert_allclose(r_end, r2, rtol=1e-6, atol=1e5)
    np.testing.assert_allclose(v_end, sol["v2"], rtol=1e-6, atol=1e-2)


def test_two_year_saturn_transfer_reaches_saturn_orbit_at_tof() -> None:
    tr = ix02.saturn_transfer(tof=SATURN_TRIP_S)
    required = {
        "t",
        "x_au",
        "y_au",
        "earth_x_au",
        "earth_y_au",
        "mars_x_au",
        "mars_y_au",
        "saturn_x_au",
        "saturn_y_au",
        "v_inf_depart",
        "v_inf_arrive",
        "c3",
        "dv_from_leo",
        "hohmann_tof",
    }
    assert required.issubset(tr.keys())

    assert np.isclose(tr["t"][0], 0.0)
    assert np.isclose(tr["t"][-1], SATURN_TRIP_S)

    r_start_au = math.hypot(float(tr["x_au"][0]), float(tr["y_au"][0]))
    r_end_au = math.hypot(float(tr["x_au"][-1]), float(tr["y_au"][-1]))
    assert np.isclose(r_start_au, A_EARTH / AU, rtol=1e-6)
    assert np.isclose(r_end_au, A_SATURN / AU, rtol=1e-4)

    # Saturn is phased to meet the Endurance at t = tof
    assert np.isclose(tr["x_au"][-1], tr["saturn_x_au"][-1], rtol=1e-4, atol=1e-4)
    assert np.isclose(tr["y_au"][-1], tr["saturn_y_au"][-1], rtol=1e-4, atol=1e-4)

    # Fast 2-year transfer requires more departure excess energy than a 6.09-year Hohmann transfer
    tr_hoh = ix02.saturn_transfer(tof=tr["hohmann_tof"])
    assert tr["v_inf_depart"] > tr_hoh["v_inf_depart"]
    assert tr["dv_from_leo"] > tr_hoh["dv_from_leo"]
    assert np.isclose(tr["c3"], tr["v_inf_depart"] ** 2, rtol=1e-12)


def test_ix_02_main_writes_figure(tmp_path) -> None:
    ix02.main()
    assert (tmp_path / "ix_02_saturn_transfer.png").exists()

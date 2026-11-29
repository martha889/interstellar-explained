"""Checks for the Kerr orbit toolkit in common.py."""
from __future__ import annotations

import math

import pytest

from common import (
    GARGANTUA_DELTA,
    G,
    M_SUN,
    C,
    TG_GARG,
    burn_dv,
    circular_EL,
    circular_dilation,
    free_fall_leg,
    imbh_assist,
    orbit_from_turning_points,
    solve_circular_radius_for_dilation,
    MILLER_DILATION,
)


def test_circular_orbits_match_known_values() -> None:
    E, L = circular_EL(5.0, 1.0)                    # Schwarzschild (a = 0) ISCO at r = 6
    assert float(E) == pytest.approx(math.sqrt(8.0 / 9.0), rel=1e-12)
    assert float(L) == pytest.approx(math.sqrt(12.0), rel=1e-12)
    x_m = solve_circular_radius_for_dilation(MILLER_DILATION, GARGANTUA_DELTA) - 1.0
    E, L = circular_EL(x_m, GARGANTUA_DELTA)        # near-extremal ISCO: E -> 1/sqrt(3), L -> 2/sqrt(3)
    assert float(E) == pytest.approx(1.0 / math.sqrt(3.0), rel=1e-3)
    assert float(L) == pytest.approx(2.0 / math.sqrt(3.0), rel=1e-3)


def test_free_fall_matches_kepler_in_weak_field() -> None:
    leg = free_fall_leg(499.0, 1000.0, 1.0)         # r_p = 500, r_a = 1000, no spin
    half_period = math.pi * 750.0 ** 1.5 * TG_GARG
    assert leg["tau"][-1] == pytest.approx(half_period, rel=5e-3)
    assert leg["phi"][-1] == pytest.approx(math.pi, rel=5e-3)


def test_free_fall_turning_points_and_convergence() -> None:
    x_m = solve_circular_radius_for_dilation(MILLER_DILATION, GARGANTUA_DELTA) - 1.0
    o = orbit_from_turning_points(x_m, 99.0)
    a = 1.0 - GARGANTUA_DELTA
    for r in (1.0 + x_m, 99.0):                     # R(r) = (E r^2 - a y)^2 - Delta (r^2 + y^2) = 0
        dlt = (r - 1.0) ** 2 - GARGANTUA_DELTA * (2.0 - GARGANTUA_DELTA)
        R = (o["E"] * r * r - a * o["y"]) ** 2 - dlt * (r * r + o["y"] ** 2)
        assert abs(R) < 1e-9 * r ** 4
    coarse, fine = free_fall_leg(x_m, 99.0, n=3000), free_fall_leg(x_m, 99.0, n=24000)
    assert coarse["t"][-1] == pytest.approx(fine["t"][-1], rel=1e-4)
    assert coarse["tau"][-1] == pytest.approx(fine["tau"][-1], rel=1e-6)


def test_burns_and_slingshot() -> None:
    E, L = (float(v) for v in circular_EL(98.0, GARGANTUA_DELTA))
    assert burn_dv(98.0, (E, L, 0.0), (E, L, 0.0)) == pytest.approx(0.0, abs=1e-7)
    a = imbh_assist(0.3)
    assert 2.0 * a["v_inf_c"] * math.sin(math.radians(a["turn_deg"]) / 2.0) == pytest.approx(0.3)
    assert a["r_closest_m"] == pytest.approx(G * 1e4 * M_SUN / (0.3 * C) ** 2, rel=1e-9)

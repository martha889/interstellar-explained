from __future__ import annotations

import math

import numpy as np
import pytest

from common import C, HOUR, MILLER_DILATION, YEAR, circular_dilation, r_isco_prograde
import ix_00_relativity as ix00


def test_lorentz_gamma_exact_values() -> None:
    assert np.isclose(ix00.lorentz_gamma(0.0), 1.0, rtol=1e-12)
    assert np.isclose(ix00.lorentz_gamma(0.6 * C), 1.25, rtol=1e-12)
    assert np.isclose(ix00.lorentz_gamma(0.8 * C), 5.0 / 3.0, rtol=1e-12)

    arr = ix00.lorentz_gamma(np.array([0.0, 0.6 * C, 0.8 * C]))
    np.testing.assert_allclose(arr, [1.0, 1.25, 5.0 / 3.0], rtol=1e-12)

    with pytest.raises(ValueError):
        ix00.lorentz_gamma(C)


def test_schwarzschild_static_and_isco_dilation() -> None:
    # Static observer at r = 3 r_g and r = 4 r_g (horizon at 2 r_g)
    assert np.isclose(ix00.schwarzschild_static_dilation(3.0), math.sqrt(3.0), rtol=1e-12)
    assert np.isclose(ix00.schwarzschild_static_dilation(4.0), math.sqrt(2.0), rtol=1e-12)
    assert np.isnan(ix00.schwarzschild_static_dilation(2.0))
    assert np.isnan(ix00.schwarzschild_static_dilation(1.5))

    # Non-spinning Schwarzschild (delta = 1.0) prograde ISCO is at 6 r_g with orbital dt/dtau = sqrt(2)
    r_isco_schw = r_isco_prograde(1.0)
    assert np.isclose(r_isco_schw, 6.0, rtol=1e-12)
    assert np.isclose(float(circular_dilation(r_isco_schw, 1.0)), math.sqrt(2.0), rtol=1e-12)


def test_earth_time_constant_and_linear_dilation() -> None:
    tau = np.linspace(0.0, 3.0 * HOUR, 121)
    t_const = ix00.earth_time(tau, MILLER_DILATION)
    assert t_const[0] == 0.0
    np.testing.assert_allclose(t_const, MILLER_DILATION * tau, rtol=1e-12)
    assert np.isclose(t_const[-1], 21.0 * YEAR, rtol=1e-12)

    # Linear ramp dil(tau) = 1 + 4 * tau => integral_0^tau (1 + 4 u) du = tau + 2 * tau^2
    tau_lin = np.linspace(0.0, 10.0, 101)
    dil_lin = 1.0 + 4.0 * tau_lin
    t_lin = ix00.earth_time(tau_lin, dil_lin)
    np.testing.assert_allclose(t_lin, tau_lin + 2.0 * (tau_lin ** 2), rtol=1e-12)


def test_dilation_table_ordering_and_values() -> None:
    tbl = ix00.dilation_table()
    expected_keys = {
        "Earth orbit",
        "Endurance parking",
        "Mann's planet",
        "Miller's planet",
        "ISCO",
    }
    assert set(tbl.keys()) == expected_keys
    assert np.isclose(tbl["Earth orbit"], 1.0, rtol=1e-9)
    assert (
        tbl["Earth orbit"]
        < tbl["Endurance parking"]
        < tbl["Mann's planet"]
        < tbl["Miller's planet"]
        < tbl["ISCO"]
    )
    assert np.isclose(tbl["Miller's planet"], 61_362.0, rtol=1e-3)


def test_ix_00_main_writes_figure(tmp_path) -> None:
    ix00.main()
    assert (tmp_path / "ix_00_dilation_curve.png").exists()

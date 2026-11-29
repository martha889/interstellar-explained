from __future__ import annotations

import numpy as np
import pytest

from common import (
    GARGANTUA_DELTA,
    SLINGSHOT_COST_S,
    circular_dilation,
    endurance_parking_radius,
    r_horizon,
)
import ix_07_slingshot as ix07


def test_slingshot_pass_earth_time_cost_and_dilation() -> None:
    sp = ix07.slingshot_pass()
    tau = sp["tau"]
    dil = sp["dil"]
    t_earth = sp["t_earth"]

    # Dilation is >= 1 everywhere
    assert np.all(np.isfinite(dil))
    assert np.all(dil >= 1.0)

    # Earth-time integral minus parking-orbit baseline for the same Cooper time = 51 y within 0.5%
    dil_park = float(circular_dilation(endurance_parking_radius(GARGANTUA_DELTA), GARGANTUA_DELTA))
    trapz_earth_s = float(np.sum(0.5 * (dil[1:] + dil[:-1]) * np.diff(tau)))
    baseline_s = dil_park * float(tau[-1])
    net_cost_s = trapz_earth_s - baseline_s

    assert net_cost_s == pytest.approx(SLINGSHOT_COST_S, rel=5e-3)
    assert float(t_earth[-1]) - baseline_s == pytest.approx(SLINGSHOT_COST_S, rel=5e-3)


def test_slingshot_marks_ordered() -> None:
    sp = ix07.slingshot_pass()
    marks = sp["marks"]
    for key in ("periapsis", "tars_detach", "cooper_detach"):
        assert key in marks

    assert 0.0 < marks["periapsis"] < marks["tars_detach"] < marks["cooper_detach"] < float(sp["tau"][-1])


def test_cooper_plunge_reaches_horizon_in_finite_proper_time() -> None:
    pl = ix07.cooper_plunge()
    tau = pl["tau"]
    r_rg = pl["r_rg"]
    x_off = pl["x_offset_rg"]

    r_h = r_horizon(GARGANTUA_DELTA)
    x_h = r_h - 1.0

    assert tau[0] == pytest.approx(0.0)
    assert np.all(np.isfinite(tau))
    assert 0.0 < float(tau[-1]) < 1.0e5
    assert np.all(np.diff(tau) > 0.0)
    assert np.all(np.diff(x_off) < 0.0)
    assert float(r_rg[-1]) == pytest.approx(r_h, rel=1e-12)
    assert float(x_off[-1]) == pytest.approx(x_h, rel=1e-9)


def test_mass_drop_boost() -> None:
    mb = ix07.mass_drop_boost()
    assert mb["dv_m_s"] > mb["dv_without_drop_m_s"] > 0.0
    assert mb["dv_gain_from_drop_m_s"] > 0.0


def test_cooper_plunge_dilation_grows_without_limit() -> None:
    """dt/dtau along Cooper's fall rises monotonically and diverges at the horizon."""
    import numpy as np
    from ix_07_slingshot import cooper_plunge

    p = cooper_plunge()
    dil = np.asarray(p["dil"])[:-1]   # the last sample sits on r_+
    assert np.all(np.diff(dil) > 0)
    assert dil[0] > 1e5
    assert dil[-1] > 1e3 * dil[0]


def test_slingshot_is_geodesics_plus_a_skim() -> None:
    sp = ix07.slingshot_pass()
    m = sp["marks"]
    assert float(np.min(sp["x_offset_rg"])) == pytest.approx(sp["r_periapsis_rg"] - 1.0, rel=1e-6)
    assert m["periapsis"] < m["tars_detach"] < m["cooper_detach"] < m["skim_end"] < m["end"]
    assert sp["skim_tau_s"] > 3600.0
    assert sp["dv_match_c"] > 0.25 and sp["dv_climb_c"] > 0.25
    assert sp["net_earth_cost_s"] == pytest.approx(SLINGSHOT_COST_S, rel=1e-9)

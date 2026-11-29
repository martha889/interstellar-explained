from __future__ import annotations

import numpy as np
import pytest

import ix_04_gargantua as ix04


def test_gargantua_radii_strictly_ordered() -> None:
    r = ix04.gargantua_radii()
    assert (
        1.0
        < r["horizon_rg"]
        < r["photon_rg"]
        < r["isco_rg"]
        < r["miller_rg"]
        < r["parking_rg"]
    )
    assert (
        r["horizon_m"]
        < r["photon_m"]
        < r["isco_m"]
        < r["miller_m"]
        < r["parking_m"]
    )


def test_miller_orbit_dilation_and_period() -> None:
    mil = ix04.miller_orbit()
    assert {"r_rg", "r_m", "dilation", "period_far_s", "period_local_s"}.issubset(mil.keys())

    # Miller dilation == 61,362 within 0.1%
    assert np.isclose(mil["dilation"], 61_362.0, rtol=1e-3)
    # Far-away orbital period is ~1.72 hours (Thorne's 1.7 h)
    assert 1.65 <= mil["period_far_s"] / 3600.0 <= 1.80
    assert np.isclose(mil["period_local_s"], mil["period_far_s"] / mil["dilation"], rtol=1e-12)


def test_planet_orbits_and_disk_profile() -> None:
    orbits = ix04.planet_orbits()
    assert {"miller", "parking", "mann", "edmunds"}.issubset(orbits.keys())
    for key, orb in orbits.items():
        assert {"x_rg", "y_rg", "approx"}.issubset(orb.keys()), f"missing keys in {key}"
        assert len(orb["x_rg"]) == len(orb["y_rg"]) and len(orb["x_rg"]) > 50

    # Mann's orbit is an elongated ellipse per Thorne
    assert float(orbits["mann"]["e"]) > 0.5
    assert orbits["miller"]["approx"] is False
    assert orbits["mann"]["approx"] is True

    disk = ix04.disk_profile()
    assert {"r_rg", "temperature_k", "brightness", "approx"}.issubset(disk.keys())
    assert disk["approx"] is True
    assert float(np.max(disk["temperature_k"])) > 1_000.0


def test_ix_04_main_writes_figure(tmp_path) -> None:
    ix04.main()
    assert (tmp_path / "ix_04_gargantua.png").exists()


def test_ray_tracer_shadow_and_render() -> None:
    import math
    from ix_04_gargantua import render_gargantua, trace_rays

    al = np.linspace(-8.0, 8.0, 321)                 # Schwarzschild shadow radius is 3 sqrt(3)
    res = trace_rays(al, np.zeros_like(al), a=0.0, incl_deg=89.0, r_in=1e9, r_out=1e9 + 1)
    cap = al[res["captured"]]
    assert cap.max() == pytest.approx(3.0 * math.sqrt(3.0), abs=0.06)
    assert cap.min() == pytest.approx(-3.0 * math.sqrt(3.0), abs=0.06)
    img = render_gargantua(80, 40)
    assert img["unfinished"] == 0
    assert img["g_max"] > 1.0 > img["g_min"]          # Doppler: one side blueshifted, one redshifted
    rgba = img["rgba"]
    left, right = rgba[:, :40, 3].sum(), rgba[:, 40:, 3].sum()
    assert left > right                               # the approaching side is brighter

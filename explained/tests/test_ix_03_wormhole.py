from __future__ import annotations

import math

import numpy as np
import pytest

import ix_03_wormhole as ix03


def test_wormhole_throat_radius_and_isometric_embedding() -> None:
    emb = ix03.embedding_profile()
    assert {"l", "r", "z"}.issubset(emb.keys())

    idx0 = int(np.argmin(np.abs(emb["l"])))
    assert emb["l"][idx0] == 0.0
    assert np.isclose(emb["r"][idx0], ix03.RHO_M, rtol=1e-12)
    assert np.isclose(emb["z"][idx0], 0.0, atol=1e-12)
    np.testing.assert_allclose(emb["r"], np.sqrt(ix03.RHO_M ** 2 + emb["l"] ** 2), rtol=1e-12)

    # Isometric embedding relation: (dr/dl)^2 + (dz/dl)^2 == 1
    dr_dl = np.gradient(emb["r"], emb["l"])
    dz_dl = np.gradient(emb["z"], emb["l"])
    np.testing.assert_allclose(dr_dl ** 2 + dz_dl ** 2, 1.0, rtol=1e-3, atol=1e-3)


def test_wormhole_transit_passes_throat() -> None:
    tr = ix03.transit()
    assert {"t", "l", "r"}.issubset(tr.keys())
    assert tr["l"][0] < 0.0 < tr["l"][-1]
    assert np.isclose(np.min(tr["r"]), ix03.RHO_M, rtol=1e-12)


def test_deflection_angle_grows_as_b_approaches_rho() -> None:
    rho = ix03.RHO_M
    b_vals = np.array([5.0, 3.0, 2.0, 1.5, 1.2, 1.05, 1.01, 1.001]) * rho
    angles = ix03.deflection_angle(b_vals)

    # Strictly positive and strictly increasing as b decreases toward rho
    assert np.all(angles > 0.0)
    assert np.all(np.diff(angles) > 0.0)
    assert angles[-1] > math.pi

    # Weak-field asymptotic check for b >> rho: alpha(b) ~ (pi / 4) * (rho / b)^2
    b_far = 50.0 * rho
    alpha_far = ix03.deflection_angle(b_far)
    alpha_asymp = 0.25 * math.pi * ((rho / b_far) ** 2)
    assert np.isclose(alpha_far, alpha_asymp, rtol=5e-3)


def test_lensing_rays_split_between_universes() -> None:
    data = ix03.lensing_rays()
    assert "rays" in data
    rays = data["rays"]
    assert len(rays) >= 5
    sides = {r["side"] for r in rays}
    assert len(sides) == 2
    for r in rays:
        assert {"x", "y", "side", "b"}.issubset(r.keys())
        if abs(float(r["b"])) < ix03.RHO_M:
            assert r["side"] == "gargantua"
        else:
            assert r["side"] == "saturn"


def test_ix_03_main_writes_figure(tmp_path) -> None:
    ix03.main()
    assert (tmp_path / "ix_03_wormhole.png").exists()


def test_lensing_tables_flat_limit_and_sphere_edge() -> None:
    import math
    from ix_03_wormhole import RHO_M, lensing_table, sky_direction

    for t in (0.1, 0.3, 0.5):                       # a vanishing throat bends nothing
        side, psi = sky_direction(-15_000.0, t, rho=1e-6)
        assert side == 0 and psi == pytest.approx(t, abs=1e-9)
    for l0 in (-15_000.0, -5_000.0, -1_800.0):      # the sphere's edge sits at asin(rho / r0)
        tb = lensing_table(l0, n=512)
        edge = tb["theta"][int(np.argmax(tb["side"] == 0))]
        expect = math.asin(RHO_M / math.hypot(RHO_M, l0))
        assert edge == pytest.approx(expect, abs=2 * (tb["theta"][1] - tb["theta"][0]))
    assert np.all(lensing_table(0.0)["side"] == 1)    # inside the throat every ray goes through

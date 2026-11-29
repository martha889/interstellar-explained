from __future__ import annotations

import pytest

from common import COOPER_FINAL_AGE_Y, G0, MURPH_AGE_AT_LAUNCH_Y, TOM_AGE_AT_LAUNCH_Y, YEAR
import ix_09_cooper_station as ix09


def test_oneill_spin_gives_1g_at_rim() -> None:
    for radius_m in (500.0, 1_600.0, 3_200.0):
        res = ix09.oneill_spin(radius_m, g_target=1.0)
        accel_m_s2 = (res["omega"] ** 2) * radius_m
        assert accel_m_s2 == pytest.approx(G0, rel=1e-12)
        assert res["centripetal_g"] == pytest.approx(1.0, rel=1e-12)
        assert res["rim_speed"] == pytest.approx(res["omega"] * radius_m, rel=1e-12)


def test_station_dimensions_and_gravity_profile() -> None:
    st = ix09.station()
    assert st["radius_m"] > 0.0
    assert st["length_m"] > st["radius_m"]
    assert st["rim_g"] == pytest.approx(1.0, rel=1e-12)
    assert float(st["radial_g"][0]) == pytest.approx(0.0, abs=1e-12)
    assert float(st["radial_g"][-1]) == pytest.approx(1.0, rel=1e-12)


def test_final_ages_self_consistency() -> None:
    t_earth_s = 84.0 * YEAR
    tau_s = 2.25 * YEAR
    ages = ix09.final_ages(t_earth_s, tau_s, cooper_age_final_y=COOPER_FINAL_AGE_Y)

    # Calendar and proper clock identities
    assert ages["cooper_age_final_y"] == pytest.approx(124.0)
    assert ages["cooper_age_launch_y"] + ages["t_earth_elapsed_y"] == pytest.approx(ages["cooper_age_final_y"])
    assert ages["cooper_biological_age_y"] - ages["cooper_age_launch_y"] == pytest.approx(ages["tau_elapsed_y"])
    assert ages["murph_age_final_y"] - ages["murph_age_launch_y"] == pytest.approx(ages["t_earth_elapsed_y"])
    assert ages["tom_age_final_y"] - ages["tom_age_launch_y"] == pytest.approx(ages["t_earth_elapsed_y"])
    assert ages["tom_age_final_y"] - ages["murph_age_final_y"] == pytest.approx(
        TOM_AGE_AT_LAUNCH_Y - MURPH_AGE_AT_LAUNCH_Y
    )
    assert ages["cooper_age_final_y"] - ages["cooper_biological_age_y"] == pytest.approx(
        ages["t_earth_elapsed_y"] - ages["tau_elapsed_y"]
    )

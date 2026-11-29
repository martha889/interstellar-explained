"""Phase 09 — Cooper Station: O'Neill Cylinder Artificial Gravity and the Mission Age Ledger.

When the tesseract closes and ejects Cooper back through the wormhole near Saturn, he wakes
in a hospital bed aboard Cooper Station—an O'Neill-style rotating cylindrical space habitat
named after his daughter Murph, who solved the gravity equation using the quantum data he
transmitted through the watch.

This module computes:
  1. The rotational kinematics (`oneill_spin(radius_m, g_target=1.0)`) required to generate
     1.0 g of centrifugal artificial gravity at the inner surface of an O'Neill cylinder:
         omega = sqrt(g_target * G0 / R),   v_rim = omega * R
  2. Cooper Station's dimensions, radial gravity gradient from the zero-g docking hub to the
     1-g farmhouse rim, and the Coriolis deflection (-2 omega x v) that bends a fly baseball
     upward into a neighbour's roof window (`station()`).
  3. The self-consistent mission age ledger (`final_ages(t_earth_total_s, tau_total_s,
     cooper_age_final_y=124)`), reconciling Cooper's calendar age of 124 years at wake with
     his biological proper age, his implied age at launch, and Murph's and Tom's ages.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from common import (
    COOPER_FINAL_AGE_Y,
    DAY,
    G0,
    HOUR,
    MURPH_AGE_AT_LAUNCH_Y,
    PALETTE,
    ROMILLY_WAIT_S,
    SATURN_TRIP_S,
    SLINGSHOT_COST_S,
    TOM_AGE_AT_LAUNCH_Y,
    YEAR,
)

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"

# --- Modelled Cooper Station dimensions and mission totals (# approx where not in film) ---
STATION_RADIUS_M = 1_600.0               # O'Neill cylinder radius (m, 3.2 km diameter) # approx
STATION_LENGTH_M = 16_000.0              # O'Neill cylinder habitable length (m, 16 km) # approx

# Default total mission Earth time and Cooper proper time up to waking on Cooper Station:
# Earth time: 2 y to Saturn + 23 y 4 mo 8 d at Miller + ~65 d transit/Mann + 51 y slingshot + ~1.5 y to wake
DEFAULT_T_EARTH_TOTAL_S = (
    SATURN_TRIP_S
    + ROMILLY_WAIT_S
    + 65.0 * DAY
    + SLINGSHOT_COST_S
    + 1.5 * YEAR
)  # ~78.03 years # approx
# Cooper proper time: 2 y to Saturn + ~70 d in Gargantua system + ~4 d rescue/wake
DEFAULT_TAU_TOTAL_S = SATURN_TRIP_S + 74.0 * DAY  # ~2.20 years # approx


def oneill_spin(radius_m: float = STATION_RADIUS_M, g_target: float = 1.0) -> dict:
    """Compute angular rate `omega` (rad/s), spin rate `rpm`, and tangential `rim_speed` (m/s)
    for an O'Neill cylinder of radius `radius_m` producing `g_target` Earth gravities at the rim.
    """
    r = float(radius_m)
    g_ratio = float(g_target)
    if r <= 0.0 or g_ratio <= 0.0:
        raise ValueError("radius_m and g_target must be strictly positive")

    accel_target_m_s2 = g_ratio * G0
    omega = math.sqrt(accel_target_m_s2 / r)
    rpm = omega * 60.0 / (2.0 * math.pi)
    rim_speed = omega * r
    period_s = 2.0 * math.pi / omega
    centripetal_accel_m_s2 = (omega**2) * r
    centripetal_g = centripetal_accel_m_s2 / G0

    return {
        "radius_m": r,
        "g_target": g_ratio,
        "omega": omega,
        "omega_rad_s": omega,
        "rpm": rpm,
        "rim_speed": rim_speed,
        "rim_speed_m_s": rim_speed,
        "period_s": period_s,
        "centripetal_accel_m_s2": centripetal_accel_m_s2,
        "centripetal_g": centripetal_g,
        "rim_g": centripetal_g,
    }


def station(radius_m: float = STATION_RADIUS_M, length_m: float = STATION_LENGTH_M) -> dict:
    """Return Cooper Station's approximate O'Neill cylinder geometry, radial artificial-gravity
    profile from hub to rim, and a Coriolis-curved baseball trajectory in the rotating frame.
    """
    spin_info = oneill_spin(radius_m=radius_m, g_target=1.0)
    r = float(radius_m)
    length = float(length_m)
    omega = spin_info["omega"]

    radial_r_m = np.linspace(0.0, r, 200)
    radial_g = (omega**2) * radial_r_m / G0

    # Simulate a pop-fly baseball hit from the rim farmhouse (x0 = 0, y0 = -r) in the rotating
    # cross-sectional plane, comparing the true rotating-frame path against a flat-Earth parabola.
    # In the inertial frame, a ball launched with relative velocity (vx_rel, vy_rel) at (0, -r)
    # has inertial velocity (v_rim + vx_rel, vy_rel) and moves in a straight line at constant speed!
    v_hit_m_s = 44.0          # batted ball exit speed (m/s) # approx
    elev_rad = math.radians(62.0)  # high pop-fly launch angle (rad) # approx
    vx_rel = v_hit_m_s * math.cos(elev_rad)  # spinward component
    vy_rel = v_hit_m_s * math.sin(elev_rad)  # radially inward (upward toward hub)

    t_ball = np.linspace(0.0, 12.5, 300)
    # Inertial straight-line coordinates from launch point (X0 = 0, Y0 = -r)
    x_inert = (spin_info["rim_speed"] + vx_rel) * t_ball
    y_inert = -r + vy_rel * t_ball

    # Transform back into the station frame rotating by angle theta = omega * t_ball
    th = omega * t_ball
    ct, st = np.cos(th), np.sin(th)
    x_rot = ct * x_inert + st * y_inert
    y_rot = -st * x_inert + ct * y_inert
    alt_above_ground_m = r - np.hypot(x_rot, y_rot)

    return {
        "name": "Cooper Station",
        "radius_m": r,
        "diameter_m": 2.0 * r,
        "length_m": length,
        "surface_area_km2": (2.0 * math.pi * r * length) / 1e6,
        "omega": omega,
        "rpm": spin_info["rpm"],
        "rim_speed": spin_info["rim_speed"],
        "period_s": spin_info["period_s"],
        "rim_g": spin_info["centripetal_g"],
        "radial_r_m": radial_r_m,
        "radial_g": radial_g,
        "baseball_t_s": t_ball,
        "baseball_x_m": x_rot,
        "baseball_y_m": y_rot,
        "baseball_alt_m": alt_above_ground_m,
        "approx": True,
    }


def final_ages(
    t_earth_total_s: float = DEFAULT_T_EARTH_TOTAL_S,
    tau_total_s: float = DEFAULT_TAU_TOTAL_S,
    cooper_age_final_y: float = COOPER_FINAL_AGE_Y,
) -> dict:
    """Reconcile the mission clocks at Cooper Station wake (`cooper_age_final_y = 124`).

    Given total elapsed Earth coordinate time `t_earth_total_s` and Cooper proper time
    `tau_total_s`, computes:
      * Cooper's implied age at launch (`cooper_age_launch_y = cooper_age_final_y - t_earth_y`),
      * Cooper's biological age at wake (`cooper_age_launch_y + tau_y`),
      * Murph's and Tom's ages at launch and at Cooper's wake.
    """
    t_earth_y = float(t_earth_total_s) / YEAR
    tau_y = float(tau_total_s) / YEAR
    coop_final_cal_y = float(cooper_age_final_y)

    cooper_age_launch_y = coop_final_cal_y - t_earth_y
    cooper_biological_age_y = cooper_age_launch_y + tau_y
    murph_age_final_y = MURPH_AGE_AT_LAUNCH_Y + t_earth_y
    tom_age_final_y = TOM_AGE_AT_LAUNCH_Y + t_earth_y

    return {
        "t_earth_total_s": float(t_earth_total_s),
        "t_earth_elapsed_y": t_earth_y,
        "tau_total_s": float(tau_total_s),
        "tau_elapsed_y": tau_y,
        "cooper_age_launch_y": cooper_age_launch_y,
        "cooper_age0_y": cooper_age_launch_y,
        "cooper_age_final_y": coop_final_cal_y,
        "cooper_calendar_age_y": coop_final_cal_y,
        "cooper_biological_age_y": cooper_biological_age_y,
        "cooper_bio_age_final_y": cooper_biological_age_y,
        "murph_age_launch_y": float(MURPH_AGE_AT_LAUNCH_Y),
        "murph_age_final_y": murph_age_final_y,
        "murph_age_y": murph_age_final_y,
        "tom_age_launch_y": float(TOM_AGE_AT_LAUNCH_Y),
        "tom_age_final_y": tom_age_final_y,
        "tom_age_y": tom_age_final_y,
        "clock_divergence_y": t_earth_y - tau_y,
        "approx": True,
    }


def _plot_station_and_ages(st: dict, ages: dict) -> Path:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 5.6))

    # Panel 1: O'Neill cylinder artificial gravity vs radius & spin rate family
    radii_m = np.linspace(200.0, 3_500.0, 300)
    rpms_1g = [oneill_spin(rm, 1.0)["rpm"] for rm in radii_m]
    ax1.plot(radii_m / 1e3, rpms_1g, color=PALETTE["amber"], lw=2.3, label="Spin rate for 1.0 g at rim (RPM)")
    ax1.scatter(
        [st["radius_m"] / 1e3],
        [st["rpm"]],
        color=PALETTE["ice"],
        s=55,
        zorder=5,
        label=f"Cooper Station (R={st['radius_m']/1e3:.1f} km, {st['rpm']:.2f} RPM, v={st['rim_speed']:.0f} m/s)",
    )
    ax1.axvline(st["radius_m"] / 1e3, color=PALETTE["ice"], ls=":", lw=1.1)
    ax1.set_xlabel("O'Neill cylinder radius R (km)")
    ax1.set_ylabel("Required rotation rate (RPM)")
    ax1.set_title("O'Neill Cylinder 1-g Spin Curve (omega = sqrt(g_0 / R))")
    ax1.legend(loc="upper right", fontsize=8.5)

    # Panel 2: Mission Age Comparison (Launch vs Cooper Wake at 124 Calendar Years)
    labels = ["Cooper\n(Biological)", "Cooper\n(Earth Calendar)", "Murph\n(Earth Clock)", "Tom\n(Earth Clock)"]
    launch_ages = [
        ages["cooper_age_launch_y"],
        ages["cooper_age_launch_y"],
        ages["murph_age_launch_y"],
        ages["tom_age_launch_y"],
    ]
    final_vals = [
        ages["cooper_biological_age_y"],
        ages["cooper_age_final_y"],
        ages["murph_age_final_y"],
        ages["tom_age_final_y"],
    ]
    added_years = [f - a0 for a0, f in zip(launch_ages, final_vals)]

    x_pos = np.arange(len(labels))
    ax2.bar(x_pos, launch_ages, width=0.52, color=PALETTE["ice"], alpha=0.85, label="Age at Endurance launch")
    ax2.bar(
        x_pos,
        added_years,
        width=0.52,
        bottom=launch_ages,
        color=[PALETTE["green"], PALETTE["amber"], PALETTE["purple"], PALETTE["cyan"]],
        alpha=0.88,
        label="Years elapsed during mission",
    )
    for i, fv in enumerate(final_vals):
        ax2.text(i, fv + 2.2, f"{fv:.1f} y", ha="center", va="bottom", fontsize=9.0, fontweight="bold", color=PALETTE["text"])

    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(labels)
    ax2.set_ylim(0, 140)
    ax2.set_ylabel("Age (years)")
    ax2.set_title("Mission Age Ledger at Cooper Station Wake")
    ax2.legend(loc="upper right", fontsize=8.5)

    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / "ix_09_cooper_station.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    return out


def main() -> None:
    st = station()
    ages = final_ages()
    out = _plot_station_and_ages(st, ages)

    print("=== IX-09: COOPER STATION — O'NEILL CYLINDER & FINAL MISSION AGE LEDGER ===")
    print("1. O'Neill Cylinder Artificial Gravity (omega = sqrt(g_target * g_0 / R)):")
    print("   Habitat setting         : Rotating cylindrical colony orbiting near Saturn, named for Murph.")
    print(f"   Cylinder dimensions     : radius R = {st['radius_m']:,.0f} m (diameter {st['diameter_m']/1e3:.1f} km), "
          f"length = {st['length_m']/1e3:.1f} km (approx)")
    print(f"   Internal surface area   : {st['surface_area_km2']:.1f} km^2")
    print(f"   Spin for 1.00 g at rim  : omega = {st['omega']:.5f} rad/s ({st['rpm']:.3f} RPM, period = {st['period_s']:.1f} s)")
    print(f"   Tangential rim speed    : {st['rim_speed']:.2f} m/s ({st['rim_speed']*3.6:.1f} km/h)")
    print(f"   Verified rim gravity    : {st['rim_g']:.6f} g (0.00 g at central docking hub)")
    print(f"   Coriolis pop-fly apex   : {np.max(st['baseball_alt_m']):.1f} m above rim before curving into upper houses")
    print("")
    print("2. Mission Clock Reconciliation & Age Ledger at Cooper Station Wake:")
    print(f"   Total Earth time elapsed: {ages['t_earth_elapsed_y']:.2f} years (2y Saturn + 23.36y Miller + 51y slingshot + transit)")
    print(f"   Total Cooper proper time: {ages['tau_elapsed_y']:.2f} years ({ages['tau_total_s']/DAY:.1f} days)")
    print(f"   Clock divergence        : {ages['clock_divergence_y']:.2f} years between Earth and Cooper wristwatches")
    print(f"   Cooper age at launch    : {ages['cooper_age_launch_y']:.2f} y (implied by 124 y calendar age at wake, approx)")
    print(f"   Cooper at station wake  : {ages['cooper_age_final_y']:.1f} y by Earth calendar, "
          f"{ages['cooper_biological_age_y']:.2f} y biological")
    print(f"   Murph (10 y at launch)  : {ages['murph_age_final_y']:.2f} y at reunion on Cooper Station")
    print(f"   Tom (15 y at launch)    : {ages['tom_age_final_y']:.2f} y on Earth clock (5.00 y older than Murph)")
    print("   Epilogue                : Cooper steals a Ranger to join Brand on Edmunds' planet.")
    print(f"   Saved figure            : {out}")


if __name__ == "__main__":
    main()

"""
Prologue: Two Clocks — Special & General Relativistic Time Dilation
===================================================================
Covers the central physical spine of *Interstellar* (2014): Cooper's mission is
measured on two clocks that diverge by more than eighty years — Cooper's own
proper time ``tau`` (his wristwatch and biological age) and coordinate time ``t``
back on Earth (Murph's and Tom's lives).

Physics modelled here:
  1. Special-relativistic kinematic time dilation:
         gamma(v) = dt / dtau = 1 / sqrt(1 - (v / c)^2)
  2. Schwarzschild (non-spinning, a = 0) gravitational time dilation:
       * Static hovering observer at r > 2 r_g:
             dt / dtau = 1 / sqrt(1 - 2 / r_rg)
       * Circular geodesic orbit at r >= 6 r_g (ISCO at 6 r_g):
             dt / dtau = 1 / sqrt(1 - 3 / r_rg)
         Even at the Schwarzschild ISCO (r = 6 r_g), dt/dtau = sqrt(2) ~ 1.414 —
         nowhere near the film's 1 hour = 7 years (dt/dtau ~ 61,362).
  3. Near-extremal Kerr black hole (Gargantua, spin a/M = 1 - 1.3e-14 per Kip
     Thorne, *The Science of Interstellar*, Ch. 6 & 17): frame dragging pulls the
     prograde ISCO inward to r ~ 1.0000373 r_g, allowing Miller's planet to stay
     on a stable circular orbit at r ~ 1.0000376 r_g where dt/dtau = 61,362.
  4. Proper-to-Earth clock integration:
         t(tau) = integral_0^tau (dt / dtau') dtau'
     integrated via the cumulative trapezoidal rule.

Where the film is vague:
  * The film never states the orbital radii of the Endurance's parking orbit or
    Mann's planet in units of r_g. Those radii are marked ``# approx`` and chosen
    consistently with Kip Thorne's book and the film's elapsed times.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import (  # noqa: E402
    C,
    GARGANTUA_DELTA,
    HOUR,
    MANN_ORBIT_RG,
    MILLER_DILATION,
    PALETTE,
    YEAR,
    annotate_event,
    circular_dilation,
    endurance_parking_radius,
    fmt_duration,
    glow_line,
    r_isco_prograde,
    save,
    solve_circular_radius_for_dilation,
    step,
)

SCHWARZSCHILD_DELTA = 1.0            # a = 0 => delta = 1 - a = 1
EARTH_ORBIT_DILATION = 1.0           # reference Earth clock baseline (dt/dtau = 1)


def lorentz_gamma(v):
    """Special-relativistic Lorentz factor gamma = 1 / sqrt(1 - (v/c)^2).

    Parameters
    ----------
    v : float or array-like
        Speed in m/s (SI). Must satisfy |v| < c.
    """
    v_arr = np.asarray(v, dtype=float)
    beta2 = (v_arr / C) ** 2
    if np.any(beta2 >= 1.0):
        raise ValueError("Speed |v| must be strictly less than c")
    out = 1.0 / np.sqrt(1.0 - beta2)
    return float(out) if np.ndim(v) == 0 else out


def schwarzschild_static_dilation(r_rg):
    """Gravitational time dilation dt/dtau = 1 / sqrt(1 - 2/r_rg) for a static
    observer hovering at coordinate radius r_rg (in units of GM/c^2) outside a
    non-spinning Schwarzschild black hole (horizon at r_rg = 2).

    Returns NaN where r_rg <= 2.
    """
    r_arr = np.asarray(r_rg, dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(r_arr > 2.0, 1.0 / np.sqrt(1.0 - 2.0 / r_arr), np.nan)
    return float(out) if np.ndim(r_rg) == 0 else out


def earth_time(tau, dil) -> np.ndarray:
    """Integrate Earth coordinate time t(tau) from Cooper proper time tau and
    instantaneous dilation factor dil = dt/dtau using the cumulative trapezoid
    rule, returning an array t with t[0] = 0.0.
    """
    tau_arr = np.asarray(tau, dtype=float)
    if tau_arr.ndim != 1 or tau_arr.size == 0:
        raise ValueError("tau must be a non-empty 1-D array")
    dil_arr = np.broadcast_to(np.asarray(dil, dtype=float), tau_arr.shape)
    t_arr = np.zeros_like(tau_arr)
    if tau_arr.size > 1:
        dtau = np.diff(tau_arr)
        t_arr[1:] = np.cumsum(0.5 * (dil_arr[:-1] + dil_arr[1:]) * dtau)
    return t_arr


def dilation_table() -> dict[str, float]:
    """Return a dict mapping named mission locations to their gravitational/orbital
    time dilation factor dt/dtau:
      * 'Earth orbit'
      * 'Endurance parking'
      * "Mann's planet"
      * "Miller's planet"
      * 'ISCO'
    """
    r_park = endurance_parking_radius(GARGANTUA_DELTA)
    r_miller = solve_circular_radius_for_dilation(MILLER_DILATION, GARGANTUA_DELTA)
    r_isco = r_isco_prograde(GARGANTUA_DELTA)
    return {
        "Earth orbit": float(EARTH_ORBIT_DILATION),
        "Endurance parking": float(circular_dilation(r_park, GARGANTUA_DELTA)),
        "Mann's planet": float(circular_dilation(MANN_ORBIT_RG, GARGANTUA_DELTA)),  # approx
        "Miller's planet": float(circular_dilation(r_miller, GARGANTUA_DELTA)),
        "ISCO": float(circular_dilation(r_isco, GARGANTUA_DELTA)),
    }


def dilation_places_detail() -> dict[str, dict[str, float | bool]]:
    """Extended metadata (radius in r_g, dilation, approx flag) for each place."""
    r_park = endurance_parking_radius(GARGANTUA_DELTA)
    r_miller = solve_circular_radius_for_dilation(MILLER_DILATION, GARGANTUA_DELTA)
    r_isco = r_isco_prograde(GARGANTUA_DELTA)
    tbl = dilation_table()
    return {
        "Earth orbit": {"r_rg": np.inf, "dilation": tbl["Earth orbit"], "approx": False},
        "Endurance parking": {"r_rg": float(r_park), "dilation": tbl["Endurance parking"], "approx": True},
        "Mann's planet": {"r_rg": float(MANN_ORBIT_RG), "dilation": tbl["Mann's planet"], "approx": True},
        "Miller's planet": {"r_rg": float(r_miller), "dilation": tbl["Miller's planet"], "approx": False},
        "ISCO": {"r_rg": float(r_isco), "dilation": tbl["ISCO"], "approx": False},
    }


def plot_dilation_vs_radius():
    """Plot time dilation dt/dtau vs radius for Schwarzschild and Gargantua on log axes."""
    r_isco_garg = r_isco_prograde(GARGANTUA_DELTA)
    r_miller = solve_circular_radius_for_dilation(MILLER_DILATION, GARGANTUA_DELTA)
    r_park = endurance_parking_radius(GARGANTUA_DELTA)

    # Dense radial grid from r_isco_garg out to 500 r_g using log spacing in (r - 1)
    dr_garg = np.logspace(np.log10(r_isco_garg - 1.0), np.log10(500.0 - 1.0), 700)
    r_garg = 1.0 + dr_garg
    dil_garg = circular_dilation(r_garg, GARGANTUA_DELTA)

    r_schw_circ = np.logspace(np.log10(6.0), np.log10(500.0), 400)
    dil_schw_circ = circular_dilation(r_schw_circ, SCHWARZSCHILD_DELTA)

    r_schw_stat = np.logspace(np.log10(2.0005), np.log10(500.0), 450)
    dil_schw_stat = schwarzschild_static_dilation(r_schw_stat)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.8))
    fig.suptitle(
        "Interstellar Relativistic Clocks — Schwarzschild vs Near-Extremal Kerr (Gargantua)",
        fontsize=13,
        fontweight="bold",
        color=PALETTE["text"],
    )

    # Panel 1: Dilation vs radius r / r_g (log-log)
    glow_line(
        ax1,
        r_garg,
        dil_garg,
        color=PALETTE["amber"],
        lw=2.2,
        label="Gargantua prograde orbit (a = 1 - 1.3e-14)",
    )
    ax1.plot(
        r_schw_circ,
        dil_schw_circ,
        color=PALETTE["ice"],
        lw=2.0,
        ls="--",
        label="Schwarzschild circular orbit (a = 0, ISCO = 6 r_g)",
    )
    ax1.plot(
        r_schw_stat,
        dil_schw_stat,
        color=PALETTE["purple"],
        lw=1.6,
        ls=":",
        label="Schwarzschild static hovering (horizon = 2 r_g)",
    )

    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xlim(0.95, 500.0)
    ax1.set_ylim(1.0, 1.5e5)
    ax1.set_xlabel("Coordinate Radius r / r_g  (r_g = GM / c^2)")
    ax1.set_ylabel("Time Dilation Factor  dt / dtau")
    ax1.set_title("Time Dilation vs Coordinate Radius r / r_g (Log Axes)")

    places = [
        ("Miller's planet\n(1 h = 7 y, x61,362)", r_miller, MILLER_DILATION, PALETTE["amber"], (16, -18)),
        ("Mann's planet (approx)\n(r = 40 r_g, x1.040)", MANN_ORBIT_RG, float(circular_dilation(MANN_ORBIT_RG, GARGANTUA_DELTA)), PALETTE["cyan"], (-15, 26)),
        ("Endurance parking (approx)\n(r = 99.2 r_g, x1.015)", r_park, float(circular_dilation(r_park, GARGANTUA_DELTA)), PALETTE["green"], (-55, 52)),
        ("Schwarzschild ISCO\n(r = 6 r_g, x1.414)", 6.0, float(circular_dilation(6.0, SCHWARZSCHILD_DELTA)), PALETTE["ice"], (10, 24)),
    ]
    for label, r_p, d_p, col, offset in places:
        ax1.plot(r_p, d_p, "o", color=col, ms=7, zorder=6)
        annotate_event(ax1, label, xy=(r_p, d_p), xytext=offset, color=col, fontsize=8.0)

    ax1.legend(loc="upper right", fontsize=8.0)

    # Panel 2: Log-log against radial offset (r - r_horizon) / r_g to resolve the near-horizon throat
    r_hor = 1.0 + np.sqrt(GARGANTUA_DELTA * (2.0 - GARGANTUA_DELTA))
    glow_line(
        ax2,
        r_garg - r_hor,
        dil_garg,
        color=PALETTE["amber"],
        lw=2.2,
        label="Gargantua circular orbit dt/dtau",
    )
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlim(1e-5, 500.0)
    ax2.set_ylim(1.0, 1.5e5)
    ax2.set_xlabel("Radial Distance Above Horizon  (r - r_+) / r_g")
    ax2.set_ylabel("Time Dilation Factor  dt / dtau")
    ax2.set_title("Near-Horizon Kerr Throat: Resolving ISCO vs Miller's Orbit")

    d_isco = float(circular_dilation(r_isco_garg, GARGANTUA_DELTA))
    ax2.plot(r_isco_garg - r_hor, d_isco, "s", color=PALETTE["alarm"], ms=7, zorder=6)
    ax2.plot(r_miller - r_hor, MILLER_DILATION, "o", color=PALETTE["amber"], ms=7, zorder=6)
    ax2.plot(MANN_ORBIT_RG - r_hor, float(circular_dilation(MANN_ORBIT_RG, GARGANTUA_DELTA)), "o", color=PALETTE["cyan"], ms=6, zorder=6)
    ax2.plot(r_park - r_hor, float(circular_dilation(r_park, GARGANTUA_DELTA)), "o", color=PALETTE["green"], ms=6, zorder=6)

    annotate_event(
        ax2,
        f"Gargantua ISCO\nr - r_+ = {r_isco_garg - r_hor:.2e} r_g\ndt/dtau = {d_isco:,.0f}",
        xy=(r_isco_garg - r_hor, d_isco),
        xytext=(22, 10),
        color=PALETTE["alarm"],
        fontsize=8.0,
    )
    annotate_event(
        ax2,
        f"Miller's Planet\nr - r_+ = {r_miller - r_hor:.2e} r_g\ndt/dtau = {MILLER_DILATION:,.0f}",
        xy=(r_miller - r_hor, MILLER_DILATION),
        xytext=(24, -34),
        color=PALETTE["amber"],
        fontsize=8.0,
    )
    annotate_event(
        ax2,
        f"Mann's Planet (approx)\nr = {MANN_ORBIT_RG:.0f} r_g",
        xy=(MANN_ORBIT_RG - r_hor, float(circular_dilation(MANN_ORBIT_RG, GARGANTUA_DELTA))),
        xytext=(-40, 26),
        color=PALETTE["cyan"],
        fontsize=8.0,
    )
    annotate_event(
        ax2,
        f"Endurance Parking (approx)\nr = {r_park:.1f} r_g",
        xy=(r_park - r_hor, float(circular_dilation(r_park, GARGANTUA_DELTA))),
        xytext=(-65, 50),
        color=PALETTE["green"],
        fontsize=8.0,
    )
    ax2.legend(loc="upper right", fontsize=8.0)

    return save(fig, "ix_00_dilation_curve")


def main() -> None:
    print("=" * 72)
    print("Interstellar [ix_00] — Prologue: Relativistic Clocks & Time Dilation")
    print("=" * 72)

    g_06 = lorentz_gamma(0.6 * C)
    g_099 = lorentz_gamma(0.99 * C)
    step(
        1,
        "Special-Relativistic Kinematic Time Dilation (lorentz_gamma)",
        f"At v = 0.60 c ({0.6*C/1e3:,.0f} km/s): gamma = {g_06:.4f} (exact 1.25).\n"
        f"At v = 0.99 c ({0.99*C/1e3:,.0f} km/s): gamma = {g_099:.4f}.\n"
        f"To reach Miller's 61,362x dilation purely by speed would require v = (1 - 1.33e-10) c.",
    )

    d_schw_isco = float(circular_dilation(6.0, SCHWARZSCHILD_DELTA))
    d_schw_stat_3 = schwarzschild_static_dilation(3.0)
    step(
        2,
        "Why a Non-Spinning Black Hole Cannot Host Miller's Planet",
        f"Around a Schwarzschild black hole (a = 0), the innermost stable circular orbit sits at\n"
        f"r_ISCO = 6.0 r_g with orbital dilation dt/dtau = 1/sqrt(1 - 3/6) = {d_schw_isco:.4f}.\n"
        f"Even hovering statically at the photon sphere r = 3.0 r_g gives dt/dtau = {d_schw_stat_3:.4f}.",
    )

    tbl = dilation_table()
    r_isco = r_isco_prograde(GARGANTUA_DELTA)
    r_miller = solve_circular_radius_for_dilation(MILLER_DILATION, GARGANTUA_DELTA)
    r_park = endurance_parking_radius(GARGANTUA_DELTA)
    step(
        3,
        "Gargantua Dilation Table Across Mission Locations (dilation_table)",
        f"Spin parameter a/M = 1 - {GARGANTUA_DELTA:.1e} drags the prograde ISCO inward to {r_isco:.7f} r_g:\n"
        f"  * Earth orbit                   : dt/dtau = {tbl['Earth orbit']:10.4f}  (1 h -> 1.00 h)\n"
        f"  * Endurance parking ({r_park:5.1f} r_g†) : dt/dtau = {tbl['Endurance parking']:10.4f}  (23 y -> {fmt_duration(23*YEAR*tbl['Endurance parking'])})\n"
        f"  * Mann's planet     ({MANN_ORBIT_RG:5.1f} r_g†) : dt/dtau = {tbl['Mann\'s planet']:10.4f}  (1 d -> {24*tbl['Mann\'s planet']:.2f} h)\n"
        f"  * Miller's planet ({r_miller:.7f} r_g): dt/dtau = {tbl['Miller\'s planet']:10.1f}  (1 h -> {fmt_duration(HOUR*tbl['Miller\'s planet'])})\n"
        f"  * Gargantua ISCO  ({r_isco:.7f} r_g): dt/dtau = {tbl['ISCO']:10.1f}  (max stable circular dilation)",
    )

    tau_sample = np.linspace(0.0, 3.0 * HOUR, 301)
    t_sample = earth_time(tau_sample, MILLER_DILATION)
    step(
        4,
        "Proper-Time to Earth-Time Clock Integration (earth_time)",
        f"Integrating 3.00 hours of proper time at Miller's dilation ({MILLER_DILATION:,.1f}x)\n"
        f"via cumulative trapezoid yields Delta t_Earth = {t_sample[-1]/YEAR:.2f} years ({fmt_duration(t_sample[-1])}).",
    )

    plot_dilation_vs_radius()


if __name__ == "__main__":
    main()

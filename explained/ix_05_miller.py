"""Phase 05 — Miller's Planet: getting there, one hour = seven years, and the kilometre-high waves.

The Ranger leaves the Endurance's parking orbit (~99.2 r_g, where clocks run 1.5% slow) for Miller's
planet, which circles Gargantua at r = 1.0000376 r_g, just outside the innermost stable orbit, where
dt/dtau = 61,362: "one hour here is seven years back on Earth".

Getting there. A free fall from the parking orbit to Miller's depth is a real Kerr geodesic (computed
here with `common.free_fall_leg`). It takes about 6.5 days of Cooper's time and, because the orbit
lingers near its closest point, about 2 years of Earth time. Two changes of orbit are needed and
neither is possible with rockets: about 0.08 c to drop out of the parking orbit, and about 0.31 c to
match Miller's orbit at the bottom, which means shedding about 42% of the craft's energy. Kip Thorne's
answer (The Science of Interstellar, 2014) is a gravitational slingshot around a smaller black hole
orbiting Gargantua. We model each change as a Newtonian flyby of a ~10^4 solar-mass black hole
(approx: the speeds are relativistic, so this is an estimate), choosing the gentlest turn that keeps
tidal forces on the craft survivable. The film shows none of this; it cuts to the descent.

The surface stay is solved so that the whole excursion costs exactly Romilly's 23 years, 4 months and
8 days of Earth time.

The waves. Gargantua's tides at Miller's orbit, from the general-relativistic tidal field of a circular
Kerr orbit (Marck 1983), stretch the planet radially at (M/r^3)(2 + 3K/r^2) with K = (L - aE)^2,
about 1.2e-5 s^-2. A body only holds itself together against that if its mean density exceeds about
44 g/cm^3, eight times Earth's, so Miller's planet must be small and extraordinarily dense: the film
doesn't address this, and we take the planet as given. Thorne's explanation of the waves is that the
tidally locked planet rocks back and forth. Its tidal bulge is so large (well over 100 km) that a
rocking of a fraction of a degree moves kilometre-scale heights of water, a wave every hour or two.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from common import (
    C,
    DAY,
    G,
    G0,
    GARGANTUA_DELTA,
    HOUR,
    M_SUN,
    MILLER_DILATION,
    RG_GARG,
    ROMILLY_WAIT_S,
    TG_GARG,
    YEAR,
    circular_EL,
    circular_dilation,
    circular_omega,
    endurance_parking_radius,
    fmt_duration,
    free_fall_leg,
    imbh_assist as _imbh_assist,
    solve_circular_radius_for_dilation,
    spin,
    transfer_budget,
)

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"

MILLER_SURFACE_G_RATIO = 1.30            # film: about 130% of Earth's gravity
ORBIT_TO_SURFACE_S = 600.0               # landing from Miller's orbit (Cooper time, s) # approx
SURFACE_TO_ORBIT_S = 600.0               # climb back to Miller's orbit (s) # approx
WAVE1_AFTER_LANDING_S = 1_800.0          # first wave seen ~30 min after landing (s) # approx
DOYLE_AFTER_WAVE1_S = 900.0              # the wave reaches the Ranger 15 min later (s) # approx
WAVE_PEAK_HEIGHT_M = 1_200.0             # ~1.2 km waves (Thorne 2014) # approx
SHALLOW_WATER_DEPTH_M = 0.7              # knee-deep ocean between waves (m) # approx
IMBH_MASS_SUNS = 1.0e4                   # the smaller black hole used for slingshots (Thorne) # approx
IMBH_TURN_DEG = 60.0                     # gentlest turn: keeps the flyby as far out as possible
CRAFT_LENGTH_M = 30.0                    # Ranger length, for tidal stretch (m) # approx
PLANET_DENSITY_FACTOR = 2.0              # planet density = 2 x the minimum to hold together # approx
EARTH_DENSITY = 5_514.0                  # kg/m^3

PALETTE = {
    "fig_bg": "#0d121b", "ax_bg": "#131a26", "grid": "#26324a", "spine": "#26324a",
    "text": "#dbe3ef", "muted": "#8593a8", "amber": "#f2b13c", "ice": "#6cc3ff",
    "alarm": "#ff5a4f", "green": "#9bf28a", "cyan": "#4de2d8", "purple": "#b58cff",
}


def _apply_dark_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": PALETTE["fig_bg"], "savefig.facecolor": PALETTE["fig_bg"],
        "axes.facecolor": PALETTE["ax_bg"], "axes.edgecolor": PALETTE["spine"],
        "axes.labelcolor": PALETTE["text"], "axes.titlecolor": PALETTE["text"], "axes.titleweight": "bold",
        "axes.grid": True, "axes.spines.top": False, "axes.spines.right": False,
        "grid.color": PALETTE["grid"], "grid.alpha": 0.55,
        "xtick.color": PALETTE["muted"], "ytick.color": PALETTE["muted"],
        "xtick.labelcolor": PALETTE["text"], "ytick.labelcolor": PALETTE["text"], "text.color": PALETTE["text"],
        "legend.facecolor": PALETTE["fig_bg"], "legend.edgecolor": PALETTE["spine"], "legend.labelcolor": PALETTE["text"],
    })


def miller_x(delta: float = GARGANTUA_DELTA) -> float:
    """x = r/r_g - 1 of Miller's orbit (dt/dtau = 61,362)."""
    return solve_circular_radius_for_dilation(MILLER_DILATION, delta) - 1.0


def imbh_assist(dv_c: float, mass_suns: float = IMBH_MASS_SUNS, turn_deg: float = IMBH_TURN_DEG) -> dict:
    """Slingshot around a smaller black hole changing the velocity by dv_c (see common.imbh_assist)."""
    return _imbh_assist(dv_c, mass_suns, turn_deg, CRAFT_LENGTH_M)


def ranger_transfer(delta: float = GARGANTUA_DELTA) -> dict:
    """The free fall from the parking orbit to Miller's depth and the two orbit changes it needs."""
    x_m = miller_x(delta)
    r_park = endurance_parking_radius(delta)
    leg = free_fall_leg(x_m, r_park, delta)
    budget = transfer_budget(r_park, x_m, delta)
    return {
        "leg": leg, "budget": budget, "r_parking_rg": r_park, "x_miller": x_m,
        "assist_leave": imbh_assist(budget["dv1_c"]), "assist_arrive": imbh_assist(budget["dv2_c"]),
        "coast_tau_s": float(leg["tau"][-1]), "coast_earth_s": float(leg["t"][-1]),
    }


def excursion_profile(delta: float = GARGANTUA_DELTA) -> dict:
    """Cooper time `tau`, dt/dtau `dil`, Earth time `t_earth` and radius `r_rg` from the Ranger
    leaving the Endurance to docking again, with `marks` in Cooper seconds since departure.

    Down: free fall (Kerr geodesic). At the bottom: a slingshot matches Miller's orbit, then landing.
    Surface stay: solved so the excursion costs exactly ROMILLY_WAIT_S of Earth time. Up: the mirror.
    """
    tr = ranger_transfer(delta)
    leg = tr["leg"]
    x_m = tr["x_miller"]
    r_m = 1.0 + x_m
    dil_m = float(circular_dilation(r_m, delta))
    tau_c, t_c = tr["coast_tau_s"], tr["coast_earth_s"]
    on_orbit = ORBIT_TO_SURFACE_S + SURFACE_TO_ORBIT_S
    surface = (ROMILLY_WAIT_S - 2.0 * t_c) / dil_m - on_orbit
    if surface <= WAVE1_AFTER_LANDING_S + DOYLE_AFTER_WAVE1_S:
        raise ValueError("the fall alone costs too much Earth time for this surface stay")

    marks = {"depart": 0.0, "arrive": tau_c}
    marks["landing"] = tau_c + ORBIT_TO_SURFACE_S
    marks["wave1"] = marks["landing"] + WAVE1_AFTER_LANDING_S
    marks["doyle"] = marks["wave1"] + DOYLE_AFTER_WAVE1_S
    marks["liftoff"] = marks["landing"] + surface
    marks["leave"] = marks["liftoff"] + SURFACE_TO_ORBIT_S
    marks["redock"] = marks["leave"] + tau_c

    n_mid = 400
    tau_mid = np.linspace(marks["arrive"], marks["leave"], n_mid)[1:-1]
    tau = np.concatenate([leg["tau"], tau_mid, marks["leave"] + (tau_c - leg["tau"][::-1])])
    dil = np.concatenate([leg["dil"], np.full(n_mid - 2, dil_m), leg["dil"][::-1]])
    r_rg = np.concatenate([leg["r"], np.full(n_mid - 2, r_m), leg["r"][::-1]])
    x = np.concatenate([leg["x"], np.full(n_mid - 2, x_m), leg["x"][::-1]])
    # Earth time: the legs' own integrals (accurate near periapsis), plus the orbit stay at dil_m
    t_mid = t_c + (tau_mid - marks["arrive"]) * dil_m
    t_up = t_c + (marks["leave"] - marks["arrive"]) * dil_m + (t_c - leg["t"][::-1])
    t_earth = np.concatenate([leg["t"], t_mid, t_up])

    return {
        "tau": tau, "dil": dil, "t_earth": t_earth, "r_rg": r_rg, "x": x, "marks": marks,
        "r_parking_rg": tr["r_parking_rg"], "r_miller_rg": r_m,
        "dil_parking": float(circular_dilation(tr["r_parking_rg"], delta)), "dil_surface": dil_m,
        "descent_tau_s": tau_c, "ascent_tau_s": tau_c, "coast_earth_s": t_c,
        "surface_tau_s": float(surface), "total_tau_s": float(marks["redock"]),
        "total_earth_s": float(t_earth[-1]), "transfer": tr,
    }


def tidal_tensor(delta: float = GARGANTUA_DELTA) -> dict:
    """Gargantua's tidal field at Miller's orbit, in the planet's own frame (s^-2).

    For a circular equatorial Kerr orbit (Marck 1983) the eigenvalues are, in units of M/r^3:
    radial stretch 2 + 3K/r^2, vertical squeeze 1 + 3K/r^2, along-track squeeze 1, with K = (L - aE)^2.
    Newtonian limit (K -> 0): 2GM/r^3, GM/r^3, GM/r^3.
    """
    x_m = miller_x(delta)
    r = 1.0 + x_m
    E, L = (float(v) for v in circular_EL(x_m, delta))
    K = (L - spin(delta) * E) ** 2
    unit = (C / RG_GARG) ** 2 / r ** 3          # M/r^3 in s^-2
    return {
        "K": K, "unit_s2": unit,
        "stretch_radial_s2": unit * (2.0 + 3.0 * K / r ** 2),
        "squeeze_vertical_s2": unit * (1.0 + 3.0 * K / r ** 2),
        "squeeze_along_s2": unit,
        "newtonian_radial_s2": 2.0 * unit,
    }


def tidal_estimate(delta: float = GARGANTUA_DELTA) -> dict:
    """Can Miller's planet hold together, how big is it, and how high is its tidal bulge?

    Self-gravity per unit distance from the centre is (4 pi / 3) G rho; the planet only holds together
    if that beats the radial tidal stretch, which sets a minimum density. With surface gravity 1.3 g the
    radius follows from the density. The equilibrium tidal bulge (height difference between the
    sub-Gargantua point and the limb) is (stretch + squeeze_along) R^2 / (2 g).
    """
    tt = tidal_tensor(delta)
    s_r = tt["stretch_radial_s2"]
    rho_min = s_r / (4.0 * math.pi / 3.0 * G)
    rho = PLANET_DENSITY_FACTOR * rho_min
    g_surface = MILLER_SURFACE_G_RATIO * G0
    radius = g_surface / (4.0 * math.pi / 3.0 * G * rho)
    tidal_accel = s_r * radius
    bulge = (s_r + tt["squeeze_along_s2"]) * radius ** 2 / (2.0 * g_surface)
    x_m = miller_x(delta)
    period_far = 2.0 * math.pi / float(circular_omega(1.0 + x_m, delta)) * TG_GARG
    return {
        "r_orbit_rg": 1.0 + x_m, "surface_gravity_g": MILLER_SURFACE_G_RATIO, "surface_gravity_m_s2": g_surface,
        "tidal_gradient_s2": s_r, "newtonian_gradient_s2": tt["newtonian_radial_s2"],
        "min_density_kg_m3": rho_min, "min_density_vs_earth": rho_min / EARTH_DENSITY,
        "density_kg_m3": rho, "planet_radius_m": radius,
        "tidal_accel_m_s2": tidal_accel, "tidal_to_gravity_ratio": tidal_accel / g_surface,
        "equilibrium_bulge_m": bulge,
        "orbital_period_far_s": period_far, "orbital_period_local_s": period_far / MILLER_DILATION,
    }


def rocking_waves(delta: float = GARGANTUA_DELTA) -> dict:
    """Thorne's rocking planet. A tidally locked body with moments of inertia A < B < C rocks about
    its locked orientation at omega^2 = (squeeze_along + stretch_radial) (B - A) / C, the general-
    relativistic version of the Newtonian 3 GM/r^3 (B - A)/C. Rocking by angle eps shifts the tidal
    bulge and changes the water height at a point by up to bulge x eps, twice per rocking period.

    (B - A)/C is not known; we choose it so that one wave hits as Doyle is lost and the next arrives
    as the Ranger lifts off, as in the film (approx). eps is then fixed by the 1.2 km
    wave height, and a bore of height H moves at about sqrt(g H).
    """
    ex = excursion_profile(delta)
    tt = tidal_tensor(delta)
    td = tidal_estimate(delta)
    m = ex["marks"]
    span = m["liftoff"] - m["doyle"]
    n = 1
    interval = span
    omega = 2.0 * math.pi / (2.0 * interval)              # two waves per rocking period
    bc = omega ** 2 / (tt["squeeze_along_s2"] + tt["stretch_radial_s2"])
    eps = WAVE_PEAK_HEIGHT_M / td["equilibrium_bulge_m"]
    return {
        "interval_s": interval, "rocking_period_s": 2.0 * interval, "n_intervals": n,
        "b_minus_a_over_c": bc, "rocking_amplitude_rad": eps, "rocking_amplitude_deg": math.degrees(eps),
        "bore_speed_m_s": math.sqrt(td["surface_gravity_m_s2"] * WAVE_PEAK_HEIGHT_M),
        "crests_s": [m["doyle"] + k * interval for k in range(n + 1)], "approx": True,
    }


def wave_profile(tau=None) -> dict:
    """Water height at the Ranger over the surface stay (`tau`, `height_m`) and a cross-section of
    the wave train (`x_m`, `spatial_height_m`), from the rocking model."""
    ex = excursion_profile()
    rw = rocking_waves()
    marks = ex["marks"]
    tau_arr = np.linspace(marks["landing"], marks["liftoff"], 400) if tau is None else np.atleast_1d(np.asarray(tau, dtype=float))
    c = rw["bore_speed_m_s"]
    half_s = 110.0                                          # steep front of a bore (s) # approx
    crests = rw["crests_s"]
    peak = np.zeros_like(tau_arr)
    for tc in crests:
        peak = np.maximum(peak, 1.0 / np.cosh(np.clip((tau_arr - tc) / half_s, -60.0, 60.0)) ** 2)
    height = SHALLOW_WATER_DEPTH_M + (WAVE_PEAK_HEIGHT_M - SHALLOW_WATER_DEPTH_M) * peak
    wavelength = c * rw["interval_s"]
    x_m = np.linspace(-0.35 * wavelength, 1.35 * wavelength, 500)
    x0 = c * (crests[0] - marks["wave1"])
    sp = np.zeros_like(x_m)
    for k in range(2):
        sp = np.maximum(sp, 1.0 / np.cosh((x_m - x0 - k * wavelength) / (c * half_s)) ** 2)
    return {
        "tau": tau_arr, "height_m": height, "x_m": x_m, "x_km": x_m / 1e3,
        "spatial_height_m": SHALLOW_WATER_DEPTH_M + (WAVE_PEAK_HEIGHT_M - SHALLOW_WATER_DEPTH_M) * sp,
        "peak_height_m": WAVE_PEAK_HEIGHT_M, "trough_depth_m": SHALLOW_WATER_DEPTH_M,
        "speed_m_s": c, "period_s": rw["interval_s"], "wavelength_m": wavelength,
        "t_crest1_s": crests[0], "t_crest2_s": crests[-1], "crests_s": crests, "approx": True,
    }


def _plot(ex: dict, wp: dict, rw: dict) -> Path:
    _apply_dark_style()
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10.5, 9.2))
    m = ex["marks"]
    day = ex["tau"] / DAY
    ax1.plot(day, ex["dil"], color=PALETTE["amber"], lw=2)
    ax1.set_yscale("log")
    ax1.set_ylabel("dt/dτ")
    ax1.set_title("To Miller's planet and back: free fall (Kerr geodesic), slingshots, surface stay")
    ax1.axhline(MILLER_DILATION, color=PALETTE["ice"], ls="--", lw=1, label="Miller's orbit, 61,362")
    for k, lab in (("arrive", "slingshot onto Miller's orbit"), ("leave", "slingshot out")):
        ax1.axvline(m[k] / DAY, color=PALETTE["alarm"], ls=":", lw=1)
        ax1.text(m[k] / DAY, 2.0, " " + lab, color=PALETTE["alarm"], fontsize=8, rotation=90, va="bottom")
    ax1.legend(loc="upper left", fontsize=8.5)
    ax2.plot(day, ex["t_earth"] / YEAR, color=PALETTE["ice"], lw=2.2)
    ax2.set_ylabel("Earth years elapsed")
    ax2.set_xlabel("Cooper's time since leaving the Endurance (days)")
    ax2.annotate(f"each fall: {ex['coast_earth_s'] / YEAR:.2f} y", (m["arrive"] / DAY, ex["coast_earth_s"] / YEAR),
                 xytext=(1.0, 8.0), color=PALETTE["muted"], arrowprops=dict(arrowstyle="->", color=PALETTE["muted"]))
    hrs = (wp["tau"] - m["landing"]) / HOUR
    ax3.plot(hrs, wp["height_m"], color=PALETTE["cyan"], lw=2)
    ax3.fill_between(hrs, 0, wp["height_m"], color=PALETTE["cyan"], alpha=0.18)
    ax3.set_xlabel("Hours on the surface")
    ax3.set_ylabel("Water at the Ranger (m)")
    ax3.set_title(f"Waves every {rw['interval_s'] / 60:.0f} min from the planet rocking by {rw['rocking_amplitude_deg']:.2f}°")
    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / "ix_05_miller_excursion.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


def main() -> None:
    ex = excursion_profile()
    tr = ex["transfer"]
    td = tidal_estimate()
    rw = rocking_waves()
    wp = wave_profile()
    out = _plot(ex, wp, rw)
    m = ex["marks"]
    b = tr["budget"]
    print("=== IX-05: MILLER'S PLANET ===")
    print("1. Where Miller's planet orbits (Thorne 2014):")
    print(f"   Endurance parking orbit : r = {ex['r_parking_rg']:.3f} r_g (dt/dtau = {ex['dil_parking']:.5f})")
    print(f"   Miller's orbit          : r = {ex['r_miller_rg']:.7f} r_g (dt/dtau = {ex['dil_surface']:,.0f}: 1 hour = 7 years)")
    print(f"   Orbital period          : {td['orbital_period_far_s'] / HOUR:.2f} h by a far-away clock")
    print("")
    print("2. Getting there (free fall along a Kerr geodesic, plus two slingshots):")
    print(f"   Free fall, each way     : {tr['coast_tau_s'] / DAY:.2f} days for Cooper, {tr['coast_earth_s'] / YEAR:.2f} years on Earth")
    print(f"   Leaving the parking orbit needs {b['dv1_c']:.3f} c; matching Miller's orbit needs {b['dv2_c']:.3f} c")
    print(f"   (shedding {100 * b['energy_to_shed']:.0f}% of the craft's energy). No rocket can do either.")
    for name, a in (("Leaving", tr["assist_leave"]), ("Arriving", tr["assist_arrive"])):
        print(f"   {name:<8} slingshot   : {a['mass_suns']:.0e} solar-mass black hole, closest approach {a['r_closest_m'] / 1e3:,.0f} km, "
              f"tidal stretch on the Ranger {a['tidal_stretch_g']:.2f} g (approx)")
    print("")
    print("3. The excursion (Cooper's time from leaving the Endurance):")
    print(f"   Landing {m['landing'] / DAY:.2f} d, first wave {m['wave1'] / DAY:.3f} d, Doyle lost {m['doyle'] / DAY:.3f} d, "
          f"liftoff {m['liftoff'] / DAY:.3f} d, back at the Endurance {m['redock'] / DAY:.2f} d")
    print(f"   Solved surface stay     : {fmt_duration(ex['surface_tau_s'])}")
    print(f"   Earth time, total       : {fmt_duration(ex['total_earth_s'])} (Romilly's wait: {fmt_duration(ROMILLY_WAIT_S)})")
    print("")
    print("4. Tides and waves:")
    print(f"   Radial tidal stretch    : {td['tidal_gradient_s2']:.3e} s^-2 (general relativity; Newtonian 2GM/r^3 would give {td['newtonian_gradient_s2']:.3e})")
    print(f"   To hold itself together the planet needs a mean density of at least {td['min_density_kg_m3'] / 1e3:.0f} g/cm^3 "
          f"({td['min_density_vs_earth']:.1f} x Earth's)")
    print(f"   Taking twice that (approx): radius {td['planet_radius_m'] / 1e3:,.0f} km for 1.3 g at the surface; tidal bulge {td['equilibrium_bulge_m'] / 1e3:,.0f} km")
    print(f"   Rocking by {rw['rocking_amplitude_deg']:.2f} deg moves {WAVE_PEAK_HEIGHT_M:,.0f} m of water; a wave every {rw['interval_s'] / 60:.0f} min "
          f"((B-A)/C = {rw['b_minus_a_over_c']:.3f}, approx), each a bore moving at {rw['bore_speed_m_s']:.0f} m/s")
    print(f"   Saved figure            : {out}")


if __name__ == "__main__":
    main()

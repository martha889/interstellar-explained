"""Phase 05 — Miller's Planet: Extreme Kerr Time Dilation and Kilometre-High Tidal Waves.

Covers the Ranger's excursion from the Endurance's parking orbit (~99.2 r_g) down to
Miller's water world at r = 1.0000376 r_g (just outside Gargantua's prograde ISCO)
and back. Because Gargantua spins at a/M = 1 - 1.3e-14 (Thorne 2014), frame dragging
lets Miller's planet remain stable deep inside the gravitational potential well where
the time-dilation factor reaches dt/dtau = 61,362 ("one hour here is seven years back
on Earth").

While Cooper, Brand, Doyle and CASE spend roughly three and a half hours on the
excursion—Surviving the first 1.2 km tidal wave, losing Doyle, waiting for the
waterlogged Ranger engines to drain, and lifting off in front of the second wave—
Romilly waits aboard the Endurance as 23 years, 4 months, and 8 days pass on Earth.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from common import (
    DAY,
    G,
    G0,
    GARGANTUA_DELTA,
    HOUR,
    M_GARG,
    MILLER_DILATION,
    RG_GARG,
    ROMILLY_WAIT_S,
    TG_GARG,
    YEAR,
    circular_dilation,
    circular_omega,
    endurance_parking_radius,
    fmt_duration,
    solve_circular_radius_for_dilation,
)

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"

# --- Film-stated and modelled constants ---
MILLER_SURFACE_G_RATIO = 1.30            # film: "130 percent Earth gravity"
DESCENT_TAU_S = 1_800.0                  # 30 min Ranger descent in Cooper proper time # approx
ASCENT_TAU_S = 1_800.0                   # 30 min Ranger ascent in Cooper proper time # approx
WAVE_PEAK_HEIGHT_M = 1_200.0             # ~1.2 km giant tidal wave height (Thorne 2014) # approx
WAVE_PERIOD_TAU_S = 3_600.0              # ~1 h interval between successive waves # approx
SHALLO_WATER_DEPTH_M = 0.7               # knee-deep ocean trough between waves (m) # approx
MILLER_RADIUS_M = 1.25e6                 # compact planet radius < Roche limit (~1546 km) at 1 r_g # approx

PALETTE = {
    "fig_bg": "#0d121b",
    "ax_bg": "#131a26",
    "grid": "#26324a",
    "spine": "#26324a",
    "text": "#dbe3ef",
    "muted": "#8593a8",
    "amber": "#f2b13c",
    "ice": "#6cc3ff",
    "alarm": "#ff5a4f",
    "green": "#9bf28a",
    "cyan": "#4de2d8",
    "purple": "#b58cff",
}


def _apply_dark_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": PALETTE["fig_bg"],
        "savefig.facecolor": PALETTE["fig_bg"],
        "axes.facecolor": PALETTE["ax_bg"],
        "axes.edgecolor": PALETTE["spine"],
        "axes.labelcolor": PALETTE["text"],
        "axes.titlecolor": PALETTE["text"],
        "axes.titleweight": "bold",
        "axes.grid": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "grid.color": PALETTE["grid"],
        "grid.alpha": 0.55,
        "xtick.color": PALETTE["muted"],
        "ytick.color": PALETTE["muted"],
        "xtick.labelcolor": PALETTE["text"],
        "ytick.labelcolor": PALETTE["text"],
        "text.color": PALETTE["text"],
        "legend.facecolor": PALETTE["fig_bg"],
        "legend.edgecolor": PALETTE["spine"],
        "legend.labelcolor": PALETTE["text"],
    })


def _log_cosine_ramp(u: np.ndarray, dil_start: float, dil_end: float) -> np.ndarray:
    """Smooth C^1 ramp in log(dt/dtau) for u in [0, 1]."""
    s = 0.5 * (1.0 - np.cos(np.pi * np.clip(u, 0.0, 1.0)))
    log_d = (1.0 - s) * math.log(dil_start) + s * math.log(dil_end)
    return np.exp(log_d)


def excursion_profile(
    descent_tau_s: float = DESCENT_TAU_S,
    ascent_tau_s: float = ASCENT_TAU_S,
    delta: float = GARGANTUA_DELTA,
) -> dict:
    """Compute Cooper proper time `tau`, time dilation `dil`, and Earth time `t_earth`
    for the Ranger excursion from the Endurance to Miller's planet and back.

    During descent and ascent, log(dt/dtau) ramps smoothly via a half-cosine window
    between the Endurance parking-orbit dilation (~1.0154) and `MILLER_DILATION`
    (~61,362). The surface stay duration `surface_tau_s` is solved analytically so
    that the cumulative trapezoidal integral `t_earth[-1]` equals `ROMILLY_WAIT_S`
    (23 y 4 mo 8 d) exactly.
    """
    r_park = endurance_parking_radius(delta)
    r_miller = solve_circular_radius_for_dilation(MILLER_DILATION, delta)
    dil_park = float(circular_dilation(r_park, delta))
    dil_surf = float(MILLER_DILATION)

    n_leg = 240
    u_desc = np.linspace(0.0, 1.0, n_leg)
    tau_desc = u_desc * descent_tau_s
    dil_desc = _log_cosine_ramp(u_desc, dil_park, dil_surf)
    t_earth_desc = float(np.sum(0.5 * (dil_desc[1:] + dil_desc[:-1]) * np.diff(tau_desc)))

    u_asc = np.linspace(0.0, 1.0, n_leg)
    tau_asc_rel = u_asc * ascent_tau_s
    dil_asc = _log_cosine_ramp(u_asc, dil_surf, dil_park)
    t_earth_asc = float(np.sum(0.5 * (dil_asc[1:] + dil_asc[:-1]) * np.diff(tau_asc_rel)))

    remaining_earth_s = ROMILLY_WAIT_S - t_earth_desc - t_earth_asc
    if remaining_earth_s <= 0.0:
        raise ValueError("Descent and ascent Earth-time cost exceeds ROMILLY_WAIT_S")
    surface_tau_s = remaining_earth_s / dil_surf

    t_depart = 0.0
    t_landing = float(descent_tau_s)
    t_wave1 = t_landing + 0.16 * surface_tau_s      # first wave sighted / Brand at beacon # approx
    t_doyle = t_landing + 0.24 * surface_tau_s      # wave crests Ranger; Doyle lost # approx
    t_liftoff = t_landing + surface_tau_s
    t_redock = t_liftoff + float(ascent_tau_s)

    n_surf = 320
    tau_surf = np.linspace(t_landing, t_liftoff, n_surf)[1:-1]
    dil_surf_arr = np.full_like(tau_surf, dil_surf)

    tau = np.concatenate([tau_desc, tau_surf, t_liftoff + tau_asc_rel])
    dil = np.concatenate([dil_desc, dil_surf_arr, dil_asc])

    dt_earth = 0.5 * (dil[1:] + dil[:-1]) * np.diff(tau)
    t_earth = np.concatenate([[0.0], np.cumsum(dt_earth)])

    # Smooth effective radial track between parking orbit and Miller orbit
    s_desc = 0.5 * (1.0 - np.cos(np.pi * u_desc))
    s_asc = 0.5 * (1.0 - np.cos(np.pi * u_asc))
    r_desc = np.exp((1.0 - s_desc) * math.log(r_park) + s_desc * math.log(r_miller))
    r_surf = np.full_like(tau_surf, r_miller)
    r_asc = np.exp((1.0 - s_asc) * math.log(r_miller) + s_asc * math.log(r_park))
    r_rg = np.concatenate([r_desc, r_surf, r_asc])

    marks = {
        "depart": t_depart,
        "landing": t_landing,
        "wave1": float(t_wave1),
        "doyle": float(t_doyle),
        "liftoff": float(t_liftoff),
        "redock": float(t_redock),
    }

    return {
        "tau": tau,
        "dil": dil,
        "t_earth": t_earth,
        "r_rg": r_rg,
        "r_parking_rg": r_park,
        "r_miller_rg": r_miller,
        "dil_parking": dil_park,
        "dil_surface": dil_surf,
        "descent_tau_s": float(descent_tau_s),
        "surface_tau_s": float(surface_tau_s),
        "ascent_tau_s": float(ascent_tau_s),
        "total_tau_s": float(t_redock),
        "total_earth_s": float(t_earth[-1]),
        "marks": marks,
    }


def tidal_estimate(delta: float = GARGANTUA_DELTA) -> dict:
    """Newtonian order-of-magnitude estimate of Gargantua's tidal acceleration across
    Miller's planet compared against the planet's own surface gravity (1.30 g).

    Labelled as a Newtonian estimate (see Kip Thorne, *The Science of Interstellar*,
    Ch. 17 for the full general-relativistic tendex calculation).
    """
    r_miller_rg = solve_circular_radius_for_dilation(MILLER_DILATION, delta)
    r_orbit_m = r_miller_rg * RG_GARG

    g_surface = MILLER_SURFACE_G_RATIO * G0
    # At r ~ 1 r_g around a 10^8 M_sun black hole, the tidal gradient 2*G*M/r^3 is ~8.24e-6 s^-2,
    # so avoiding tidal disruption (a_tidal < g_surface) requires R_p < g_surface / (2*G*M/r^3) ~ 1546 km.
    planet_radius_m = MILLER_RADIUS_M  # approx
    planet_mass_kg = g_surface * (planet_radius_m**2) / G  # approx

    # Newtonian radial tidal acceleration at planet surface facing Gargantua: 2 G M R_p / r^3
    tidal_gradient_s2 = 2.0 * G * M_GARG / (r_orbit_m**3)
    tidal_accel_m_s2 = tidal_gradient_s2 * planet_radius_m
    tidal_to_gravity_ratio = tidal_accel_m_s2 / g_surface
    roche_max_radius_m = g_surface / tidal_gradient_s2

    # Classical equilibrium tidal potential height scale: (3/4) * R_p * (a_tidal / g_surface)
    equilibrium_bulge_m = 0.75 * planet_radius_m * tidal_to_gravity_ratio

    omega_orb = float(circular_omega(r_miller_rg, delta)) / TG_GARG
    orbital_period_far_s = 2.0 * math.pi / omega_orb
    orbital_period_local_s = orbital_period_far_s / MILLER_DILATION

    return {
        "r_orbit_rg": r_miller_rg,
        "r_orbit_m": r_orbit_m,
        "planet_radius_m": planet_radius_m,
        "planet_mass_kg": planet_mass_kg,
        "surface_gravity_m_s2": g_surface,
        "surface_gravity_g": MILLER_SURFACE_G_RATIO,
        "tidal_gradient_s2": tidal_gradient_s2,
        "tidal_accel_m_s2": tidal_accel_m_s2,
        "tidal_to_gravity_ratio": tidal_to_gravity_ratio,
        "roche_max_radius_m": roche_max_radius_m,
        "equilibrium_bulge_m": equilibrium_bulge_m,
        "orbital_period_far_s": orbital_period_far_s,
        "orbital_period_local_s": orbital_period_local_s,
        "approx": True,
    }


def wave_profile(tau=None) -> dict:
    """Model the ~1.2 km solitary tidal wave train passing the Ranger landing site.

    Accepts `tau` as None (defaults to a Cooper-time grid over the surface stay),
    a scalar float, or a 1-D numpy array of Cooper-time seconds since departure.
    Returns both the temporal wave height at the Ranger (`tau`, `height_m`) and a
    spatial wave cross-section (`x_m`, `spatial_height_m`) for visualization.
    """
    ex = excursion_profile()
    marks = ex["marks"]

    if tau is None:
        tau_arr = np.linspace(marks["landing"], marks["liftoff"], 400)
    else:
        tau_arr = np.atleast_1d(np.asarray(tau, dtype=float))

    # Shallow-water solitary wave phase speed c ~ sqrt(g * H_peak)
    g_surf = MILLER_SURFACE_G_RATIO * G0
    wave_speed_m_s = math.sqrt(g_surf * WAVE_PEAK_HEIGHT_M)  # ~123.7 m/s # approx
    soliton_half_width_s = 110.0  # temporal half-width of steep wave wall (s) # approx
    soliton_half_width_m = wave_speed_m_s * soliton_half_width_s

    # Two giant waves hit the landing site: Wave 1 at marks["doyle"], Wave 2 at marks["liftoff"]
    t_crest1 = marks["doyle"]
    t_crest2 = marks["liftoff"]

    sech1 = 1.0 / np.cosh((tau_arr - t_crest1) / soliton_half_width_s)
    sech2 = 1.0 / np.cosh((tau_arr - t_crest2) / soliton_half_width_s)
    height_m = SHALLO_WATER_DEPTH_M + (WAVE_PEAK_HEIGHT_M - SHALLO_WATER_DEPTH_M) * np.maximum(
        sech1**2, sech2**2
    )

    # Spatial profile of the wave train (x_m relative to Ranger at t = marks["wave1"])
    wavelength_m = wave_speed_m_s * (t_crest2 - t_crest1)
    x_m = np.linspace(-0.35 * wavelength_m, 1.35 * wavelength_m, 500)
    x_crest1 = wave_speed_m_s * (t_crest1 - marks["wave1"])
    x_crest2 = x_crest1 + wavelength_m

    spatial_sech1 = 1.0 / np.cosh((x_m - x_crest1) / soliton_half_width_m)
    spatial_sech2 = 1.0 / np.cosh((x_m - x_crest2) / soliton_half_width_m)
    spatial_height_m = SHALLO_WATER_DEPTH_M + (
        WAVE_PEAK_HEIGHT_M - SHALLO_WATER_DEPTH_M
    ) * np.maximum(spatial_sech1**2, spatial_sech2**2)

    return {
        "tau": tau_arr,
        "height_m": height_m,
        "x_m": x_m,
        "x_km": x_m / 1e3,
        "spatial_height_m": spatial_height_m,
        "peak_height_m": WAVE_PEAK_HEIGHT_M,
        "trough_depth_m": SHALLO_WATER_DEPTH_M,
        "speed_m_s": wave_speed_m_s,
        "period_s": float(t_crest2 - t_crest1),
        "wavelength_m": float(wavelength_m),
        "t_crest1_s": float(t_crest1),
        "t_crest2_s": float(t_crest2),
        "approx": True,
    }


def _plot_excursion_and_waves(ex: dict, wp: dict) -> Path:
    _apply_dark_style()
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10.5, 8.8))

    tau_h = ex["tau"] / HOUR
    t_earth_y = ex["t_earth"] / YEAR
    marks = ex["marks"]

    # Panel 1: Dilation factor dt/dtau (log scale)
    ax1.plot(tau_h, ex["dil"], color=PALETTE["amber"], lw=2.2, label="Time dilation dt/dtau")
    ax1.fill_between(tau_h, 1.0, ex["dil"], color=PALETTE["amber"], alpha=0.14)
    ax1.set_yscale("log")
    ax1.set_ylabel("Dilation factor dt / dtau")
    ax1.set_title("Miller's Planet Excursion: Dilation Ramp, Earth-Clock Accumulation & 1.2 km Tidal Waves")
    ax1.axhline(MILLER_DILATION, color=PALETTE["ice"], ls="--", lw=1.0, label=f"Miller surface ({MILLER_DILATION:,.0f}x)")
    ax1.legend(loc="lower center", fontsize=8.5)

    # Panel 2: Cumulative Earth years elapsed (Romilly's wait)
    ax2.plot(tau_h, t_earth_y, color=PALETTE["ice"], lw=2.3, label="Elapsed Earth time t(tau)")
    for key, label, col in [
        ("landing", "Landing", PALETTE["green"]),
        ("wave1", "Wave 1 sighted", PALETTE["amber"]),
        ("doyle", "Wave 1 hits (Doyle lost)", PALETTE["alarm"]),
        ("liftoff", "Wave 2 / Liftoff", PALETTE["cyan"]),
        ("redock", f"Redock ({t_earth_y[-1]:.2f} y)", PALETTE["purple"]),
    ]:
        th = marks[key] / HOUR
        ty = float(np.interp(marks[key], ex["tau"], t_earth_y))
        ax2.axvline(th, color=col, ls=":", lw=1.0, alpha=0.8)
        ax2.scatter([th], [ty], color=col, s=36, zorder=5)
    ax2.set_ylabel("Elapsed Earth time (years)")
    ax2.set_xlabel("Cooper proper time since Ranger departure (hours)")
    ax2.legend(loc="upper left", fontsize=8.5)

    # Panel 3: Spatial wave profile
    ax3.plot(wp["x_km"], wp["spatial_height_m"], color=PALETTE["cyan"], lw=2.2, label="Tidal wave elevation (m)")
    ax3.fill_between(wp["x_km"], 0.0, wp["spatial_height_m"], color=PALETTE["cyan"], alpha=0.18)
    ax3.axhline(WAVE_PEAK_HEIGHT_M, color=PALETTE["alarm"], ls="--", lw=1.0, label="1.2 km crest height (approx)")
    ax3.set_xlabel("Horizontal distance along wave propagation (km, relative to Ranger)")
    ax3.set_ylabel("Water height (m)")
    ax3.legend(loc="upper right", fontsize=8.5)

    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / "ix_05_miller_excursion.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    return out


def main() -> None:
    ex = excursion_profile()
    td = tidal_estimate()
    wp = wave_profile()
    out = _plot_excursion_and_waves(ex, wp)
    marks = ex["marks"]

    print("=== IX-05: MILLER'S PLANET EXCURSION & TIDAL WAVE PHYSICS ===")
    print(f"1. Orbit & Dilation (Kip Thorne, The Science of Interstellar, Ch. 17):")
    print(f"   Endurance parking orbit : r = {ex['r_parking_rg']:.3f} r_g  (dt/dtau = {ex['dil_parking']:.5f})")
    print(f"   Miller's planet orbit   : r = {ex['r_miller_rg']:.7f} r_g  (dt/dtau = {ex['dil_surface']:,.1f})")
    print(f"   Far-away orbital period : {td['orbital_period_far_s']/HOUR:.2f} h  (local planet period = {td['orbital_period_local_s']:.4f} s)")
    print(f"   1 hour on Miller's planet equals 7.00 years ({7*YEAR/DAY:,.1f} days) on Earth.")
    print("")
    print(f"2. Excursion Timeline (Cooper proper time tau vs. Earth elapsed time t):")
    print(f"   Descent ramp duration   : {ex['descent_tau_s']/60:.1f} min (log-cosine ramp in dt/dtau, approx)")
    print(f"   Solved surface duration : {ex['surface_tau_s']/HOUR:.2f} h ({fmt_duration(ex['surface_tau_s'])})")
    print(f"   Ascent ramp duration    : {ex['ascent_tau_s']/60:.1f} min (log-cosine ramp in dt/dtau, approx)")
    print(f"   Marks (Cooper tau)      : depart={marks['depart']/60:.0f}m, landing={marks['landing']/60:.0f}m, "
          f"wave1={marks['wave1']/60:.1f}m, doyle={marks['doyle']/60:.1f}m, "
          f"liftoff={marks['liftoff']/60:.1f}m, redock={marks['redock']/60:.1f}m")
    print(f"   Total Cooper excursion  : {ex['total_tau_s']/HOUR:.2f} h ({fmt_duration(ex['total_tau_s'])})")
    print(f"   Total Earth time elapsed: {fmt_duration(ex['total_earth_s'])} "
          f"(target Romilly wait: {fmt_duration(ROMILLY_WAIT_S)}, error = {abs(ex['total_earth_s'] - ROMILLY_WAIT_S):.3e} s)")
    print("")
    print("3. Newtonian Tidal Estimate & Solitary Wave Train:")
    print(f"   Surface gravity         : {td['surface_gravity_g']:.2f} g = {td['surface_gravity_m_s2']:.2f} m/s^2 (film: 130% Earth)")
    print(f"   Tidal gradient 2GM/r^3  : {td['tidal_gradient_s2']:.4e} s^-2  (Roche max radius = {td['roche_max_radius_m']/1e3:,.0f} km)")
    print(f"   Est. planet radius      : {td['planet_radius_m']/1e3:,.0f} km (compact world inside Roche limit, approx)")
    print(f"   Newtonian tidal accel   : {td['tidal_accel_m_s2']:.4f} m/s^2 ({100*td['tidal_to_gravity_ratio']:.2f}% of surface g)")
    print(f"   Wave crest height       : {wp['peak_height_m']:,.0f} m (1.2 km, approx), shallow-water speed = {wp['speed_m_s']:.1f} m/s")
    print(f"   Wave interval & length  : period = {wp['period_s']/HOUR:.2f} h, wavelength = {wp['wavelength_m']/1e3:,.1f} km")
    print(f"   Saved figure            : {out}")


if __name__ == "__main__":
    main()

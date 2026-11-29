"""
Phase 4: The Gargantua System — Near-Extremal Kerr Radii, Orbits & Accretion Disk
=================================================================================
Covers the Endurance's arrival on the far side of the wormhole in the system of
**Gargantua**, the supermassive rapidly spinning Kerr black hole at the heart of
*Interstellar* (2014).

Physics modelled here (following Kip Thorne, *The Science of Interstellar*,
Ch. 6, 9, 17, 19):
  1. Gargantua's fundamental scales:
       * Mass ``M = 1.0e8 M_sun`` (100 million solar masses). Tides near the horizon
         weaken as 1/M^2, so a big hole is gentler; even so, ix_05 shows Miller's
         planet must be extraordinarily dense to survive them.
       * Gravitational radius ``r_g = GM/c^2 ~ 1.477e11 m ~ 0.987 AU``.
       * Light-crossing time ``t_g = GM/c^3 ~ 492.6 s``.
       * Dimensionless spin ``a/M = 1 - delta`` with ``delta = 1.3e-14`` (within
         ``1.3e-14`` of the Thorne/extremal spin limit ``a/M = 1``).
  2. Characteristic equatorial Kerr radii ``gargantua_radii()``, strictly ordered:
         r_horizon < r_photon < r_ISCO < r_Miller < r_parking
     Because ``delta = 1.3e-14``, the horizon (``1.000000161 r_g``), prograde
     photon orbit (``1.000000186 r_g``), prograde ISCO (``1.000037309 r_g``),
     and Miller's orbit (``1.000037645 r_g``) all cluster inside a radial band
     less than ``4e-5 r_g`` wide in Boyer-Lindquist coordinate ``r``, even though
     their proper physical separation is stretched into millions of kilometres
     by the near-horizon spatial metric component ``g_rr``.
  3. Miller's orbital kinematics ``miller_orbit()``:
     At ``r = 1.000037645 r_g``, ``dt/dtau = 61,362`` (1 hour = 7 years). By a
     far-away coordinate clock, Miller's planet completes one revolution every
     ``T_far = 2*pi / Omega ~ 1.72 hours`` (matching Thorne's 1.7 hours), while
     in the planet's own proper time frame a full orbit takes only ``0.10 s``!
  4. Illustrative system orbits ``planet_orbits()`` (Miller's near-ISCO circle,
     the Endurance's parking orbit at ``~99.2 r_g``, Mann's highly elongated
     ellipse per Thorne Ch. 19, and Edmunds' outer circular orbit) plus the
     anemic Novikov-Thorne optical accretion disk ``disk_profile()``.

Where the film is vague:
  * The film gives Miller's time dilation (1 hour = 7 years) and Romilly's wait
    (23 years, 4 months, 8 days), from which Miller's radius and the Endurance's
    illustrative parking radius (``~99.2 r_g``) follow. The orbital elements of
    Mann's and Edmunds' planets and the accretion disk outer radius/temperature
    are illustrative values based on Thorne's book and are marked ``# approx``.
"""
from __future__ import annotations

import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import (  # noqa: E402
    AU,
    EDMUNDS_ORBIT_RG,
    GARGANTUA_DELTA,
    HOUR,
    MANN_APO_RG,
    MANN_ORBIT_RG,
    MANN_PERI_RG,
    MILLER_DILATION,
    PALETTE,
    RG_GARG,
    TG_GARG,
    annotate_event,
    circular_dilation,
    circular_omega,
    endurance_parking_radius,
    glow_line,
    r_horizon,
    r_isco_prograde,
    r_photon_prograde,
    save,
    solve_circular_radius_for_dilation,
    step,
)

DISK_ROUT_RG = 18.0           # approx outer visible edge of Gargantua's accretion disk (r_g)
DISK_T_PEAK_K = 4_600.0       # approx peak optical temperature of Thorne's anemic disk (K)
MANN_ELLIPSE_ROT_RAD = 0.42   # approx orientation angle of Mann's elongated orbit (rad)


def gargantua_radii(delta: float = GARGANTUA_DELTA) -> dict[str, float]:
    """Return the five key equatorial radii around Gargantua in both gravitational
    radii ``r_g = GM/c^2`` and SI metres:
      * ``horizon_rg``, ``horizon_m``
      * ``photon_rg``,  ``photon_m``
      * ``isco_rg``,    ``isco_m``
      * ``miller_rg``,  ``miller_m``
      * ``parking_rg``, ``parking_m``
    Also provides shorthand keys ``horizon, photon, isco, miller, parking`` (in ``r_g``).
    """
    r_h = float(r_horizon(delta))
    r_ph = float(r_photon_prograde(delta))
    r_isco = float(r_isco_prograde(delta))
    r_mil = float(solve_circular_radius_for_dilation(MILLER_DILATION, delta))
    r_park = float(endurance_parking_radius(delta))  # approx

    return {
        "horizon": r_h,
        "photon": r_ph,
        "isco": r_isco,
        "miller": r_mil,
        "parking": r_park,
        "horizon_rg": r_h,
        "photon_rg": r_ph,
        "isco_rg": r_isco,
        "miller_rg": r_mil,
        "parking_rg": r_park,
        "horizon_m": r_h * RG_GARG,
        "photon_m": r_ph * RG_GARG,
        "isco_m": r_isco * RG_GARG,
        "miller_m": r_mil * RG_GARG,
        "parking_m": r_park * RG_GARG,
        "rg_m": float(RG_GARG),
    }


def miller_orbit(delta: float = GARGANTUA_DELTA) -> dict[str, float]:
    """Return Miller's planet circular equatorial Kerr orbital parameters:
      * ``r_rg``           : coordinate radius in units of GM/c^2 (~1.0000376)
      * ``r_m``            : coordinate radius in metres
      * ``dilation``       : dt / dtau (~61,362)
      * ``omega_rad_s``    : coordinate angular speed dphi/dt (rad/s)
      * ``period_far_s``   : orbital period measured by a far-away clock (s, ~1.72 h)
      * ``period_far_h``   : orbital period measured by a far-away clock (hours)
      * ``period_local_s`` : orbital period in Miller's own proper time frame (s, ~0.10 s)
    """
    r_mil = float(solve_circular_radius_for_dilation(MILLER_DILATION, delta))
    dil = float(circular_dilation(r_mil, delta))
    omega_geom = float(circular_omega(r_mil, delta))
    omega_si = omega_geom / TG_GARG
    period_far_s = (2.0 * math.pi) / omega_si
    period_local_s = period_far_s / dil

    return {
        "r_rg": r_mil,
        "r_m": r_mil * RG_GARG,
        "dilation": dil,
        "omega_rad_s": omega_si,
        "period_far_s": period_far_s,
        "period_far_h": period_far_s / HOUR,
        "period_local_s": period_local_s,
    }


def planet_orbits(n_pts: int = 361) -> dict[str, dict[str, np.ndarray | float | bool | str]]:
    """Return illustrative orbital polylines ``(x_rg, y_rg)`` and ``approx`` flags
    for ``miller``, ``parking`` (Endurance parking orbit), ``mann`` (highly
    elongated ellipse per Kip Thorne Ch. 19), and ``edmunds``.
    """
    th = np.linspace(0.0, 2.0 * math.pi, n_pts)
    r_mil = float(solve_circular_radius_for_dilation(MILLER_DILATION, GARGANTUA_DELTA))
    r_park = float(endurance_parking_radius(GARGANTUA_DELTA))  # approx

    # Mann's elongated ellipse (periapsis 14 r_g, apoapsis 260 r_g, approx per Thorne)
    a_mann = 0.5 * (MANN_PERI_RG + MANN_APO_RG)
    e_mann = (MANN_APO_RG - MANN_PERI_RG) / (MANN_APO_RG + MANN_PERI_RG)
    r_mann = a_mann * (1.0 - e_mann * e_mann) / (1.0 + e_mann * np.cos(th))
    x_mann_0 = r_mann * np.cos(th)
    y_mann_0 = r_mann * np.sin(th)
    c_rot = math.cos(MANN_ELLIPSE_ROT_RAD)
    s_rot = math.sin(MANN_ELLIPSE_ROT_RAD)
    x_mann = c_rot * x_mann_0 - s_rot * y_mann_0
    y_mann = s_rot * x_mann_0 + c_rot * y_mann_0

    return {
        "miller": {
            "name": "Miller's planet",
            "x_rg": r_mil * np.cos(th),
            "y_rg": r_mil * np.sin(th),
            "a_rg": r_mil,
            "e": 0.0,
            "r_visit_rg": r_mil,
            "approx": False,
        },
        "parking": {
            "name": "Endurance parking orbit",
            "x_rg": r_park * np.cos(th),
            "y_rg": r_park * np.sin(th),
            "a_rg": r_park,
            "e": 0.0,
            "r_visit_rg": r_park,
            "approx": True,
        },
        "mann": {
            "name": "Mann's planet",
            "x_rg": x_mann,
            "y_rg": y_mann,
            "a_rg": float(a_mann),
            "e": float(e_mann),
            "r_peri_rg": float(MANN_PERI_RG),
            "r_apo_rg": float(MANN_APO_RG),
            "r_visit_rg": float(MANN_ORBIT_RG),
            "approx": True,
        },
        "edmunds": {
            "name": "Edmunds' planet",
            "x_rg": EDMUNDS_ORBIT_RG * np.cos(th),
            "y_rg": EDMUNDS_ORBIT_RG * np.sin(th),
            "a_rg": float(EDMUNDS_ORBIT_RG),
            "e": 0.0,
            "r_visit_rg": float(EDMUNDS_ORBIT_RG),
            "approx": True,
        },
    }


def disk_profile(n: int = 300) -> dict[str, np.ndarray | float | bool]:
    """Compute an illustrative Novikov-Thorne / Shakura-Sunyaev thin accretion disk
    radial profile from ``r_in = r_ISCO`` out to ``DISK_ROUT_RG`` (approx).

    Returns ``r_rg, r_m, temperature_k, brightness, r_in_rg, r_out_rg, approx``.
    """
    r_in = float(r_isco_prograde(GARGANTUA_DELTA))
    r_rg = np.geomspace(r_in, DISK_ROUT_RG, n)
    # Thin-disk flux factor F(r) ~ (r_in / r)^3 * (1 - sqrt(r_in / r)), T(r) ~ F(r)^(1/4)
    u = r_in / r_rg
    flux_raw = (u ** 3) * np.maximum(1.0 - np.sqrt(u), 0.0)
    temp_raw = flux_raw ** 0.25
    t_max = float(np.max(temp_raw))
    temperature_k = DISK_T_PEAK_K * (temp_raw / max(t_max, 1e-12))
    brightness = (temperature_k / DISK_T_PEAK_K) ** 4

    return {
        "r_rg": r_rg,
        "r_m": r_rg * RG_GARG,
        "temperature_k": temperature_k,
        "brightness": brightness,
        "r_in_rg": r_in,
        "r_out_rg": float(DISK_ROUT_RG),
        "approx": True,
    }


# ---------------------------------------------------------------------------
# A light-ray tracer: what Gargantua and its disk look like from far away
# ---------------------------------------------------------------------------
RENDER_SPIN = 0.999          # traced spin; 1 - 1.3e-14 is numerically intractable, the image barely differs
RENDER_INCL_DEG = 84.0       # camera 6 degrees above the disk plane # approx
RENDER_R_OBS = 500.0         # camera distance (r_g)
RENDER_DISK_ROUT = 15.0      # outer edge of the glowing disk (r_g) # approx
RENDER_HALF_WIDTH = 16.0     # half-width of the image (r_g on the sky)
RENDER_EXPOSURE = 7.0        # tone-mapping exposure for brightness g^4 F # approx


def _ray_rhs(r, th, pr, pth, L, a):
    """Hamilton's equations for a photon (E = 1) in Boyer-Lindquist coordinates:
    2 H Sigma = Delta p_r^2 + p_th^2 - P^2/Delta + (L/sin th - a sin th)^2, P = r^2 + a^2 - a L."""
    s = np.maximum(np.abs(np.sin(th)), 1e-9)
    c = np.cos(th)
    sig = r * r + a * a * c * c
    dlt = r * r - 2.0 * r + a * a
    P = r * r + a * a - a * L
    Wt = L / s - a * s
    dr = dlt * pr / sig
    dth = pth / sig
    dpr = -((r - 1.0) * pr * pr - (2.0 * r * P * dlt - P * P * (r - 1.0)) / (dlt * dlt)) / sig
    dpth = Wt * (L * c / (s * s) + a * c) / sig
    return dr, dth, dpr, dpth


def trace_rays(alpha, beta, a=RENDER_SPIN, incl_deg=RENDER_INCL_DEG, r_obs=RENDER_R_OBS,
               r_in=None, r_out=RENDER_DISK_ROUT, max_steps=4000):
    """Trace photons backwards from a distant camera through the Kerr metric.

    alpha, beta: image-plane impact parameters (r_g). Each photon has E = 1, L = -alpha sin(i) and
    Carter constant Q = beta^2 + cos^2(i)(alpha^2 - a^2). Returns, per ray: `hit` (crossed the disk
    between r_in and r_out, the disk being opaque), `r_hit`, `L`, `captured` (fell into the hole).
    """
    alpha = np.asarray(alpha, dtype=float).ravel()
    beta = np.asarray(beta, dtype=float).ravel()
    th0 = math.radians(incl_deg)
    if r_in is None:
        r_in = _isco_for_spin(a)
    r_h = 1.0 + math.sqrt(max(0.0, 1.0 - a * a))
    L = -alpha * math.sin(th0)
    n = alpha.size
    r = np.full(n, r_obs)
    th = np.full(n, th0)
    pth = -beta.copy()
    dlt0 = r_obs * r_obs - 2.0 * r_obs + a * a
    P0 = r_obs * r_obs + a * a - a * L
    W0 = L / math.sin(th0) - a * math.sin(th0)
    pr = np.sqrt(np.maximum(0.0, (P0 * P0 / dlt0 - pth * pth - W0 * W0) / dlt0))
    hit = np.zeros(n, dtype=bool)
    captured = np.zeros(n, dtype=bool)
    r_hit = np.full(n, np.nan)
    act = np.arange(n)
    for _ in range(max_steps):
        if act.size == 0:
            break
        R, TH, PR, PTH, LL = r[act], th[act], pr[act], pth[act], L[act]
        # integrate backwards in the affine parameter; shorter steps near the poles, where L/sin(th) is stiff
        h = (-0.04 * (R - r_h) - 0.002) * np.clip(4.0 * np.abs(np.sin(TH)), 0.01, 1.0)
        k1 = _ray_rhs(R, TH, PR, PTH, LL, a)
        k2 = _ray_rhs(R + 0.5 * h * k1[0], TH + 0.5 * h * k1[1], PR + 0.5 * h * k1[2], PTH + 0.5 * h * k1[3], LL, a)
        k3 = _ray_rhs(R + 0.5 * h * k2[0], TH + 0.5 * h * k2[1], PR + 0.5 * h * k2[2], PTH + 0.5 * h * k2[3], LL, a)
        k4 = _ray_rhs(R + h * k3[0], TH + h * k3[1], PR + h * k3[2], PTH + h * k3[3], LL, a)
        Rn = R + h / 6.0 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        THn = TH + h / 6.0 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        PRn = PR + h / 6.0 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        PTHn = PTH + h / 6.0 * (k1[3] + 2 * k2[3] + 2 * k3[3] + k4[3])
        c0, c1 = np.cos(TH), np.cos(THn)
        cross = (c0 * c1 <= 0.0) & (c0 != c1)
        f = np.where(cross, c0 / np.where(cross, c0 - c1, 1.0), 0.0)
        rc = R + f * (Rn - R)
        on_disk = cross & (rc >= r_in) & (rc <= r_out)
        r_hit[act[on_disk]] = rc[on_disk]
        hit[act[on_disk]] = True
        fell = Rn - r_h < 0.01
        captured[act[fell & ~on_disk]] = True
        r[act], th[act], pr[act], pth[act] = Rn, THn, PRn, PTHn
        done = on_disk | fell | (Rn > r_obs * 1.05)
        act = act[~done]
    return {"hit": hit, "r_hit": r_hit, "L": L, "captured": captured, "unfinished": act.size}


def _isco_for_spin(a: float) -> float:
    """Prograde ISCO for a moderate spin a (M = 1), Bardeen, Press & Teukolsky (1972)."""
    z1 = 1.0 + (1.0 - a * a) ** (1 / 3) * ((1.0 + a) ** (1 / 3) + (1.0 - a) ** (1 / 3))
    z2 = math.sqrt(3.0 * a * a + z1 * z1)
    return 3.0 + z2 - math.sqrt((3.0 - z1) * (3.0 + z1 + 2.0 * z2))


def _blackbody_rgb(T):
    """Approximate sRGB colour of a blackbody at temperature T (K), 0..1 (Tanner Helland's fit)."""
    t = np.clip(np.asarray(T, dtype=float), 1000.0, 40000.0) / 100.0
    with np.errstate(invalid="ignore", divide="ignore"):
        return _bb(t)


def _bb(t):
    r = np.where(t <= 66, 255.0, 329.698727446 * (t - 60) ** -0.1332047592)
    g = np.where(t <= 66, 99.4708025861 * np.log(t) - 161.1195681661, 288.1221695283 * (t - 60) ** -0.0755148492)
    b = np.where(t >= 66, 255.0, np.where(t <= 19, 0.0, 138.5177312231 * np.log(np.maximum(t - 10, 1e-9)) - 305.0447927307))
    return np.clip(np.stack([r, g, b], axis=-1) / 255.0, 0.0, 1.0)


def render_gargantua(nx: int = 720, ny: int = 360, a: float = RENDER_SPIN, incl_deg: float = RENDER_INCL_DEG) -> dict:
    """Ray-trace Gargantua and a thin, opaque disk from r_in (ISCO) to RENDER_DISK_ROUT.

    Each disk hit is coloured by its observed temperature g T(r) and brightness g^4 F(r), where
    g = 1 / (u^t (1 - Omega L)) is the photon's redshift from an emitter on a circular orbit
    (gravitational redshift plus Doppler), F(r) ~ r^-3 (1 - sqrt(r_in / r)) (approx disk profile) and
    T ~ F^(1/4) peaking at DISK_T_PEAK_K. Rays that fall in are black; rays that escape are transparent.
    Returns `rgba` (ny, nx, 4) floats and the image scale.
    """
    hw = RENDER_HALF_WIDTH
    hh = hw * ny / nx
    al, be = np.meshgrid(np.linspace(-hw, hw, nx), np.linspace(hh, -hh, ny))
    r_in = _isco_for_spin(a)
    res = trace_rays(al, be, a=a, incl_deg=incl_deg, r_in=r_in)
    rgba = np.zeros((ny * nx, 4))
    hit = res["hit"]
    rh = res["r_hit"][hit]
    Lh = res["L"][hit]
    ut = (rh ** 1.5 + a) / (rh ** 0.75 * np.sqrt(rh ** 1.5 - 3.0 * np.sqrt(rh) + 2.0 * a))
    omega = 1.0 / (rh ** 1.5 + a)
    g = 1.0 / (ut * (1.0 - omega * Lh))
    F = rh ** -3 * (1.0 - np.sqrt(r_in / rh))
    rr = np.linspace(r_in, RENDER_DISK_ROUT, 4000)
    Fmax = float(np.max(rr ** -3 * (1.0 - np.sqrt(r_in / rr))))
    T = DISK_T_PEAK_K * (F / Fmax) ** 0.25 * g
    inten = g ** 4 * F / Fmax
    val = 1.0 - np.exp(-RENDER_EXPOSURE * inten)
    rgba[hit, :3] = _blackbody_rgb(T)
    rgba[hit, 3] = np.clip(val, 0.0, 1.0) ** 0.6     # dim disk lets the stars show through (display gamma)
    rgba[res["captured"], 3] = 1.0          # the shadow: opaque black
    return {"rgba": rgba.reshape(ny, nx, 4), "half_width_rg": hw, "half_height_rg": hh, "spin": a,
            "incl_deg": incl_deg, "r_in": r_in, "r_out": RENDER_DISK_ROUT, "unfinished": res["unfinished"],
            "g_min": float(g.min()) if g.size else None, "g_max": float(g.max()) if g.size else None}


def gargantua_image_path(nx: int = 900, ny: int = 450, rerender: bool = False):
    """Render once and cache the image as figures/ix_04_gargantua_render.png (the build reuses it)."""
    from pathlib import Path
    out = Path(__file__).resolve().parent / "figures" / "ix_04_gargantua_render.png"
    if rerender or not out.exists():
        img = render_gargantua(nx, ny)
        out.parent.mkdir(parents=True, exist_ok=True)
        plt.imsave(out, np.clip(img["rgba"], 0.0, 1.0))
    return out


def plot_gargantua_system(radii: dict, orbits: dict, disk: dict):
    """Create the Gargantua system figure: system orbit diagram plus dilation & disk curves."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.8))
    fig.suptitle(
        "Interstellar Phase 4 — Gargantua Kerr System Architecture & Accretion Disk",
        fontsize=13,
        fontweight="bold",
        color=PALETTE["text"],
    )

    # Panel 1: System orbits to scale (inner & middle system out to Mann's apoapsis)
    th = np.linspace(0.0, 2.0 * math.pi, 240)
    ax1.fill(
        radii["horizon_rg"] * np.cos(th),
        radii["horizon_rg"] * np.sin(th),
        color="#05070b",
        edgecolor=PALETTE["amber"],
        lw=1.5,
        zorder=5,
        label=f"Gargantua Horizon & Miller (~1.00004 r_g)",
    )
    ax1.fill(
        DISK_ROUT_RG * np.cos(th),
        DISK_ROUT_RG * np.sin(th),
        color=PALETTE["amber"],
        alpha=0.18,
        zorder=2,
        label=f"Accretion Disk (1.0 - {DISK_ROUT_RG:.0f} r_g, approx)",
    )

    glow_line(
        ax1,
        orbits["parking"]["x_rg"],
        orbits["parking"]["y_rg"],
        color=PALETTE["green"],
        lw=1.9,
        label=f"Endurance Parking Orbit ({radii['parking_rg']:.1f} r_g, approx)",
    )
    glow_line(
        ax1,
        orbits["mann"]["x_rg"],
        orbits["mann"]["y_rg"],
        color=PALETTE["ice"],
        lw=2.1,
        label=f"Mann's Elliptical Orbit ({MANN_PERI_RG:.0f} - {MANN_APO_RG:.0f} r_g, approx)",
    )
    ax1.plot(
        orbits["edmunds"]["x_rg"],
        orbits["edmunds"]["y_rg"],
        "--",
        color=PALETTE["purple"],
        lw=1.5,
        label=f"Edmunds' Orbit ({EDMUNDS_ORBIT_RG:.0f} r_g, approx)",
    )

    ax1.set_xlim(-310.0, 220.0)
    ax1.set_ylim(-240.0, 240.0)
    ax1.set_aspect("equal", adjustable="box")
    ax1.set_xlabel("Equatorial X (r_g  ~  0.987 AU)")
    ax1.set_ylabel("Equatorial Y (r_g  ~  0.987 AU)")
    ax1.set_title("To-Scale Orbits Around Gargantua (1 r_g = 1.48e11 m)")
    ax1.legend(loc="lower left", fontsize=7.8)

    # Panel 2: Radial ordering in (r - 1) log-scale with dilation curve & disk temperature
    dr_grid = np.logspace(-7.2, 2.8, 700)
    r_grid = 1.0 + dr_grid
    dil_grid = circular_dilation(r_grid, GARGANTUA_DELTA)

    glow_line(
        ax2,
        dr_grid,
        dil_grid,
        color=PALETTE["amber"],
        lw=2.2,
        label="Circular Orbit Dilation dt/dtau (r > r_ISCO)",
    )

    markers = [
        ("Event Horizon r_+", radii["horizon_rg"] - 1.0, PALETTE["alarm"], "-"),
        ("Prograde Photon Orbit", radii["photon_rg"] - 1.0, PALETTE["purple"], "--"),
        ("Prograde ISCO", radii["isco_rg"] - 1.0, PALETTE["cyan"], "-."),
        ("Miller's Planet", radii["miller_rg"] - 1.0, PALETTE["amber"], ":"),
        ("Endurance Parking (approx)", radii["parking_rg"] - 1.0, PALETTE["green"], "--"),
    ]
    for lbl, dr_m, col, ls in markers:
        ax2.axvline(dr_m, color=col, ls=ls, lw=1.4, alpha=0.85, label=f"{lbl} (r-1 = {dr_m:.2e})")

    ax2_r = ax2.twinx()
    ax2_r.plot(
        disk["r_rg"] - 1.0,
        disk["temperature_k"],
        color=PALETTE["ice"],
        lw=1.8,
        alpha=0.85,
        label="Disk Temperature (K, approx)",
    )
    ax2_r.set_ylabel("Accretion Disk Temperature (K, approx)", color=PALETTE["ice"])
    ax2_r.tick_params(axis="y", labelcolor=PALETTE["ice"])
    ax2_r.spines["right"].set_visible(True)
    ax2_r.spines["right"].set_color(PALETTE["spine"])
    ax2_r.grid(False)

    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlim(8e-8, 600.0)
    ax2.set_ylim(1.0, 2e5)
    ax2.set_xlabel("Coordinate Offset Above M = 1  (r - 1) / r_g")
    ax2.set_ylabel("Time Dilation Factor  dt / dtau", color=PALETTE["amber"])
    ax2.tick_params(axis="y", labelcolor=PALETTE["amber"])
    ax2.set_title("Ordered Kerr Radii (r_+ < r_ph < r_ISCO < r_Miller < r_park) & Disk")

    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2_r.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="upper right", fontsize=7.2)

    return save(fig, "ix_04_gargantua")


def main() -> None:
    print("=" * 72)
    print("Interstellar [ix_04] — The Gargantua Kerr Black Hole System")
    print("=" * 72)

    radii = gargantua_radii()
    step(
        1,
        "Gargantua Fundamental Scale & Strictly Ordered Kerr Radii (gargantua_radii)",
        f"Mass M = 1.0e8 M_sun, spin delta = 1 - a/M = {GARGANTUA_DELTA:.1e}, "
        f"r_g = {RG_GARG:.4e} m ({RG_GARG/AU:.3f} AU):\n"
        f"  1. Event horizon   r_+     = {radii['horizon_rg']:.9f} r_g  ({radii['horizon_m']/1e9:8.3f} million km)\n"
        f"  2. Photon orbit    r_ph    = {radii['photon_rg']:.9f} r_g  ({radii['photon_m']/1e9:8.3f} million km)\n"
        f"  3. Prograde ISCO   r_ISCO  = {radii['isco_rg']:.9f} r_g  ({radii['isco_m']/1e9:8.3f} million km)\n"
        f"  4. Miller's planet r_Mil   = {radii['miller_rg']:.9f} r_g  ({radii['miller_m']/1e9:8.3f} million km)\n"
        f"  5. Endurance park  r_park  = {radii['parking_rg']:11.4f} r_g  ({radii['parking_m']/1e9:8.1f} million km, approx)",
    )

    mil = miller_orbit()
    step(
        2,
        "Miller's Planet Relativistic Orbit Kinematics (miller_orbit)",
        f"Sitting just delta_r = {mil['r_rg'] - radii['isco_rg']:.3e} r_g outside the prograde ISCO:\n"
        f"  * Time dilation dt/dtau       : {mil['dilation']:,.1f} (1 hour = 7.00 years on Earth)\n"
        f"  * Orbital period (far clock)  : {mil['period_far_h']:.2f} hours ({mil['period_far_s']:,.1f} s, Thorne: 1.7 h)\n"
        f"  * Orbital period (local time) : {mil['period_local_s']*1e3:.1f} ms ({mil['period_local_s']:.4f} s — 10 orbits per second!)",
    )

    orbits = planet_orbits()
    disk = disk_profile()
    step(
        3,
        "Planetary Orbits & Anemic Accretion Disk (planet_orbits, disk_profile)",
        f"  * Miller's planet  : circular at {orbits['miller']['a_rg']:.7f} r_g (approx={orbits['miller']['approx']})\n"
        f"  * Endurance park   : circular at {orbits['parking']['a_rg']:.2f} r_g (approx={orbits['parking']['approx']})\n"
        f"  * Mann's planet    : ellipse {MANN_PERI_RG:.0f} -> {MANN_APO_RG:.0f} r_g, e = {orbits['mann']['e']:.3f} (approx={orbits['mann']['approx']})\n"
        f"  * Edmunds' planet  : circular at {orbits['edmunds']['a_rg']:.0f} r_g (approx={orbits['edmunds']['approx']})\n"
        f"  * Accretion disk   : r_in = {disk['r_in_rg']:.5f} r_g to r_out = {disk['r_out_rg']:.1f} r_g, T_peak = {np.max(disk['temperature_k']):,.0f} K (approx)",
    )

    plot_gargantua_system(radii, orbits, disk)


if __name__ == "__main__":
    main()

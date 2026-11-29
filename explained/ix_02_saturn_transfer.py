"""
Phase 2: Two Years to Saturn — Heliocentric Lambert Transfer
============================================================
Covers the Endurance's two-year interplanetary cruise from Earth to Saturn in
*Interstellar* (2014), passing Mars's orbit on the way out to the wormhole
parked near Saturn.

Physics modelled here:
  1. Universal-variable Lambert boundary-value solver ``lambert(r1, r2, tof, mu)``
     using universal anomaly ``z = alpha * x^2`` and the Stumpff functions
     ``C(z)`` and ``S(z)`` across elliptic (``z > 0``), parabolic (``z = 0``),
     and hyperbolic (``z < 0``) orbits, with an exact analytical/1-D branch at
     ``Delta_nu = pi`` (180-deg Hohmann geometry where ``p = 2 r1 r2 / (r1 + r2)``).
  2. Heliocentric Earth-to-Saturn transfer ``saturn_transfer(tof=SATURN_TRIP_S)``:
       * A minimum-energy Hohmann transfer from Earth (1.000 AU) to Saturn
         (9.5826 AU) has semi-major axis ``a_H = 5.2913 AU`` and takes
         ``hohmann_tof = pi * sqrt(a_H^3 / mu_Sun) = 6.09 years``.
       * Even a parabolic tangent escape from 1 AU takes 2.55 years to reach
         Saturn's distance.
       * Therefore, the film's 2.00-year trip requires a fast heliocentric
         hyperbola (``e ~ 1.19``, departure excess speed ``v_inf ~ 14.9 km/s``,
         ``C3 ~ 223 km^2/s^2``).

Where the film is vague:
  * The film states the trip to Saturn takes two years and passes Mars, without
    specifying the launch epoch, parking-orbit altitude, or propulsion system
    Delta-v budget. Planetary orbits are modelled as circular and coplanar
    (``# approx``), with Saturn phased so the Endurance meets it at ``t = tof``.
"""
from __future__ import annotations

import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import (  # noqa: E402
    A_EARTH,
    A_MARS,
    A_SATURN,
    AU,
    DAY,
    MU_EARTH,
    MU_SUN,
    PALETTE,
    R_EARTH,
    SATURN_TRIP_S,
    YEAR,
    annotate_event,
    glow_line,
    save,
    step,
)

LEO_PARK_ALT_M = 400_000.0  # approx 400 km circular LEO departure altitude


def stumpff_c_s(z: float) -> tuple[float, float]:
    """Evaluate Stumpff functions C(z) and S(z) for elliptic (z > 0), parabolic
    (z ~ 0), and hyperbolic (z < 0) universal variable z = alpha * x^2.
    """
    if abs(z) < 1e-4:
        c = 0.5 - z / 24.0 + (z * z) / 720.0 - (z ** 3) / 40320.0
        s = (1.0 / 6.0) - z / 120.0 + (z * z) / 5040.0 - (z ** 3) / 362880.0
        return c, s
    if z > 0.0:
        sz = math.sqrt(z)
        return (1.0 - math.cos(sz)) / z, (sz - math.sin(sz)) / (z * sz)
    sz = math.sqrt(-z)
    return (math.cosh(sz) - 1.0) / (-z), (math.sinh(sz) - sz) / ((-z) * sz)


def _kepler_propagate_uv(r0_vec: np.ndarray, v0_vec: np.ndarray, dt: float, mu: float) -> tuple[np.ndarray, np.ndarray]:
    """Propagate heliocentric state (r0, v0) by dt using universal variables."""
    if abs(dt) < 1e-12:
        return r0_vec.copy(), v0_vec.copy()
    sqrt_mu = math.sqrt(mu)
    r0 = float(np.linalg.norm(r0_vec))
    v0_sq = float(np.dot(v0_vec, v0_vec))
    r0_dot_v0 = float(np.dot(r0_vec, v0_vec))
    sigma0 = r0_dot_v0 / sqrt_mu
    alpha = 2.0 / r0 - v0_sq / mu

    # Initial guess and robust bracket for universal anomaly x
    if alpha > 0.0:
        x_max = 2.0 * math.pi / math.sqrt(alpha) * 1.5
    else:
        x_max = 6.5 / math.sqrt(max(abs(alpha), 1e-24))
    x_lo, x_hi = (0.0, x_max) if dt >= 0.0 else (-x_max, 0.0)
    x = 0.5 * (x_lo + x_hi)

    for _ in range(80):
        z = alpha * x * x
        c, s = stumpff_c_s(z)
        t_x = ((x ** 3) * s + sigma0 * (x ** 2) * c + r0 * x * (1.0 - z * s)) / sqrt_mu
        err = t_x - dt
        if abs(err) <= 1e-8 * max(abs(dt), 1.0):
            break
        r_x = (x ** 2) * c + sigma0 * x * (1.0 - z * s) + r0 * (1.0 - z * c)
        dtdx = max(r_x / sqrt_mu, 1e-12)
        if err < 0.0:
            x_lo = x
        else:
            x_hi = x
        x_new = x - err / dtdx
        if not (x_lo < x_new < x_hi):
            x_new = 0.5 * (x_lo + x_hi)
        x = x_new

    z = alpha * x * x
    c, s = stumpff_c_s(z)
    r_x = (x ** 2) * c + sigma0 * x * (1.0 - z * s) + r0 * (1.0 - z * c)
    f = 1.0 - (x ** 2) * c / r0
    g = dt - (x ** 3) * s / sqrt_mu
    fdot = (sqrt_mu / (r0 * r_x)) * x * (z * s - 1.0)
    gdot = 1.0 - (x ** 2) * c / r_x
    return f * r0_vec + g * v0_vec, fdot * r0_vec + gdot * v0_vec


def lambert(
    r1,
    r2,
    tof: float,
    mu: float = MU_SUN,
    prograde: bool = True,
) -> dict[str, np.ndarray | float]:
    """Solve Lambert's two-point orbital boundary-value problem using universal
    variables (supporting elliptic, parabolic, hyperbolic, and 180-deg Hohmann
    transfers).

    Parameters
    ----------
    r1, r2 : array-like (shape (2,) or (3,))
        Initial and final position vectors (m).
    tof : float
        Time of flight (s, must be > 0).
    mu : float
        Gravitational parameter (m^3/s^2).
    prograde : bool
        True for prograde motion (+z normal), False for retrograde (-z normal).

    Returns
    -------
    dict with keys ``v1, v2, a, z, dnu_rad, tof``.
    """
    if tof <= 0.0:
        raise ValueError("Time of flight tof must be positive")
    r1_in = np.asarray(r1, dtype=float)
    r2_in = np.asarray(r2, dtype=float)
    is_2d = r1_in.shape == (2,)
    r1_vec = np.array([r1_in[0], r1_in[1], 0.0]) if is_2d else r1_in.copy()
    r2_vec = np.array([r2_in[0], r2_in[1], 0.0]) if is_2d else r2_in.copy()

    r1_mag = float(np.linalg.norm(r1_vec))
    r2_mag = float(np.linalg.norm(r2_vec))
    u1 = r1_vec / r1_mag
    u2 = r2_vec / r2_mag

    cos_dnu = float(np.clip(np.dot(u1, u2), -1.0, 1.0))
    cross_12 = np.cross(u1, u2)
    cross_norm = float(np.linalg.norm(cross_12))

    # Determine orbital plane unit normal and transfer angle dnu in (0, 2*pi)
    if cross_norm < 1e-11:
        u_normal = np.array([0.0, 0.0, 1.0 if prograde else -1.0])
        dnu = math.pi
    else:
        u_normal = cross_12 / cross_norm
        if (prograde and cross_12[2] < 0.0) or ((not prograde) and cross_12[2] > 0.0):
            u_normal = -u_normal
            dnu = 2.0 * math.pi - math.acos(cos_dnu)
        else:
            dnu = math.acos(cos_dnu)

    u_theta1 = np.cross(u_normal, u1)
    u_theta2 = np.cross(u_normal, u2)

    # Special exact branch for 180-deg transfer (dnu == pi, including Hohmann transfer)
    if abs(math.sin(dnu)) < 1e-10:
        p = 2.0 * r1_mag * r2_mag / (r1_mag + r2_mag)
        h = math.sqrt(mu * p)
        v1_theta = h / r1_mag
        v2_theta = h / r2_mag
        a_hoh = 0.5 * (r1_mag + r2_mag)
        t_hoh = math.pi * math.sqrt((a_hoh ** 3) / mu)

        if abs(tof - t_hoh) <= 1e-7 * t_hoh:
            v1_r = 0.0
            v2_r = 0.0
            a_val = a_hoh
            z_val = math.pi ** 2
        else:
            # For tof < t_hoh at dnu = pi, solve monotonically for radial velocity v1_r
            sign_r = 1.0 if r2_mag >= r1_mag else -1.0

            def tof_for_vr(vr_mag: float) -> tuple[float, float, float]:
                v1_sq = v1_theta * v1_theta + vr_mag * vr_mag
                alpha = 2.0 / r1_mag - v1_sq / mu
                sigma0 = (r1_mag * sign_r * vr_mag) / math.sqrt(mu)
                if alpha > 1e-12:
                    e_val = math.sqrt(max(1.0 - p * alpha, 0.0))
                    cos_e1 = float(np.clip((1.0 - r1_mag * alpha) / max(e_val, 1e-15), -1.0, 1.0))
                    cos_e2 = float(np.clip((1.0 - r2_mag * alpha) / max(e_val, 1e-15), -1.0, 1.0))
                    # At dnu = pi, r1 and r2 sit on opposite sides of the semi-latus rectum
                    e1 = -math.acos(cos_e1) * sign_r
                    e2 = math.acos(cos_e2) * sign_r
                    de = e2 - e1
                    if de < 0.0:
                        de += 2.0 * math.pi
                    x = de / math.sqrt(alpha)
                else:
                    e_val = math.sqrt(max(1.0 - p * alpha, 1.0))
                    cosh_h1 = max((1.0 - r1_mag * alpha) / e_val, 1.0)
                    cosh_h2 = max((1.0 - r2_mag * alpha) / e_val, 1.0)
                    dh = math.acosh(cosh_h2) + math.acosh(cosh_h1)
                    x = dh / math.sqrt(-alpha)
                z_cur = alpha * x * x
                c_cur, s_cur = stumpff_c_s(z_cur)
                t_cur = ((x ** 3) * s_cur + sigma0 * (x ** 2) * c_cur + r1_mag * x * (1.0 - z_cur * s_cur)) / math.sqrt(mu)
                return t_cur, alpha, z_cur

            lo_vr, hi_vr = 0.0, 15.0 * v1_theta
            for _ in range(80):
                mid_vr = 0.5 * (lo_vr + hi_vr)
                t_mid, alpha_mid, z_mid = tof_for_vr(mid_vr)
                if t_mid > tof:
                    lo_vr = mid_vr
                else:
                    hi_vr = mid_vr
            v1_r = sign_r * 0.5 * (lo_vr + hi_vr)
            # At dnu = pi, e*sin(nu2) = -e*sin(nu1), so v2_r = -v1_r
            v2_r = -v1_r
            _, alpha_val, z_val = tof_for_vr(abs(v1_r))
            a_val = 1.0 / alpha_val if abs(alpha_val) > 1e-15 else np.inf

        v1_3d = v1_r * u1 + v1_theta * u_theta1
        v2_3d = v2_r * u2 + v2_theta * u_theta2
        return {
            "v1": v1_3d[:2] if is_2d else v1_3d,
            "v2": v2_3d[:2] if is_2d else v2_3d,
            "a": float(a_val),
            "z": float(z_val),
            "dnu_rad": float(dnu),
            "tof": float(tof),
        }

    # General universal-variable Lambert solver for 0 < dnu < 2*pi, dnu != pi
    sqrt_mu = math.sqrt(mu)
    A = math.sin(dnu) * math.sqrt(r1_mag * r2_mag / (1.0 - cos_dnu))

    def y_of_z(z: float) -> float:
        c, s = stumpff_c_s(z)
        return r1_mag + r2_mag + A * (z * s - 1.0) / math.sqrt(max(c, 1e-30))

    def tof_of_z(z: float) -> float:
        c, s = stumpff_c_s(z)
        y = r1_mag + r2_mag + A * (z * s - 1.0) / math.sqrt(max(c, 1e-30))
        if y <= 0.0:
            return 0.0
        x = math.sqrt(y / c)
        return ((x ** 3) * s + A * math.sqrt(y)) / sqrt_mu

    # Find lower bound z_low where y(z) > 0
    z_low = -4.0 * math.pi * math.pi
    while y_of_z(z_low) <= 0.0:
        z_low *= 0.5
        if abs(z_low) < 1e-12:
            break
    if A > 0.0:
        # Refine lower bound to just above the y(z) = 0 asymptote
        lo_a, hi_a = -4.0 * (math.pi ** 2), 4.0 * (math.pi ** 2)
        while y_of_z(lo_a) > 0.0:
            lo_a *= 2.0
        for _ in range(60):
            mid = 0.5 * (lo_a + hi_a)
            if y_of_z(mid) > 0.0:
                hi_a = mid
            else:
                lo_a = mid
        z_low = hi_a + 1e-7

    z_high = (2.0 * math.pi - 1e-4) ** 2
    while tof_of_z(z_low) > tof and z_low > -1e4:
        z_low *= 2.0

    lo, hi = z_low, z_high
    z = 0.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        t_mid = tof_of_z(mid)
        if abs(t_mid - tof) <= 1e-9 * tof:
            z = mid
            break
        if t_mid < tof:
            lo = mid
        else:
            hi = mid
        z = mid

    c, s = stumpff_c_s(z)
    y = y_of_z(z)
    f = 1.0 - y / r1_mag
    g = A * math.sqrt(y / mu)
    gdot = 1.0 - y / r2_mag

    v1_3d = (r2_vec - f * r1_vec) / g
    v2_3d = (gdot * r2_vec - r1_vec) / g
    alpha = 2.0 / r1_mag - float(np.dot(v1_3d, v1_3d)) / mu
    a_val = 1.0 / alpha if abs(alpha) > 1e-15 else np.inf

    return {
        "v1": v1_3d[:2] if is_2d else v1_3d,
        "v2": v2_3d[:2] if is_2d else v2_3d,
        "a": float(a_val),
        "z": float(z),
        "dnu_rad": float(dnu),
        "tof": float(tof),
    }


def _tangent_departure_angle(r1_mag: float, r2_mag: float, tof: float, mu: float) -> float:
    """Find the true anomaly transfer angle dnu in (0, pi] for an orbit with
    perihelion at r1_mag that reaches radius r2_mag at time tof.
    """
    a_hoh = 0.5 * (r1_mag + r2_mag)
    t_hoh = math.pi * math.sqrt((a_hoh ** 3) / mu)
    if tof >= t_hoh * (1.0 - 1e-9):
        return math.pi

    # Parameterise by perihelion speed v1 >= v_hohmann: at perihelion r1_dot_v1 = 0
    v_hoh = math.sqrt(2.0 * mu * r2_mag / (r1_mag * (r1_mag + r2_mag)))

    def tof_and_dnu_for_v1(v1: float) -> tuple[float, float]:
        h = r1_mag * v1
        p = (h * h) / mu
        alpha = 2.0 / r1_mag - (v1 * v1) / mu
        e = p / r1_mag - 1.0
        cos_dnu = float(np.clip((p / r2_mag - 1.0) / max(e, 1e-12), -1.0, 1.0))
        dnu = math.acos(cos_dnu)
        if alpha > 1e-12:
            a = 1.0 / alpha
            cos_e = float(np.clip((1.0 - r2_mag / a) / max(e, 1e-12), -1.0, 1.0))
            big_e = math.acos(cos_e)
            t_val = math.sqrt((a ** 3) / mu) * (big_e - e * math.sin(big_e))
        else:
            a_neg = -1.0 / min(alpha, -1e-12)
            cosh_h = max((1.0 + r2_mag / a_neg) / max(e, 1.0 + 1e-12), 1.0)
            big_h = math.acosh(cosh_h)
            t_val = math.sqrt((a_neg ** 3) / mu) * (e * math.sinh(big_h) - big_h)
        return t_val, dnu

    lo_v = v_hoh
    hi_v = v_hoh * 4.0
    while tof_and_dnu_for_v1(hi_v)[0] > tof:
        hi_v *= 1.5
    for _ in range(80):
        mid_v = 0.5 * (lo_v + hi_v)
        t_mid, _ = tof_and_dnu_for_v1(mid_v)
        if t_mid > tof:
            lo_v = mid_v
        else:
            hi_v = mid_v
    _, dnu_sol = tof_and_dnu_for_v1(0.5 * (lo_v + hi_v))
    return dnu_sol


def saturn_transfer(tof: float = SATURN_TRIP_S, n_steps: int = 400) -> dict[str, np.ndarray | float]:
    """Compute the Endurance's heliocentric transfer from Earth (1.0 AU) to Saturn
    (9.5826 AU) in time ``tof`` using ``lambert``.

    Planets move on circular coplanar orbits; Earth starts at ``(1 AU, 0)`` at
    ``t = 0``, Mars is phased for the early inner-system flyby, and Saturn is
    phased so that it arrives at the Endurance's intercept point at ``t = tof``.

    Returns
    -------
    dict with keys ``t, x_au, y_au, earth_x_au, earth_y_au, mars_x_au, mars_y_au,
    saturn_x_au, saturn_y_au, v_inf_depart, v_inf_arrive, c3, dv_from_leo,
    hohmann_tof``.
    """
    a_hoh = 0.5 * (A_EARTH + A_SATURN)
    hohmann_tof = math.pi * math.sqrt((a_hoh ** 3) / MU_SUN)

    dnu = _tangent_departure_angle(A_EARTH, A_SATURN, tof, MU_SUN)
    r1_vec = np.array([A_EARTH, 0.0, 0.0])
    r2_vec = np.array([A_SATURN * math.cos(dnu), A_SATURN * math.sin(dnu), 0.0])

    sol = lambert(r1_vec, r2_vec, tof, MU_SUN, prograde=True)
    v1_vec = np.asarray(sol["v1"], dtype=float)
    v2_vec = np.asarray(sol["v2"], dtype=float)

    # Planet mean motions (coplanar circular orbits, approx)
    omega_earth = math.sqrt(MU_SUN / (A_EARTH ** 3))
    omega_mars = math.sqrt(MU_SUN / (A_MARS ** 3))
    omega_saturn = math.sqrt(MU_SUN / (A_SATURN ** 3))

    # Earth velocity at t = 0 and Saturn velocity at t = tof
    v_earth_0 = np.array([0.0, math.sqrt(MU_SUN / A_EARTH), 0.0])
    v_saturn_f = math.sqrt(MU_SUN / A_SATURN) * np.array([-math.sin(dnu), math.cos(dnu), 0.0])

    v_inf_depart = float(np.linalg.norm(v1_vec - v_earth_0))
    v_inf_arrive = float(np.linalg.norm(v2_vec - v_saturn_f))
    c3 = v_inf_depart * v_inf_depart

    # Oberth injection Delta-v from a 400 km circular LEO parking orbit (approx)
    r_leo = R_EARTH + LEO_PARK_ALT_M
    v_leo = math.sqrt(MU_EARTH / r_leo)
    v_perigee = math.sqrt(c3 + 2.0 * MU_EARTH / r_leo)
    dv_from_leo = v_perigee - v_leo

    t_arr = np.linspace(0.0, tof, n_steps + 1)
    x_au = np.zeros_like(t_arr)
    y_au = np.zeros_like(t_arr)

    for i, t_s in enumerate(t_arr):
        r_t, _ = _kepler_propagate_uv(r1_vec, v1_vec, float(t_s), MU_SUN)
        x_au[i] = r_t[0] / AU
        y_au[i] = r_t[1] / AU

    # Find when Endurance crosses Mars's orbital radius so Mars can be phased for the flyby
    r_craft_m = np.hypot(x_au, y_au) * AU
    idx_mars = int(np.argmin(np.abs(r_craft_m - A_MARS)))
    theta_mars_flyby = math.atan2(y_au[idx_mars], x_au[idx_mars])
    theta_mars_0 = theta_mars_flyby - omega_mars * float(t_arr[idx_mars])

    # Saturn is phased so that theta_saturn(tof) == dnu
    theta_saturn_0 = dnu - omega_saturn * tof

    th_e = omega_earth * t_arr
    th_m = theta_mars_0 + omega_mars * t_arr
    th_s = theta_saturn_0 + omega_saturn * t_arr

    earth_x_au = (A_EARTH / AU) * np.cos(th_e)
    earth_y_au = (A_EARTH / AU) * np.sin(th_e)
    mars_x_au = (A_MARS / AU) * np.cos(th_m)
    mars_y_au = (A_MARS / AU) * np.sin(th_m)
    saturn_x_au = (A_SATURN / AU) * np.cos(th_s)
    saturn_y_au = (A_SATURN / AU) * np.sin(th_s)

    return {
        "t": t_arr,
        "x_au": x_au,
        "y_au": y_au,
        "earth_x_au": earth_x_au,
        "earth_y_au": earth_y_au,
        "mars_x_au": mars_x_au,
        "mars_y_au": mars_y_au,
        "saturn_x_au": saturn_x_au,
        "saturn_y_au": saturn_y_au,
        "v_inf_depart": float(v_inf_depart),
        "v_inf_arrive": float(v_inf_arrive),
        "c3": float(c3),
        "dv_from_leo": float(dv_from_leo),
        "hohmann_tof": float(hohmann_tof),
    }


def plot_saturn_transfer(fast: dict, hoh: dict):
    """Plot the 2-year fast hyperbolic transfer alongside the 6.1-year Hohmann ellipse."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.8))
    fig.suptitle(
        "Interstellar Phase 2 — Two-Year Heliocentric Transfer from Earth to Saturn",
        fontsize=13,
        fontweight="bold",
        color=PALETTE["text"],
    )

    th = np.linspace(0.0, 2.0 * math.pi, 360)
    for r_p_au, col, lbl in [
        (A_EARTH / AU, PALETTE["earth"], "Earth Orbit (1.00 AU)"),
        (A_MARS / AU, PALETTE["mars"], "Mars Orbit (1.52 AU)"),
        (A_SATURN / AU, PALETTE["saturn"], "Saturn Orbit (9.58 AU)"),
    ]:
        ax1.plot(r_p_au * np.cos(th), r_p_au * np.sin(th), ":", color=col, lw=1.1, alpha=0.75, label=lbl)

    glow_line(
        ax1,
        fast["x_au"],
        fast["y_au"],
        color=PALETTE["amber"],
        lw=2.4,
        label="Endurance 2.0-yr Fast Transfer (Hyperbolic)",
    )
    ax1.plot(
        hoh["x_au"],
        hoh["y_au"],
        "--",
        color=PALETTE["ice"],
        lw=1.7,
        label=f"Minimum-Energy Hohmann ({fast['hohmann_tof']/YEAR:.2f} yr)",
    )

    ax1.plot(0.0, 0.0, "o", color=PALETTE["amber"], ms=7, zorder=6)
    ax1.plot(fast["x_au"][0], fast["y_au"][0], "o", color=PALETTE["earth"], ms=7, zorder=6)
    ax1.plot(fast["x_au"][-1], fast["y_au"][-1], "o", color=PALETTE["saturn"], ms=8, zorder=6)

    annotate_event(
        ax1,
        "Earth Departure\n(t = 0, r = 1.00 AU)",
        xy=(fast["x_au"][0], fast["y_au"][0]),
        xytext=(12, -26),
        color=PALETTE["earth"],
        fontsize=8.0,
    )
    annotate_event(
        ax1,
        f"Saturn Arrival\n(t = 2.00 yr, r = {A_SATURN/AU:.2f} AU)",
        xy=(fast["x_au"][-1], fast["y_au"][-1]),
        xytext=(14, -12),
        color=PALETTE["saturn"],
        fontsize=8.0,
    )

    ax1.set_aspect("equal", adjustable="datalim")
    ax1.set_xlabel("Heliocentric Ecliptic X (AU)")
    ax1.set_ylabel("Heliocentric Ecliptic Y (AU)")
    ax1.set_title("Heliocentric Trajectory: 2-Year Fast vs 6.1-Year Hohmann")
    ax1.legend(loc="lower left", fontsize=7.8)

    # Panel 2: Heliocentric radius vs time and departure Delta-v comparison
    t_yr_fast = fast["t"] / YEAR
    r_au_fast = np.hypot(fast["x_au"], fast["y_au"])
    t_yr_hoh = hoh["t"] / YEAR
    r_au_hoh = np.hypot(hoh["x_au"], hoh["y_au"])

    glow_line(ax2, t_yr_fast, r_au_fast, color=PALETTE["amber"], lw=2.3, label="Endurance 2.0-yr Transfer r(t)")
    ax2.plot(t_yr_hoh, r_au_hoh, "--", color=PALETTE["ice"], lw=1.8, label="Hohmann Transfer r(t) (6.09 yr)")
    ax2.axhline(A_MARS / AU, color=PALETTE["mars"], ls=":", lw=1.1, label="Mars Orbit (1.52 AU)")
    ax2.axhline(A_SATURN / AU, color=PALETTE["saturn"], ls=":", lw=1.2, label="Saturn Orbit (9.58 AU)")

    idx_m = int(np.argmin(np.abs(r_au_fast - A_MARS / AU)))
    ax2.plot(t_yr_fast[idx_m], r_au_fast[idx_m], "o", color=PALETTE["mars"], ms=6.5, zorder=6)
    annotate_event(
        ax2,
        f"Mars Orbit Crossing\n(t = {fast['t'][idx_m]/DAY:.0f} d)",
        xy=(t_yr_fast[idx_m], r_au_fast[idx_m]),
        xytext=(24, 16),
        color=PALETTE["mars"],
        fontsize=8.0,
    )
    annotate_event(
        ax2,
        f"2-yr Saturn Intercept\nv_inf = {fast['v_inf_depart']/1e3:.2f} km/s\nLEO dv = {fast['dv_from_leo']/1e3:.2f} km/s",
        xy=(t_yr_fast[-1], r_au_fast[-1]),
        xytext=(25, -35),
        color=PALETTE["amber"],
        fontsize=8.0,
    )

    ax2.set_xlabel("Mission Elapsed Time Since Earth Departure (years)")
    ax2.set_ylabel("Heliocentric Distance  r (AU)")
    ax2.set_title("Heliocentric Distance vs Time")
    ax2.legend(loc="lower right", fontsize=8.0)

    return save(fig, "ix_02_saturn_transfer")


def main() -> None:
    print("=" * 72)
    print("Interstellar [ix_02] — Two-Year Heliocentric Transfer to Saturn")
    print("=" * 72)

    fast = saturn_transfer(tof=SATURN_TRIP_S)
    hoh = saturn_transfer(tof=fast["hohmann_tof"])

    step(
        1,
        "Minimum-Energy Hohmann Benchmark (Earth 1.00 AU -> Saturn 9.58 AU)",
        f"Semi-major axis a_H = {0.5*(A_EARTH+A_SATURN)/AU:.4f} AU:\n"
        f"  * Hohmann transit time  : {fast['hohmann_tof']/YEAR:.2f} years ({fast['hohmann_tof']:,.0f} s)\n"
        f"  * Departure v_infinity  : {hoh['v_inf_depart']/1e3:.2f} km/s (C3 = {hoh['c3']/1e6:.1f} km^2/s^2)\n"
        f"  * Arrival v_infinity    : {hoh['v_inf_arrive']/1e3:.2f} km/s\n"
        f"  * LEO departure Delta-v : {hoh['dv_from_leo']/1e3:.2f} km/s (from 400 km LEO, approx)",
    )

    r_arr_au = math.hypot(float(fast["x_au"][-1]), float(fast["y_au"][-1]))
    r_craft_au = np.hypot(fast["x_au"], fast["y_au"])
    idx_mars = int(np.argmin(np.abs(r_craft_au - A_MARS / AU)))
    step(
        2,
        "Endurance 2.00-Year Fast Hyperbolic Transfer (saturn_transfer)",
        f"To reach Saturn in 2.00 years as stated in the film, the Endurance flies a\n"
        f"heliocentric hyperbola solved via universal-variable Lambert:\n"
        f"  * Departure v_infinity  : {fast['v_inf_depart']/1e3:.2f} km/s (C3 = {fast['c3']/1e6:.1f} km^2/s^2)\n"
        f"  * LEO departure Delta-v : {fast['dv_from_leo']/1e3:.2f} km/s (from 400 km LEO, approx)\n"
        f"  * Mars orbit crossing   : t = {fast['t'][idx_mars]/DAY:.1f} days at r = {r_craft_au[idx_mars]:.3f} AU\n"
        f"  * Saturn arrival radius : r(2.00 yr) = {r_arr_au:.4f} AU (target {A_SATURN/AU:.4f} AU)\n"
        f"  * Arrival v_infinity    : {fast['v_inf_arrive']/1e3:.2f} km/s relative to Saturn",
    )

    plot_saturn_transfer(fast, hoh)


if __name__ == "__main__":
    main()

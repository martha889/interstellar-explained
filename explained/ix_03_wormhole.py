"""
Phase 3: Through the Wormhole Near Saturn — Ellis Geometry & Null Geodesic Lensing
==================================================================================
Covers the Endurance's approach to and transit through the spherical wormhole
orbiting near Saturn in *Interstellar* (2014). As Romilly explains to Cooper by
folding a sheet of paper and pushing a pencil through it, a three-dimensional
mouth appears not as a flat circle in space, but as a crystal-like **sphere**
that lenses the light of the distant galaxy on the other side.

Physics modelled here:
  1. Zero-tidal-force Bronnikov-Ellis / Morris-Thorne wormhole metric (Kip
     Thorne, *The Science of Interstellar*, Ch. 14):
         ds^2 = -c^2 dt^2 + dl^2 + r(l)^2 (dtheta^2 + sin^2(theta) dphi^2)
         r(l) = sqrt(rho^2 + l^2)
     where ``l in (-inf, +inf)`` is the proper radial distance through the
     throat (``l < 0`` Solar System, ``l = 0`` throat of radius ``r(0) = rho``,
     ``l > 0`` Gargantua system).
  2. Isometric 3-D Euclidean embedding diagram ``embedding_profile()`` of the
     equatorial slice (``t = const, theta = pi/2``):
         dr^2 + dz^2 = dl^2  =>  dz/dl = rho / sqrt(rho^2 + l^2)
         z(l) = rho * arcsinh(l / rho)
  3. Proper axial transit ``transit(v=...)`` at speed ``dl/dt = v`` through
     ``l = 0``, where the circumferential radius reaches its minimum ``r(0) = rho``.
  4. Equatorial null geodesic bending ``deflection_angle(b)`` and ray tracing
     ``lensing_rays()``:
         dphi / dl = +- b / [ r(l) * sqrt(r(l)^2 - b^2) ]
     Rays with impact parameter ``|b| > rho`` turn back in our universe at
     ``l_min = -sqrt(b^2 - rho^2)`` with deflection angle ``alpha(b) = Delta_phi - pi``
     that diverges logarithmically as ``b -> rho+`` (the unstable photon sphere
     at the throat). Rays with ``|b| < rho`` pass through ``l = 0`` into the
     Gargantua universe.

Where the film is vague:
  * Dialogue states the wormhole is a sphere roughly two kilometres across, so
    we set ``RHO_M = 1000.0 # approx`` (1 km throat radius). The transit speed
    and interior length are not stated quantitatively and are marked ``# approx``.
"""
from __future__ import annotations

import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import integrate  # noqa: E402

from common import (  # noqa: E402
    PALETTE,
    annotate_event,
    glow_line,
    save,
    step,
)

RHO_M = 1000.0                 # approx wormhole throat radius (m), 2 km diameter sphere
TRANSIT_SPEED_M_S = 50.0       # approx axial proper speed through throat (m/s)
TRANSIT_L_MAX_M = 15_000.0     # approx axial half-length of transit profile (m, 600 s total)


def embedding_profile(
    l_max: float = 4.0 * RHO_M,
    n: int = 401,
    rho: float = RHO_M,
) -> dict[str, np.ndarray | float]:
    """Compute the isometric embedding profile (l, r(l), z(l)) of an Ellis wormhole
    with throat radius ``rho``:
        r(l) = sqrt(rho^2 + l^2)
        z(l) = rho * arcsinh(l / rho)
    ``n`` is forced odd so ``l = 0`` (where ``r(0) = rho``) is an exact sample.
    """
    n_odd = int(n) if int(n) % 2 == 1 else int(n) + 1
    l_arr = np.linspace(-float(l_max), float(l_max), n_odd)
    r_arr = np.sqrt(rho * rho + l_arr * l_arr)
    z_arr = rho * np.arcsinh(l_arr / rho)
    return {
        "l": l_arr,
        "r": r_arr,
        "z": z_arr,
        "rho": float(rho),
    }


def transit(
    v: float = TRANSIT_SPEED_M_S,
    l_max: float = TRANSIT_L_MAX_M,
    n: int = 401,
    rho: float = RHO_M,
) -> dict[str, np.ndarray | float]:
    """Simulate a proper-speed axial transit ``l(t) = -l_max + v * t`` from
    ``l = -l_max`` (Saturn side) through the throat ``l = 0`` (``r(0) = rho``)
    to ``l = +l_max`` (Gargantua side).

    Returns ``t, l, r`` (plus ``z, v, rho``).
    """
    if v <= 0.0:
        raise ValueError("Transit speed v must be positive")
    n_odd = int(n) if int(n) % 2 == 1 else int(n) + 1
    l_arr = np.linspace(-float(l_max), float(l_max), n_odd)
    t_arr = (l_arr + float(l_max)) / float(v)
    r_arr = np.sqrt(rho * rho + l_arr * l_arr)
    z_arr = rho * np.arcsinh(l_arr / rho)
    return {
        "t": t_arr,
        "l": l_arr,
        "r": r_arr,
        "z": z_arr,
        "v": float(v),
        "rho": float(rho),
    }


def _deflection_single(b_val: float, rho: float) -> float:
    """Numeric integral for null geodesic deflection angle alpha(b) > 0 (radians).

    For exterior scattering rays (b > rho):
        Delta_phi(b) = 2 * integral_{l_min}^{inf} b dl / sqrt((rho^2+l^2)(rho^2+l^2-b^2))
    Under the substitution r = sqrt(rho^2 + l^2) = b / sin(psi) (0 < psi < pi/2):
        Delta_phi(b) = 2 * integral_0^{pi/2} dpsi / sqrt(1 - (rho/b)^2 sin^2(psi))
        alpha(b) = Delta_phi(b) - pi
    At b == rho (the throat photon sphere), alpha -> +inf.
    For capture rays passing through the throat (0 <= b < rho), we integrate the
    total azimuthal winding angle from l = -inf to +inf minus the straight-line value.
    """
    b_abs = abs(float(b_val))
    if abs(b_abs - rho) < 1e-12 * rho:
        return np.inf
    if b_abs > rho:
        k = rho / b_abs
        val, _ = integrate.quad(
            lambda psi: 2.0 / math.sqrt(max(1.0 - (k * math.sin(psi)) ** 2, 1e-15)),
            0.0,
            0.5 * math.pi,
            epsabs=1e-10,
            epsrel=1e-10,
        )
        return float(val - math.pi)
    # Transmitted ray (0 <= b < rho): integrate dphi/dl from l = -inf to +inf via l = rho * tan(u)
    k = b_abs / rho
    val, _ = integrate.quad(
        lambda u: 2.0 * k / math.sqrt(max(1.0 - (k * math.cos(u)) ** 2, 1e-15)),
        0.0,
        0.5 * math.pi,
        epsabs=1e-10,
        epsrel=1e-10,
    )
    return float(val)


def deflection_angle(b, rho: float = RHO_M):
    """Null geodesic deflection angle (radians) vs impact parameter ``b`` (metres),
    computed by numerical quadrature of the Ellis null geodesic integral.

    Accepts a scalar float or an array-like of impact parameters ``b``.
    """
    if np.ndim(b) == 0:
        return _deflection_single(float(b), rho)
    b_arr = np.asarray(b, dtype=float)
    return np.array([_deflection_single(float(bi), rho) for bi in b_arr], dtype=float)


# ---------------------------------------------------------------------------
# What a camera near the wormhole sees: exact lensing tables for the viewer
# ---------------------------------------------------------------------------
LENS_FOV_DEG = 35.0                       # half-angle of the camera's field of view
LENS_KEYFRAMES_KM = (15.0, 10.0, 7.0, 5.0, 3.5, 2.5, 1.8, 1.3, 1.0, 0.7, 0.4, 0.15)


def _sweep_part(b: float, r_lo: float, r_hi: float, rho: float) -> float:
    """Azimuth swept, |dphi| = b dr / (sqrt(r^2 - rho^2) sqrt(r^2 - b^2)), from r_lo to r_hi
    (r_hi may be inf). r_lo is the larger of b and rho, where the integrand has a 1/sqrt
    singularity; r = r_lo + s^2 removes it."""
    def f(r):
        return b / math.sqrt(max((r * r - rho * rho) * (r * r - b * b), 1e-300))
    mid = r_lo * 2.0 if math.isinf(r_hi) else min(r_hi, r_lo * 2.0)
    s_max = math.sqrt(max(mid - r_lo, 0.0))
    near, _ = integrate.quad(lambda sv: 2.0 * sv * f(r_lo + sv * sv), 0.0, s_max, epsabs=1e-12, epsrel=1e-10, limit=200)
    far = 0.0
    if r_hi > mid:
        far, _ = integrate.quad(f, mid, r_hi, epsabs=1e-12, epsrel=1e-10, limit=200)
    return near + far


def sky_direction(l0_m: float, theta: float, rho: float = RHO_M) -> tuple[int, float]:
    """Where a ray leaving the camera at angle theta from the throat direction ends up.

    The camera sits at proper distance |l0| from the throat and looks toward it. With
    b = r(l0) sin(theta): if b < rho the ray goes through and ends in the other universe; if b > rho
    it turns back at r = b. Returns (side, psi): side 1 = the other universe, psi measured from
    straight ahead through the throat; side 0 = our universe, psi measured from the direction past
    the wormhole. A negative psi means the opposite side of the image (the ray wrapped around).
    """
    r0 = math.hypot(rho, l0_m)
    b = r0 * math.sin(theta)
    if b < rho:
        dphi = _sweep_part(b, rho, math.inf, rho) + (_sweep_part(b, rho, r0, rho) if r0 > rho else 0.0)
        side, psi = 1, dphi
    else:
        dphi = _sweep_part(b, b, r0, rho) + _sweep_part(b, b, math.inf, rho)
        side, psi = 0, math.pi - dphi
    psi = math.atan2(math.sin(psi), math.cos(psi))
    return side, psi


def lensing_table(l0_m: float, n: int = 256, fov_deg: float = LENS_FOV_DEG, rho: float = RHO_M) -> dict:
    """sky_direction for n angles from the image centre out to fov_deg (rays exactly at b = rho,
    which circle the throat forever, are nudged off it)."""
    th = np.linspace(0.0, math.radians(fov_deg), n)
    side = np.zeros(n, dtype=int)
    psi = np.zeros(n)
    r0 = math.hypot(rho, l0_m)
    for i, t in enumerate(th):
        if abs(r0 * math.sin(t) - rho) < 1e-6 * rho:
            t = t + 1e-5
        side[i], psi[i] = sky_direction(l0_m, t, rho)
    return {"l0_m": l0_m, "theta": th, "side": side, "psi": psi}


def lensing_tables(keyframes_km=LENS_KEYFRAMES_KM, n: int = 256) -> list[dict]:
    """Tables for the camera approaching the throat (the far side is the mirror image)."""
    return [lensing_table(-k * 1000.0, n) for k in keyframes_km] + [lensing_table(0.0, n)]


def lensing_rays(
    rho: float = RHO_M,
    l_start: float = 4.5 * RHO_M,
) -> dict[str, list[dict[str, np.ndarray | float | str]] | np.ndarray | float]:
    """Trace a fan of equatorial null geodesics approaching the wormhole from
    ``l = -l_start`` (Saturn universe, left) across impact parameters ``b`` spanning
    both transmitted rays (``|b| < rho``, ending in the ``'gargantua'`` universe)
    and scattered rays (``|b| > rho``, remaining in the ``'saturn'`` universe).

    Returns a dictionary containing:
      * ``rays`` : list of ray dicts, each with ``x, y, l, r, phi, b, side``
      * ``b``    : 1-D numpy array of impact parameters (m)
      * ``rho``  : throat radius (m)
    """
    b_fracs = [-2.2, -1.6, -1.22, -1.04, -0.78, -0.42, 0.0, 0.42, 0.78, 1.04, 1.22, 1.6, 2.2]
    b_vals = [f * rho for f in b_fracs]
    rays: list[dict[str, np.ndarray | float | str]] = []

    for b_val in b_vals:
        b_abs = abs(b_val)
        sign_b = 1.0 if b_val >= 0.0 else -1.0
        r_start = math.sqrt(rho * rho + l_start * l_start)
        phi_0 = math.pi - sign_b * math.asin(np.clip(b_abs / r_start, 0.0, 0.999999))

        if b_abs < rho:
            # Transmitted ray: travels from l = -l_start through l = 0 to l = +l_start
            l_pts = np.linspace(-l_start, l_start, 241)
            # Integrate phi(l) via smooth substitution l = rho * sinh(eta)
            eta_pts = np.arcsinh(l_pts / rho)
            deta = np.diff(eta_pts)
            integrand = b_val / np.sqrt(
                np.maximum(
                    (rho * rho * np.cosh(eta_pts) ** 2) - b_val * b_val,
                    1e-12,
                )
            )
            phi_pts = np.zeros_like(l_pts)
            phi_pts[0] = phi_0
            phi_pts[1:] = phi_0 + np.cumsum(0.5 * (integrand[:-1] + integrand[1:]) * deta)
            r_pts = np.sqrt(rho * rho + l_pts * l_pts)
            # Signed radial display coordinate so rays crossing l = 0 continue into the right-hand sheet
            x_pts = l_pts * (-np.cos(phi_pts - math.pi))
            y_pts = r_pts * np.sin(phi_pts)
            side = "gargantua"
        else:
            # Scattered ray: approaches from l = -l_start to turning point l_min = -sqrt(b^2 - rho^2), then returns
            l_turn = math.sqrt(b_abs * b_abs - rho * rho)
            u_max = math.acosh(max(l_start / max(l_turn, 1e-6), 1.0))
            u_grid = np.linspace(-u_max, u_max, 241)
            l_pts = -l_turn * np.cosh(u_grid)
            r_pts = np.sqrt(rho * rho + l_pts * l_pts)
            # Under l = -l_turn * cosh(u), dl / sqrt(r^2 - b^2) = du
            du = np.diff(u_grid)
            integrand = b_val / r_pts
            phi_pts = np.zeros_like(u_grid)
            phi_pts[0] = phi_0
            phi_pts[1:] = phi_0 + np.cumsum(0.5 * (integrand[:-1] + integrand[1:]) * du)
            x_pts = r_pts * np.cos(phi_pts)
            y_pts = r_pts * np.sin(phi_pts)
            side = "saturn"

        rays.append({
            "b": float(b_val),
            "x": x_pts,
            "y": y_pts,
            "l": l_pts,
            "r": r_pts,
            "phi": phi_pts,
            "side": side,
        })

    return {
        "rays": rays,
        "b": np.array(b_vals, dtype=float),
        "rho": float(rho),
    }


def plot_wormhole_embedding_and_lensing(emb: dict, ray_data: dict):
    """Plot the Ellis catenoid embedding diagram and the null geodesic lensing fan."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.8))
    fig.suptitle(
        "Interstellar Phase 3 — Ellis Wormhole Embedding Geometry & Gravitational Lensing",
        fontsize=13,
        fontweight="bold",
        color=PALETTE["text"],
    )

    rho = float(emb["rho"])
    r_km = emb["r"] / 1e3
    z_km = emb["z"] / 1e3
    l_km = emb["l"] / 1e3

    # Panel 1: 2-D cross-section of the embedding surface z(r) for both sheets (l < 0 and l > 0)
    glow_line(ax1, r_km, z_km, color=PALETTE["amber"], lw=2.3, label="Embedding Sheet +r(l), z(l)")
    glow_line(ax1, -r_km, z_km, color=PALETTE["amber"], lw=2.3)

    # Draw latitude rings of constant proper coordinate l
    th = np.linspace(0.0, math.pi, 80)
    for l_ring in np.linspace(-3.5 * rho, 3.5 * rho, 9):
        r_ring = math.sqrt(rho * rho + l_ring * l_ring) / 1e3
        z_ring = (rho * math.asinh(l_ring / rho)) / 1e3
        col = PALETTE["alarm"] if abs(l_ring) < 1e-6 else PALETTE["ice"]
        lw = 2.0 if abs(l_ring) < 1e-6 else 0.9
        ax1.plot(r_ring * np.cos(th), np.full_like(th, z_ring) + 0.12 * r_ring * np.sin(th), color=col, lw=lw, alpha=0.8)
        ax1.plot(r_ring * np.cos(th), np.full_like(th, z_ring) - 0.12 * r_ring * np.sin(th), "--", color=col, lw=0.7, alpha=0.45)

    ax1.axhline(0.0, color=PALETTE["muted"], ls=":", lw=0.9)
    annotate_event(
        ax1,
        f"Throat l = 0\nr(0) = rho = {rho/1e3:.1f} km",
        xy=(rho / 1e3, 0.0),
        xytext=(24, 0),
        color=PALETTE["alarm"],
        fontsize=8.0,
    )
    ax1.text(0.0, 1.75, "Gargantua Universe (l > 0)", color=PALETTE["amber"], ha="center", fontweight="bold", fontsize=9.0)
    ax1.text(0.0, -1.85, "Solar System / Saturn Side (l < 0)", color=PALETTE["ice"], ha="center", fontweight="bold", fontsize=9.0)

    ax1.set_xlim(-4.8, 4.8)
    ax1.set_ylim(-2.4, 2.4)
    ax1.set_xlabel("Embedding Circumferential Radius  +-r(l) (km)")
    ax1.set_ylabel("Embedding Height  z(l) = rho arcsinh(l / rho) (km)")
    ax1.set_title("Ellis Wormhole Isometric Embedding Diagram")

    # Panel 2: Null geodesic lensing rays and deflection curve inset
    for idx_r, ray in enumerate(ray_data["rays"]):
        is_through = ray["side"] == "gargantua"
        col = PALETTE["amber"] if is_through else PALETTE["ice"]
        lbl = None
        if idx_r == 0:
            lbl = "Scattered Rays (|b| > rho, stay on Saturn side)"
        elif is_through and all(r_prev["side"] != "gargantua" for r_prev in ray_data["rays"][:idx_r]):
            lbl = "Transmitted Rays (|b| < rho, enter Gargantua side)"
        ax2.plot(ray["x"] / 1e3, ray["y"] / 1e3, color=col, lw=1.6, alpha=0.9, label=lbl)

    th_circle = np.linspace(0.0, 2.0 * math.pi, 200)
    ax2.plot(
        (rho / 1e3) * np.cos(th_circle),
        (rho / 1e3) * np.sin(th_circle),
        "--",
        color=PALETTE["alarm"],
        lw=2.0,
        label=f"Throat Photon Sphere (r = rho = {rho/1e3:.1f} km)",
    )

    ax2.set_xlim(-4.5, 4.5)
    ax2.set_ylim(-3.8, 3.8)
    ax2.set_aspect("equal", adjustable="box")
    ax2.set_xlabel("Equatorial Coordinate  x (km)")
    ax2.set_ylabel("Equatorial Coordinate  y (km)")
    ax2.set_title("Equatorial Null Geodesic Lensing Across the Throat")
    ax2.legend(loc="lower right", fontsize=7.8)

    return save(fig, "ix_03_wormhole")


def main() -> None:
    print("=" * 72)
    print("Interstellar [ix_03] — Ellis Wormhole Geometry & Null Geodesic Lensing")
    print("=" * 72)

    emb = embedding_profile()
    mid = len(emb["l"]) // 2
    step(
        1,
        "Ellis Wormhole Metric & Embedding Diagram (embedding_profile)",
        f"Throat radius RHO_M = {RHO_M:,.1f} m (2.0 km sphere diameter, approx):\n"
        f"  * At throat l = {emb['l'][mid]:.1f} m : r(0) = {emb['r'][mid]:,.1f} m == RHO_M, z(0) = {emb['z'][mid]:.1f} m\n"
        f"  * At mouth  l = +-{emb['l'][-1]/1e3:.1f} km : r(l) = {emb['r'][-1]/1e3:.3f} km, z(l) = +-{emb['z'][-1]/1e3:.3f} km",
    )

    tr = transit()
    t_mid = len(tr["t"]) // 2
    step(
        2,
        "Endurance Axial Transit Through the Throat (transit)",
        f"Transit from l = {tr['l'][0]/1e3:.1f} km to +{tr['l'][-1]/1e3:.1f} km at proper speed v = {tr['v']:.1f} m/s (approx):\n"
        f"  * Total proper transit duration : {tr['t'][-1]:.1f} s ({tr['t'][-1]/60:.1f} min)\n"
        f"  * Throat passage at t = {tr['t'][t_mid]:.1f} s : l = {tr['l'][t_mid]:.1f} m, r_min = {tr['r'][t_mid]:,.1f} m",
    )

    b_samples = np.array([3.0, 2.0, 1.5, 1.1, 1.01, 1.001]) * RHO_M
    defl_rad = deflection_angle(b_samples)
    defl_lines = "\n".join(
        f"  * b / rho = {b_s/RHO_M:6.3f} (b = {b_s:7.1f} m) -> deflection = {d_r:6.3f} rad ({math.degrees(d_r):6.1f} deg)"
        for b_s, d_r in zip(b_samples, defl_rad)
    )
    step(
        3,
        "Null Geodesic Deflection Angle vs Impact Parameter (deflection_angle)",
        f"As impact parameter b approaches the throat photon sphere r = rho from outside,\n"
        f"the light-bending integral diverges logarithmically:\n{defl_lines}",
    )

    ray_data = lensing_rays()
    n_trans = sum(1 for r in ray_data["rays"] if r["side"] == "gargantua")
    n_scat = sum(1 for r in ray_data["rays"] if r["side"] == "saturn")
    step(
        4,
        "Lensing Ray Fan Across Both Universes (lensing_rays)",
        f"Traced {len(ray_data['rays'])} equatorial light rays: {n_trans} transmitted into the Gargantua\n"
        f"universe (|b| < rho) and {n_scat} scattered back into the Saturn universe (|b| > rho).",
    )

    plot_wormhole_embedding_and_lensing(emb, ray_data)


if __name__ == "__main__":
    main()

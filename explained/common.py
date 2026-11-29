"""Shared constants and Kerr black-hole formulas for the Interstellar walkthroughs.

Units: SI unless a name says otherwise. Kerr formulas use geometric units with
G = c = M = 1, so radii are in units of GM/c^2 ("r_g") and times in GM/c^3.

Gargantua's parameters follow Kip Thorne, *The Science of Interstellar* (2014):
mass 100 million Suns, spin a/M = 1 - 1.3e-14 (so close to the maximum that
Miller's planet can sit where one hour is seven years on Earth).
"""
from __future__ import annotations

import math
from pathlib import Path

from cycler import cycler
import matplotlib

matplotlib.use("Agg")  # render to files; no display needed
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
FIGURES = HERE / "figures"

# --- physical constants (CODATA / IAU) ---
G = 6.67430e-11            # m^3 kg^-1 s^-2
C = 299_792_458.0          # m/s
M_SUN = 1.98847e30         # kg
AU = 1.495978707e11        # m
YEAR = 365.25 * 86400.0    # Julian year, s
DAY = 86400.0
HOUR = 3600.0
G0 = 9.80665               # standard gravity, m/s^2

# --- Solar system ---
MU_SUN = 1.32712440018e20  # m^3/s^2
MU_EARTH = 3.986004418e14
R_EARTH = 6.371e6          # m (mean)
A_EARTH = 1.0 * AU
A_MARS = 1.523679 * AU
A_SATURN = 9.5826 * AU
MU_SATURN = 3.7931187e16
R_SATURN = 5.8232e7        # m (mean)

# --- Gargantua (Thorne 2014) ---
GARGANTUA_MASS_SUNS = 1.0e8
GARGANTUA_DELTA = 1.3e-14            # 1 - a/M
M_GARG = GARGANTUA_MASS_SUNS * M_SUN
RG_GARG = G * M_GARG / C**2          # GM/c^2 in metres (~1.48e11 m, ~1 AU)
TG_GARG = G * M_GARG / C**3          # GM/c^3 in seconds (~493 s)

# --- Film-stated numbers ---
MILLER_HOUR_TO_EARTH_YEARS = 7.0                     # "every hour there is seven years back on Earth"
MILLER_DILATION = MILLER_HOUR_TO_EARTH_YEARS * YEAR / HOUR   # ~61,362
ROMILLY_WAIT_S = 23 * YEAR + (4 / 12) * YEAR + 8 * DAY       # "23 years, 4 months, 8 days"
SLINGSHOT_COST_S = 51 * YEAR                         # Cooper: the slingshot costs 51 years
SATURN_TRIP_S = 2 * YEAR                             # "two years" to Saturn
ENDURANCE_SPIN_RPM = 68.0                            # spin while Cooper docks ("67, 68 RPM")
COOPER_FINAL_AGE_Y = 124.0                           # Cooper's age when he wakes on Cooper Station
MURPH_AGE_AT_LAUNCH_Y = 10.0
TOM_AGE_AT_LAUNCH_Y = 15.0


# ---------------------------------------------------------------------------
# Kerr metric, equatorial plane, geometric units (M = 1)
# Spin is passed as delta = 1 - a so near-extremal values keep their precision.
# ---------------------------------------------------------------------------
def spin(delta: float) -> float:
    return 1.0 - delta


def one_minus_a2(delta: float) -> float:
    """1 - a^2 computed without cancellation."""
    return delta * (2.0 - delta)


def r_horizon(delta: float) -> float:
    """Outer event horizon r_+ = 1 + sqrt(1 - a^2)."""
    return 1.0 + math.sqrt(one_minus_a2(delta))


def r_photon_prograde(delta: float) -> float:
    """Prograde circular photon orbit radius."""
    a = spin(delta)
    return 2.0 * (1.0 + math.cos((2.0 / 3.0) * math.acos(-a)))


def r_isco_prograde(delta: float) -> float:
    """Innermost stable circular orbit (Bardeen, Press & Teukolsky 1972), prograde."""
    a = spin(delta)
    z1 = 1.0 + one_minus_a2(delta) ** (1 / 3) * ((1.0 + a) ** (1 / 3) + delta ** (1 / 3))
    z2 = math.sqrt(3.0 * a * a + z1 * z1)
    return 3.0 + z2 - math.sqrt((3.0 - z1) * (3.0 + z1 + 2.0 * z2))


def circular_dilation(r, delta: float):
    """dt/dtau for a prograde circular equatorial geodesic orbit at radius r (array ok).

    u^t = (r^{3/2} + a) / (r^{3/4} sqrt(r^{3/2} - 3 r^{1/2} + 2a)).
    For a = 0 this is 1/sqrt(1 - 3/r). Returns nan where no circular orbit exists.
    """
    a = spin(delta)
    r = np.asarray(r, dtype=float)
    den2 = r**1.5 - 3.0 * np.sqrt(r) + 2.0 * a
    with np.errstate(invalid="ignore", divide="ignore"):
        out = (r**1.5 + a) / (r**0.75 * np.sqrt(den2))
    return np.where(den2 > 0, out, np.nan)


def circular_omega(r, delta: float):
    """Coordinate angular velocity d(phi)/dt of a prograde circular orbit, in 1/(GM/c^3)."""
    a = spin(delta)
    return 1.0 / (np.asarray(r, dtype=float) ** 1.5 + a)


def solve_circular_radius_for_dilation(target: float, delta: float) -> float:
    """Radius (> ISCO) of the prograde circular orbit with dt/dtau == target (bisection).

    Dilation falls monotonically with r outside the ISCO, so bisect between the ISCO and 1e6.
    """
    lo = r_isco_prograde(delta)
    hi = 1.0e6
    if not (float(circular_dilation(lo, delta)) >= target >= float(circular_dilation(hi, delta))):
        raise ValueError("target dilation not reachable on a stable circular orbit")
    for _ in range(400):
        mid = lo + 0.5 * (hi - lo)
        if float(circular_dilation(mid, delta)) > target:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-15 * hi:
            break
    return 0.5 * (lo + hi)


ROMILLY_AGED_S = 23 * YEAR   # assumption: Romilly himself ages ~23 years during the wait (approx)


def endurance_parking_radius(delta: float = GARGANTUA_DELTA) -> float:
    """Radius (r_g) of the Endurance's parking orbit, chosen (approx) so Romilly ages 23 y
    while Earth ages 23 y 4 mo 8 d: dt/dtau = ROMILLY_WAIT_S / ROMILLY_AGED_S (~1.0154).
    The film gives no radius; this is a modelling choice."""
    return solve_circular_radius_for_dilation(ROMILLY_WAIT_S / ROMILLY_AGED_S, delta)


# ---------------------------------------------------------------------------
# Kerr equatorial orbits: circular orbits, free-fall legs between turning points, and burns.
# Geometric units (M = 1). Near the horizon r - 1 is tiny (~4e-5 at Miller's orbit), so radii are
# carried as x = r - 1 and the formulas are factorised to avoid cancellation.
# ---------------------------------------------------------------------------
def kerr_delta(x, delta: float = GARGANTUA_DELTA):
    """Delta = r^2 - 2r + a^2 = x^2 - (1 - a^2), with r = 1 + x."""
    return np.asarray(x, dtype=float) ** 2 - one_minus_a2(delta)


def _s_minus_1(x):
    """sqrt(1 + x) - 1 without cancellation."""
    x = np.asarray(x, dtype=float)
    return x / (np.sqrt(1.0 + x) + 1.0)


def circular_EL(x, delta: float = GARGANTUA_DELTA):
    """Specific energy E and angular momentum L of the prograde circular orbit at r = 1 + x.

    E = (r^{3/2} - 2 r^{1/2} + a) / q,  L = (r^2 - 2a r^{1/2} + a^2) / q,
    q = r^{3/4} sqrt(r^{3/2} - 3 r^{1/2} + 2a)   (Bardeen, Press & Teukolsky 1972),
    using r^{3/2} - 3 r^{1/2} + 2 = (s - 1)^2 (s + 2) with s = sqrt(r).
    """
    x = np.asarray(x, dtype=float)
    r = 1.0 + x
    s, s1 = np.sqrt(r), _s_minus_1(x)
    den = s1 * s1 * (s + 2.0) - 2.0 * delta
    e_num = s1 * (s * s + s - 1.0) - delta
    l_num = s1 * (s ** 3 + s * s + s - 1.0) + 2.0 * delta * s1 + delta * delta
    q = r ** 0.75 * np.sqrt(den)
    return e_num / q, l_num / q


def zamo_velocity(x, E, L, delta: float = GARGANTUA_DELTA, radial_sign: float = 0.0):
    """Lorentz factor and velocity (vphi, vr, units of c) of a particle with energy E and angular
    momentum L at r = 1 + x, measured by the local zero-angular-momentum observer (ZAMO)."""
    a = spin(delta)
    x = float(x)
    r = 1.0 + x
    dlt = float(kerr_delta(x, delta))
    A = (r * r + a * a) ** 2 - a * a * dlt
    omega = 2.0 * a * r / A
    alpha = math.sqrt(r * r * dlt / A)
    gamma = (E - omega * L) / alpha
    vphi = (L * r / math.sqrt(A)) / gamma
    vr = radial_sign * math.sqrt(max(0.0, 1.0 - 1.0 / gamma ** 2 - vphi ** 2))
    return gamma, vphi, vr


def burn_dv(x, orbit_a: tuple, orbit_b: tuple, delta: float = GARGANTUA_DELTA) -> float:
    """Speed change (fraction of c) to switch, at r = 1 + x, from orbit a to orbit b.

    Each orbit is (E, L, radial_sign). The relative Lorentz factor of the two local velocities is
    gamma_rel = gamma_a gamma_b (1 - v_a . v_b), and dv = sqrt(1 - 1/gamma_rel^2).
    """
    ga, pa, ra = zamo_velocity(x, orbit_a[0], orbit_a[1], delta, orbit_a[2])
    gb, pb, rb = zamo_velocity(x, orbit_b[0], orbit_b[1], delta, orbit_b[2])
    g_rel = ga * gb * (1.0 - (pa * pb + ra * rb))
    return math.sqrt(max(0.0, 1.0 - 1.0 / g_rel ** 2))


def orbit_from_turning_points(x_p: float, r_a: float, delta: float = GARGANTUA_DELTA) -> dict:
    """Prograde equatorial geodesic with periapsis r_p = 1 + x_p and apoapsis r_a.

    With y = L - aE the radial potential is R(r) = (E r^2 - a y)^2 - Delta (r^2 + y^2), so a turning
    point at r gives E = [a y + sqrt(Delta (r^2 + y^2))] / r^2. Equating E at both turning points
    leaves one equation for y.
    """
    from scipy.optimize import brentq

    a = spin(delta)
    r_p = 1.0 + x_p
    d_p, d_a = float(kerr_delta(x_p, delta)), float(kerr_delta(r_a - 1.0, delta))

    def e_at(y, r, d):
        return (a * y + math.sqrt(d * (r * r + y * y))) / (r * r)

    y = brentq(lambda yy: e_at(yy, r_a, d_a) - e_at(yy, r_p, d_p), 1e-9, 4.0 * math.sqrt(r_a) + 10.0, xtol=1e-15, rtol=1e-15)
    E = e_at(y, r_a, d_a)
    return {"E": E, "L": a * E + y, "y": y, "x_p": x_p, "r_a": r_a}


def free_fall_leg(x_p: float, r_a: float, delta: float = GARGANTUA_DELTA, n: int = 6000) -> dict:
    """Proper time, coordinate time, azimuth and dt/dtau along a free fall from apoapsis r_a down
    to periapsis r_p = 1 + x_p (time-reverse it for a climb).

    R(r) = (1 - E^2) r (r_a - r)(r - r_p)(r - r3), r3 = 2 y^2 / ((1 - E^2) r_a r_p). With
    r = r_p + (r_a - r_p) cos^2(psi/2) the turning points drop out:
    dtau/dpsi = r^{3/2} / sqrt((1 - E^2)(r - r3)). Along the orbit
    dt/dtau = [E (r^2 + a^2) - 2 a y / r] / Delta and dphi/dtau = [a E + y (r - 2) / r] / Delta.
    Times are returned in seconds (Gargantua's GM/c^3) and the grid is dense near periapsis.
    """
    o = orbit_from_turning_points(x_p, r_a, delta)
    a, E, y = spin(delta), o["E"], o["y"]
    r_p = 1.0 + x_p
    one_m_e2 = (1.0 - E) * (1.0 + E)
    r3 = 2.0 * y * y / (one_m_e2 * r_a * r_p)
    s = np.linspace(0.0, 1.0, n)
    psi = math.pi * (1.0 - (1.0 - s) ** 4)
    c2 = np.cos(psi / 2.0) ** 2
    x = x_p + (r_a - r_p) * c2
    r = 1.0 + x
    dtau_dpsi = r ** 1.5 / np.sqrt(one_m_e2 * (r - r3))
    dlt = kerr_delta(x, delta)
    ut = (E * (r * r + a * a) - 2.0 * a * y / r) / dlt
    uphi = (a * E + y * (r - 2.0) / r) / dlt

    def cumtrap(f):
        return np.concatenate([[0.0], np.cumsum(0.5 * (f[1:] + f[:-1]) * np.diff(psi))])

    tau = cumtrap(dtau_dpsi)
    return {
        "tau": tau * TG_GARG, "t": cumtrap(ut * dtau_dpsi) * TG_GARG, "phi": cumtrap(uphi * dtau_dpsi),
        "x": x, "r": r, "dil": ut, "E": E, "L": o["L"], "y": y, "r3": r3, "x_p": x_p, "r_a": r_a,
    }


def transfer_budget(r_from: float, x_to: float, delta: float = GARGANTUA_DELTA) -> dict:
    """Burns for a transfer between the circular orbit at r_from and the one at r = 1 + x_to:
    dv1 drops (or raises) the far end of the orbit, dv2 matches the circular orbit at the near end."""
    o = orbit_from_turning_points(x_to, r_from, delta)
    Ec_far, Lc_far = (float(v) for v in circular_EL(r_from - 1.0, delta))
    Ec_near, Lc_near = (float(v) for v in circular_EL(x_to, delta))
    dv1 = burn_dv(r_from - 1.0, (Ec_far, Lc_far, 0.0), (o["E"], o["L"], 0.0), delta)
    dv2 = burn_dv(x_to, (o["E"], o["L"], 0.0), (Ec_near, Lc_near, 0.0), delta)
    return {"dv1_c": dv1, "dv2_c": dv2, "E_transfer": o["E"], "L_transfer": o["L"],
            "E_circ_far": Ec_far, "E_circ_near": Ec_near,
            "energy_to_shed": 1.0 - Ec_near / o["E"]}


def imbh_assist(dv_c: float, mass_suns: float = 1.0e4, turn_deg: float = 60.0, craft_length_m: float = 30.0) -> dict:
    """A slingshot around a smaller black hole (Thorne's suggestion; mass approx) that changes a
    craft's velocity by dv_c (units of c).

    Newtonian hyperbolic flyby (approx at these speeds): a turn by angle d changes the velocity by
    dv = 2 v_inf sin(d/2), with closest approach r = (G m / v_inf^2)(1/sin(d/2) - 1). For a fixed dv the
    closest approach is largest, r = G m / dv^2, at d = 60 degrees, which keeps tides gentlest.
    """
    gm = G * mass_suns * M_SUN
    s = math.sin(math.radians(turn_deg) / 2.0)
    dv = dv_c * C
    v_inf = dv / (2.0 * s)
    r_close = gm / v_inf ** 2 * (1.0 / s - 1.0)
    return {
        "dv_c": dv_c, "v_inf_c": v_inf / C, "turn_deg": turn_deg, "mass_suns": mass_suns,
        "r_closest_m": r_close, "r_closest_rg": r_close / (gm / C ** 2),
        "tidal_stretch_g": 2.0 * gm / r_close ** 3 * craft_length_m / G0, "approx": True,
    }


def fmt_duration(seconds: float) -> str:
    """Human-readable duration: '23 y 4 mo 8 d', '3 h 20 min', '41 s'."""
    s = float(seconds)
    if s >= YEAR:
        y = int(s // YEAR)
        rem = s - y * YEAR
        mo = int(rem // (YEAR / 12))
        d = int((rem - mo * YEAR / 12) // DAY)
        return f"{y} y {mo} mo {d} d"
    if s >= DAY:
        return f"{s / DAY:.1f} d"
    if s >= HOUR:
        h = int(s // HOUR)
        return f"{h} h {int((s - h * HOUR) // 60)} min"
    if s >= 60:
        return f"{s / 60:.1f} min"
    return f"{s:.1f} s"


# ---------------------------------------------------------------------------
# Shared orbit approximations & dark matplotlib theme / walkthrough helpers
# ---------------------------------------------------------------------------
MANN_ORBIT_RG = 40.0       # approx representative visit radius of Mann's planet (r_g)
MANN_PERI_RG = 14.0        # approx periapsis of Mann's elongated orbit (r_g)
MANN_APO_RG = 260.0        # approx apoapsis of Mann's elongated orbit (r_g)
EDMUNDS_ORBIT_RG = 600.0   # approx circular orbit radius of Edmunds' planet (r_g)

PALETTE: dict[str, str] = {
    "fig_bg": "#0d121b",
    "ax_bg": "#131a26",
    "panel_bg": "#1a2333",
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
    "pink": "#ff7ab8",
    "earth": "#3d7fd9",
    "mars": "#e06b50",
    "saturn": "#e8c47c",
    "csm": "#6cc3ff",
    "lm": "#f2b13c",
    "dsky": "#9bf28a",
}

COLOR_CYCLE: list[str] = [
    PALETTE["amber"],
    PALETTE["ice"],
    PALETTE["green"],
    PALETTE["alarm"],
    PALETTE["cyan"],
    PALETTE["purple"],
    PALETTE["earth"],
    PALETTE["saturn"],
]

plt.rcParams.update({
    "figure.figsize": (11, 6),
    "figure.dpi": 160,
    "savefig.dpi": 160,
    "figure.facecolor": PALETTE["fig_bg"],
    "figure.edgecolor": PALETTE["fig_bg"],
    "savefig.facecolor": PALETTE["fig_bg"],
    "savefig.edgecolor": PALETTE["fig_bg"],
    "axes.facecolor": PALETTE["ax_bg"],
    "axes.edgecolor": PALETTE["spine"],
    "axes.labelcolor": PALETTE["text"],
    "axes.titlecolor": PALETTE["text"],
    "axes.titleweight": "bold",
    "axes.titlesize": 11.5,
    "axes.labelsize": 10,
    "axes.grid": True,
    "axes.prop_cycle": cycler(color=COLOR_CYCLE),
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.color": PALETTE["grid"],
    "grid.alpha": 0.55,
    "grid.linewidth": 0.7,
    "xtick.color": PALETTE["muted"],
    "ytick.color": PALETTE["muted"],
    "xtick.labelcolor": PALETTE["text"],
    "ytick.labelcolor": PALETTE["text"],
    "text.color": PALETTE["text"],
    "font.size": 10,
    "figure.titlesize": 13,
    "figure.titleweight": "bold",
    "legend.facecolor": PALETTE["fig_bg"],
    "legend.edgecolor": PALETTE["spine"],
    "legend.framealpha": 0.88,
    "legend.labelcolor": PALETTE["text"],
    "legend.fontsize": 8.5,
    "patch.edgecolor": PALETTE["spine"],
})


def glow_line(
    ax,
    x,
    y,
    color: str | None = None,
    lw: float = 2.0,
    glow_alpha: float = 0.18,
    glow_mult: float = 3.2,
    **kwargs,
):
    """Draw a soft wider low-alpha glow underneath a main line."""
    c = color or kwargs.pop("c", PALETTE["amber"])
    zorder = kwargs.pop("zorder", 3)
    ax.plot(
        x,
        y,
        color=c,
        lw=lw * glow_mult,
        alpha=glow_alpha,
        solid_capstyle="round",
        zorder=zorder - 0.1,
    )
    return ax.plot(x, y, color=c, lw=lw, zorder=zorder, **kwargs)


def annotate_event(
    ax,
    text: str,
    xy: tuple[float, float],
    xytext: tuple[float, float] = (10, 12),
    color: str | None = None,
    fontsize: float = 8.5,
    ha: str = "left",
    va: str = "center",
    box: bool = True,
    **kwargs,
):
    """Add a styled dark-box event annotation with an arrow."""
    c = color or PALETTE["text"]
    bbox_kw = (
        dict(
            boxstyle="round,pad=0.28",
            facecolor=PALETTE["fig_bg"],
            edgecolor=c,
            alpha=0.9,
            lw=0.9,
        )
        if box
        else None
    )
    return ax.annotate(
        text,
        xy=xy,
        xytext=xytext,
        textcoords="offset points",
        fontsize=fontsize,
        color=c,
        fontweight="bold",
        ha=ha,
        va=va,
        bbox=bbox_kw,
        arrowprops=dict(arrowstyle="->", color=c, lw=1.0, shrinkA=0, shrinkB=3),
        **kwargs,
    )


def step(n: int, title: str, detail: str = "") -> None:
    """Print one narrated step of a walkthrough."""
    print(f"\n[{n}] {title}")
    if detail:
        for line in detail.strip().splitlines():
            print(f"     {line}")


def save(fig, name: str) -> Path:
    """Save a figure to explained/figures/<name>.png and close it."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / f"{name}.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    try:
        rel = out.relative_to(REPO)
    except ValueError:
        rel = out
    print(f"     -> saved {rel}")
    return out


if __name__ == "__main__":
    d = GARGANTUA_DELTA
    r_m = solve_circular_radius_for_dilation(MILLER_DILATION, d)
    print(f"r_g = {RG_GARG:.4e} m = {RG_GARG / AU:.3f} AU; GM/c^3 = {TG_GARG:.1f} s")
    print(f"horizon {r_horizon(d):.8f}  photon {r_photon_prograde(d):.8f}  ISCO {r_isco_prograde(d):.8f}")
    print(f"dilation at ISCO {float(circular_dilation(r_isco_prograde(d), d)):,.0f}")
    print(f"Miller: r = {r_m:.8f} r_g, dilation {float(circular_dilation(r_m, d)):,.0f} (target {MILLER_DILATION:,.0f})")
    period = 2 * math.pi / float(circular_omega(r_m, d)) * TG_GARG
    print(f"Miller orbital period (far-away clock) {period / 3600:.2f} h")

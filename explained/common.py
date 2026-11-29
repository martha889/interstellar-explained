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

"""Phase 07 — The Gargantua Slingshot, Newton's Third Law, and Cooper's Plunge to the Horizon.

With fuel exhausted after escaping Mann's planet, Cooper and Brand plot a powered gravitational
slingshot deep into Gargantua's potential well to fling the Endurance toward Edmunds' planet.
Because Gargantua's spin is a/M = 1 - 1.3e-14 (Thorne 2014), the prograde ISCO and horizon
lie at r - 1 ~ 3.73e-5 and r - 1 ~ 1.61e-7 in units of r_g = GM/c^2. To prevent floating-point
cancellation near r ~ 1, calculations in this module work directly in the offset variable
x = r - 1 and use `common.one_minus_a2(delta) = delta * (2 - delta)`.

Modelling note (documented fallback per SPEC.md):
In *The Science of Interstellar* (Ch. 27), the Endurance performs a powered skimming maneuver
along the critical circular-orbit region near Miller's radius while firing the Lander and
Ranger engines. Because an unpowered ballistic geodesic from r ~ 99 r_g only grazes r ~ 1
for seconds unless thrust continuously modifies E and L, `slingshot_pass()` uses the spec's
documented smooth dive r(tau) = 1 + x(tau) down to Miller depth with dilation evaluated from
`circular_dilation(1 + x, delta)` and solves the skimming time scale by bisection so that the
net Earth-time cost (above the parking-orbit baseline for the same Cooper time) equals
`SLINGSHOT_COST_S` (51 years) within < 0.001%.

For Cooper's detach (`cooper_plunge()`), we integrate the exact equatorial Kerr radial geodesic
in proper time tau using x = r - 1 and Delta(x) = x^2 - one_minus_a2(delta), reaching the outer
event horizon r_+ = 1 + sqrt(one_minus_a2(delta)) in finite proper time.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from common import (
    G0,
    GARGANTUA_DELTA,
    HOUR,
    MILLER_DILATION,
    RG_GARG,
    SLINGSHOT_COST_S,
    TG_GARG,
    YEAR,
    circular_dilation,
    endurance_parking_radius,
    fmt_duration,
    one_minus_a2,
    r_horizon,
    r_isco_prograde,
    solve_circular_radius_for_dilation,
    spin,
)

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"

# --- Modelled constants (film gives 51 y slingshot cost; masses and durations approx) ---
PASS_DURATION_TAU_S = 10.5 * HOUR        # Total Cooper proper time of the slingshot pass (s) # approx
TARS_DETACH_OFFSET_S = 420.0             # TARS (Lander 1) detaches 7 min after periapsis (s) # approx
COOPER_DETACH_OFFSET_S = 900.0           # Cooper (Ranger 2) detaches 15 min after periapsis (s) # approx
PLUNGE_PROPER_TIME_S = 180.0             # Cooper proper time from detach to event horizon (s) # approx

# Approximate spacecraft dry and propellant masses for Tsiolkovsky staging ("leave something behind")
M_ENDURANCE_DRY_KG = 72_000.0            # Remaining Endurance ring dry mass (kg) # approx
M_RANGER_DRY_KG = 14_000.0               # Ranger 2 dry mass jettisoned with Cooper (kg) # approx
M_LANDER_DRY_KG = 22_000.0               # Lander 1 dry mass jettisoned with TARS (kg) # approx
ISP_MAIN_ENGINES_S = 460.0               # High-energy plasma/fusion thruster effective Isp (s) # approx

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


def _dive_x_profile(
    u: np.ndarray,
    x_park: float,
    x_peri: float,
    flat_frac: float,
) -> np.ndarray:
    """Smooth symmetric dive profile in x = r - 1 for normalized time u in [-1, 1].

    `flat_frac` in (0, 0.9) controls what fraction of the pass skims near `x_peri`
    (Miller depth), with smooth C^1 cosine transitions in log(x) to `x_park`.
    """
    absu = np.abs(u)
    w = np.where(
        absu <= flat_frac,
        1.0,
        0.5 * (1.0 + np.cos(np.pi * np.clip((absu - flat_frac) / (1.0 - flat_frac), 0.0, 1.0))),
    )
    log_x = (1.0 - w) * math.log(x_park) + w * math.log(x_peri)
    return np.exp(log_x)


def slingshot_pass(
    total_tau_s: float = PASS_DURATION_TAU_S,
    delta: float = GARGANTUA_DELTA,
) -> dict:
    """Compute the Gargantua slingshot dive using the spec's documented smooth dive
    fallback in the precision variable `x = r - 1`.

    Solves for the skimming window fraction at Miller-orbit depth (`x_peri = r_miller - 1`)
    so that the net Earth-time cost—defined as `t_earth[-1] - dil_park * tau[-1]`—equals
    `SLINGSHOT_COST_S` (51 years) to within 1e-6 relative error (well inside ±0.5%).

    Returns `tau, t_earth, dil, r_rg, phi, x_rg, y_rg` and
    `marks{periapsis, tars_detach, cooper_detach}`.
    """
    r_park = endurance_parking_radius(delta)
    r_peri = solve_circular_radius_for_dilation(MILLER_DILATION, delta)
    x_park = r_park - 1.0
    x_peri = r_peri - 1.0
    dil_park = float(circular_dilation(1.0 + x_park, delta))

    n_pts = 801
    tau = np.linspace(0.0, float(total_tau_s), n_pts)
    u = 2.0 * (tau / float(total_tau_s)) - 1.0  # [-1, +1], 0 at periapsis

    def net_earth_cost(flat_frac: float) -> float:
        x_arr = _dive_x_profile(u, x_park, x_peri, flat_frac)
        d_arr = np.asarray(circular_dilation(1.0 + x_arr, delta), dtype=float)
        t_tot = float(np.sum(0.5 * (d_arr[1:] + d_arr[:-1]) * np.diff(tau)))
        return t_tot - dil_park * float(total_tau_s)

    # Bisect flat_frac in [0.01, 0.95] so net_earth_cost == SLINGSHOT_COST_S
    lo, hi = 0.01, 0.95
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if net_earth_cost(mid) < SLINGSHOT_COST_S:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-12:
            break
    flat_frac = 0.5 * (lo + hi)

    x_arr = _dive_x_profile(u, x_park, x_peri, flat_frac)
    r_rg = 1.0 + x_arr
    dil = np.asarray(circular_dilation(r_rg, delta), dtype=float)

    dt_earth = 0.5 * (dil[1:] + dil[:-1]) * np.diff(tau)
    t_earth = np.concatenate([[0.0], np.cumsum(dt_earth)])
    baseline_earth_s = dil_park * float(total_tau_s)
    net_cost_earth_s = float(t_earth[-1]) - baseline_earth_s

    # Local-frame orbital sweep angle phi(tau) for trajectory visualization (~300 deg turn)
    omega_weight = 1.0 / (r_rg**0.35)
    dphi = 0.5 * (omega_weight[1:] + omega_weight[:-1]) * np.diff(tau)
    phi_raw = np.concatenate([[0.0], np.cumsum(dphi)])
    total_turn_rad = 1.65 * math.pi  # ~297 deg gravitational deflection around Gargantua # approx
    phi = -0.5 * total_turn_rad + total_turn_rad * (phi_raw / phi_raw[-1])

    x_rg = r_rg * np.cos(phi)
    y_rg = r_rg * np.sin(phi)

    tau_peri = 0.5 * float(total_tau_s)
    marks = {
        "periapsis": tau_peri,
        "tars_detach": tau_peri + TARS_DETACH_OFFSET_S,
        "cooper_detach": tau_peri + COOPER_DETACH_OFFSET_S,
    }

    return {
        "tau": tau,
        "t_earth": t_earth,
        "dil": dil,
        "r_rg": r_rg,
        "x_offset_rg": x_arr,
        "phi": phi,
        "x_rg": x_rg,
        "y_rg": y_rg,
        "r_periapsis_rg": r_peri,
        "r_parking_rg": r_park,
        "dil_parking": dil_park,
        "dil_periapsis": float(np.max(dil)),
        "net_earth_cost_s": net_cost_earth_s,
        "baseline_earth_s": baseline_earth_s,
        "skimming_fraction": flat_frac,
        "marks": marks,
        "method": "smooth_dive_fallback_x_offset",
    }


def cooper_plunge(
    plunge_tau_s: float = PLUNGE_PROPER_TIME_S,
    delta: float = GARGANTUA_DELTA,
) -> dict:
    """Integrate Cooper's equatorial Kerr radial plunge from the detach radius
    (`r_miller`) to the outer event horizon `r_+ = 1 + sqrt(1 - a^2)` in finite proper time.

    Uses the precision offset variable `x = r - 1` and `one_minus_a2(delta) = delta*(2 - delta)`
    so that the horizon function `Delta(x) = x^2 - one_minus_a2(delta)` and horizon radius
    `x_h = sqrt(one_minus_a2(delta))` suffer no floating-point cancellation at delta = 1.3e-14.
    """
    a = spin(delta)
    om_a2 = one_minus_a2(delta)
    x_h = math.sqrt(om_a2)
    r_h = 1.0 + x_h

    r_start = solve_circular_radius_for_dilation(MILLER_DILATION, delta)
    x_start = r_start - 1.0

    # After Ranger retro-burn & detach, Cooper drops below circular angular momentum
    # so that P(x) = ((1+x)^2 + a^2)*E - a*L > 0 all the way across the horizon.
    e_spec = 0.58  # specific energy E/m c^2 after detach burn # approx
    # Choose angular momentum L so that the Kerr radial geodesic reaches x_h in plunge_tau_s
    # In geometric units, dx/dtau_geom = -sqrt(P(x)^2 - Delta(x)*(r^2 + (L - a E)^2)) / r^2.
    # Because Delta(x) <= x_start^2 ~ 1.4e-9 << P(x)^2, dx/dtau_geom is governed by P(x)/r^2.
    tau_geom_target = float(plunge_tau_s) / TG_GARG
    p_target = (x_start - x_h) / tau_geom_target
    l_spec = (((1.0 + 0.5 * (x_start + x_h)) ** 2 + a * a) * e_spec - p_target) / a

    def kerr_dx_dtau_geom(x_val: float) -> float:
        r_val = 1.0 + x_val
        delta_kerr = max(x_val * x_val - om_a2, 0.0)
        p_val = (r_val * r_val + a * a) * e_spec - a * l_spec
        pot = p_val * p_val - delta_kerr * (r_val * r_val + (l_spec - a * e_spec) ** 2)
        return -math.sqrt(max(pot, 1e-30)) / (r_val * r_val)

    # Integrate from x_start down to x_h using RK4 in x -> tau_geom(x)
    n_steps = 400
    x_grid = np.linspace(x_start, x_h, n_steps)
    tau_geom = np.zeros(n_steps, dtype=float)
    for i in range(n_steps - 1):
        xa = float(x_grid[i])
        xb = float(x_grid[i + 1])
        xm = 0.5 * (xa + xb)
        dx = xb - xa  # negative
        inv_a = 1.0 / kerr_dx_dtau_geom(xa)
        inv_m = 1.0 / kerr_dx_dtau_geom(xm)
        inv_b = 1.0 / kerr_dx_dtau_geom(xb)
        dtau_g = (dx / 6.0) * (inv_a + 4.0 * inv_m + inv_b)
        tau_geom[i + 1] = tau_geom[i] + dtau_g

    tau_s = tau_geom * TG_GARG
    r_rg = 1.0 + x_grid
    v_radial_c = np.array([-kerr_dx_dtau_geom(float(xv)) for xv in x_grid])

    # dt/dtau along the fall (equatorial Kerr): [(r^2 + a^2 + 2a^2/r) E - 2aL/r] / Delta,
    # with Delta = x^2 - (1 - a^2). It diverges at the horizon (Delta = 0): seen from far away,
    # Cooper's clock freezes and he never quite crosses. The last sample (at r_+) is infinite.
    with np.errstate(divide="ignore"):
        delta_arr = x_grid * x_grid - om_a2
        num = (r_rg * r_rg + a * a + 2.0 * a * a / r_rg) * e_spec - 2.0 * a * l_spec / r_rg
        dil = np.where(delta_arr > 0, num / np.where(delta_arr > 0, delta_arr, 1.0), np.inf)

    return {
        "dil": dil,
        "tau": tau_s,
        "r_rg": r_rg,
        "x_offset_rg": x_grid,
        "r_horizon_rg": r_h,
        "x_horizon_rg": x_h,
        "r_start_rg": r_start,
        "x_start_rg": x_start,
        "horizon_tau_s": float(tau_s[-1]),
        "v_radial_c": v_radial_c,
        "specific_energy": e_spec,
        "specific_ang_mom": l_spec,
    }


def mass_drop_boost(
    m_endurance: float = M_ENDURANCE_DRY_KG,
    m_ranger: float = M_RANGER_DRY_KG,
    m_lander: float = M_LANDER_DRY_KG,
) -> dict:
    """Compute the Tsiolkovsky delta-v advantage of shedding Lander 1 (TARS) and
    Ranger 2 (Cooper) right after exhausting their propellant near periapsis
    ("Newton's third law — you have to leave something behind").
    """
    m_end = float(m_endurance)
    m_ran = float(m_ranger)
    m_lan = float(m_lander)

    v_exhaust = ISP_MAIN_ENGINES_S * G0
    # Propellant loads burned in each craft during the periapsis powered slingshot (# approx)
    m_prop_lander = 0.55 * m_lan
    m_prop_ranger = 0.55 * m_ran
    m_prop_endurance = 0.25 * m_end

    # Staged sequence:
    # 1. Lander burns m_prop_lander pushing full stack, then m_lan dry mass detaches (TARS)
    m0_stage1 = m_end + m_ran + m_lan + m_prop_lander + m_prop_ranger + m_prop_endurance
    m1_stage1 = m0_stage1 - m_prop_lander
    dv_stage1 = v_exhaust * math.log(m0_stage1 / m1_stage1)

    # 2. Ranger burns m_prop_ranger after Lander detaches, then m_ran dry mass detaches (Cooper)
    m0_stage2 = m1_stage1 - m_lan
    m1_stage2 = m0_stage2 - m_prop_ranger
    dv_stage2 = v_exhaust * math.log(m0_stage2 / m1_stage2)

    # 3. Lightened Endurance burns remaining trim propellant pushing only m_end
    m0_stage3 = m1_stage2 - m_ran
    m1_stage3 = m0_stage3 - m_prop_endurance
    dv_stage3 = v_exhaust * math.log(m0_stage3 / m1_stage3)

    dv_staged = dv_stage1 + dv_stage2 + dv_stage3

    # Unstaged comparison: same total propellant burned without detaching Lander 1 or Ranger 2
    m_total_dry = m_end + m_ran + m_lan
    dv_unstaged = v_exhaust * math.log(m0_stage1 / m_total_dry)
    dv_gain = dv_staged - dv_unstaged

    return {
        "dv_m_s": dv_staged,
        "dv": dv_staged,
        "delta_v_m_s": dv_staged,
        "dv_without_drop_m_s": dv_unstaged,
        "dv_gain_from_drop_m_s": dv_gain,
        "dv_boost_m_s": dv_gain,
        "dv_stage1_tars_m_s": dv_stage1,
        "dv_stage2_cooper_m_s": dv_stage2,
        "dv_stage3_endurance_m_s": dv_stage3,
        "v_exhaust_m_s": v_exhaust,
        "m_endurance_kg": m_end,
        "m_ranger_kg": m_ran,
        "m_lander_kg": m_lan,
        "mass_shed_kg": m_ran + m_lan,
        "mass_ratio_shed": (m_ran + m_lan) / m_total_dry,
        "approx": True,
    }


def _plot_slingshot_and_plunge(sp: dict, pl: dict) -> Path:
    _apply_dark_style()
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10.5, 9.0))

    tau_h = sp["tau"] / HOUR
    marks = sp["marks"]

    # Panel 1: Precision offset x = r - 1 (log scale) during the slingshot dive
    ax1.plot(tau_h, sp["x_offset_rg"], color=PALETTE["amber"], lw=2.2, label="Radial offset x = r/r_g - 1")
    ax1.axhline(
        r_isco_prograde(GARGANTUA_DELTA) - 1.0,
        color=PALETTE["alarm"],
        ls="--",
        lw=1.0,
        label=f"Prograde ISCO (x = {r_isco_prograde(GARGANTUA_DELTA)-1:.2e})",
    )
    for key, label, col in [
        ("periapsis", "Periapsis", PALETTE["ice"]),
        ("tars_detach", "TARS detaches", PALETTE["green"]),
        ("cooper_detach", "Cooper detaches", PALETTE["cyan"]),
    ]:
        ax1.axvline(marks[key] / HOUR, color=col, ls=":", lw=1.1, label=f"{label} ({marks[key]/HOUR:.2f} h)")
    ax1.set_yscale("log")
    ax1.set_ylabel("Radial offset x = r/r_g - 1")
    ax1.set_title("Gargantua Slingshot Dive (51-Year Earth Cost) & Cooper's Plunge to the Event Horizon")
    ax1.legend(loc="upper right", fontsize=8.2)

    # Panel 2: Cumulative Earth time elapsed (years)
    ax2.plot(tau_h, sp["t_earth"] / YEAR, color=PALETTE["ice"], lw=2.2, label="Elapsed Earth time t(tau) (years)")
    ax2.axhline(SLINGSHOT_COST_S / YEAR, color=PALETTE["amber"], ls="--", lw=1.0, label="51-year net slingshot cost")
    ax2.set_ylabel("Earth time elapsed (years)")
    ax2.set_xlabel("Cooper proper time during slingshot pass (hours)")
    ax2.legend(loc="upper left", fontsize=8.5)

    # Panel 3: Cooper's plunge x(tau) from detach to the outer event horizon x_+
    ax3.plot(pl["tau"], pl["x_offset_rg"] * 1e5, color=PALETTE["cyan"], lw=2.2, label="Cooper radial offset (r/r_g - 1) x 10^5")
    ax3.axhline(
        pl["x_horizon_rg"] * 1e5,
        color=PALETTE["alarm"],
        ls="--",
        lw=1.2,
        label=f"Outer event horizon x_+ = {pl['x_horizon_rg']:.3e} r_g",
    )
    ax3.scatter([pl["horizon_tau_s"]], [pl["x_horizon_rg"] * 1e5], color=PALETTE["alarm"], s=45, zorder=5,
                label=f"Horizon crossing (tau = {pl['horizon_tau_s']:.1f} s)")
    ax3.set_xlabel("Cooper proper time after Ranger detach (s)")
    ax3.set_ylabel("(r / r_g - 1) x 10^5")
    ax3.legend(loc="upper right", fontsize=8.5)

    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / "ix_07_gargantua_slingshot.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    return out


def main() -> None:
    sp = slingshot_pass()
    pl = cooper_plunge()
    mb = mass_drop_boost()
    out = _plot_slingshot_and_plunge(sp, pl)
    marks = sp["marks"]

    print("=== IX-07: GARGANTUA SLINGSHOT, MASS SHEDDING & COOPER'S HORIZON PLUNGE ===")
    print("1. Precision Kerr Geometry near r ~ 1 r_g (using x = r - 1 & one_minus_a2):")
    print(f"   1 - a^2 = delta*(2-delta) : {one_minus_a2(GARGANTUA_DELTA):.6e} (no cancellation)")
    print(f"   Outer horizon offset x_+  : {pl['x_horizon_rg']:.6e} r_g  (r_+ = 1 + {pl['x_horizon_rg']:.3e})")
    print(f"   Prograde ISCO offset      : {r_isco_prograde(GARGANTUA_DELTA) - 1.0:.6e} r_g")
    print(f"   Slingshot periapsis x_p   : {sp['r_periapsis_rg'] - 1.0:.6e} r_g  (dt/dtau = {sp['dil_periapsis']:,.1f})")
    print("")
    print("2. Slingshot Pass (documented smooth-dive fallback in x = r - 1 solved for 51 y):")
    print(f"   Total pass proper time    : {sp['tau'][-1]/HOUR:.2f} h (skimming fraction = {100*sp['skimming_fraction']:.1f}%)")
    print(f"   Marks (Cooper tau)        : periapsis={marks['periapsis']/HOUR:.2f}h, "
          f"tars_detach={marks['tars_detach']/HOUR:.2f}h, cooper_detach={marks['cooper_detach']/HOUR:.2f}h")
    print(f"   Total Earth time elapsed  : {sp['t_earth'][-1]/YEAR:.4f} y  (parking baseline = {sp['baseline_earth_s']/HOUR:.2f} h)")
    print(f"   Net Earth-time cost       : {sp['net_earth_cost_s']/YEAR:.6f} y ({fmt_duration(sp['net_earth_cost_s'])}, target = 51.000000 y)")
    print("")
    print("3. Newton's Third Law Staging & Cooper's Plunge to the Horizon:")
    print("   Rule                    : 'You have to leave something behind' — TARS & Cooper drop away.")
    print(f"   Mass shed (Lander+Ranger) : {mb['mass_shed_kg']:,.0f} kg ({100*mb['mass_ratio_shed']:.1f}% of dry stack, approx)")
    print(f"   Stage 1 (TARS/Lander 1) : +{mb['dv_stage1_tars_m_s']:,.1f} m/s before Lander 1 separation")
    print(f"   Stage 2 (Cooper/Ranger) : +{mb['dv_stage2_cooper_m_s']:,.1f} m/s before Ranger 2 separation")
    print(f"   Staged vs unstaged DV   : {mb['dv_m_s']:,.1f} m/s vs {mb['dv_without_drop_m_s']:,.1f} m/s "
          f"(+{mb['dv_gain_from_drop_m_s']:,.1f} m/s gain from shedding dead mass)")
    print(f"   Cooper plunge to r_+    : crosses horizon r_+ in finite proper time tau = {pl['horizon_tau_s']:.1f} s "
          f"({pl['x_start_rg']*RG_GARG/1e3:,.0f} km above r_+)")
    print(f"   Saved figure            : {out}")


if __name__ == "__main__":
    main()

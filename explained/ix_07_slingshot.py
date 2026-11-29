"""Phase 07 — The Gargantua slingshot, Newton's third law, and Cooper's fall to the horizon.

After Mann's planet the Endurance is short of fuel. Cooper's plan: dive to the critical orbit just
outside Gargantua's horizon, ride it, and climb out toward Edmunds' planet, at a cost of 51 years on
Earth (film). TARS and Cooper detach near the end so that Brand can get away with less mass.

What the physics needs. Lingering at "1 hour = 7 years" depth means riding a circular orbit there: a
free fall only grazes that depth for moments. So the pass is modelled as real Kerr geodesics joined by
changes of orbit:
  1. leave a circular orbit at Mann's distance (approx 40 r_g) into a free fall (geodesic) whose
     closest point is Miller's depth, r = 1.0000376 r_g;
  2. at the bottom, match the circular orbit there and skim it; the skim is solved so the whole pass
     costs exactly 51 years of Earth time above what the same time would cost in the parking orbit;
  3. near the end of the skim TARS and Cooper detach; Brand leaves on a free fall that climbs toward
     Edmunds' planet (approx 600 r_g).
The changes of orbit are enormous: about 0.11 c to drop out of Mann's orbit, 0.30 c to match the
critical orbit (shedding about 41% of the ship's energy) and 0.31 c to climb out. No rocket comes close;
the engines and the shed mass give about 1.7 km/s. As for the trip to Miller's planet (ix_05), we model
each change as a slingshot around a smaller black hole (Thorne's suggestion; Newtonian flyby, approx).

Cooper's own fall after he detaches (`cooper_plunge`) is an exact equatorial Kerr geodesic to the
horizon, integrated in x = r - 1 with Delta = x^2 - (1 - a^2) to keep precision near r = 1.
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
    circular_omega,
    endurance_parking_radius,
    fmt_duration,
    one_minus_a2,
    r_horizon,
    r_isco_prograde,
    solve_circular_radius_for_dilation,
    spin,
    EDMUNDS_ORBIT_RG,
    MANN_ORBIT_RG,
    free_fall_leg,
    imbh_assist,
    transfer_budget,
)

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"

# --- Modelled constants (film gives 51 y slingshot cost; masses and durations approx) ---
DIVE_FROM_RG = MANN_ORBIT_RG             # the dive starts from Mann's distance (r_g) # approx
CLIMB_TO_RG = EDMUNDS_ORBIT_RG           # Brand climbs toward Edmunds' planet (r_g) # approx
TARS_BEFORE_END_S = 600.0                # TARS detaches 10 min before the climb-out (s) # approx
COOPER_BEFORE_END_S = 180.0              # Cooper detaches 3 min before the climb-out (s) # approx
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


def slingshot_pass(delta: float = GARGANTUA_DELTA) -> dict:
    """The Endurance's pass: free fall from Mann's distance to Miller's depth (Kerr geodesic), a skim
    on the circular orbit there, then Brand's free-fall climb toward Edmunds' planet, cut where it
    passes Mann's distance again. The skim length is solved so the net Earth-time cost, t_earth minus
    what the same Cooper time costs in the parking orbit, is SLINGSHOT_COST_S (51 years).

    Returns `tau, t_earth, dil, r_rg, x_offset_rg, phi, x_rg, y_rg` and `marks` (periapsis = arrival
    on the critical orbit, tars_detach, cooper_detach, skim_end, end), plus the orbit-change budgets.
    """
    x_m = solve_circular_radius_for_dilation(MILLER_DILATION, delta) - 1.0
    r_m = 1.0 + x_m
    r_park = endurance_parking_radius(delta)
    dil_park = float(circular_dilation(r_park, delta))
    dil_m = float(circular_dilation(r_m, delta))
    omega_tau = float(circular_omega(r_m, delta)) * dil_m          # dphi/dtau on the critical orbit

    down = free_fall_leg(x_m, DIVE_FROM_RG, delta)
    up = free_fall_leg(x_m, CLIMB_TO_RG, delta)
    tau_u = up["tau"][-1] - up["tau"][::-1]
    t_u = up["t"][-1] - up["t"][::-1]
    phi_u = up["phi"][-1] - up["phi"][::-1]
    r_u, x_u, dil_u = up["r"][::-1], up["x"][::-1], up["dil"][::-1]
    keep = r_u <= DIVE_FROM_RG
    tau_d, t_d = float(down["tau"][-1]), float(down["t"][-1])
    tau_up, t_up = float(tau_u[keep][-1]), float(t_u[keep][-1])

    fixed = (t_d + t_up) - dil_park * (tau_d + tau_up)
    skim = (SLINGSHOT_COST_S - fixed) / (dil_m - dil_park)
    if skim <= COOPER_BEFORE_END_S:
        raise ValueError("the dive and climb alone cost more than 51 years")

    marks = {"start": 0.0, "periapsis": tau_d, "skim_end": tau_d + skim}
    marks["tars_detach"] = marks["skim_end"] - TARS_BEFORE_END_S
    marks["cooper_detach"] = marks["skim_end"] - COOPER_BEFORE_END_S
    marks["end"] = marks["skim_end"] + tau_up

    n_mid = 600
    tau_mid = np.unique(np.concatenate([np.linspace(tau_d, tau_d + skim, n_mid)[1:-1],
                                        [marks["tars_detach"], marks["cooper_detach"]]]))
    tau = np.concatenate([down["tau"], tau_mid, marks["skim_end"] + tau_u[keep]])
    dil = np.concatenate([down["dil"], np.full(tau_mid.size, dil_m), dil_u[keep]])
    t_earth = np.concatenate([down["t"], t_d + (tau_mid - tau_d) * dil_m, t_d + skim * dil_m + t_u[keep]])
    x_off = np.concatenate([down["x"], np.full(tau_mid.size, x_m), x_u[keep]])
    phi_d_end = float(down["phi"][-1])
    phi_skim_end = phi_d_end + omega_tau * skim
    phi = np.concatenate([down["phi"], phi_d_end + omega_tau * (tau_mid - tau_d), phi_skim_end + phi_u[keep]])
    phi = np.mod(phi, 2.0 * math.pi)
    r_rg = 1.0 + x_off
    baseline = dil_park * float(tau[-1])

    b_in = transfer_budget(DIVE_FROM_RG, x_m, delta)
    b_out = transfer_budget(CLIMB_TO_RG, x_m, delta)
    return {
        "tau": tau, "t_earth": t_earth, "dil": dil, "r_rg": r_rg, "x_offset_rg": x_off,
        "phi": phi, "x_rg": r_rg * np.cos(phi), "y_rg": r_rg * np.sin(phi),
        "r_periapsis_rg": r_m, "r_parking_rg": r_park, "dil_parking": dil_park, "dil_periapsis": dil_m,
        "net_earth_cost_s": float(t_earth[-1]) - baseline, "baseline_earth_s": baseline,
        "skim_tau_s": skim, "skimming_fraction": skim / float(tau[-1]),
        "dive_tau_s": tau_d, "dive_earth_s": t_d, "climb_tau_s": tau_up, "climb_earth_s": t_up,
        "dive_from_rg": DIVE_FROM_RG, "climb_to_rg": CLIMB_TO_RG, "marks": marks,
        "dv_leave_mann_c": b_in["dv1_c"], "dv_match_c": b_in["dv2_c"], "dv_climb_c": b_out["dv2_c"],
        "energy_to_shed": b_in["energy_to_shed"],
        "assist_match": imbh_assist(b_in["dv2_c"]), "assist_climb": imbh_assist(b_out["dv2_c"]),
        "method": "kerr_geodesics_with_slingshots",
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
    m = sp["marks"]
    ax1.plot(tau_h, sp["x_offset_rg"], color=PALETTE["amber"], lw=2.2, label="r/r_g - 1 (Kerr geodesics + skim)")
    ax1.axhline(r_isco_prograde(GARGANTUA_DELTA) - 1.0, color=PALETTE["alarm"], ls="--", lw=1.0, label="innermost stable orbit")
    for key, label, col in [("periapsis", "onto the critical orbit", PALETTE["ice"]), ("tars_detach", "TARS detaches", PALETTE["green"]),
                            ("cooper_detach", "Cooper detaches", PALETTE["cyan"]), ("skim_end", "Brand climbs out", PALETTE["purple"])]:
        ax1.axvline(m[key] / HOUR, color=col, ls=":", lw=1.1, label=f"{label} ({m[key] / HOUR:.1f} h)")
    ax1.set_yscale("log")
    ax1.set_ylabel("r/r_g - 1")
    ax1.set_title("The slingshot: fall, skim the critical orbit (51 years on Earth), climb out")
    ax1.legend(loc="upper right", fontsize=8)
    ax2.plot(tau_h, sp["t_earth"] / YEAR, color=PALETTE["ice"], lw=2.2, label="Earth years elapsed (the Endurance)")
    ax2.axhline(SLINGSHOT_COST_S / YEAR, color=PALETTE["amber"], ls="--", lw=1.0, label="51 years")
    ax2.set_ylabel("Earth years")
    ax2.set_xlabel("Cooper's / Brand's time since the dive began (hours)")
    ax2.legend(loc="upper left", fontsize=8.5)
    ax3.plot(pl["tau"], pl["x_offset_rg"] * 1e5, color=PALETTE["cyan"], lw=2.2, label="Cooper: (r/r_g - 1) x 10^5")
    ax3.axhline(pl["x_horizon_rg"] * 1e5, color=PALETTE["alarm"], ls="--", lw=1.2, label="horizon")
    ax3.scatter([pl["horizon_tau_s"]], [pl["x_horizon_rg"] * 1e5], color=PALETTE["alarm"], s=45, zorder=5,
                label=f"crosses at {pl['horizon_tau_s']:.1f} s of his time")
    ax3.set_xlabel("Cooper's time after he detaches (s)")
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
    m = sp["marks"]
    print("=== IX-07: THE GARGANTUA SLINGSHOT ===")
    print("1. The pass (Kerr geodesics joined by changes of orbit):")
    print(f"   Free fall from {sp['dive_from_rg']:.0f} r_g to the critical orbit : {sp['dive_tau_s'] / HOUR:.1f} h of ship time, "
          f"{sp['dive_earth_s'] / YEAR:.2f} y on Earth")
    print(f"   Skim at r = {sp['r_periapsis_rg']:.7f} r_g (dt/dtau = {sp['dil_periapsis']:,.0f}) : {sp['skim_tau_s'] / HOUR:.2f} h (solved)")
    print(f"   Brand's climb back past {sp['dive_from_rg']:.0f} r_g         : {sp['climb_tau_s'] / HOUR:.1f} h, {sp['climb_earth_s'] / YEAR:.2f} y on Earth")
    print(f"   Net Earth-time cost                 : {sp['net_earth_cost_s'] / YEAR:.6f} y (target 51)")
    print(f"   TARS detaches at {m['tars_detach'] / HOUR:.2f} h, Cooper at {m['cooper_detach'] / HOUR:.2f} h, Brand climbs out at {m['skim_end'] / HOUR:.2f} h")
    print("")
    print("2. Changes of orbit (no rocket comes close):")
    print(f"   Leave Mann's orbit {sp['dv_leave_mann_c']:.3f} c; match the critical orbit {sp['dv_match_c']:.3f} c "
          f"(shed {100 * sp['energy_to_shed']:.0f}% of the energy); climb out {sp['dv_climb_c']:.3f} c")
    for name, a in (("Matching", sp["assist_match"]), ("Climbing", sp["assist_climb"])):
        print(f"   {name} slingshot: {a['mass_suns']:.0e} solar-mass black hole at {a['r_closest_m'] / 1e3:,.0f} km, "
              f"tidal stretch {a['tidal_stretch_g']:.1f} g on a 30 m craft (approx)")
    print("")
    print("3. Newton's third law: TARS and Cooper drop away")
    print(f"   Mass shed {mb['mass_shed_kg']:,.0f} kg; staged rocket boost {mb['dv_m_s']:,.0f} m/s "
          f"(+{mb['dv_gain_from_drop_m_s']:,.0f} m/s from shedding mass) = {mb['dv_m_s'] / 299792458.0:.1e} c, "
          "tiny beside the slingshots")
    print(f"   Cooper's fall: crosses the horizon after {pl['horizon_tau_s']:.1f} s of his own time")
    print(f"   Saved figure : {out}")


if __name__ == "__main__":
    main()

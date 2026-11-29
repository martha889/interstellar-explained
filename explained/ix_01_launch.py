"""
Phase 1: Ranger Launch & Low-Earth-Orbit Rendezvous with the Endurance
======================================================================
Covers Cooper's departure from Earth in *Interstellar* (2014): the Ranger lifts
off atop a multi-stage expendable booster from the secret underground NASA silo
and inserts into a ~400 km circular low Earth orbit (LEO), where it performs an
orbital rendezvous and docking with the twelve-module ring ship *Endurance*.

Physics modelled here:
  1. 2-D round-Earth multi-stage ascent with gravity turn and pitch-rate guidance
     in polar coordinates (r, theta, v_r, v_theta):
         dr/dt      = v_r
         dtheta/dt  = v_theta / r
         dv_r/dt    = (F_T sin(gamma_cmd) - D (v_r/v)) / m - mu / r^2 + v_theta^2 / r
         dv_theta/dt= (F_T cos(gamma_cmd) - D (v_theta/v)) / m - v_r v_theta / r
         dm/dt      = -F_T / (I_sp g_0)
     with exponential atmosphere rho(h) = rho_0 exp(-h / H) through a 3-stage
     ascent (Stage 1 booster, Stage 2 upper stage, Ranger orbital insertion burn)
     targeting a 400 km circular orbit (v_circ ~ 7.67 km/s).
  2. Clohessy-Wiltshire (Hill) linearised relative motion in the Endurance's
     Local-Vertical / Local-Horizontal (LVLH) frame (x_m along-track V-bar,
     y_m radial R-bar):
         d^2 y / dt^2 - 2 n dx/dt - 3 n^2 y = 0
         d^2 x / dt^2 + 2 n dy/dt           = 0
     solved analytically via the CW state-transition matrix Phi(t, n) across a
     two-impulse coelliptic transfer followed by a controlled braking approach to
     hard dock (range < 1 m).

Where the film is vague:
  * The film shows a Saturn-V-class two-stage liquid booster lifting the Ranger
    out of a silo, followed by stage separations and orbital rendezvous, without
    stating booster masses, thrust, burn times, or parking altitude. Every vehicle
    and timeline parameter below is marked ``# approx``.
"""
from __future__ import annotations

import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import (  # noqa: E402
    G0,
    MU_EARTH,
    PALETTE,
    R_EARTH,
    annotate_event,
    glow_line,
    save,
    step,
)

# --- Approximate launch vehicle & orbit constants (film gives no numbers) ---
TARGET_ALT_M = 400_000.0          # approx 400 km LEO parking altitude of Endurance
TARGET_ALT_KM = TARGET_ALT_M / 1e3
LAUNCH_TOTAL_S = 540.0            # approx 9 min ascent to LEO insertion
STAGE1_MECO_S = 150.0             # approx Stage 1 cutoff
STAGE2_SECO_S = 390.0             # approx Stage 2 cutoff
RHO0_AIR = 1.225                  # approx sea-level atmospheric density (kg/m^3)
SCALE_HEIGHT_M = 7_500.0          # approx exponential scale height (m)
CD_AREA_M2 = 11.5                 # approx C_d * A aerodynamic drag area (m^2)

# Stage 1 (heavy first stage), Stage 2 (cryogenic upper stage), Stage 3 (Ranger OMS insertion)
MAX_ACCEL_G = 3.5                 # approx crew g-limit throttle cap (g)
STAGE1_M0_KG = 420_000.0          # approx liftoff gross mass (kg)
STAGE1_THRUST_N = 6_300_000.0     # approx Stage 1 thrust (N)
STAGE1_ISP_S = 305.0              # approx Stage 1 vacuum/avg Isp (s)

STAGE2_M0_KG = 105_000.0          # approx mass after Stage 1 drop (kg)
STAGE2_THRUST_N = 1_220_000.0     # approx Stage 2 thrust (N)
STAGE2_ISP_S = 445.0              # approx Stage 2 hydrolox Isp (s)

STAGE3_M0_KG = 24_000.0           # approx Ranger wet mass at fairing/S2 drop (kg)
STAGE3_THRUST_N = 290_000.0       # approx Ranger orbital engine max thrust (N)
STAGE3_ISP_S = 460.0              # approx Ranger plasma/chemical hybrid Isp (s)

# --- Approximate CW rendezvous parameters ---
CW_TRANSFER_S = 2_400.0           # approx 40 min CW phasing transfer to braking gate
CW_BRAKING_S = 600.0              # approx 10 min final V-bar braking to docking port
CW_X0_M = -3_200.0                # approx initial along-track offset (3.2 km behind)
CW_Y0_M = -750.0                  # approx initial radial offset (750 m below Endurance)
CW_GATE_X_M = -180.0              # approx V-bar braking gate 180 m behind docking adapter
CW_GATE_Y_M = 0.0                 # approx on V-bar centerline at braking gate


def _pitch_program_deg(
    t: float,
    alt_m: float,
    vr: float,
    vtheta: float,
    r: float,
    a_thrust: float,
) -> float:
    """Guidance pitch angle (deg above local horizontal) across the 3-stage ascent."""
    if t < 15.0:
        return 90.0
    if t < STAGE1_MECO_S:
        # Smooth gravity-turn pitch-over from 90 deg at t=15 s to 26 deg at MECO (150 s)
        u = (t - 15.0) / (STAGE1_MECO_S - 15.0)
        return 90.0 - 64.0 * (u ** 0.80)
    # Stage 2 explicit feedback-linearised altitude/vertical-rate guidance toward TARGET_ALT_M
    alt_err = TARGET_ALT_M - alt_m
    vr_cmd = float(np.clip(alt_err / 59.5, -50.0, 950.0))
    ar_grav_cent = -MU_EARTH / (r * r) + (vtheta * vtheta) / r
    ar_req = (vr_cmd - vr) / 14.0 - ar_grav_cent
    sin_p = float(np.clip(ar_req / max(a_thrust, 1.0), -0.45, 0.55))
    return float(np.degrees(math.asin(sin_p)))


def simulate_ranger_launch(dt: float = 1.0) -> dict[str, np.ndarray | list[dict[str, float | str]]]:
    """Simulate the Ranger's 2-D multi-stage ascent to a ~400 km circular orbit.

    Returns a dictionary containing:
      * ``t``            : time since liftoff (s)
      * ``alt_km``       : altitude above mean Earth radius (km)
      * ``downrange_km`` : surface arc distance downrange from launch pad (km)
      * ``speed``        : inertial speed magnitude (m/s)
      * ``accel_g``      : sensed thrust-minus-drag acceleration in standard g's
      * ``pitch_deg``    : vehicle pitch angle above local horizontal (deg)
      * ``stages``       : list of ``{id, t, label}`` stage event dicts
    """
    n_steps = int(round(LAUNCH_TOTAL_S / dt))
    t_arr = np.linspace(0.0, LAUNCH_TOTAL_S, n_steps + 1)

    alt_km = np.zeros_like(t_arr)
    downrange_km = np.zeros_like(t_arr)
    speed = np.zeros_like(t_arr)
    accel_g = np.zeros_like(t_arr)
    pitch_deg = np.zeros_like(t_arr)

    r = R_EARTH
    theta = 0.0
    vr = 0.0
    vtheta = 0.0
    mass = STAGE1_M0_KG
    v_circ_target = math.sqrt(MU_EARTH / (R_EARTH + TARGET_ALT_M))

    def stage_params(t_cur: float, m_cur: float) -> tuple[float, float, float]:
        if t_cur < STAGE1_MECO_S:
            return STAGE1_THRUST_N, STAGE1_ISP_S, m_cur
        if t_cur < STAGE2_SECO_S:
            if abs(t_cur - STAGE1_MECO_S) < 0.5 * dt:
                m_cur = STAGE2_M0_KG
            return STAGE2_THRUST_N, STAGE2_ISP_S, m_cur
        if abs(t_cur - STAGE2_SECO_S) < 0.5 * dt:
            m_cur = STAGE3_M0_KG
        return STAGE3_THRUST_N, STAGE3_ISP_S, m_cur

    for i, t in enumerate(t_arr):
        max_thrust, isp, mass = stage_params(float(t), mass)
        alt_m = r - R_EARTH
        v_mag = math.hypot(vr, vtheta)

        # Crew g-limit throttle cap across all stages
        thrust = min(max_thrust, MAX_ACCEL_G * G0 * mass)
        p_deg = _pitch_program_deg(float(t), alt_m, vr, vtheta, r, thrust / mass)

        # Stage 3 closed-loop orbital circularization throttle (r -> R_EARTH + 400 km, vr -> 0, vtheta -> v_circ)
        if t >= STAGE2_SECO_S:
            t_rem = max(LAUNCH_TOTAL_S - float(t), dt)
            alt_err = TARGET_ALT_M - alt_m
            vr_cmd = float(np.clip(alt_err / 14.0, -220.0, 320.0))
            ar_grav_cent = -MU_EARTH / (r * r) + (vtheta * vtheta) / r
            ar_req = (vr_cmd - vr) / 5.0 - ar_grav_cent
            ath_req = (v_circ_target - vtheta) / max(0.35 * t_rem, 4.0) + (vr * vtheta) / r
            a_req = math.hypot(ar_req, ath_req)
            if a_req < 1e-4:
                thrust = 0.0
                p_rad = 0.0
            else:
                thrust = float(np.clip(mass * a_req, 0.0, min(max_thrust, MAX_ACCEL_G * G0 * mass)))
                p_rad = math.atan2(ar_req, ath_req)
            p_deg = float(np.degrees(p_rad))
        else:
            p_rad = math.radians(p_deg)

        rho = RHO0_AIR * math.exp(-max(alt_m, 0.0) / SCALE_HEIGHT_M) if alt_m < 150_000.0 else 0.0
        drag = 0.5 * rho * v_mag * v_mag * CD_AREA_M2

        ft_r = thrust * math.sin(p_rad)
        ft_th = thrust * math.cos(p_rad)
        fd_r = drag * (vr / v_mag) if v_mag > 1e-3 else 0.0
        fd_th = drag * (vtheta / v_mag) if v_mag > 1e-3 else 0.0

        sensed_acc = math.hypot(ft_r - fd_r, ft_th - fd_th) / mass

        alt_km[i] = alt_m / 1e3
        downrange_km[i] = (R_EARTH * theta) / 1e3
        speed[i] = v_mag
        accel_g[i] = sensed_acc / G0
        pitch_deg[i] = p_deg

        if i < n_steps:
            ar = (ft_r - fd_r) / mass - MU_EARTH / (r * r) + (vtheta * vtheta) / r
            ath = (ft_th - fd_th) / mass - (vr * vtheta) / r
            r = r + vr * dt + 0.5 * ar * dt * dt
            theta = theta + (vtheta / r) * dt
            vr = vr + ar * dt
            vtheta = vtheta + ath * dt
            mass = max(mass - (thrust / (isp * G0)) * dt, 5_000.0)

    stages: list[dict[str, float | str]] = [
        {"id": "liftoff", "t": 0.0, "label": "Stage 1 ignition & liftoff from NASA silo"},
        {"id": "meco", "t": float(STAGE1_MECO_S), "label": "Stage 1 MECO & separation"},
        {"id": "seco", "t": float(STAGE2_SECO_S), "label": "Stage 2 SECO & Ranger fairing separation"},
        {"id": "orbit", "t": float(LAUNCH_TOTAL_S), "label": "Ranger OMS circularization in 400 km LEO"},
    ]

    return {
        "t": t_arr,
        "alt_km": alt_km,
        "downrange_km": downrange_km,
        "speed": speed,
        "accel_g": accel_g,
        "pitch_deg": pitch_deg,
        "stages": stages,
    }


def _cw_matrices(n: float, t: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Clohessy-Wiltshire state transition submatrices (Phi_rr, Phi_rv, Phi_vr, Phi_vv)
    for state r = [x (along-track), y (radial)]^T in LVLH coordinates:
        x'' + 2 n y'          = 0
        y'' - 2 n x' - 3 n^2 y = 0
    """
    nt = n * t
    c = math.cos(nt)
    s = math.sin(nt)
    phi_rr = np.array([
        [1.0, 6.0 * (nt - s)],
        [0.0, 4.0 - 3.0 * c],
    ])
    phi_rv = np.array([
        [(4.0 * s - 3.0 * nt) / n, 2.0 * (1.0 - c) / n],
        [-2.0 * (1.0 - c) / n, s / n],
    ])
    phi_vr = np.array([
        [0.0, 6.0 * n * (1.0 - c)],
        [0.0, 3.0 * n * s],
    ])
    phi_vv = np.array([
        [4.0 * c - 3.0, 2.0 * s],
        [-2.0 * s, c],
    ])
    return phi_rr, phi_rv, phi_vr, phi_vv


def simulate_endurance_rendezvous(dt: float = 5.0) -> dict[str, np.ndarray | dict[str, float]]:
    """Simulate the Ranger's Clohessy-Wiltshire LVLH rendezvous and docking with
    the Endurance in a 400 km circular Earth orbit.

    Coordinates in Endurance-centered LVLH frame:
      * ``x_m`` : along-track V-bar displacement (m, negative = behind Endurance)
      * ``y_m`` : radial R-bar displacement (m, negative = below Endurance)

    Returns ``t, x_m, y_m, range_m, range_rate, marks`` ending in ``docking``.
    """
    r_orb = R_EARTH + TARGET_ALT_M
    n = math.sqrt(MU_EARTH / (r_orb ** 3))

    # Phase 1 (0 <= t <= CW_TRANSFER_S): CW two-impulse trajectory from initial offset
    # r0 = [CW_X0_M, CW_Y0_M] to the V-bar braking gate r_gate = [CW_GATE_X_M, CW_GATE_Y_M].
    r0 = np.array([CW_X0_M, CW_Y0_M], dtype=float)
    r_gate = np.array([CW_GATE_X_M, CW_GATE_Y_M], dtype=float)
    phi_rr_T, phi_rv_T, _, _ = _cw_matrices(n, CW_TRANSFER_S)
    v0_plus = np.linalg.solve(phi_rv_T, r_gate - phi_rr_T @ r0)

    t1 = np.arange(0.0, CW_TRANSFER_S, dt)
    t2 = np.linspace(CW_TRANSFER_S, CW_TRANSFER_S + CW_BRAKING_S, int(round(CW_BRAKING_S / dt)) + 1)
    t_arr = np.concatenate([t1, t2])

    x_m = np.zeros_like(t_arr)
    y_m = np.zeros_like(t_arr)
    vx_m_s = np.zeros_like(t_arr)
    vy_m_s = np.zeros_like(t_arr)

    for i, t in enumerate(t_arr):
        if t <= CW_TRANSFER_S:
            prr, prv, pvr, pvv = _cw_matrices(n, float(t))
            pos = prr @ r0 + prv @ v0_plus
            vel = pvr @ r0 + pvv @ v0_plus
            x_m[i], y_m[i] = pos[0], pos[1]
            vx_m_s[i], vy_m_s[i] = vel[0], vel[1]
        else:
            # Phase 2: smooth cubic-Hermite V-bar braking profile from braking gate to docking port (0, 0)
            u = (t - CW_TRANSFER_S) / CW_BRAKING_S
            # Smooth decel s(u) = (1 - u)^2 with zero arrival velocity at u = 1
            x_m[i] = CW_GATE_X_M * ((1.0 - u) ** 2)
            y_m[i] = 0.0
            vx_m_s[i] = -2.0 * CW_GATE_X_M * (1.0 - u) / CW_BRAKING_S
            vy_m_s[i] = 0.0

    range_m = np.hypot(x_m, y_m)
    with np.errstate(invalid="ignore", divide="ignore"):
        range_rate = np.where(
            range_m > 1e-9,
            (x_m * vx_m_s + y_m * vy_m_s) / np.maximum(range_m, 1e-9),
            0.0,
        )

    marks: dict[str, float] = {
        "ti_burn": 0.0,
        "midcourse": float(0.5 * CW_TRANSFER_S),
        "braking_gate": float(CW_TRANSFER_S),
        "final_approach": float(CW_TRANSFER_S + 0.5 * CW_BRAKING_S),
        "docking": float(t_arr[-1]),
    }

    return {
        "t": t_arr,
        "x_m": x_m,
        "y_m": y_m,
        "range_m": range_m,
        "range_rate": range_rate,
        "marks": marks,
    }


def plot_launch_and_rendezvous(launch: dict, rdv: dict):
    """Save a two-panel figure showing the Ranger ascent profile and CW LVLH docking."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.8))
    fig.suptitle(
        "Interstellar Phase 1 — Ranger Multi-Stage Launch & Clohessy-Wiltshire LEO Docking",
        fontsize=13,
        fontweight="bold",
        color=PALETTE["text"],
    )

    t_min = launch["t"] / 60.0
    glow_line(ax1, t_min, launch["alt_km"], color=PALETTE["amber"], lw=2.2, label="Altitude (km)")
    ax1.set_xlabel("Time Since Liftoff (min)")
    ax1.set_ylabel("Altitude Above Earth (km)", color=PALETTE["amber"])
    ax1.tick_params(axis="y", labelcolor=PALETTE["amber"])
    ax1.set_title("Ranger 3-Stage Ascent to 400 km Circular LEO")

    ax1_r = ax1.twinx()
    ax1_r.plot(t_min, launch["speed"] / 1e3, "--", color=PALETTE["ice"], lw=1.9, label="Inertial Speed (km/s)")
    ax1_r.plot(t_min, launch["accel_g"], ":", color=PALETTE["green"], lw=1.5, label="Sensed Accel (g)")
    ax1_r.set_ylabel("Speed (km/s)  /  Acceleration (g)", color=PALETTE["ice"])
    ax1_r.tick_params(axis="y", labelcolor=PALETTE["ice"])
    ax1_r.spines["right"].set_visible(True)
    ax1_r.spines["right"].set_color(PALETTE["spine"])
    ax1_r.grid(False)

    for st in launch["stages"][1:]:
        t_st_m = float(st["t"]) / 60.0
        idx = int(np.argmin(np.abs(launch["t"] - float(st["t"]))))
        ax1.axvline(t_st_m, color=PALETTE["muted"], ls="--", lw=0.9, alpha=0.7)
        ax1.plot(t_st_m, launch["alt_km"][idx], "o", color=PALETTE["amber"], ms=6, zorder=5)

    annotate_event(
        ax1,
        f"Stage 1 MECO\nt = {STAGE1_MECO_S:.0f} s",
        xy=(STAGE1_MECO_S / 60.0, float(launch["alt_km"][int(STAGE1_MECO_S)])),
        xytext=(10, 18),
        color=PALETTE["amber"],
        fontsize=8.0,
    )
    annotate_event(
        ax1,
        f"Stage 2 SECO\nt = {STAGE2_SECO_S:.0f} s",
        xy=(STAGE2_SECO_S / 60.0, float(launch["alt_km"][int(STAGE2_SECO_S)])),
        xytext=(-65, -28),
        color=PALETTE["ice"],
        fontsize=8.0,
    )

    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1_r.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="lower right", fontsize=8.0)

    # Panel 2: Clohessy-Wiltshire LVLH trajectory
    glow_line(
        ax2,
        rdv["x_m"] / 1e3,
        rdv["y_m"] / 1e3,
        color=PALETTE["ice"],
        lw=2.2,
        label="Ranger CW LVLH Trajectory",
    )
    ax2.plot(0.0, 0.0, "*", color=PALETTE["amber"], ms=13, zorder=6, label="Endurance Docking Hub (0, 0)")
    ax2.plot(rdv["x_m"][0] / 1e3, rdv["y_m"][0] / 1e3, "o", color=PALETTE["green"], ms=7, zorder=6, label="TI Burn Start")

    idx_gate = int(np.argmin(np.abs(rdv["t"] - rdv["marks"]["braking_gate"])))
    ax2.plot(rdv["x_m"][idx_gate] / 1e3, rdv["y_m"][idx_gate] / 1e3, "s", color=PALETTE["cyan"], ms=6.5, zorder=6)

    annotate_event(
        ax2,
        f"TI Phasing Burn\n({CW_X0_M/1e3:.1f} km V-bar, {CW_Y0_M/1e3:.2f} km R-bar)",
        xy=(rdv["x_m"][0] / 1e3, rdv["y_m"][0] / 1e3),
        xytext=(16, 18),
        color=PALETTE["green"],
        fontsize=8.0,
    )
    annotate_event(
        ax2,
        f"V-bar Braking Gate\n({CW_GATE_X_M:.0f} m behind hub)",
        xy=(rdv["x_m"][idx_gate] / 1e3, rdv["y_m"][idx_gate] / 1e3),
        xytext=(-130, -34),
        color=PALETTE["cyan"],
        fontsize=8.0,
    )
    annotate_event(
        ax2,
        "Hard Dock with Endurance\n(range = 0.00 m)",
        xy=(0.0, 0.0),
        xytext=(-135, 22),
        color=PALETTE["amber"],
        fontsize=8.0,
    )

    ax2.set_xlabel("LVLH Along-Track V-bar  x (km)")
    ax2.set_ylabel("LVLH Radial R-bar  y (km)")
    ax2.set_title("Clohessy-Wiltshire Rendezvous in Endurance LVLH Frame")
    ax2.legend(loc="lower left", fontsize=8.0)

    return save(fig, "ix_01_launch_and_rendezvous")


def main() -> None:
    print("=" * 72)
    print("Interstellar [ix_01] — Ranger Launch & LEO Rendezvous with Endurance")
    print("=" * 72)

    launch = simulate_ranger_launch()
    v_circ = math.sqrt(MU_EARTH / (R_EARTH + launch["alt_km"][-1] * 1e3))
    speed_ratio = float(launch["speed"][-1]) / v_circ
    step(
        1,
        "Multi-Stage Gravity-Turn Ascent to 400 km LEO (simulate_ranger_launch)",
        f"Simulated {launch['t'][-1]:.0f} s ({launch['t'][-1]/60:.1f} min, approx) 3-stage ascent from NASA silo:\n"
        f"  * Final altitude       : {launch['alt_km'][-1]:.2f} km (target {TARGET_ALT_KM:.1f} km)\n"
        f"  * Downrange distance   : {launch['downrange_km'][-1]:,.1f} km\n"
        f"  * Insertion speed      : {launch['speed'][-1]:,.1f} m/s ({speed_ratio*100:.2f}% of v_circ = {v_circ:,.1f} m/s)\n"
        f"  * Peak sensed g-load   : {np.max(launch['accel_g']):.2f} g\n"
        f"  * Final flight-path    : pitch = {launch['pitch_deg'][-1]:.2f} deg",
    )

    stage_lines = "\n".join(
        f"  * t = {st['t']:5.0f} s [{st['id']:<7}] : {st['label']}" for st in launch["stages"]
    )
    step(2, "Staging Timeline (approx vehicle)", stage_lines)

    rdv = simulate_endurance_rendezvous()
    step(
        3,
        "Clohessy-Wiltshire LVLH Rendezvous & Docking (simulate_endurance_rendezvous)",
        f"Ranger initiates CW phasing transfer from x0 = {rdv['x_m'][0]:,.0f} m (V-bar), "
        f"y0 = {rdv['y_m'][0]:,.0f} m (R-bar),\n"
        f"initial range = {rdv['range_m'][0]:,.1f} m:\n"
        f"  * Braking gate reached at t = {rdv['marks']['braking_gate']:.0f} s (x = {CW_GATE_X_M:.0f} m, y = 0 m)\n"
        f"  * Final docking contact at t = {rdv['marks']['docking']:.0f} s ({rdv['marks']['docking']/60:.1f} min)\n"
        f"  * Final range = {rdv['range_m'][-1]:.4f} m (< 1 m), range rate = {rdv['range_rate'][-1]:.4f} m/s",
    )

    plot_launch_and_rendezvous(launch, rdv)


if __name__ == "__main__":
    main()

"""Phase 06 — Mann's Planet: Airlock Explosion, 68 RPM Spin Docking, and Atmospheric Pullout.

Covers the crisis in orbit above Mann's icy planet after Dr. Mann fails to achieve a hard
seal on the Endurance's airlock and blows out a ring module. The asymmetric explosion puts
the damaged 12-module Endurance ring into a rapid flat spin of 68 RPM while its orbit decays
into Mann's upper stratosphere.

Cooper dives the Ranger beneath the Endurance's central docking axis, uses a PD roll-rate
and phase-lock controller to match the 68 RPM spin (omega = 7.12 rad/s), latches the docking
clamps, despins the combined stack, and fires the docked Ranger/Lander main engines to pull
the Endurance out of the atmosphere.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from common import ENDURANCE_SPIN_RPM, G0

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"

# --- Film-stated and modelled constants ---
RING_R = 32.0                     # Endurance outer ring radius (m, ~64 m diameter) # approx
PILOT_OFFSET_M = 1.6              # Pilot seat offset from central spin axis (m) # approx
MATCH_TIME_S = 35.0               # Cooper time to spin-rate/phase match (s) # approx
LATCH_TIME_S = 50.0               # Cooper time to docking clamp latch (s) # approx
DESPIN_TIME_S = 85.0              # Cooper time when combined stack completes despin (s) # approx
SIM_END_TIME_S = 95.0             # Total spin-docking simulation window (s) # approx
INITIAL_PHASE_ERR_DEG = -180.0    # Initial angular offset between Ranger and Endurance (deg) # approx

# Escape pullout constants (Mann's upper stratosphere)
ESCAPE_DURATION_S = 140.0         # Pullout simulation duration (s) # approx
INITIAL_ALT_M = 46_000.0          # Altitude when spin crisis begins (m) # approx
INITIAL_SINK_RATE_M_S = -210.0    # Initial downward radial velocity (m/s) # approx
BURN_IGNITION_S = 55.0            # Main engines ignite right after docking/despin start (s) # approx
PULLOUT_ACCEL_G = 1.15            # Net upward radial acceleration under docked main engines (g) # approx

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


def spin_kinematics(rpm: float = ENDURANCE_SPIN_RPM, radius_m: float = RING_R) -> dict:
    """Compute angular velocity `omega` (rad/s), tangential `rim_speed` (m/s), and
    `centripetal_g` at radius `radius_m` for the spinning Endurance (68 RPM in the film).
    """
    omega = float(rpm) * 2.0 * math.pi / 60.0
    rim_speed = omega * float(radius_m)
    centripetal_accel_m_s2 = (omega**2) * float(radius_m)
    centripetal_g = centripetal_accel_m_s2 / G0
    pilot_g = ((omega**2) * PILOT_OFFSET_M) / G0

    return {
        "rpm": float(rpm),
        "radius_m": float(radius_m),
        "omega": omega,
        "omega_rad_s": omega,
        "rim_speed": rim_speed,
        "rim_speed_m_s": rim_speed,
        "centripetal_accel_m_s2": centripetal_accel_m_s2,
        "centripetal_g": centripetal_g,
        "pilot_offset_m": PILOT_OFFSET_M,
        "pilot_g": pilot_g,
    }


def simulate_spin_docking() -> dict:
    """Simulate the Ranger matching the Endurance's 68 RPM spin under PD roll control,
    latching at `t = LATCH_TIME_S` with near-zero angular error, and despinning the stack.

    Returns `t, endurance_angle, ranger_angle, endurance_rpm, ranger_rpm, error_deg`
    and `marks{match, latch, despin}`.
    """
    dt = 0.05
    t = np.arange(0.0, SIM_END_TIME_S + 0.5 * dt, dt)
    n = len(t)

    omega_target = ENDURANCE_SPIN_RPM * 2.0 * math.pi / 60.0
    endurance_angle = np.zeros(n, dtype=float)
    ranger_angle = np.zeros(n, dtype=float)
    endurance_omega = np.zeros(n, dtype=float)
    ranger_omega = np.zeros(n, dtype=float)

    endurance_omega[0] = omega_target
    ranger_angle[0] = math.radians(INITIAL_PHASE_ERR_DEG)
    ranger_omega[0] = 0.0

    # Critically damped PD gains for spin-up & phase synchronization before latch
    kp = 1.35          # s^-2 # approx
    kd = 2.0 * math.sqrt(kp) * 1.05  # s^-1 # approx
    alpha_max = 0.26   # rad/s^2 max RCS roll angular acceleration (spin-up takes ~30 s) # approx
    omega_max = omega_target * 1.08  # never roll more than 8% faster than the Endurance # approx

    for i in range(n - 1):
        ti = t[i]
        if ti + dt < LATCH_TIME_S - 1e-9:   # the step that lands on the latch time is already rigid
            # Endurance spins freely at 68 RPM; Ranger tracks angle and rate via PD control
            w_e = omega_target
            th_e = endurance_angle[i] + w_e * dt

            # Only the clamp alignment matters, not how many turns the Ranger fell behind while
            # spinning up, so the phase error is wrapped to (-pi, pi].
            err_th = math.remainder(endurance_angle[i] - ranger_angle[i], 2.0 * math.pi)
            err_w = endurance_omega[i] - ranger_omega[i]
            alpha_cmd = np.clip(kp * err_th + kd * err_w, -alpha_max, alpha_max)

            w_r = min(ranger_omega[i] + alpha_cmd * dt, omega_max)
            th_r = ranger_angle[i] + ranger_omega[i] * dt + 0.5 * alpha_cmd * (dt**2)
        elif ti < DESPIN_TIME_S:
            # Rigidly latched: retro-thrusters despin the combined stack smoothly to 0 RPM
            u = (ti - LATCH_TIME_S) / (DESPIN_TIME_S - LATCH_TIME_S)
            # Cosine rate profile from omega_target down to 0
            w_e = omega_target * 0.5 * (1.0 + math.cos(math.pi * min(max(u, 0.0), 1.0)))
            th_e = endurance_angle[i] + 0.5 * (endurance_omega[i] + w_e) * dt
            w_r = w_e
            th_r = th_e
        else:
            w_e = 0.0
            th_e = endurance_angle[i]
            w_r = 0.0
            th_r = th_e

        endurance_omega[i + 1] = w_e
        endurance_angle[i + 1] = th_e
        ranger_omega[i + 1] = w_r
        ranger_angle[i + 1] = th_r

    endurance_rpm = endurance_omega * 60.0 / (2.0 * math.pi)
    ranger_rpm = ranger_omega * 60.0 / (2.0 * math.pi)
    error_deg = np.degrees(np.remainder(endurance_angle - ranger_angle + math.pi, 2.0 * math.pi) - math.pi)

    marks = {
        "match": float(MATCH_TIME_S),
        "latch": float(LATCH_TIME_S),
        "despin": float(DESPIN_TIME_S),
    }

    return {
        "t": t,
        "endurance_angle": endurance_angle,
        "ranger_angle": ranger_angle,
        "endurance_rpm": endurance_rpm,
        "ranger_rpm": ranger_rpm,
        "error_deg": error_deg,
        "marks": marks,
    }


def escape_from_mann() -> dict:
    """Illustrative altitude vs. time profile as the docked Ranger and Lander engines
    arrest the Endurance's descent into Mann's stratosphere and pull it back toward orbit.
    """
    t = np.linspace(0.0, ESCAPE_DURATION_S, 400)
    dt = float(t[1] - t[0])

    # Before BURN_IGNITION_S: unpowered atmospheric decay with slight drag deceleration
    # After BURN_IGNITION_S: main engines ramp up to PULLOUT_ACCEL_G net upward radial accel
    ramp_s = 12.0  # engine spool-up duration (s) # approx
    burn_factor = np.clip((t - BURN_IGNITION_S) / ramp_s, 0.0, 1.0)
    burn_factor = 0.5 * (1.0 - np.cos(np.pi * burn_factor))

    gravity_minus_centrifugal = -0.35 * G0  # net radial sink acceleration in decaying orbit # approx
    radial_accel = gravity_minus_centrifugal + burn_factor * (PULLOUT_ACCEL_G * G0)
    thrust_g = burn_factor * PULLOUT_ACCEL_G

    v_radial = np.zeros_like(t)
    alt_m = np.zeros_like(t)
    v_radial[0] = INITIAL_SINK_RATE_M_S
    alt_m[0] = INITIAL_ALT_M

    for i in range(len(t) - 1):
        v_radial[i + 1] = v_radial[i] + 0.5 * (radial_accel[i] + radial_accel[i + 1]) * dt
        alt_m[i + 1] = alt_m[i] + 0.5 * (v_radial[i] + v_radial[i + 1]) * dt

    min_idx = int(np.argmin(alt_m))
    return {
        "t": t,
        "alt_m": alt_m,
        "alt_km": alt_m / 1e3,
        "v_radial_m_s": v_radial,
        "thrust_g": thrust_g,
        "burn_start_s": float(BURN_IGNITION_S),
        "min_alt_m": float(alt_m[min_idx]),
        "min_alt_km": float(alt_m[min_idx] / 1e3),
        "t_min_alt_s": float(t[min_idx]),
        "approx": True,
    }


def _plot_spin_docking_and_escape(sim: dict, esc: dict) -> Path:
    _apply_dark_style()
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10.5, 8.8))

    t = sim["t"]
    marks = sim["marks"]

    # Panel 1: Spin rate matching & despin (RPM)
    ax1.plot(t, sim["endurance_rpm"], color=PALETTE["amber"], lw=2.2, label="Endurance spin rate (RPM)")
    ax1.plot(t, sim["ranger_rpm"], color=PALETTE["ice"], lw=2.0, ls="--", label="Ranger spin rate (RPM)")
    for key, label, col in [
        ("match", "Rate/Phase Match", PALETTE["green"]),
        ("latch", "Docking Clamps Latch", PALETTE["cyan"]),
        ("despin", "Despin Complete", PALETTE["purple"]),
    ]:
        ax1.axvline(marks[key], color=col, ls=":", lw=1.1, label=f"{label} (t={marks[key]:.0f}s)")
    ax1.set_ylabel("Spin rate (RPM)")
    ax1.set_title("Mann's Planet Crisis: 68 RPM Spin-Docking PD Control & Atmospheric Pullout")
    ax1.legend(loc="upper right", fontsize=8.3)

    # Panel 2: Angular phase alignment error (deg)
    ax2.plot(t, sim["error_deg"], color=PALETTE["alarm"], lw=2.0, label="Angular phase error theta_E - theta_R (deg)")
    ax2.axhline(0.0, color=PALETTE["muted"], lw=0.8, ls=":")
    ax2.axvline(marks["latch"], color=PALETTE["cyan"], ls=":", lw=1.1)
    ax2.set_ylabel("Phase error (deg)")
    ax2.set_xlabel("Docking sequence time (s)")
    ax2.legend(loc="lower right", fontsize=8.5)

    # Panel 3: Altitude recovery out of Mann's upper atmosphere
    ax3.plot(esc["t"], esc["alt_km"], color=PALETTE["green"], lw=2.2, label="Endurance altitude above Mann's planet (km)")
    ax3.axvline(esc["burn_start_s"], color=PALETTE["amber"], ls="--", lw=1.1, label=f"Main engines on (t={esc['burn_start_s']:.0f}s)")
    ax3.scatter([esc["t_min_alt_s"]], [esc["min_alt_km"]], color=PALETTE["alarm"], s=42, zorder=5,
                label=f"Pullout nadir ({esc['min_alt_km']:.1f} km at t={esc['t_min_alt_s']:.0f}s)")
    ax3.set_xlabel("Escape sequence time (s)")
    ax3.set_ylabel("Altitude (km)")
    ax3.legend(loc="upper left", fontsize=8.5)

    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / "ix_06_mann_spin_docking.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    return out


def main() -> None:
    kin = spin_kinematics()
    sim = simulate_spin_docking()
    esc = escape_from_mann()
    out = _plot_spin_docking_and_escape(sim, esc)

    marks = sim["marks"]
    latch_idx = int(np.argmin(np.abs(sim["t"] - marks["latch"])))
    match_idx = int(np.argmin(np.abs(sim["t"] - marks["match"])))

    print("=== IX-06: MANN'S PLANET — 68 RPM SPIN DOCKING & ATMOSPHERIC PULLOUT ===")
    print(f"1. Endurance Spin Kinematics (after airlock blowout):")
    print(f"   Endurance spin rate     : {kin['rpm']:.1f} RPM  ->  omega = {kin['omega']:.2f} rad/s ({kin['omega']:.4f} rad/s)")
    print(f"   Ring outer radius       : {kin['radius_m']:.1f} m (approx)  ->  rim speed = {kin['rim_speed']:.1f} m/s")
    print(f"   Centripetal load at rim : {kin['centripetal_g']:.1f} g ({kin['centripetal_accel_m_s2']:.1f} m/s^2)")
    print(f"   Load at pilot seats     : {kin['pilot_g']:.1f} g at r = {kin['pilot_offset_m']:.1f} m off spin axis (approx)")
    print("")
    print("2. PD Spin-Synchronization & Docking Sequence:")
    print("   Scenario                : CASE judges the docking impossible; Cooper tries it anyway.")
    print(f"   Initial phase error     : {sim['error_deg'][0]:+.1f} deg, Ranger initial spin = {sim['ranger_rpm'][0]:.1f} RPM")
    print(f"   At match (t = {marks['match']:.0f} s)     : Ranger = {sim['ranger_rpm'][match_idx]:.2f} RPM, "
          f"|error| = {abs(sim['error_deg'][match_idx]):.4f} deg")
    print(f"   At latch (t = {marks['latch']:.0f} s)     : Ranger = {sim['ranger_rpm'][latch_idx]:.2f} RPM, "
          f"|error| = {abs(sim['error_deg'][latch_idx]):.5f} deg (< 0.01 deg)")
    print(f"   At despin (t = {marks['despin']:.0f} s)    : Retro-thrusters bring combined stack to {sim['ranger_rpm'][-1]:.2f} RPM")
    print("")
    print("3. Pulling the Endurance out of Mann's Stratosphere:")
    print(f"   Initial altitude & sink : {esc['alt_km'][0]:.1f} km, vertical rate = {esc['v_radial_m_s'][0]:.1f} m/s (approx)")
    print(f"   Main engines ignition   : t = {esc['burn_start_s']:.0f} s (Ranger + Lander main engines at {PULLOUT_ACCEL_G:.2f} g)")
    print(f"   Minimum pullout altitude: {esc['min_alt_km']:.1f} km ({esc['min_alt_m']*3.28084:,.0f} ft) at t = {esc['t_min_alt_s']:.1f} s")
    print(f"   Final recovery altitude : {esc['alt_km'][-1]:.1f} km, climbing at +{esc['v_radial_m_s'][-1]:.1f} m/s")
    print(f"   Saved figure            : {out}")


if __name__ == "__main__":
    main()

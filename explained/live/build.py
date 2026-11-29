"""Build the Interstellar Explained live mission viewer.

Assembles explained/live/src/ (HTML, CSS, JS, bundled WOFF2 fonts) and embeds
the mission data object D into explained/live/interstellar_live.html.

    .venv/bin/python explained/live/build.py                     # -> explained/live/interstellar_live.html
    .venv/bin/python explained/live/build.py --fragment OUT.html # page without <html>/<head>/<body>
    .venv/bin/python explained/live/build.py --json OUT.json     # also dump the data

Each data section lives in its own function (build_events, build_phases,
build_clock, build_captions, build_people, build_code, build_tracks, and
track_<scene>()) so physics-module outputs from explained/ix_*.py can be wired
in cleanly.
"""
from __future__ import annotations

import argparse
import base64
import html
import inspect
import json
import math
import sys
from pathlib import Path

import numpy as np

LIVE = Path(__file__).resolve().parent
EXPLAINED = LIVE.parent
REPO = EXPLAINED.parent
sys.path.insert(0, str(EXPLAINED))

import common  # noqa: E402
from common import (  # noqa: E402
    COOPER_FINAL_AGE_Y,
    DAY,
    ENDURANCE_SPIN_RPM,
    GARGANTUA_DELTA,
    HOUR,
    MILLER_DILATION,
    MURPH_AGE_AT_LAUNCH_Y,
    R_EARTH,
    ROMILLY_WAIT_S,
    SATURN_TRIP_S,
    SLINGSHOT_COST_S,
    TOM_AGE_AT_LAUNCH_Y,
    YEAR,
    circular_dilation,
    endurance_parking_radius,
    r_isco_prograde,
    solve_circular_radius_for_dilation,
)


def r1(arr, nd: int = 2) -> list[float]:
    return [round(float(v), nd) for v in arr]


def tele(key: str, label: str, unit: str, tau_s, v, nd: int = 2, tau_nd: int = 1) -> dict:
    """One HUD strip-chart series: own tau array (Cooper s) and values; drops non-increasing times."""
    t_arr = np.asarray(tau_s, float)
    v_arr = np.asarray(v, float)
    keep = np.ones(len(t_arr), bool)
    keep[1:] = np.diff(t_arr) > 1e-6
    return dict(
        key=key,
        label=label,
        unit=unit,
        tau=r1(t_arr[keep], tau_nd),
        v=r1(v_arr[keep], nd),
    )


# ---------------------------------------------------------------------------
# Provisional Miller & Slingshot durations derived from common.py constants
# ---------------------------------------------------------------------------
def _miller_excursion_params() -> dict:
    """Solve the provisional Miller excursion surface duration so total Earth time == ROMILLY_WAIT_S."""
    r_park = endurance_parking_radius(GARGANTUA_DELTA)
    dil_park = float(circular_dilation(r_park, GARGANTUA_DELTA))
    tau_desc = 1800.0  # 30 min descent ramp (approx)
    tau_asc = 1800.0   # 30 min ascent ramp (approx)

    n_ramp = 121
    u = np.linspace(0.0, 1.0, n_ramp)
    s_curve = 0.5 - 0.5 * np.cos(np.pi * u)
    log_dil = np.log(dil_park) + s_curve * (np.log(MILLER_DILATION) - np.log(dil_park))
    dil_ramp = np.exp(log_dil)
    dt_desc = float(np.trapezoid(dil_ramp, u * tau_desc))
    dt_asc = float(np.trapezoid(dil_ramp[::-1], u * tau_asc))

    tau_surf = (ROMILLY_WAIT_S - (dt_desc + dt_asc)) / MILLER_DILATION
    return dict(
        dil_park=dil_park,
        tau_desc=tau_desc,
        tau_surf=tau_surf,
        tau_asc=tau_asc,
        u_ramp=u,
        dil_ramp=dil_ramp,
    )


def _slingshot_params() -> dict:
    """Solve the provisional Gargantua slingshot duration so extra Earth time == SLINGSHOT_COST_S."""
    r_park = endurance_parking_radius(GARGANTUA_DELTA)
    dil_park = float(circular_dilation(r_park, GARGANTUA_DELTA))
    dil_peak = MILLER_DILATION  # dive near Miller / ISCO depth

    n_pts = 241
    u = np.linspace(0.0, 1.0, n_pts)
    bell = np.sin(np.pi * u) ** 2
    dil_shape = np.exp(np.log(dil_park) + bell * (np.log(dil_peak) - np.log(dil_park)))
    mean_excess_dil = float(np.trapezoid(dil_shape - dil_park, u))
    tau_pass = SLINGSHOT_COST_S / mean_excess_dil
    return dict(
        dil_park=dil_park,
        dil_peak=dil_peak,
        tau_pass=tau_pass,
        u=u,
        dil_profile=dil_shape,
    )


# ---------------------------------------------------------------------------
# Timeline events (Cooper proper time tau, seconds since launch)
# ---------------------------------------------------------------------------
def build_events() -> list[dict]:
    mil = _miller_excursion_params()
    slg = _slingshot_params()

    t_launch = 0.0
    t_orbit = 9.0 * 60.0
    t_dock = 3.0 * HOUR
    t_depart_earth = 6.0 * HOUR
    t_hypersleep = 1.0 * DAY
    t_saturn = float(SATURN_TRIP_S)
    t_wh_enter = t_saturn + 3.0 * DAY
    t_wh_exit = t_wh_enter + 10.0 * 60.0
    t_parking = t_wh_exit + 2.0 * DAY

    # Miller excursion
    t_mil_depart = t_parking + 1.0 * HOUR
    t_mil_landing = t_mil_depart + mil["tau_desc"]
    t_wave1 = t_mil_landing + 25.0 * 60.0
    t_doyle = t_mil_landing + 38.0 * 60.0
    t_mil_liftoff = t_mil_landing + mil["tau_surf"]
    t_redock = t_mil_liftoff + mil["tau_asc"]

    # Return to Romilly & transit to Mann's planet
    t_choose_mann = t_redock + 2.0 * HOUR
    t_mann_arrive = t_choose_mann + 60.0 * DAY
    t_mann_wake = t_mann_arrive + 3.0 * HOUR
    t_betrayal = t_mann_wake + 1.0 * DAY
    t_kipp = t_betrayal + 1.0 * HOUR
    t_explosion = t_kipp + 2.0 * HOUR
    t_spin_dock = t_explosion + 10.0 * 60.0
    t_escape = t_spin_dock + 20.0 * 60.0

    # Gargantua slingshot & horizon plunge
    t_slingshot_start = t_escape + 1.0 * DAY
    t_periapsis = t_slingshot_start + 0.50 * slg["tau_pass"]
    t_tars_detach = t_slingshot_start + 0.56 * slg["tau_pass"]
    t_cooper_detach = t_slingshot_start + 0.62 * slg["tau_pass"]
    t_horizon = t_slingshot_start + slg["tau_pass"]

    # Tesseract & Cooper Station
    t_tesseract = t_horizon + 5.0 * 60.0
    t_watch = t_tesseract + 30.0 * 60.0
    t_tesseract_close = t_watch + 20.0 * 60.0
    t_rescue = t_tesseract_close + 1.0 * DAY
    t_wake = t_rescue + 3.0 * DAY
    t_murph = t_wake + 2.0 * DAY
    t_depart_edmunds = t_murph + 1.0 * DAY

    raw = [
        ("launch", t_launch, "Ranger lifts off from the NASA base", "Launch",
         "Ranger 1 launches atop a multi-stage booster from the underground NASA facility toward low Earth orbit.", False),
        ("orbit", t_orbit, "Earth parking orbit insertion", "Orbit",
         "Booster cutoff places Ranger 1 in a ~400 km circular low Earth parking orbit.", True),
        ("endurance-dock", t_dock, "Ranger docks with the Endurance", "Dock",
         "Cooper completes the orbital rendezvous and latches Ranger 1 onto the Endurance ring module.", True),
        ("depart-earth", t_depart_earth, "Endurance leaves Earth orbit", "Depart Earth",
         "The Endurance fires its trans-Saturn injection burn to leave Earth behind.", True),
        ("hypersleep", t_hypersleep, "Crew enters hypersleep", "Hypersleep",
         "The crew settles into two-year hibernation for the heliocentric cruise to Saturn.", True),
        ("saturn", t_saturn, "Arrival at Saturn", "Saturn",
         "After a two-year interplanetary transfer, the Endurance arrives in the Saturn system near the wormhole.", False),
        ("wormhole-enter", t_wh_enter, "Into the wormhole", "Wormhole in",
         "Cooper steers the Endurance across the spherical mouth of the Ellis wormhole near Saturn.", True),
        ("wormhole-exit", t_wh_exit, "Out near Gargantua", "Wormhole out",
         "The Endurance emerges through the throat into the Gargantua system in another galaxy.", True),
        ("parking", t_parking, "Endurance parks in orbit about 99 r_g out", "Parking orbit",
         "The Endurance establishes a safe parking orbit at ~99.2 r_g where time dilation is only 1.0154×.", True),
        ("miller-depart", t_mil_depart, "Ranger departs for Miller's planet", "Miller depart",
         "Cooper, Brand, Doyle and CASE undock in Ranger 1 and dive deep into Gargantua's potential well.", True),
        ("miller-landing", t_mil_landing, "Landing on Miller's water world", "Miller landing",
         "Ranger 1 touches down in knee-deep water where dt/dtau ≈ 61,362 (one hour equals seven Earth years).", True),
        ("wave1", t_wave1, "First 1.2 km tidal wave strikes", "Tidal wave",
         "A kilometer-high gravity-driven tidal wave swamps the Ranger's engines, forcing a multi-hour drainage delay.", True),
        ("doyle", t_doyle, "Doyle lost to the wave", "Doyle lost",
         "Doyle is swept away before the hatch seals; Cooper and Brand wait for the engines to clear water.", True),
        ("miller-liftoff", t_mil_liftoff, "Liftoff from Miller's planet", "Miller liftoff",
         "With the engines purged and the next wave cresting, Ranger 1 blasts off from Miller's ocean.", True),
        ("redock", t_redock, "Return to Endurance: Romilly 23 years older", "Redock",
         "Ranger 1 redocks at ~99.2 r_g; 23 years, 4 months, 8 days have passed for Romilly and Earth.", False),
        ("choose-mann", t_choose_mann, "Fuel for one more planet: Mann's", "Choose Mann",
         "With twenty-three years of fuel spent keeping the Endurance on station, the crew plots a course to Mann's planet.", True),
        ("mann-arrive", t_mann_arrive, "Arrive at Mann's ice planet", "Mann arrive",
         "The Endurance reaches Mann's long-period elliptical orbit and sends the Ranger down through frozen ammonia clouds.", True),
        ("mann-wake", t_mann_wake, "Dr. Mann revived from hypersleep", "Mann revived",
         "The crew revives Dr. Mann at his surface pod; he claims a breathable surface awaits below the ice.", True),
        ("betrayal", t_betrayal, "Mann's attack on Cooper; Mann's data is fake", "Betrayal",
         "Mann cracks Cooper's helmet visor on the ice plains and admits he falsified the habitability telemetry.", True),
        ("kipp", t_kipp, "Romilly killed at KIPP", "KIPP blast",
         "Mann's booby-trapped archive in the dismantled robot KIPP detonates, killing Romilly.", True),
        ("explosion", t_explosion, "Mann's docking attempt blows the Endurance airlock", "Airlock blast",
         "Mann overrides the imperfect docking interlock; explosive decompression rips the module apart and sets the Endurance spinning at 68 RPM.", True),
        ("spin-dock", t_spin_dock, "Cooper matches the 68 RPM spin and docks", "Spin dock",
         "Cooper uses the Ranger's thrusters to match the Endurance's 68 RPM roll rate and engages the central docking latches.", False),
        ("escape", t_escape, "Pulling the Endurance out of Mann's decaying orbit", "Orbit escape",
         "Docked at the hub, Cooper and CASE fire the main engines to haul the damaged ring out of the upper stratosphere.", True),
        ("slingshot-start", t_slingshot_start, "Fall toward Gargantua for the slingshot", "Slingshot start",
         "With insufficient propellant left, Cooper commits the Endurance to a powered gravity-assist dive around Gargantua.", True),
        ("periapsis", t_periapsis, "Slingshot periapsis near Gargantua: 51 years pass on Earth", "Periapsis",
         "Skimming just outside the critical orbit, frame-dragging and intense gravitational redshift cost 51 Earth years.", False),
        ("tars-detach", t_tars_detach, "TARS detaches in Lander 1", "TARS detach",
         "After exhausting its fuel at periapsis, TARS jettisons Lander 1 into Gargantua to shed mass for Brand.", True),
        ("cooper-detach", t_cooper_detach, "Cooper detaches in Ranger 2", "Cooper detach",
         "Cooper releases Ranger 2 so Newton's third law gives the Endurance the final delta-v to reach Edmunds' planet.", True),
        ("horizon", t_horizon, "Cooper crosses Gargantua's event horizon", "Horizon",
         "Ranger 2 breaks up in the tidal shear; Cooper ejects and crosses the outer Kerr horizon r_+ in finite proper time.", True),
        ("tesseract", t_tesseract, "Inside the tesseract (Earth time undefined)", "Tesseract",
         "Cooper lands inside a four-dimensional hypercube built by bulk beings, where Murph's bedroom timeline is laid out in space.", True),
        ("watch", t_watch, "Quantum data transmitted to Murph through the watch", "Watch Morse",
         "With TARS's horizon measurements, Cooper deflects the watch second hand in Morse code across the worldline of the shelf.", True),
        ("tesseract-close", t_tesseract_close, "The tesseract collapses", "Tesseract close",
         "With the quantum gravity data sent, the bulk beings fold the four-dimensional lattice closed around Cooper.", True),
        ("rescue", t_rescue, "Found near Saturn by a Cooper Station ranger", "Rescue",
         "Ejected back through the wormhole near Saturn with minutes of oxygen remaining, Cooper is recovered by patrol craft.", True),
        ("wake", t_wake, "Wakes on Cooper Station: 124 years old by the calendar", "Cooper Station",
         "Cooper wakes in a hospital room inside the rotating O'Neill habitat Cooper Station, 124 years old by Earth's calendar.", True),
        ("murph", t_murph, "Reunion with an elderly Murph", "Murph reunion",
         "Cooper reunites with his daughter Murph, now elderly after solving the gravity equation and leading humanity off Earth.", True),
        ("depart-edmunds", t_depart_edmunds, "Cooper takes a ranger toward Edmunds' planet", "To Edmunds",
         "At Murph's urging, Cooper and TARS take a ranger back toward the wormhole to join Brand on Edmunds' planet.", True),
    ]
    return [
        dict(id=eid, tau=round(float(tau), 1), label=label, short=short, note=note, approx=approx)
        for eid, tau, label, short, note, approx in raw
    ]


# ---------------------------------------------------------------------------
# Phases and dense playback time map
# ---------------------------------------------------------------------------
def build_phases(events: list[dict]) -> tuple[list[dict], list[list[float]]]:
    ev = {e["id"]: e["tau"] for e in events}
    end_tau = ev["depart-edmunds"] + 3600.0

    # Phases from SPEC.md: (id, name, tau_start, tau_end, scene, playback_s)
    # Total playback = 30+30+30+20+70+25+60+50+40+35 = 390 s (6.5 min)
    phase_defs = [
        ("launch", "Launch and Endurance docking", 0.0, ev["depart-earth"], "launch", 30.0),
        ("to-saturn", "Two-year transfer to Saturn", ev["depart-earth"], ev["wormhole-enter"], "solar", 30.0),
        ("wormhole", "Through the Ellis wormhole", ev["wormhole-enter"], ev["wormhole-exit"], "wormhole", 30.0),
        ("gargantua", "Arrival at Gargantua & parking orbit", ev["wormhole-exit"], ev["miller-depart"], "gargantua", 20.0),
        ("miller", "Miller's planet excursion (1 h = 7 y)", ev["miller-depart"], ev["redock"], "miller", 70.0),
        ("return", "Romilly's 23-year wait & transit to Mann", ev["redock"], ev["mann-arrive"], "gargantua", 25.0),
        ("mann", "Mann's planet & 68 RPM spin docking", ev["mann-arrive"], ev["slingshot-start"], "mann", 60.0),
        ("slingshot", "Gargantua slingshot & horizon plunge", ev["slingshot-start"], ev["horizon"], "slingshot", 50.0),
        ("tesseract", "Inside the tesseract & watch Morse", ev["horizon"], ev["rescue"], "tesseract", 40.0),
        ("station", "Cooper Station & reunion with Murph", ev["rescue"], end_tau, "station", 35.0),
    ]
    phases = [
        dict(id=pid, name=name, tau_start=round(a, 1), tau_end=round(b, 1), scene=sc, playback_s=ps)
        for pid, name, a, b, sc, ps in phase_defs
    ]

    # Piecewise-linear knots (tau, play_s), dense around short-duration events inside multi-day/year phases
    knots: list[tuple[float, float]] = [
        # Phase 1: launch (0 .. 6h, 30 s)
        (0.0, 0.0),
        (ev["orbit"], 11.0),
        (ev["endurance-dock"], 22.0),
        (ev["depart-earth"], 30.0),
        # Phase 2: to-saturn (6h .. 2y+3d, 30 s -> cumulative 60 s)
        (ev["hypersleep"], 35.0),
        (ev["saturn"], 54.0),
        (ev["wormhole-enter"], 60.0),
        # Phase 3: wormhole (10 min, 30 s -> cumulative 90 s)
        (ev["wormhole-exit"], 90.0),
        # Phase 4: gargantua (2d+1h, 20 s -> cumulative 110 s)
        (ev["parking"], 103.0),
        (ev["miller-depart"], 110.0),
        # Phase 5: miller (~4.2h, 70 s -> cumulative 180 s)
        (ev["miller-landing"], 124.0),
        (ev["wave1"], 138.0),
        (ev["doyle"], 150.0),
        (ev["miller-liftoff"], 166.0),
        (ev["redock"], 180.0),
        # Phase 6: return (60d+2h, 25 s -> cumulative 205 s)
        (ev["choose-mann"], 190.0),
        (ev["mann-arrive"], 205.0),
        # Phase 7: mann (~2.2d, 60 s -> cumulative 265 s)
        (ev["mann-wake"], 213.0),
        (ev["betrayal"], 223.0),
        (ev["kipp"], 231.0),
        (ev["explosion"], 240.0),
        (ev["spin-dock"], 251.0),
        (ev["escape"], 259.0),
        (ev["slingshot-start"], 265.0),
        # Phase 8: slingshot (~14.5h, 50 s -> cumulative 315 s)
        (ev["periapsis"], 285.0),
        (ev["tars-detach"], 294.0),
        (ev["cooper-detach"], 303.0),
        (ev["horizon"], 315.0),
        # Phase 9: tesseract (~1d+55m, 40 s -> cumulative 355 s)
        (ev["tesseract"], 322.0),
        (ev["watch"], 336.0),
        (ev["tesseract-close"], 347.0),
        (ev["rescue"], 355.0),
        # Phase 10: station (~6d+1h, 35 s -> cumulative 390 s)
        (ev["wake"], 367.0),
        (ev["murph"], 379.0),
        (ev["depart-edmunds"], 387.0),
        (end_tau, 390.0),
    ]

    timemap = [[round(tau, 1), round(play, 3)] for tau, play in knots]
    return phases, timemap


# ---------------------------------------------------------------------------
# Provisional relativistic clock model built from explained/common.py
# ---------------------------------------------------------------------------
def build_clock(events: list[dict]) -> dict:
    ev = {e["id"]: e["tau"] for e in events}
    end_tau = ev["depart-edmunds"] + 3600.0
    mil = _miller_excursion_params()
    slg = _slingshot_params()
    dil_park = mil["dil_park"]

    tau_list: list[float] = []
    t_list: list[float | None] = []
    dil_list: list[float] = []

    def append_pt(tau_val: float, t_val: float | None, dil_val: float) -> None:
        if tau_list and abs(tau_val - tau_list[-1]) < 1e-3:
            tau_list[-1] = round(tau_val, 1)
            t_list[-1] = None if t_val is None else round(t_val, 2)
            dil_list[-1] = round(dil_val, 5)
            return
        tau_list.append(round(tau_val, 1))
        t_list.append(None if t_val is None else round(t_val, 2))
        dil_list.append(round(dil_val, 5))

    def integrate_segment(taus_seg: np.ndarray, dils_seg: np.ndarray, t0: float) -> float:
        cur_t = t0
        append_pt(float(taus_seg[0]), cur_t, float(dils_seg[0]))
        for i in range(1, len(taus_seg)):
            dtau = float(taus_seg[i] - taus_seg[i - 1])
            cur_t += 0.5 * (float(dils_seg[i - 1]) + float(dils_seg[i])) * dtau
            append_pt(float(taus_seg[i]), cur_t, float(dils_seg[i]))
        return cur_t

    # 1. Launch through wormhole exit: dt/dtau = 1.0
    pre_wh_knots = np.array([
        0.0,
        ev["orbit"],
        ev["endurance-dock"],
        ev["depart-earth"],
        ev["hypersleep"],
        ev["saturn"],
        ev["wormhole-enter"],
        ev["wormhole-exit"],
    ])
    t_cur = integrate_segment(pre_wh_knots, np.ones_like(pre_wh_knots), 0.0)

    # 2. Wormhole exit to Miller departure: Endurance parking dilation (~1.0154)
    park_knots = np.array([ev["wormhole-exit"], ev["parking"], ev["miller-depart"]])
    t_cur = integrate_segment(park_knots, np.full_like(park_knots, dil_park), t_cur)
    t_before_miller = t_cur

    # 3. Miller excursion: descent ramp -> surface at MILLER_DILATION -> ascent ramp
    # Total Earth time across [miller-depart, redock] equals ROMILLY_WAIT_S
    u_r = mil["u_ramp"]
    d_r = mil["dil_ramp"]
    t_cur = integrate_segment(ev["miller-depart"] + u_r * mil["tau_desc"], d_r, t_cur)
    surf_knots = np.array([
        ev["miller-landing"],
        ev["wave1"],
        ev["doyle"],
        ev["miller-liftoff"],
    ])
    t_cur = integrate_segment(surf_knots, np.full_like(surf_knots, MILLER_DILATION), t_cur)
    t_cur = integrate_segment(ev["miller-liftoff"] + u_r * mil["tau_asc"], d_r[::-1], t_cur)
    # Pin exact ROMILLY_WAIT_S total at redock
    t_cur = t_before_miller + float(ROMILLY_WAIT_S)
    append_pt(ev["redock"], t_cur, dil_park)

    # 4. Redock through Mann's planet to slingshot start: parking/system dilation
    mann_knots = np.array([
        ev["redock"],
        ev["choose-mann"],
        ev["mann-arrive"],
        ev["mann-wake"],
        ev["betrayal"],
        ev["kipp"],
        ev["explosion"],
        ev["spin-dock"],
        ev["escape"],
        ev["slingshot-start"],
    ])
    t_cur = integrate_segment(mann_knots, np.full_like(mann_knots, dil_park), t_cur)
    t_before_slingshot = t_cur

    # 5. Gargantua slingshot pass up to horizon crossing: costs SLINGSHOT_COST_S above parking
    slg_span = (ev["horizon"] - 0.5) - ev["slingshot-start"]
    taus_slg = ev["slingshot-start"] + slg["u"] * slg_span
    t_cur = integrate_segment(taus_slg, slg["dil_profile"], t_cur)
    t_end_slingshot = t_before_slingshot + float(SLINGSHOT_COST_S) + dil_park * slg["tau_pass"]
    append_pt(ev["horizon"] - 0.5, t_end_slingshot, float(slg["dil_profile"][-1]))

    # 6. Undefined window from horizon to rescue (Earth time null inside tesseract)
    undef_knots = [
        ev["horizon"],
        ev["tesseract"],
        ev["watch"],
        ev["tesseract-close"],
        ev["rescue"] - 0.5,
    ]
    for ut in undef_knots:
        append_pt(ut, None, 1.0)

    # 7. At rescue, Earth time resumes at (Earth time at end of slingshot pass + 1 year approx)
    t_rescue = t_end_slingshot + 1.0 * YEAR
    post_knots = np.array([
        ev["rescue"],
        ev["wake"],
        ev["murph"],
        ev["depart-edmunds"],
        end_tau,
    ])
    integrate_segment(post_knots, np.ones_like(post_knots), t_rescue)

    return dict(
        tau=tau_list,
        t=t_list,
        dil=dil_list,
        undefined=[dict(tau0=round(ev["horizon"], 1), tau1=round(ev["rescue"], 1))],
    )


# ---------------------------------------------------------------------------
# Paraphrased captions (~42 lines spanning the whole mission; no verbatim dialogue)
# ---------------------------------------------------------------------------
def build_captions(events: list[dict]) -> list[dict]:
    ev = {e["id"]: e["tau"] for e in events}
    raw = [
        (ev["launch"], "Narration", "Ranger 1 lifts off from the underground NASA facility atop a multi-stage chemical booster.", False),
        (ev["launch"] + 180, "Cooper", "Cooper monitors the gravity turn as the first stage clears the stratosphere.", True),
        (ev["orbit"], "TARS", "Orbital insertion confirmed: circular parking orbit at 400 kilometres altitude.", True),
        (ev["orbit"] + 1800, "Brand", "The twelve-module Endurance ring comes into view along the orbital velocity vector.", True),
        (ev["endurance-dock"], "CASE", "Docking latches engaged at the central ring hub; cabin pressure equalized.", True),
        (ev["depart-earth"], "Cooper", "Trans-Saturn injection burn complete; the Endurance leaves Earth's gravitational well.", True),
        (ev["hypersleep"], "Romilly", "The crew prepares the hibernation pods for the two-year heliocentric coast to Saturn.", True),
        (ev["hypersleep"] + 180 * DAY, "Narration", "Endurance crosses the orbit of Mars on a high-energy Lambert transfer arc.", True),
        (ev["saturn"] - 10 * DAY, "Murph", "From Earth, Professor Brand's team relays regular status messages across the two-year transit.", True),
        (ev["saturn"], "Narration", "After two years of proper and Earth time alike, the Endurance arrives in the Saturn system.", False),
        (ev["wormhole-enter"] - 1800, "Romilly", "Romilly explains that the wormhole is a three-dimensional sphere: a gravitational lens into another galaxy.", False),
        (ev["wormhole-enter"], "Cooper", "Cooper aligns the Endurance with the Ellis wormhole mouth and releases the controls for transit.", True),
        (ev["wormhole-enter"] + 300, "Brand", "Inside the bulk throat, warped starlight from the distant galaxy streams past the hull.", True),
        (ev["wormhole-exit"], "CASE", "Wormhole transit complete; the Endurance emerges into the gravitational domain of Gargantua.", True),
        (ev["parking"], "Romilly", "Endurance parks at roughly 99 gravitational radii where clocks tick within 1.5 percent of Earth's.", True),
        (ev["parking"] + 1200, "Brand", "Brand notes that on Miller's orbit deep in the gravity well, every hour costs seven years back on Earth.", False),
        (ev["miller-depart"], "Cooper", "Cooper, Brand, Doyle and CASE undock in Ranger 1 to descend toward Miller's water world.", True),
        (ev["miller-depart"] + 900, "CASE", "CASE flies a steep braking pass near Gargantua to shed orbital energy without burning fuel.", True),
        (ev["miller-landing"], "Brand", "Ranger 1 touches down in a shallow global ocean under extreme relativistic time dilation.", True),
        (ev["miller-landing"] + 600, "Doyle", "The wreckage of Miller's beacon shows the transmitter was torn apart only minutes earlier in local time.", True),
        (ev["wave1"], "Cooper", "What looked like distant mountains resolves into a 1.2-kilometre tidal wave racing toward the craft.", False),
        (ev["doyle"], "CASE", "Doyle is lost to the wave surge; water floods the Ranger's thrusters, forcing an hour-long purge.", False),
        (ev["doyle"] + 3600, "Brand", "While the engines drain on the ocean swell, more than two decades pass on Earth and aboard the Endurance.", True),
        (ev["miller-liftoff"], "Cooper", "With the main thrusters dry as the second tidal wave rises, Cooper lifts off from Miller's ocean.", True),
        (ev["redock"], "Romilly", "Back aboard the Endurance, Romilly tells them he has waited 23 years, 4 months, and 8 days.", False),
        (ev["redock"] + 1800, "Murph", "Decades of stored video messages arrive at once: Murph is now the age Cooper was when he left Earth.", False),
        (ev["choose-mann"], "Cooper", "With fuel left for only one world before returning, the crew chooses Mann's active beacon over Edmunds'.", True),
        (ev["mann-arrive"], "Narration", "After a two-month transfer along Mann's eccentric orbit, Ranger 1 descends through frozen clouds.", True),
        (ev["mann-wake"], "Mann", "Revived from hibernation, Dr. Mann claims his world has a habitable surface beneath the icy crust.", False),
        (ev["mann-wake"] + 7200, "Murph", "In a message from Earth, Murph reports that Professor Brand has died and confessed Plan A was never solved.", False),
        (ev["betrayal"], "Mann", "Out on the ice shelf, Mann attacks Cooper and reveals he faked his data solely to be rescued.", False),
        (ev["kipp"], "TARS", "KIPP's booby-trapped data core explodes at the compound, killing Romilly as Mann steals Ranger 1.", False),
        (ev["explosion"], "CASE", "Mann ignores the docking warnings; the unsealed airlock blows apart and sends the Endurance spinning at 68 RPM.", False),
        (ev["spin-dock"], "Cooper", "Cooper spins the lander along its roll axis to match the Endurance's 68 RPM rotation and latches onto the hub.", False),
        (ev["escape"], "TARS", "Retro-thrusters bring the spin under control while the main engines pull the ring out of Mann's atmosphere.", True),
        (ev["slingshot-start"], "Cooper", "To reach Edmunds' planet with crippled fuel tanks, Cooper dives the Endurance close to Gargantua's horizon.", True),
        (ev["periapsis"], "Cooper", "At the bottom of the relativistic slingshot pass, fifty-one years elapse on Earth in a matter of hours.", False),
        (ev["tars-detach"], "TARS", "TARS detaches Lander 1 into the black hole to collect quantum data and lighten the Endurance.", False),
        (ev["cooper-detach"], "Cooper", "Cooper detaches Ranger 2 so Brand and CASE have the mass ratio needed to escape toward Edmunds' world.", False),
        (ev["horizon"], "Narration", "Cooper crosses Gargantua's event horizon; outside coordinate time t ceases to apply to his trajectory.", True),
        (ev["tesseract"], "TARS", "Inside the five-dimensional tesseract, TARS establishes radio contact and relays the horizon quantum telemetry.", True),
        (ev["watch"], "Cooper", "Cooper encodes the quantum data in Morse code onto the second hand of the watch on Murph's bookshelf.", False),
        (ev["tesseract-close"], "Narration", "With the gravity data delivered across time, the tesseract folds shut and returns Cooper through the wormhole.", True),
        (ev["rescue"], "Narration", "Patrol craft near Saturn recover Cooper floating outside the wormhole mouth.", True),
        (ev["wake"], "Cooper", "Cooper wakes aboard the rotating O'Neill habitat Cooper Station, 124 years old by Earth's calendar.", False),
        (ev["murph"], "Murph", "Reunited with her father, an elderly Murph tells Cooper to go find Brand on Edmunds' new world.", False),
        (ev["depart-edmunds"], "Narration", "Cooper and a rebuilt TARS lift off in a ranger bound once more for the wormhole near Saturn.", True),
    ]
    return [
        dict(tau=round(float(tau), 1), who=who, text=text, approx=approx)
        for tau, who, text, approx in raw
    ]


# ---------------------------------------------------------------------------
# People & Meta
# ---------------------------------------------------------------------------
def build_meta(events: list[dict], clock: dict) -> dict:
    ev = {e["id"]: e["tau"] for e in events}
    wake_tau = ev["wake"]
    t_wake = float(clock["t"][-1])
    for tau_i, t_i in zip(clock["tau"], clock["t"]):
        if t_i is not None and abs(tau_i - wake_tau) < 1.0:
            t_wake = float(t_i)
            break

    tau_wake = float(wake_tau)
    cooper_age0_y = round(float(COOPER_FINAL_AGE_Y - t_wake / YEAR), 2)

    return dict(
        title="Interstellar Explained: Cooper's mission, live",
        subtitle="Cooper's mission, Endurance",
        cooper_age0_y=cooper_age0_y,
        cooper_age0_approx=True,
        cooper_final_age_y=COOPER_FINAL_AGE_Y,
        cooper_bio_age_at_wake_y=round(cooper_age0_y + tau_wake / YEAR, 2),
        murph_age0_y=MURPH_AGE_AT_LAUNCH_Y,
        tom_age0_y=TOM_AGE_AT_LAUNCH_Y,
        sources=[
            "Interstellar (2014), directed by Christopher Nolan, written by Jonathan Nolan and Christopher Nolan.",
            "Kip Thorne, The Science of Interstellar (W. W. Norton & Company, 2014).",
        ],
    )


def build_people(meta: dict) -> list[dict]:
    return [
        dict(id="murph", name="Murph", age0_y=MURPH_AGE_AT_LAUNCH_Y, clock="earth", approx=False),
        dict(id="tom", name="Tom", age0_y=TOM_AGE_AT_LAUNCH_Y, clock="earth", approx=False),
        dict(id="cooper", name="Cooper", age0_y=meta["cooper_age0_y"], clock="cooper", approx=True),
    ]


# ---------------------------------------------------------------------------
# Physics code panel excerpts (provisional: inspected from explained/common.py)
# ---------------------------------------------------------------------------
def py_excerpt(fn, max_lines: int = 32) -> dict:
    src, start = inspect.getsourcelines(fn)
    lines = [ln.rstrip("\n") for ln in src[:max_lines]]
    file_rel = str(Path(inspect.getsourcefile(fn)).resolve().relative_to(REPO))
    steps = [
        i for i, ln in enumerate(lines)
        if ln.strip() and not ln.lstrip().startswith(("#", '"""', "'''"))
    ]
    return dict(
        module=fn.__module__,
        func=fn.__name__,
        file=file_rel,
        line0=start,
        lines=lines,
        steps=steps,
    )


def build_code(events: list[dict]) -> list[dict]:
    ev = {e["id"]: e["tau"] for e in events}
    end_tau = ev["depart-edmunds"] + 3600.0

    raw_steps = [
        (
            0.0,
            ev["wormhole-exit"],
            common.fmt_duration,
            "Proper time τ and Earth coordinate time t",
            '<div class="eq-main">t(τ) = ∫₀^τ (dt / dτ\') dτ\' &nbsp; (dt / dτ ≈ 1.0000 in the Solar System)</div>'
            '<div class="eq-notes">Far from relativistic gravity wells and at interplanetary speeds '
            '(<code>v ≪ c</code>), special and general relativistic time dilation differ from unity by less '
            'than <code>10⁻⁸</code>, so Cooper\'s shipboard clock <code>τ</code> and Earth\'s clock <code>t</code> march together.</div>',
            "Before entering the Gargantua system, the Ranger and Endurance travel at non-relativistic orbital speeds "
            "in weak gravitational fields, so Cooper's proper time tau and Earth's coordinate time t stay synchronized.",
        ),
        (
            ev["wormhole-exit"],
            ev["miller-depart"],
            common.endurance_parking_radius,
            "Endurance parking orbit outside Gargantua",
            '<div class="eq-main">r_park ≈ 99.2 r_g &nbsp; ⇒ &nbsp; dt / dτ = 23 y 4 mo 8 d / 23 y ≈ 1.0154</div>'
            '<div class="eq-notes">At <code>r ≈ 99.2 GM/c²</code> outside a near-extremal Kerr black hole, '
            'gravitational redshift and orbital motion slow Romilly\'s clock by only <code>1.54%</code> relative to Earth.</div>',
            "The Endurance parks far outside Gargantua's inner potential well (~99.2 r_g). We solve for the circular orbit "
            "radius where dt/dtau matches the ratio between Earth's 23 y 4 mo 8 d wait and Romilly's ~23-year aging.",
        ),
        (
            ev["miller-depart"],
            ev["redock"],
            common.circular_dilation,
            "Kerr equatorial time dilation on Miller's planet",
            '<div class="eq-main">dt / dτ = u^t = (r³ᐟ² + a) / [ r³ᐟ⁴ √(r³ᐟ² − 3r¹ᐟ² + 2a) ] ≈ 61,362</div>'
            '<div class="eq-notes">With spin parameter <code>a/M = 1 − 1.3×10⁻¹⁴</code>, a stable prograde circular orbit '
            'exists at <code>r ≈ 1.0000376 r_g</code> where <code>1 hour</code> of proper time equals <code>7 years</code> on Earth.</div>',
            "Because Gargantua spins at nearly the Kerr limit (a = 1 - 1.3e-14), the innermost stable circular orbit "
            "moves right down to the horizon, allowing Miller's planet to orbit stably where dt/dtau = 61,362.",
        ),
        (
            ev["redock"],
            ev["slingshot-start"],
            common.solve_circular_radius_for_dilation,
            "Orbital radius inversion in the Kerr metric",
            '<div class="eq-main">f(r) = u^t(r; a) − (dt / dτ)_target = 0 &nbsp; for &nbsp; r ∈ (r_ISCO, ∞)</div>'
            '<div class="eq-notes">Because <code>dt/dτ</code> decreases monotonically with radius outside the ISCO, '
            'bisection in double precision pins down any target dilation factor across six orders of magnitude.</div>',
            "Outside the prograde ISCO, time dilation falls monotonically with radius r. Bisection on circular_dilation(r, delta) "
            "maps any target clock ratio directly to its prograde equatorial orbital radius in units of r_g = GM/c^2.",
        ),
        (
            ev["slingshot-start"],
            end_tau,
            common.r_isco_prograde,
            "Prograde ISCO & Gargantua slingshot dive",
            '<div class="eq-main">r_ISCO = 3 + Z₂ − √[ (3 − Z₁)(3 + Z₁ + 2Z₂) ], &nbsp; a = 1 − δ</div>'
            '<div class="eq-notes">From Bardeen, Press &amp; Teukolsky (1972): keeping <code>1 − a² = δ(2 − δ)</code> '
            'avoids catastrophic floating-point cancellation near <code>δ = 1.3×10⁻¹⁴</code>.</div>',
            "During the powered slingshot around Gargantua, the Endurance skims just above the prograde ISCO where intense "
            "frame-dragging and gravitational redshift cost 51 Earth years before Cooper plunges across the outer horizon.",
        ),
    ]

    out = []
    for t0, t1, fn, title, eq_html, explain in raw_steps:
        ex = py_excerpt(fn)
        out.append(
            dict(
                tau_start=round(float(t0), 1),
                tau_end=round(float(t1), 1),
                module=ex["module"],
                func=ex["func"],
                file=ex["file"],
                line0=ex["line0"],
                lines=ex["lines"],
                steps=ex["steps"],
                title=title,
                equation_html=eq_html,
                explain=explain,
            )
        )
    return out


# ---------------------------------------------------------------------------
# Provisional tracks (one function per scene, ready to swap for ix_NN_* outputs)
# ---------------------------------------------------------------------------
def track_launch(ev: dict) -> dict:
    r_e = R_EARTH / 1000.0
    r_leo = r_e + 400.0
    taus = np.linspace(0.0, ev["depart-earth"], 160)
    u_climb = np.clip(taus / ev["orbit"], 0.0, 1.0)
    alt = 400.0 * (1.0 - (1.0 - u_climb) ** 2)
    r = r_e + alt
    theta = -0.4 * math.pi + (taus / ev["depart-earth"]) * 2.2 * math.pi
    x = r * np.cos(theta)
    y = r * np.sin(theta)
    spd = np.where(taus < ev["orbit"], 7670.0 * u_climb, 7670.0)
    acc = np.where(taus < ev["orbit"], 1.2 + 2.6 * u_climb, 0.0)
    return dict(
        frame="Earth-centred inertial, km (provisional)",
        r_earth_km=round(r_e, 1),
        tau=r1(taus, 1),
        x=r1(x, 1),
        y=r1(y, 1),
        telemetry=[
            tele("speed", "Orbital speed", "m/s", taus, spd, 0),
            tele("alt", "Altitude", "km", taus, alt, 1),
            tele("accel_g", "Thrust acceleration", "g", taus, acc, 2),
        ],
        note="Ranger 1 gravity-turn launch to a 400 km low Earth orbit and rendezvous with the Endurance ring (approx).",
    )


def track_solar(ev: dict) -> dict:
    taus = np.linspace(ev["depart-earth"], ev["wormhole-enter"], 160)
    u = (taus - ev["depart-earth"]) / max(1.0, ev["wormhole-enter"] - ev["depart-earth"])
    r_au = 1.0 + 8.5826 * (u ** 0.85)
    theta = u * 0.72 * math.pi
    x = r_au * np.cos(theta)
    y = r_au * np.sin(theta)
    spd_kms = 38.0 - 24.0 * u
    return dict(
        frame="Heliocentric ecliptic plane, AU (provisional)",
        tau=r1(taus, 1),
        x=r1(x, 3),
        y=r1(y, 3),
        telemetry=[
            tele("r_au", "Sun distance", "AU", taus, r_au, 2),
            tele("speed_kms", "Heliocentric speed", "km/s", taus, spd_kms, 1),
        ],
        note="Two-year heliocentric transfer from Earth (1.0 AU) to Saturn (9.58 AU).",
    )


def track_wormhole(ev: dict) -> dict:
    taus = np.linspace(ev["wormhole-enter"], ev["wormhole-exit"], 100)
    u = (taus - ev["wormhole-enter"]) / max(1.0, ev["wormhole-exit"] - ev["wormhole-enter"])
    l_km = -4.5 + 9.0 * u
    r_km = np.sqrt(1.0 + l_km**2)
    y = 0.65 * np.sin(np.pi * u)
    return dict(
        frame="Ellis wormhole embedding coordinates, km (provisional)",
        tau=r1(taus, 1),
        x=r1(l_km, 3),
        y=r1(y, 3),
        telemetry=[
            tele("l_km", "Proper throat coordinate l", "km", taus, l_km, 2),
            tele("r_km", "Circumferential radius r(l)", "km", taus, r_km, 2),
        ],
        note="Transit through the Ellis wormhole throat r(l) = sqrt(rho^2 + l^2) with rho = 1 km (approx).",
    )


def track_gargantua(ev: dict) -> dict:
    r_park = endurance_parking_radius(GARGANTUA_DELTA)
    dil_park = float(circular_dilation(r_park, GARGANTUA_DELTA))
    taus = np.linspace(ev["wormhole-exit"], ev["mann-arrive"], 180)
    u = (taus - ev["wormhole-exit"]) / max(1.0, ev["mann-arrive"] - ev["wormhole-exit"])
    theta = u * 3.2 * math.pi
    x = r_park * np.cos(theta)
    y = r_park * np.sin(theta)
    r_arr = np.full_like(taus, r_park)
    d_arr = np.full_like(taus, dil_park)
    return dict(
        frame="Gargantua equatorial plane, r_g = GM/c² (provisional)",
        r_park_rg=round(r_park, 2),
        tau=r1(taus, 1),
        x=r1(x, 2),
        y=r1(y, 2),
        telemetry=[
            tele("r_rg", "Orbital radius", "r_g", taus, r_arr, 1),
            tele("dil", "Time dilation dt/dτ", "×", taus, d_arr, 4),
        ],
        note="Endurance parking orbit at ~99.2 r_g outside Gargantua (dt/dtau ≈ 1.0154).",
    )


def track_miller(ev: dict) -> dict:
    mil = _miller_excursion_params()
    taus = np.linspace(ev["miller-depart"], ev["redock"], 160)
    u = (taus - ev["miller-depart"]) / max(1.0, ev["redock"] - ev["miller-depart"])
    # Visual trajectory between parking ring (r=99.2) and Miller's orbit (visual r=28)
    r_vis = np.where(
        taus < ev["miller-landing"],
        99.2 - (99.2 - 28.0) * ((taus - ev["miller-depart"]) / mil["tau_desc"]),
        np.where(
            taus > ev["miller-liftoff"],
            28.0 + (99.2 - 28.0) * ((taus - ev["miller-liftoff"]) / mil["tau_asc"]),
            28.0,
        ),
    )
    theta = 0.45 + u * 2.4 * math.pi
    x = r_vis * np.cos(theta)
    y = r_vis * np.sin(theta)
    dils = np.where(
        (taus >= ev["miller-landing"]) & (taus <= ev["miller-liftoff"]),
        MILLER_DILATION,
        mil["dil_park"] + 0.5 * MILLER_DILATION * np.sin(np.pi * u) ** 2,
    )
    t_earth_y = np.cumsum(np.r_[0.0, 0.5 * (dils[1:] + dils[:-1]) * np.diff(taus)]) / YEAR
    return dict(
        frame="Miller excursion trajectory, visual r_g (provisional)",
        r_miller_rg=round(solve_circular_radius_for_dilation(MILLER_DILATION, GARGANTUA_DELTA), 7),
        tau=r1(taus, 1),
        x=r1(x, 2),
        y=r1(y, 2),
        telemetry=[
            tele("dil", "Time dilation dt/dτ", "×", taus, dils, 0),
            tele("t_earth_y", "Earth time elapsed on excursion", "y", taus, t_earth_y, 2),
        ],
        note="Excursion to Miller's water world (r = 1.0000376 r_g, dt/dtau = 61,362): 23 y 4 mo 8 d pass on Earth.",
    )


def track_mann(ev: dict) -> dict:
    taus = np.linspace(ev["mann-arrive"], ev["slingshot-start"], 160)
    u = (taus - ev["mann-arrive"]) / max(1.0, ev["slingshot-start"] - ev["mann-arrive"])
    theta = -0.3 * math.pi + u * 1.8 * math.pi
    r = 48.0 - 20.0 * np.sin(np.pi * u)
    x = r * np.cos(theta)
    y = r * np.sin(theta)
    in_spin = (taus >= ev["explosion"]) & (taus <= ev["escape"])
    rpm = np.where(in_spin, ENDURANCE_SPIN_RPM, 0.0)
    err = np.where(in_spin, 45.0 * np.exp(-np.maximum(0.0, taus - ev["explosion"]) / 300.0), 0.0)
    return dict(
        frame="Mann's planet local orbital frame, km (provisional)",
        tau=r1(taus, 1),
        x=r1(x, 2),
        y=r1(y, 2),
        telemetry=[
            tele("ranger_rpm", "Ranger spin rate", "RPM", taus, rpm, 1),
            tele("error_deg", "Docking alignment error", "°", taus, err, 1),
        ],
        note="Mann's ice world orbital operations and Cooper's 68 RPM spin docking after the airlock explosion.",
    )


def track_slingshot(ev: dict) -> dict:
    slg = _slingshot_params()
    taus = ev["slingshot-start"] + slg["u"] * slg["tau_pass"]
    u = slg["u"]
    r_vis = 48.0 - 30.0 * np.sin(np.pi * u)
    theta = -0.85 * math.pi + u * 1.7 * math.pi
    x = r_vis * np.cos(theta)
    y = r_vis * np.sin(theta)
    r_phys = 99.2 - (99.2 - 1.000038) * (np.sin(np.pi * u) ** 0.25)
    return dict(
        frame="Gargantua equatorial slingshot pass, r_g (provisional)",
        tau=r1(taus, 1),
        x=r1(x, 2),
        y=r1(y, 2),
        telemetry=[
            tele("r_rg", "Kerr radial coordinate", "r_g", taus, r_phys, 4),
            tele("dil", "Time dilation dt/dτ", "×", taus, slg["dil_profile"], 0),
        ],
        note="Powered Oberth slingshot dive near Gargantua's ISCO (51 Earth years) and Cooper's plunge to the horizon.",
    )


def track_tesseract(ev: dict) -> dict:
    taus = np.linspace(ev["horizon"], ev["rescue"], 120)
    u = (taus - ev["horizon"]) / max(1.0, ev["rescue"] - ev["horizon"])
    x = 1.6 * np.cos(2.0 * np.pi * u)
    y = 1.2 * np.sin(4.0 * np.pi * u)
    sig = ((np.sin(28.0 * np.pi * u) > 0.0) & (taus >= ev["tesseract"]) & (taus <= ev["tesseract-close"])).astype(float)
    return dict(
        frame="4-D hypercube projection onto 2-D scope (Earth time undefined)",
        tau=r1(taus, 1),
        x=r1(x, 3),
        y=r1(y, 3),
        telemetry=[
            tele("signal", "Watch second-hand Morse pulse", "", taus, sig, 0),
        ],
        note="Inside the five-dimensional bulk tesseract: Cooper transmits TARS's quantum data to Murph's watch in Morse code.",
    )


def track_station(ev: dict) -> dict:
    end_tau = ev["depart-edmunds"] + 3600.0
    taus = np.linspace(ev["rescue"], end_tau, 120)
    u = (taus - ev["rescue"]) / max(1.0, end_tau - ev["rescue"])
    theta = -0.3 * math.pi + u * 1.2 * math.pi
    x = -6.5 + 14.0 * np.cos(theta)
    y = 2.5 + 14.0 * np.sin(theta)
    g_cent = np.full_like(taus, 1.0)
    return dict(
        frame="Saturn orbit & Cooper Station O'Neill habitat (provisional)",
        tau=r1(taus, 1),
        x=r1(x, 2),
        y=r1(y, 2),
        telemetry=[
            tele("g_cent", "Centripetal habitat gravity", "g", taus, g_cent, 2),
        ],
        note="Cooper wakes aboard Cooper Station orbiting Saturn at age 124 by Earth's calendar, reunites with Murph, and departs for Edmunds' planet.",
    )


def build_tracks(events: list[dict]) -> dict:
    ev = {e["id"]: e["tau"] for e in events}
    return dict(
        launch=track_launch(ev),
        solar=track_solar(ev),
        wormhole=track_wormhole(ev),
        gargantua=track_gargantua(ev),
        miller=track_miller(ev),
        mann=track_mann(ev),
        slingshot=track_slingshot(ev),
        tesseract=track_tesseract(ev),
        station=track_station(ev),
    )


def build_data() -> dict:
    events = build_events()
    phases, timemap = build_phases(events)
    clock = build_clock(events)
    meta = build_meta(events, clock)
    people = build_people(meta)
    captions = build_captions(events)
    code = build_code(events)
    tracks = build_tracks(events)
    return dict(
        meta=meta,
        timemap=timemap,
        clock=clock,
        phases=phases,
        events=events,
        captions=captions,
        people=people,
        code=code,
        tracks=tracks,
    )


# ---------------------------------------------------------------------------
# Schema & invariant validation
# ---------------------------------------------------------------------------
def validate(d: dict) -> None:
    tm = d["timemap"]
    assert len(tm) >= 2, "timemap must have at least 2 knots"
    assert all(b[0] > a[0] and b[1] > a[1] for a, b in zip(tm, tm[1:])), "timemap not strictly increasing in both tau and play_s"
    tau_end = tm[-1][0]

    # Events sorted and inside range
    ev_taus = [e["tau"] for e in d["events"]]
    assert ev_taus == sorted(ev_taus), "events out of order"
    assert ev_taus[0] >= 0.0 and ev_taus[-1] <= tau_end, "events outside [0, tau_end]"
    for e in d["events"]:
        for req_k in ("id", "tau", "label", "short", "note", "approx"):
            assert req_k in e, f"event missing {req_k}: {e}"

    # Phases contiguous and covering [0, tau_end]
    ph = d["phases"]
    assert ph[0]["tau_start"] == 0.0 and abs(ph[-1]["tau_end"] - tau_end) < 1e-6, "phases do not span [0, tau_end]"
    for a, b in zip(ph, ph[1:]):
        assert a["tau_end"] == b["tau_start"] and a["tau_start"] < a["tau_end"], (a["id"], b["id"])

    # Clock arrays aligned and monotonic
    clk = d["clock"]
    n_clk = len(clk["tau"])
    assert n_clk > 2 and len(clk["t"]) == n_clk and len(clk["dil"]) == n_clk, "clock arrays misaligned"
    assert all(b > a for a, b in zip(clk["tau"], clk["tau"][1:])), "clock.tau not strictly increasing"
    undef = clk["undefined"]
    assert len(undef) >= 1
    for tau_i, t_i in zip(clk["tau"], clk["t"]):
        in_u = any(w["tau0"] <= tau_i < w["tau1"] for w in undef)
        if in_u:
            assert t_i is None, f"clock.t must be null inside undefined window at tau={tau_i}"
        else:
            assert t_i is not None and math.isfinite(t_i), f"clock.t must be finite outside undefined window at tau={tau_i}"

    # Captions sorted and speakers valid
    allowed_who = {"Narration", "Cooper", "Brand", "TARS", "Romilly", "Doyle", "Mann", "Murph", "CASE"}
    cap_taus = [c["tau"] for c in d["captions"]]
    assert cap_taus == sorted(cap_taus) and cap_taus[0] >= 0.0 and cap_taus[-1] <= tau_end, "captions out of order or range"
    for c in d["captions"]:
        assert c["who"] in allowed_who, f"invalid caption speaker {c['who']}"

    # Tracks present for all 9 scenes
    expected_scenes = {"launch", "solar", "wormhole", "gargantua", "miller", "mann", "slingshot", "tesseract", "station"}
    assert set(d["tracks"].keys()) == expected_scenes, f"tracks keys mismatch: {set(d['tracks'].keys())}"
    for sname, tr in d["tracks"].items():
        if "tau" in tr:
            nt = len(tr["tau"])
            for k in ("x", "y"):
                if k in tr:
                    assert len(tr[k]) == nt, (sname, k)
            assert all(b >= a for a, b in zip(tr["tau"], tr["tau"][1:])), f"{sname} tau not monotonic"

    # Code steps
    assert len(d["code"]) >= 1
    for c in d["code"]:
        for req_k in ("tau_start", "tau_end", "module", "func", "file", "line0", "lines", "steps", "title", "equation_html", "explain"):
            assert req_k in c, f"code entry missing {req_k}"


# ---------------------------------------------------------------------------
# Template assembly & font bundling
# ---------------------------------------------------------------------------
def assemble_template() -> str:
    src = LIVE / "src"
    css_files = sorted((src / "css").glob("*.css"), key=lambda p: p.name)
    js_files = sorted(
        list((src / "js").glob("*.js")) + list((src / "js" / "scenes").glob("*.js")),
        key=lambda p: p.name,
    )
    css = "".join(p.read_text(encoding="utf-8") for p in css_files)
    js = "".join(p.read_text(encoding="utf-8") for p in js_files)
    return (
        (src / "page.html")
        .read_text(encoding="utf-8")
        .replace("/*__CSS__*/\n", css)
        .replace("/*__JS__*/\n", js)
    )


FONTS_DIR = LIVE / "fonts"

EXPECTED_FONTS = [
    ("barlow-condensed-500.woff2", "Barlow Condensed", 500),
    ("barlow-condensed-600.woff2", "Barlow Condensed", 600),
    ("barlow-condensed-700.woff2", "Barlow Condensed", 700),
    ("ibm-plex-mono-400.woff2", "IBM Plex Mono", 400),
    ("ibm-plex-mono-500.woff2", "IBM Plex Mono", 500),
    ("ibm-plex-mono-600.woff2", "IBM Plex Mono", 600),
    ("ibm-plex-sans-400-600.woff2", "IBM Plex Sans", "400 600"),
]

UNICODE_RANGE = (
    "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, "
    "U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, "
    "U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD"
)


def bundle_fonts(template: str) -> str:
    placeholder = "/*__FONTS__*/"
    if placeholder not in template:
        raise ValueError(f"Missing font placeholder {placeholder!r} in template")

    missing = [name for name, _, _ in EXPECTED_FONTS if not (FONTS_DIR / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing required font files: {missing}")

    rules = []
    font_files = sorted(FONTS_DIR.glob("*.woff2"))
    if len(font_files) != len(EXPECTED_FONTS):
        raise FileNotFoundError(f"Expected {len(EXPECTED_FONTS)} font files, found {len(font_files)} in {FONTS_DIR}")

    for name, family, weight in EXPECTED_FONTS:
        font_path = FONTS_DIR / name
        b64_data = base64.b64encode(font_path.read_bytes()).decode("ascii")
        rule = (
            "@font-face {\n"
            f'  font-family: "{family}";\n'
            "  font-style: normal;\n"
            f"  font-weight: {weight};\n"
            "  font-display: swap;\n"
            f'  src: url(data:font/woff2;base64,{b64_data}) format("woff2");\n'
            f"  unicode-range: {UNICODE_RANGE};\n"
            "}"
        )
        rules.append(rule)

    return template.replace(placeholder, "\n".join(rules))


SITE_URL = "https://martha889.github.io/interstellar-explained/"
PAGE_TITLE = "Interstellar Explained: Cooper's mission, live"
PAGE_DESC = (
    "Replay Cooper's mission in Interstellar from launch to Cooper Station: "
    "proper time vs Earth time, Kerr black-hole time dilation, trajectories, and the Python physics."
)
PAGE_IMAGE = f"{SITE_URL}screenshot.png"
PAGE_IMAGE_ALT = "Interstellar Explained: Cooper's proper-time and Earth-time clocks, trajectory scope, and Kerr physics"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fragment", metavar="PATH", help="also write the page without the html/head/body wrapper")
    ap.add_argument("--json", metavar="PATH", help="also write the data as JSON")
    args = ap.parse_args(argv)

    data = build_data()
    validate(data)
    blob = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    frag = bundle_fonts(assemble_template()).replace("__MISSION_DATA__", blob)
    json_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": PAGE_TITLE,
        "url": SITE_URL,
        "description": PAGE_DESC,
        "applicationCategory": "EducationalApplication",
        "operatingSystem": "Any (web browser)",
        "isAccessibleForFree": True,
        "license": "https://opensource.org/licenses/MIT",
        "author": {
            "@type": "Person",
            "name": "Sarthak Choudhary",
        },
        "about": [
            "Interstellar (2014)",
            "General relativity",
            "Kerr black hole time dilation",
        ],
    }
    ld_json = json.dumps(json_ld, indent=2).replace("</", "<\\/")
    head_meta = (
        f"<title>{html.escape(PAGE_TITLE)}</title>\n"
        f'<meta name="description" content="{html.escape(PAGE_DESC, quote=True)}">\n'
        f'<link rel="canonical" href="{html.escape(SITE_URL, quote=True)}">\n'
        f'<meta property="og:type" content="website">\n'
        f'<meta property="og:site_name" content="Interstellar Explained">\n'
        f'<meta property="og:title" content="{html.escape(PAGE_TITLE, quote=True)}">\n'
        f'<meta property="og:description" content="{html.escape(PAGE_DESC, quote=True)}">\n'
        f'<meta property="og:url" content="{html.escape(SITE_URL, quote=True)}">\n'
        f'<meta property="og:image" content="{html.escape(PAGE_IMAGE, quote=True)}">\n'
        f'<meta property="og:image:alt" content="{html.escape(PAGE_IMAGE_ALT, quote=True)}">\n'
        f'<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:title" content="{html.escape(PAGE_TITLE, quote=True)}">\n'
        f'<meta name="twitter:description" content="{html.escape(PAGE_DESC, quote=True)}">\n'
        f'<meta name="twitter:image" content="{html.escape(PAGE_IMAGE, quote=True)}">\n'
        f'<meta name="theme-color" content="#0d121b">\n'
        f'<script type="application/ld+json">\n{ld_json}\n</script>\n'
    )
    full = (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        + head_meta
        + "<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}"
        "body{margin:0;font:14px system-ui,-apple-system,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>\n"
        "</head>\n<body>\n" + frag + "\n</body>\n</html>\n"
    )
    out = LIVE / "interstellar_live.html"
    out.write_text(full, encoding="utf-8")
    if args.fragment:
        Path(args.fragment).write_text(frag, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(
        f"wrote {out.relative_to(REPO)} ({out.stat().st_size / 1e6:.2f} MB): "
        f"{len(data['events'])} events, {len(data['captions'])} captions, "
        f"{len(data['code'])} physics steps, playback {data['timemap'][-1][1]:.0f} s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

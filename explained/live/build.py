"""Build the Interstellar Explained live mission viewer.

Assembles explained/live/src/ (HTML, CSS, JS, bundled WOFF2 fonts) and embeds
the mission data object D into explained/live/interstellar_live.html.

    .venv/bin/python explained/live/build.py                     # -> explained/live/interstellar_live.html
    .venv/bin/python explained/live/build.py --fragment OUT.html # page without <html>/<head>/<body>
    .venv/bin/python explained/live/build.py --json OUT.json     # also dump the data

Each data section lives in its own function (build_events, build_phases,
build_clock, build_captions, build_people, build_code, build_tracks, and
track_<scene>()) wired directly to the physics modules in explained/ix_00..09.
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
    A_EARTH,
    A_MARS,
    A_SATURN,
    AU,
    COOPER_FINAL_AGE_Y,
    DAY,
    ENDURANCE_SPIN_RPM,
    GARGANTUA_DELTA,
    HOUR,
    MANN_ORBIT_RG,
    MILLER_DILATION,
    MU_SUN,
    MURPH_AGE_AT_LAUNCH_Y,
    R_EARTH,
    ROMILLY_WAIT_S,
    SATURN_TRIP_S,
    SLINGSHOT_COST_S,
    TOM_AGE_AT_LAUNCH_Y,
    YEAR,
    circular_dilation,
    endurance_parking_radius,
    fmt_duration,
    r_isco_prograde,
    solve_circular_radius_for_dilation,
)
import ix_00_relativity as ix_00  # noqa: E402
import ix_01_launch as ix_01  # noqa: E402
import ix_02_saturn_transfer as ix_02  # noqa: E402
import ix_03_wormhole as ix_03  # noqa: E402
import ix_04_gargantua as ix_04  # noqa: E402
import ix_05_miller as ix_05  # noqa: E402
import ix_06_mann as ix_06  # noqa: E402
import ix_07_slingshot as ix_07  # noqa: E402
import ix_08_tesseract as ix_08  # noqa: E402
import ix_09_cooper_station as ix_09  # noqa: E402


def r1(arr, nd: int = 2) -> list[float]:
    return [round(float(v), nd) for v in arr]


def retime(t_sim, sim_knots, real_knots) -> np.ndarray:
    """Piecewise-linear map from simulation time to mission proper time tau."""
    return np.interp(t_sim, sim_knots, real_knots)


def tele(key: str, label: str, unit: str, tau_s, v, nd: int = 2, tau_nd: int = 1) -> dict:
    """One HUD strip-chart series: own tau array (Cooper s) and values; drops non-increasing times."""
    t_arr = np.asarray(tau_s, float)
    v_arr = np.asarray(v, float)
    t_round = np.round(t_arr, tau_nd)
    keep = np.ones(len(t_round), bool)
    keep[1:] = np.diff(t_round) > 0.0
    return dict(
        key=key,
        label=label,
        unit=unit,
        tau=r1(t_round[keep], tau_nd),
        v=r1(v_arr[keep], nd),
    )


def _sample_clock_t(clock: dict, tau_query: float) -> float:
    """Linearly interpolate defined Earth coordinate time t(tau) from built clock."""
    taus = clock["tau"]
    ts = clock["t"]
    best_idx = 0
    for i, tau_i in enumerate(taus):
        if tau_i <= tau_query + 1e-6 and ts[i] is not None:
            best_idx = i
    if abs(taus[best_idx] - tau_query) < 1e-3 and ts[best_idx] is not None:
        return float(ts[best_idx])
    nxt = min(best_idx + 1, len(taus) - 1)
    if ts[nxt] is None or taus[nxt] == taus[best_idx]:
        return float(ts[best_idx])
    f = (tau_query - taus[best_idx]) / (taus[nxt] - taus[best_idx])
    return float(ts[best_idx] + f * (ts[nxt] - ts[best_idx]))


# ---------------------------------------------------------------------------
# Timeline events (Cooper proper time tau, seconds since launch)
# ---------------------------------------------------------------------------
def build_events() -> list[dict]:
    mil = ix_05.excursion_profile()
    slg = ix_07.slingshot_pass()
    plg = ix_07.cooper_plunge()

    m_mil = mil["marks"]
    m_slg = slg["marks"]

    t_launch = 0.0
    t_orbit = 9.0 * 60.0
    t_dock = 3.0 * HOUR
    t_depart_earth = 6.0 * HOUR
    t_hypersleep = 1.0 * DAY
    t_saturn = float(SATURN_TRIP_S)
    t_wh_enter = t_saturn + 3.0 * DAY
    t_wh_exit = t_wh_enter + 10.0 * 60.0
    t_parking = t_wh_exit + 2.0 * DAY

    # Miller excursion marks from ix_05.excursion_profile()
    t_mil_depart = t_parking + 1.0 * HOUR
    t_mil_arrive = t_mil_depart + float(m_mil["arrive"])
    t_mil_landing = t_mil_depart + float(m_mil["landing"])
    t_mil_leave = t_mil_depart + float(m_mil["leave"])
    t_wave1 = t_mil_depart + float(m_mil["wave1"])
    t_doyle = t_mil_depart + float(m_mil["doyle"])
    t_mil_liftoff = t_mil_depart + float(m_mil["liftoff"])
    t_redock = t_mil_depart + float(m_mil["redock"])

    # Return to Romilly & transit to Mann's planet
    t_choose_mann = t_redock + 2.0 * HOUR
    t_mann_arrive = t_choose_mann + 60.0 * DAY
    t_mann_wake = t_mann_arrive + 3.0 * HOUR
    t_betrayal = t_mann_wake + 1.0 * DAY
    t_kipp = t_betrayal + 1.0 * HOUR
    t_explosion = t_kipp + 2.0 * HOUR
    t_spin_dock = t_explosion + 10.0 * 60.0
    t_escape = t_spin_dock + 20.0 * 60.0

    # Gargantua slingshot & horizon plunge marks from ix_07.slingshot_pass() & cooper_plunge()
    t_slingshot_start = t_escape + 1.0 * DAY
    t_periapsis = t_slingshot_start + float(m_slg["periapsis"])
    t_tars_detach = t_slingshot_start + float(m_slg["tars_detach"])
    t_cooper_detach = t_slingshot_start + float(m_slg["cooper_detach"])
    t_brand_climb = t_slingshot_start + float(m_slg["skim_end"])
    t_horizon = t_cooper_detach + float(plg["tau"][-1])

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
         "The Ranger launches on a multi-stage booster from the hidden NASA base toward low Earth orbit.", False),
        ("orbit", t_orbit, "Earth parking orbit insertion", "Orbit",
         "Booster cutoff places the Ranger in a ~400 km circular low Earth parking orbit.", True),
        ("endurance-dock", t_dock, "Ranger docks with the Endurance", "Dock",
         "The Ranger completes its rendezvous and docks with the Endurance.", True),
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
         "Cooper, Brand and Doyle take the Ranger down; Romilly stays aboard. A slingshot around a smaller black hole (0.08 c) drops it into a free fall toward Gargantua (approx).", True),
        ("miller-arrive", t_mil_arrive, "A second slingshot puts the Ranger on Miller's orbit", "Onto Miller's orbit",
         "After 6.5 days of free fall (2 years on Earth), a slingshot sheds 0.31 c, 42% of the Ranger's energy, to match Miller's orbit (Thorne's suggestion; approx).", True),
        ("miller-landing", t_mil_landing, "Landing on Miller's water world", "Miller landing",
         "The Ranger touches down in knee-deep water where dt/dtau ≈ 61,362 (one hour equals seven Earth years).", True),
        ("wave1", t_wave1, "First 1.2 km tidal wave strikes", "Tidal wave",
         "A wave over a kilometre high, raised by Gargantua's tides, lifts the Ranger and floods its engines.", True),
        ("doyle", t_doyle, "Doyle lost to the wave", "Doyle lost",
         "Doyle is lost to the wave; Cooper and Brand must wait for the engines to drain.", True),
        ("miller-liftoff", t_mil_liftoff, "Liftoff from Miller's planet", "Miller liftoff",
         "With the engines drained and the next wave coming, the Ranger lifts off.", True),
        ("miller-leave", t_mil_leave, "A slingshot sends the Ranger back up", "Climb out",
         "Back in Miller's orbit, the reverse slingshot starts the 6.5-day climb to the Endurance (approx).", True),
        ("redock", t_redock, "Return to Endurance: Romilly 23 years older", "Redock",
         "Back at the Endurance (~99.2 r_g): 23 years, 4 months, 8 days have passed on Earth, and Romilly has aged about 23 years.", False),
        ("choose-mann", t_choose_mann, "Fuel for one more planet: Mann's", "Choose Mann",
         "Fuel is short: there is enough for one more planet. The crew chooses Mann's over Edmunds'.", True),
        ("mann-arrive", t_mann_arrive, "Arrive at Mann's ice planet", "Mann arrive",
         "The Endurance reaches Mann's planet (orbit illustrative) and the Ranger lands among its frozen clouds.", True),
        ("mann-wake", t_mann_wake, "Dr. Mann revived from hypersleep", "Mann revived",
         "The crew wakes Dr. Mann from hypersleep; he says his planet can support life.", True),
        ("betrayal", t_betrayal, "Mann's attack on Cooper; Mann's data is fake", "Betrayal",
         "Mann cracks Cooper's helmet visor on the ice plains and admits he falsified the habitability telemetry.", True),
        ("kipp", t_kipp, "Romilly killed at KIPP", "KIPP blast",
         "Mann's booby-trapped archive in the dismantled robot KIPP detonates, killing Romilly.", True),
        ("mann-dock", t_explosion - 300.0, "Mann docks without a secure seal", "Mann docks",
         "Mann's craft latches on at the hub, but the docking lock does not seal. Cooper warns him not to open the hatch; he opens it anyway.", True),
        ("explosion", t_explosion, "Mann's docking attempt blows out the Endurance's airlock", "Airlock blast",
         "Mann overrides the imperfect docking interlock; explosive decompression rips the module apart and sets the Endurance spinning at 68 RPM.", True),
        ("spin-dock", t_spin_dock, "Cooper matches the 68 RPM spin and docks", "Spin dock",
         "Cooper uses the Ranger's thrusters to match the Endurance's 68 RPM roll rate and engages the central docking latches.", False),
        ("escape", t_escape, "Pulling the Endurance out of Mann's decaying orbit", "Orbit escape",
         "Docked at the hub, the crew uses the engines to pull the damaged Endurance away from Mann's planet.", True),
        ("slingshot-start", t_slingshot_start, "Fall toward Gargantua for the slingshot", "Slingshot start",
         "Short of fuel, the Endurance drops out of its orbit at Mann's distance into a free fall toward Gargantua (a 0.11 c change of orbit; modelled as a slingshot, approx).", True),
        ("periapsis", t_periapsis, "Onto the critical orbit: 1 hour costs 7 years", "Critical orbit",
         "After 42 hours of free fall, a slingshot sheds 0.30 c to put the Endurance on the circular orbit at Miller's depth. Riding it for 6.7 hours, plus the dive and climb, costs 51 years on Earth.", True),
        ("tars-detach", t_tars_detach, "TARS detaches", "TARS detach",
         "Near the end of the skim, TARS's craft detaches and falls toward Gargantua to gather data, shedding mass for the Endurance.", True),
        ("cooper-detach", t_cooper_detach, "Cooper detaches", "Cooper detach",
         "Cooper's craft detaches too, so the Endurance carries less mass (Newton's third law). The rocket boost is tiny next to the slingshot, but in the film it is the margin that matters.", True),
        ("brand-climb", t_brand_climb, "Brand climbs out toward Edmunds' planet", "Brand climbs",
         "A slingshot (0.32 c) lifts the Endurance off the critical orbit toward Edmunds' planet; the engines and the shed mass add only 1.7 km/s (approx).", True),
        ("horizon", t_horizon, "Cooper crosses Gargantua's event horizon", "Horizon",
         "Cooper ejects as his craft breaks up, and falls through the horizon r_+ in a finite time by his own clock.", True),
        ("tesseract", t_tesseract, "Inside the tesseract (Earth time undefined)", "Tesseract",
         "Cooper lands inside a four-dimensional hypercube built by bulk beings, where Murph's bedroom timeline is laid out in space.", True),
        ("watch", t_watch, "Quantum data transmitted to Murph through the watch", "Watch Morse",
         "With TARS's horizon measurements, Cooper deflects the watch second hand in Morse code across the worldline of the shelf.", True),
        ("tesseract-close", t_tesseract_close, "The tesseract collapses", "Tesseract close",
         "With the quantum gravity data sent, the bulk beings fold the four-dimensional lattice closed around Cooper.", True),
        ("rescue", t_rescue, "Found near Saturn by a Cooper Station ranger", "Rescue",
         "Cooper is found drifting near Saturn, by the wormhole, and taken to Cooper Station.", True),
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
    # Total playback = 30+30+30+20+70+25+90+80+40+35 = 450 s (7.5 min)
    phase_defs = [
        ("launch", "Launch and Endurance docking", 0.0, ev["depart-earth"], "launch", 30.0),
        ("to-saturn", "Two-year transfer to Saturn", ev["depart-earth"], ev["wormhole-enter"], "solar", 30.0),
        ("wormhole", "Through the Ellis wormhole", ev["wormhole-enter"], ev["wormhole-exit"], "wormhole", 30.0),
        ("gargantua", "Arrival at Gargantua & parking orbit", ev["wormhole-exit"], ev["miller-depart"], "gargantua", 20.0),
        ("miller", "Miller's planet excursion (1 h = 7 y)", ev["miller-depart"], ev["redock"], "miller", 70.0),
        ("return", "Romilly's 23-year wait & transit to Mann", ev["redock"], ev["mann-arrive"], "gargantua", 25.0),
        ("mann", "Mann's planet & 68 RPM spin docking", ev["mann-arrive"], ev["slingshot-start"], "mann", 90.0),
        ("slingshot", "Gargantua slingshot & horizon plunge", ev["slingshot-start"], ev["horizon"], "slingshot", 80.0),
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
        # Phase 5: miller (~13 days: 6.5-day falls each way and 2.4 h on the surface, 70 s -> cumulative 180 s)
        (ev["miller-arrive"], 119.0),
        (ev["miller-landing"], 123.0),
        (ev["wave1"], 136.0),
        (ev["doyle"], 148.0),
        (ev["miller-liftoff"], 164.0),
        (ev["miller-leave"], 168.0),
        (ev["redock"], 180.0),
        # Phase 6: return (60d+2h, 25 s -> cumulative 205 s)
        (ev["choose-mann"], 190.0),
        (ev["mann-arrive"], 205.0),
        # Phase 7: mann (~2.2d, 90 s -> cumulative 295 s); the docking sequence gets most of it
        (ev["mann-wake"], 211.0),
        (ev["betrayal"], 217.0),
        (ev["kipp"], 222.0),
        (ev["explosion"] - 3600.0, 225.0),    # Mann's approach to the Endurance begins
        (ev["mann-dock"], 236.0),             # contact, bad seal
        (ev["explosion"], 243.0),
        (ev["explosion"] + 90.0, 251.0),      # the blast, spin-up and debris (slowed)
        (ev["explosion"] + 0.7 * (ev["spin-dock"] - ev["explosion"]), 270.0),   # spin matched (ix_06 match mark)
        (ev["spin-dock"], 280.0),
        (ev["spin-dock"] + 0.39 * (ev["escape"] - ev["spin-dock"]), 287.0),     # despun
        (ev["escape"], 292.0),
        (ev["slingshot-start"], 295.0),
        # Phase 8: slingshot (42 h dive, 6.7 h skim, Cooper's 187 s fall; 80 s -> cumulative 375 s)
        (ev["slingshot-start"] + 0.85 * (ev["periapsis"] - ev["slingshot-start"]), 305.0),
        (ev["periapsis"], 314.0),
        (ev["tars-detach"], 334.0),
        (ev["cooper-detach"], 340.0),
        (ev["brand-climb"], 370.0),
        (ev["horizon"], 375.0),
        # Phase 9: tesseract (~1d+55m, 40 s -> cumulative 415 s)
        (ev["tesseract"], 382.0),
        (ev["watch"], 396.0),
        (ev["tesseract-close"], 407.0),
        (ev["rescue"], 415.0),
        # Phase 10: station (~6d+1h, 35 s -> cumulative 450 s)
        (ev["wake"], 427.0),
        (ev["murph"], 439.0),
        (ev["depart-edmunds"], 447.0),
        (end_tau, 450.0),
    ]

    timemap = [[round(tau, 1), round(play, 3)] for tau, play in knots]
    return phases, timemap


# ---------------------------------------------------------------------------
# Relativistic clock model wired to ix_00, ix_04, ix_05, ix_07 & common
# ---------------------------------------------------------------------------
def _thin(tau: np.ndarray, must: list[float], keep_every: int = 8, min_gap: float = 1.0) -> np.ndarray:
    """Indices of a thinned sample of tau that keeps the ends, every keep_every-th point and the
    samples nearest the given marks (the clock is interpolated linearly in the page)."""
    tau = np.asarray(tau, dtype=float)
    marks = {int(np.argmin(np.abs(tau - m))) for m in must} | {0, len(tau) - 1}
    idx = sorted(set(range(0, len(tau), keep_every)) | marks)
    out = []
    for i in idx:                                   # at least min_gap apart (marks win)
        if out and tau[i] - tau[out[-1]] < min_gap:
            if i in marks and out[-1] not in marks:
                out[-1] = i
            continue
        out.append(i)
    return np.array(out)


def build_clock(events: list[dict]) -> dict:
    ev = {e["id"]: e["tau"] for e in events}
    end_tau = ev["depart-edmunds"] + 3600.0

    dil_tbl = ix_00.dilation_table()
    r_park = endurance_parking_radius(GARGANTUA_DELTA)
    dil_park = float(circular_dilation(r_park, GARGANTUA_DELTA))
    dil_mann = float(dil_tbl["Mann's planet"])

    mil = ix_05.excursion_profile()
    slg = ix_07.slingshot_pass()

    tau_list: list[float] = []
    t_list: list[float | None] = []
    dil_list: list[float] = []

    def append_pt(tau_val: float, t_val: float | None, dil_val: float) -> None:
        tau_r = round(float(tau_val), 1)
        t_r = None if t_val is None else round(float(t_val), 2)
        dil_r = round(float(dil_val), 5)
        if tau_list and abs(tau_r - tau_list[-1]) < 1e-4:
            tau_list[-1] = tau_r
            t_list[-1] = t_r
            dil_list[-1] = dil_r
            return
        tau_list.append(tau_r)
        t_list.append(t_r)
        dil_list.append(dil_r)

    def append_segment(taus_seg: np.ndarray, dils_seg: np.ndarray, t0: float, dt_seg: np.ndarray | None = None) -> float:
        if dt_seg is None:
            dt_seg = ix_00.earth_time(taus_seg, dils_seg)
        for tau_i, dt_i, dil_i in zip(taus_seg, dt_seg, dils_seg):
            append_pt(float(tau_i), t0 + float(dt_i), float(dil_i))
        return t0 + float(dt_seg[-1])

    # 1. Launch through wormhole exit: dt/dtau = 1.0 (Earth orbit baseline)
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
    t_cur = append_segment(pre_wh_knots, np.full_like(pre_wh_knots, dil_tbl["Earth orbit"]), 0.0)

    # 2. Wormhole exit to Miller departure: Endurance parking dilation (~1.01545 from endurance_parking_radius)
    park_knots = np.array([ev["wormhole-exit"], ev["parking"], ev["miller-depart"]])
    t_cur = append_segment(park_knots, np.full_like(park_knots, dil_park), t_cur)

    # 3. Miller excursion: real ix_05.excursion_profile() retimed onto mission event taus
    # The module's own Earth-time integral (accurate through the dense periapsis region), thinned out
    mil_idx = _thin(mil["tau"], list(mil["marks"].values()))
    t_cur = append_segment(ev["miller-depart"] + mil["tau"][mil_idx], mil["dil"][mil_idx], t_cur,
                           dt_seg=mil["t_earth"][mil_idx])

    # 4. Redock & transit at parking dilation, then Mann's planet dilation from ix_00.dilation_table() / ix_04
    transit_mann_knots = np.array([
        ev["redock"],
        ev["choose-mann"],
        ev["mann-arrive"] - 600.0,
        ev["mann-arrive"],
        ev["mann-wake"],
        ev["betrayal"],
        ev["kipp"],
        ev["explosion"],
        ev["spin-dock"],
        ev["escape"],
        ev["escape"] + 600.0,
        ev["slingshot-start"],
    ])
    transit_mann_dils = np.array([
        dil_park,
        dil_park,
        dil_park,
        dil_mann,
        dil_mann,
        dil_mann,
        dil_mann,
        dil_mann,
        dil_mann,
        dil_mann,
        dil_park,
        dil_park,
    ])
    t_cur = append_segment(transit_mann_knots, transit_mann_dils, t_cur)
    t_before_slingshot = t_cur

    # 5. Gargantua slingshot. Cooper rides the pass (ix_07.slingshot_pass, Cooper time 1:1) until he
    #    detaches, then follows his own fall (ix_07.cooper_plunge), where dt/dtau diverges at the horizon.
    #    The Endurance (Brand) finishes the pass; its full Earth-time cost (51 y net) sets the Earth date
    #    when the pass ends, which is what the rescue date is measured from.
    m_slg = slg["marks"]
    keep = slg["tau"] <= m_slg["cooper_detach"] + 1e-6
    slg_idx = _thin(slg["tau"][keep], [m_slg["periapsis"], m_slg["tars_detach"], m_slg["cooper_detach"]])
    t_at_detach = append_segment(ev["slingshot-start"] + slg["tau"][keep][slg_idx], slg["dil"][keep][slg_idx],
                                 t_before_slingshot, dt_seg=slg["t_earth"][keep][slg_idx])
    plg = ix_07.cooper_plunge()
    plg_tau = np.asarray(plg["tau"])[:-1]           # the last sample sits on r_+, where dt/dtau is infinite
    plg_dil = np.asarray(plg["dil"])[:-1]
    t_end_slingshot = t_before_slingshot + float(slg["t_earth"][-1])   # Brand, at the end of the full pass
    # The far-away reading for Cooper's position runs to infinity at the horizon. Show it until it
    # reaches the date Brand finishes the pass; after that Earth time is "outside time" for Cooper.
    plg_dt = ix_00.earth_time(plg_tau, plg_dil)
    shown = t_at_detach + plg_dt <= t_end_slingshot
    append_segment(ev["cooper-detach"] + plg_tau[shown], plg_dil[shown], t_at_detach, dt_seg=plg_dt[shown])
    tau_undef = float(ev["cooper-detach"] + plg_tau[np.argmin(shown)]) if not shown.all() else ev["horizon"]

    # 6. Undefined window from horizon to rescue (Earth time null inside tesseract)
    undef_knots = [
        tau_undef,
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
    append_segment(post_knots, np.ones_like(post_knots), t_rescue)

    return dict(
        tau=tau_list,
        t=t_list,
        dil=dil_list,
        undefined=[dict(tau0=round(tau_undef, 1), tau1=round(ev["rescue"], 1))],
    )


# ---------------------------------------------------------------------------
# Paraphrased captions (~47 lines spanning the whole mission; no verbatim dialogue)
# ---------------------------------------------------------------------------
def build_captions(events: list[dict]) -> list[dict]:
    ev = {e["id"]: e["tau"] for e in events}
    raw = [
        (ev["launch"], "Narration", "The Ranger lifts off from the hidden NASA base on a multi-stage booster.", False),
        (ev["launch"] + 180, "Narration", "Gravity turn: the booster pitches over toward the horizon as the first stage burns out.", True),
        (ev["orbit"], "Narration", "Orbit: a circular parking orbit about 400 km up, where the Endurance waits.", True),
        (ev["orbit"] + 1800, "Narration", "The Endurance comes into view: a ring of twelve modules around a central hub.", True),
        (ev["endurance-dock"], "Narration", "The Ranger docks at the Endurance's hub.", True),
        (ev["depart-earth"], "Narration", "The departure burn sends the Endurance out of Earth orbit toward Saturn.", True),
        (ev["hypersleep"], "Narration", "The crew goes into hypersleep for the two-year coast to Saturn.", True),
        (ev["hypersleep"] + 180 * DAY, "Narration", "The Endurance crosses the orbit of Mars on a fast transfer arc.", True),
        (ev["saturn"] - 10 * DAY, "Narration", "Messages from home keep arriving; on this leg Earth's clock and Cooper's still agree.", True),
        (ev["saturn"], "Narration", "After two years, the Endurance arrives at Saturn.", False),
        (ev["wormhole-enter"] - 1800, "Romilly", "Romilly explains why the wormhole looks like a sphere, not a hole: a shortcut through a higher dimension.", False),
        (ev["wormhole-enter"], "Narration", "The Endurance enters the wormhole.", True),
        (ev["wormhole-enter"] + 300, "Narration", "Inside the throat, light from the other galaxy is bent all around the ship.", True),
        (ev["wormhole-exit"], "Narration", "The Endurance comes out in another galaxy, near the black hole Gargantua.", True),
        (ev["parking"], "Narration", "The Endurance parks far from Gargantua, about 99 r_g out, where clocks run only 1.5% slow.", True),
        (ev["parking"] + 1200, "Narration", "The catch: on Miller's planet, deep in Gargantua's gravity, every hour costs seven years on Earth.", False),
        (ev["miller-depart"], "Narration", "Cooper, Brand and Doyle take the Ranger down to Miller's planet; Romilly stays aboard.", False),
        (ev["miller-depart"] + 900, "Narration", "A slingshot drops the Ranger into a six-and-a-half-day free fall toward Gargantua; the deeper it falls, the slower its clock runs against Earth's.", True),
        (ev["miller-arrive"], "Narration", "At the bottom, a slingshot around a smaller black hole brakes the Ranger onto Miller's orbit (Thorne's idea; approx). The fall alone has cost two years on Earth.", True),
        (ev["miller-landing"], "Narration", "Touchdown in knee-deep water on an ocean world.", False),
        (ev["miller-landing"] + 600, "Narration", "Miller's beacon is found in wreckage: for her, the landing happened only minutes ago.", False),
        (ev["wave1"], "Cooper", "Cooper realizes the mountains on the horizon are a wave, over a kilometre high.", False),
        (ev["doyle"], "Narration", "Doyle is lost to the wave, and water floods the engines.", False),
        (ev["doyle"] + 3600, "Narration", "While the engines drain, years pass on Earth with every hour that goes by here.", True),
        (ev["miller-liftoff"], "Narration", "The Ranger lifts off ahead of the next wave.", True),
        (ev["miller-leave"], "Narration", "Another slingshot starts the six-and-a-half-day climb back to the Endurance.", True),
        (ev["redock"], "Romilly", "Romilly has waited 23 years, 4 months and 8 days.", False),
        (ev["redock"] + 1800, "Murph", "In 23 years of messages, Murph has grown up: she is now the age Cooper was when he left.", False),
        (ev["choose-mann"], "Narration", "There is fuel for only one more planet. They choose Mann's over Edmunds'.", False),
        (ev["mann-arrive"], "Narration", "After the transfer, the Ranger lands on Mann's frozen world.", True),
        (ev["mann-wake"], "Mann", "Mann, woken from hypersleep, insists his planet can support life.", False),
        (ev["mann-wake"] + 7200, "Murph", "Murph sends word that Professor Brand has died, and that he knew his Plan A could not work as it stood.", False),
        (ev["betrayal"], "Narration", "Mann attacks Cooper: he faked his data so someone would come for him.", False),
        (ev["kipp"], "Narration", "A booby trap in KIPP's data store explodes, killing Romilly. Mann flies for the Endurance.", False),
        (ev["explosion"] - 3000, "Narration", "Cooper and Brand race back up to the Endurance, far behind Mann.", True),
        (ev["mann-dock"], "Narration", "Mann docks, but the lock won't seal. Cooper warns him not to open the hatch.", False),
        (ev["explosion"], "Narration", "Mann opens the hatch anyway. The airlock blows out, killing him, and the Endurance spins out of control.", False),
        (ev["explosion"] + 120, "Narration", "Spinning at about 68 RPM and missing three modules, the Endurance falls toward the planet's atmosphere.", True),
        (ev["explosion"] + 330, "Narration", "Cooper rolls his craft to match the spin. Every turn of the Ranger piles on g-forces.", True),
        (ev["spin-dock"], "Narration", "Cooper matches the Endurance's spin, about 68 RPM, and docks.", False),
        (ev["escape"], "Narration", "Thrusters stop the spin, and engines pull the Endurance clear of Mann's planet.", True),
        (ev["slingshot-start"], "Narration", "Short of fuel, Cooper plans to slingshot around Gargantua, which will cost 51 years on Earth.", False),
        (ev["periapsis"], "Narration", "After a 42-hour fall, a slingshot puts the Endurance on the critical orbit. Now every hour costs seven years on Earth.", True),
        (ev["tars-detach"], "Narration", "TARS detaches and falls into Gargantua to gather data from the singularity.", False),
        (ev["cooper-detach"], "Cooper", "Cooper drops away too, because to move forward you have to leave something behind (Newton's third law).", False),
        (ev["brand-climb"], "Narration", "Brand slingshots off the critical orbit toward Edmunds' planet.", True),
        (ev["horizon"], "Narration", "Cooper crosses the event horizon. From here on, Earth time has no meaning for him.", True),
        (ev["tesseract"], "Narration", "Cooper finds himself in a tesseract, looking into Murph's bedroom at many moments at once.", False),
        (ev["watch"], "Narration", "Cooper sends TARS's data to Murph in Morse code, through the second hand of the watch he gave her.", False),
        (ev["tesseract-close"], "Narration", "The tesseract closes.", True),
        (ev["rescue"], "Narration", "Cooper is found drifting near Saturn.", False),
        (ev["wake"], "Narration", "Cooper wakes on Cooper Station, a spinning habitat in orbit at Saturn. By the calendar he is 124.", False),
        (ev["murph"], "Murph", "Murph, now very old, tells her father to go and find Brand.", False),
        (ev["depart-edmunds"], "Narration", "Cooper takes a ranger and heads for Edmunds' planet.", False),
    ]
    return [
        dict(tau=round(float(tau), 1), who=who, text=text, approx=approx)
        for tau, who, text, approx in raw
    ]


# ---------------------------------------------------------------------------
# People & Meta wired to ix_09.final_ages() and common constants
# ---------------------------------------------------------------------------
def build_meta(events: list[dict], clock: dict) -> dict:
    ev = {e["id"]: e["tau"] for e in events}
    tau_wake = float(ev["wake"])
    t_wake = _sample_clock_t(clock, tau_wake)

    ages = ix_09.final_ages(
        t_earth_total_s=t_wake,
        tau_total_s=tau_wake,
        cooper_age_final_y=COOPER_FINAL_AGE_Y,
    )
    cooper_age0_y = round(float(ages["cooper_age_launch_y"]), 2)

    return dict(
        title="Interstellar Explained: Cooper's mission, live",
        subtitle="Cooper's mission, Endurance",
        cooper_age0_y=cooper_age0_y,
        cooper_age0_approx=True,
        cooper_final_age_y=float(ages["cooper_age_final_y"]),
        cooper_bio_age_at_wake_y=round(float(ages["cooper_biological_age_y"]), 2),
        murph_age0_y=float(MURPH_AGE_AT_LAUNCH_Y),
        murph_age_at_wake_y=round(float(ages["murph_age_final_y"]), 2),
        tom_age0_y=float(TOM_AGE_AT_LAUNCH_Y),
        tom_age_at_wake_y=round(float(ages["tom_age_final_y"]), 2),
        t_earth_at_wake_y=round(float(ages["t_earth_elapsed_y"]), 2),
        tau_at_wake_y=round(float(ages["tau_elapsed_y"]), 2),
        sources=[
            "Interstellar (2014), directed by Christopher Nolan, written by Jonathan Nolan and Christopher Nolan.",
            "Kip Thorne, The Science of Interstellar (W. W. Norton & Company, 2014).",
        ],
    )


def build_people(meta: dict) -> list[dict]:
    return [
        dict(id="murph", name="Murph", age0_y=float(MURPH_AGE_AT_LAUNCH_Y), clock="earth", approx=False),
        dict(id="tom", name="Tom", age0_y=float(TOM_AGE_AT_LAUNCH_Y), clock="earth", approx=False),
        dict(id="cooper", name="Cooper", age0_y=float(meta["cooper_age0_y"]), clock="cooper", approx=True),
    ]


# ---------------------------------------------------------------------------
# Physics code panel excerpts pulled from ix_00 .. ix_09 via inspect
# ---------------------------------------------------------------------------
def py_excerpt(fn, max_lines: int = 40) -> dict:
    src, start = inspect.getsourcelines(fn)
    lines = [ln.rstrip("\n") for ln in src[:max_lines]]
    file_rel = str(Path(inspect.getsourcefile(fn)).resolve().relative_to(REPO))
    steps: list[int] = []
    in_doc = False
    doc_delim = ""
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if not in_doc:
            if s.startswith(('"""', "'''")):
                doc_delim = s[:3]
                if s.count(doc_delim) == 1:
                    in_doc = True
                continue
            steps.append(i)
        else:
            if doc_delim in s:
                in_doc = False
    if not steps:
        steps = [0]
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

    mil_ex = ix_05.excursion_profile()
    tdl = ix_05.tidal_estimate()
    rw = ix_05.rocking_waves()
    sp7 = ix_07.slingshot_pass()

    # Contiguous entries spanning [0.0, end_tau]
    raw_steps = [
        (
            0.0,
            ev["orbit"],
            ix_01.simulate_ranger_launch,
            "Ranger 3-stage gravity-turn ascent to 400 km LEO",
            '<div class="eq-main">m dv<sub>r</sub>/dt = F<sub>T</sub> sin γ − D<sub>r</sub> − μ m / r² + m v<sub>θ</sub>² / r, &nbsp; '
            'm dv<sub>θ</sub>/dt = F<sub>T</sub> cos γ − D<sub>θ</sub> − m v<sub>r</sub>v<sub>θ</sub> / r</div>'
            '<div class="eq-notes">A 3-stage booster (<code>m₀ = 420 t</code>, Stage 1 MECO at <code>150 s</code>, Stage 2 SECO at <code>390 s</code>) '
            'climbs through an exponential atmosphere (<code>H = 7.5 km</code>) under a <code>3.5 g</code> crew throttle cap into a '
            '<code>400 km</code> circular parking orbit at <code>v<sub>circ</sub> = 7,669 m/s</code>.</div>',
            "The Ranger launches from the NASA base on a 540 s three-stage gravity turn to a 400.0 km circular low Earth orbit, "
            "reaching an orbital insertion speed of 7,668.6 m/s (100.0% of circular velocity) and 1,683 km downrange with a 3.50 g peak load.",
        ),
        (
            ev["orbit"],
            ev["depart-earth"],
            ix_01.simulate_endurance_rendezvous,
            "Clohessy–Wiltshire LVLH orbital rendezvous & docking",
            '<div class="eq-main">ẍ + 2n ẏ = 0, &nbsp; ÿ − 2n ẋ − 3n² y = 0 &nbsp; ⇒ &nbsp; '
            '[<b>r</b>(t), <b>v</b>(t)]<sup>T</sup> = <b>Φ</b>(t, n) [<b>r</b>₀, <b>v</b>₀⁺]<sup>T</sup></div>'
            '<div class="eq-notes">In the Endurance\'s Local-Vertical / Local-Horizontal frame at <code>h = 400 km</code> '
            '(mean motion <code>n = √(μ/r³) = 1.13×10⁻³ rad/s</code>), the state transition matrix <code>Φ<sub>rv</sub></code> '
            'solves the two-impulse transfer from <code>(−3.2 km, −0.75 km)</code> to the V-bar braking gate at <code>−180 m</code>.</div>',
            "Starting 3,200 m behind (V-bar) and 750 m below (R-bar) the Endurance ring in 400 km LEO, the Ranger executes a 40-minute "
            "Clohessy–Wiltshire phasing transfer to the 180 m braking gate followed by a 10-minute cubic-Hermite approach to hard dock.",
        ),
        (
            ev["depart-earth"],
            ev["saturn"],
            ix_02.lambert,
            "Universal-variable Lambert solver to Saturn",
            '<div class="eq-main">√μ Δt = x³ S(z) + A √y(z), &nbsp; y(z) = r₁ + r₂ + A (z S(z) − 1) / √C(z), &nbsp; z = α x²</div>'
            '<div class="eq-notes">Using Stumpff functions <code>C(z)</code> and <code>S(z)</code> across elliptic (<code>z &gt; 0</code>) '
            'and hyperbolic (<code>z &lt; 0</code>) regimes, universal variables solve the heliocentric boundary-value problem '
            'between Earth (<code>1.000 AU</code>) and Saturn (<code>9.583 AU</code>).</div>',
            "A minimum-energy Hohmann ellipse from Earth (1.00 AU) to Saturn (9.58 AU) would take 6.09 years, and even a parabolic escape "
            "takes 2.55 years. To arrive in the film's 2.00 years, Lambert's solver finds a fast heliocentric hyperbola (z < 0, e ≈ 1.19).",
        ),
        (
            ev["saturn"],
            ev["wormhole-enter"],
            ix_02.saturn_transfer,
            "Two-year fast Saturn transfer energetics & Mars flyby",
            '<div class="eq-main">C₃ = v<sub>∞,dep</sub>² = 223.2 km²/s², &nbsp; '
            'Δv<sub>LEO</sub> = √(C₃ + 2μ<sub>⊕</sub>/r<sub>LEO</sub>) − √(μ<sub>⊕</sub>/r<sub>LEO</sub>)</div>'
            '<div class="eq-notes">Departing a <code>400 km</code> Earth orbit onto the 2.00-year Saturn hyperbola requires '
            '<code>v<sub>∞,dep</sub> = 14.94 km/s</code> (<code>Δv<sub>LEO</sub> = 9.93 km/s</code>), crossing Mars\'s orbit '
            '(<code>1.524 AU</code>) at <code>t = 52.5 days</code>.</div>',
            "The 2.00-year heliocentric transfer departs Earth with hyperbolic excess speed v_inf = 14.94 km/s (C3 = 223.2 km²/s²), "
            "crosses Mars's orbit after 52.5 days, and arrives at Saturn (9.5826 AU) with v_inf = 18.88 km/s while dt/dtau remains 1.0000.",
        ),
        (
            ev["wormhole-enter"],
            ev["wormhole-exit"],
            ix_03.sky_direction,
            "What the camera sees: light rays through the Ellis wormhole",
            '<div class="eq-main">b = r(l₀) sin θ, &nbsp; Δφ = ∫ b dr / [ √(r² − ρ²) √(r² − b²) ], &nbsp; r(l) = √(ρ² + l²)</div>'
            '<div class="eq-notes">A ray leaving the camera at angle <code>θ</code> has impact parameter <code>b</code>. If <code>b &lt; ρ</code> it passes '
            'the throat and ends in the other galaxy; if <code>b &gt; ρ</code> it turns back at <code>r = b</code>. The angle it sweeps, <code>Δφ</code>, '
            'says which point of which sky the pixel shows. The sphere\'s edge sits at <code>θ = asin(ρ / r(l₀))</code>.</div>',
            f"Every pixel of the view is one of these rays. The page uses {len(ix_03.LENS_KEYFRAMES_KM) + 1} exact tables, from 15 km out to "
            "the throat itself: rays just outside the sphere wrap around it, which is why Saturn also appears as a thin bent arc near the rim.",
        ),
        (
            ev["wormhole-exit"],
            ev["parking"],
            ix_04.trace_rays,
            "Ray-tracing Gargantua: light paths in the Kerr metric",
            '<div class="eq-main">2HΣ = Δ p<sub>r</sub>² + p<sub>θ</sub>² − P²/Δ + (L/sin θ − a sin θ)² = 0, &nbsp; P = r² + a² − aL, &nbsp; '
            'g = 1 / [ u<sup>t</sup> (1 − Ω L) ]</div>'
            '<div class="eq-notes">Photons are traced backwards from the camera with Hamilton\'s equations. A ray that crosses the thin disk takes '
            'the disk\'s colour, shifted by <code>g</code> (gravitational redshift plus Doppler) and brightened as <code>g⁴</code>; a ray that falls '
            'in is black. Traced at <code>a = 0.999</code>: the film\'s <code>1 − 1.3×10⁻¹⁴</code> is numerically intractable.</div>',
            "This is the image in the scene: the far side of the disk is bent up over the shadow, the near side crosses in front, and the side "
            "moving toward us is brighter and bluer. The film's render left the Doppler brightening out.",
        ),
        (
            ev["parking"],
            ev["miller-depart"],
            ix_04.miller_orbit,
            "Kerr equatorial time dilation & Miller's 1.7-hour orbit",
            '<div class="eq-main">dt / dτ = (r³ᐟ² + a) / [ r³ᐟ⁴ √(r³ᐟ² − 3r¹ᐟ² + 2a) ] = 61,362, &nbsp; '
            'Ω = dφ/dt = [ (r³ᐟ² + a) t<sub>g</sub> ]⁻¹</div>'
            '<div class="eq-notes">With gravitational time scale <code>t<sub>g</sub> = GM/c³ = 492.6 s</code>, Miller\'s coordinate orbital period '
            'is <code>T<sub>far</sub> = 2π / Ω = 1.72 hours</code> (matching Thorne\'s 1.7 h), which takes only <code>0.101 s</code> of local proper time.</div>',
            "At the Endurance's 99.21 r_g parking orbit, clocks run only 1.54% slower than Earth (dt/dtau = 1.01545). Down at Miller's orbit "
            "(r = 1.000037645 r_g), dt/dtau = 61,362 (1 hour = 7.00 Earth years) and one full revolution takes 1.72 hours on a far-away clock.",
        ),
        (
            ev["miller-depart"],
            ev["miller-arrive"],
            common.free_fall_leg,
            "Falling to Miller's depth along a Kerr geodesic",
            '<div class="eq-main">r = r<sub>p</sub> + (r<sub>a</sub> − r<sub>p</sub>) cos²(ψ/2), &nbsp; dτ/dψ = r³ᐟ² / √((1 − E²)(r − r₃)), &nbsp; '
            'dt/dτ = [E(r² + a²) − 2ay/r] / Δ</div>'
            '<div class="eq-notes">The free fall from the parking orbit to Miller\'s depth is a true orbit of the spinning black hole. Writing the '
            'radius with the angle <code>ψ</code> removes the turning points from the integrals; <code>x = r − 1</code> keeps precision near the horizon.</div>',
            f"The fall takes {mil_ex['transfer']['coast_tau_s'] / DAY:.1f} days of Cooper's time but {mil_ex['coast_earth_s'] / YEAR:.2f} years on Earth: the orbit "
            f"lingers near its closest point. Leaving the parking orbit needs {mil_ex['transfer']['budget']['dv1_c']:.2f} c and matching Miller's orbit "
            f"{mil_ex['transfer']['budget']['dv2_c']:.2f} c, shedding {100 * mil_ex['transfer']['budget']['energy_to_shed']:.0f}% of the Ranger's energy; no rocket can do it, so "
            "we model each change as a slingshot around a smaller black hole, as Thorne suggests (approx).",
        ),
        (
            ev["miller-arrive"],
            ev["wave1"],
            ix_05.excursion_profile,
            "The excursion's Earth-time budget: Romilly's 23 years",
            '<div class="eq-main">Δt<sub>Earth</sub> = 2 Δt<sub>fall</sub> + 61,362 × Δτ<sub>orbit + surface</sub> = 23 y 4 mo 8 d</div>'
            '<div class="eq-notes">The surface stay is the one unknown; it is solved so the whole excursion costs exactly Romilly\'s wait.</div>',
            f"Two falls cost {2 * mil_ex['coast_earth_s'] / YEAR:.2f} years between them, so the crew can spend only "
            f"{mil_ex['surface_tau_s'] / 3600:.1f} hours on the surface before 23 years, 4 months and 8 days have passed on Earth.",
        ),
        (
            ev["wave1"],
            ev["redock"],
            ix_05.rocking_waves,
            "Gargantua's tides and the rocking planet",
            '<div class="eq-main">stretch = (M/r³)(2 + 3K/r²), &nbsp; K = (L − aE)², &nbsp; ω<sub>rock</sub>² = (squeeze + stretch)(B − A)/C, &nbsp; '
            'H = bulge × ε</div>'
            '<div class="eq-notes">The general-relativistic tidal field of a circular Kerr orbit (Marck 1983). A tidally locked planet rocks about '
            'its locked orientation; rocking by <code>ε</code> shifts its tidal bulge and moves water height by up to bulge × ε.</div>',
            f"The tidal stretch here is {tdl['tidal_gradient_s2']:.2e} s⁻²: to hold together the planet needs a density of at least "
            f"{tdl['min_density_kg_m3'] / 1e3:.0f} g/cm³, {tdl['min_density_vs_earth']:.0f} times Earth's, which the film doesn't address. Its tidal bulge is "
            f"{tdl['equilibrium_bulge_m'] / 1e3:.0f} km high, so rocking by just {rw['rocking_amplitude_deg']:.2f}° raises 1.2 km waves, "
            f"one every {rw['interval_s'] / 60:.0f} minutes (approx).",
        ),
        (
            ev["redock"],
            ev["mann-arrive"],
            ix_00.earth_time,
            "Proper-to-Earth clock integration across the mission",
            '<div class="eq-main">t(τ<sub>k</sub>) = ∑<sub>i=1</sub><sup>k</sup> ½ [ (dt/dτ)<sub>i−1</sub> + (dt/dτ)<sub>i</sub> ] (τ<sub>i</sub> − τ<sub>i−1</sub>)</div>'
            '<div class="eq-notes">Cumulative trapezoidal quadrature integrates instantaneous dilation <code>dt/dτ</code> along Cooper\'s '
            'worldline, tracking the divergence between shipboard proper time <code>τ</code> and Earth coordinate time <code>t</code>.</div>',
            "Integrating dt/dtau via cumulative trapezoidal quadrature maps Cooper's proper time tau directly to Earth coordinate time t: "
            "1.0000 in the Solar System, 1.01545 in the 99.2 r_g parking orbit, 61,362 on Miller's planet, and 1.03943 at Mann's orbit.",
        ),
        (
            ev["mann-arrive"],
            ev["explosion"],
            ix_06.spin_kinematics,
            "Endurance 68 RPM blowout spin kinematics",
            '<div class="eq-main">ω = 2π · RPM / 60 = 7.121 rad/s, &nbsp; v<sub>rim</sub> = ω R<sub>ring</sub>, &nbsp; '
            'a<sub>c</sub> = ω² R<sub>ring</sub> / g₀</div>'
            '<div class="eq-notes">After Mann\'s failed docking decompresses the airlock, the <code>R = 32.0 m</code> Endurance ring spins at '
            '<code>68.0 RPM</code>, generating <code>165.5 g</code> at the outer modules and <code>8.27 g</code> at the pilot seats (<code>r = 1.6 m</code>).</div>',
            "When the airlock blowout sets the 64 m-diameter Endurance ring spinning at 68.0 RPM (omega = 7.12 rad/s), the rim moves at "
            "227.9 m/s under 165.5 g of centripetal load while Cooper's cockpit seat 1.6 m off the spin axis experiences 8.3 g.",
        ),
        (
            ev["explosion"],
            ev["slingshot-start"],
            ix_06.simulate_spin_docking,
            "PD roll-rate synchronization, 68 RPM latch & pullout",
            '<div class="eq-main">α<sub>cmd</sub> = clip[ k<sub>p</sub>·wrap(θ<sub>E</sub> − θ<sub>R</sub>) + k<sub>d</sub>(ω<sub>E</sub> − ω<sub>R</sub>), '
            '−α<sub>max</sub>, +α<sub>max</sub> ]</div>'
            '<div class="eq-notes">A critically damped PD roll controller (<code>k<sub>p</sub> = 1.35 s⁻²</code>, <code>k<sub>d</sub> = 2.44 s⁻¹</code>, '
            '<code>α<sub>max</sub> = 0.26 rad/s²</code>, approx) drives the phase error, wrapped to ±180° because only the clamp alignment matters, from <code>−180°</code> to <code>&lt; 0.01°</code> at the <code>t = 50 s</code> latch.</div>',
            "Cooper's roll thrusters spin the Ranger up over about 30 s, briefly overshooting to 72.6 RPM to catch the clamps up; by t = 35 s it "
            "turns at 68.2 RPM with 1.3° of phase error, and it latches at t = 50 s with none. The docked craft then despin the stack and fire their "
            "engines at 1.15 g from 34.1 km, bottoming out at 15.6 km before climbing away.",
        ),
        (
            ev["slingshot-start"],
            ev["cooper-detach"],
            ix_07.slingshot_pass,
            "The slingshot: free fall, a skim of the critical orbit, the climb out",
            '<div class="eq-main">Δt<sub>net</sub> = Δt<sub>dive</sub> + 61,362 × Δτ<sub>skim</sub> + Δt<sub>climb</sub> − 1.0154 × Δτ<sub>total</sub> = 51 years</div>'
            '<div class="eq-notes">Lingering where one hour costs seven years means riding the circular orbit there: a free fall only grazes that '
            'depth for moments. The skim is the one unknown, solved for the film\'s 51 years.</div>',
            f"A {sp7['dive_tau_s'] / 3600:.0f}-hour free fall (Kerr geodesic) brings the Endurance down; a slingshot sheds {sp7['dv_match_c']:.2f} c "
            f"({100 * sp7['energy_to_shed']:.0f}% of its energy) to put it on the critical orbit; it skims for {sp7['skim_tau_s'] / 3600:.1f} hours. "
            f"Brand leaves on a {sp7['dv_climb_c']:.2f} c slingshot; the engines and the shed mass add only 1.7 km/s.",
        ),
        (
            ev["cooper-detach"],
            ev["horizon"],
            ix_07.cooper_plunge,
            "Newton's third law staging & Cooper's horizon plunge",
            '<div class="eq-main">dx / dτ = −√[ P(x)² − Δ(x)(r² + (L − aE)²) ] / r², &nbsp; '
            'Δ(x) = x² − δ(2 − δ), &nbsp; x<sub>+</sub> = √[δ(2 − δ)]</div>'
            '<div class="eq-notes">Using <code>1 − a² = δ(2 − δ) = 2.60×10⁻¹⁴</code>, RK4 integration in <code>x = r − 1</code> carries Cooper across '
            'the outer horizon <code>x<sub>+</sub> = 1.612×10⁻⁷ r<sub>g</sub></code> in finite proper time while shedding 36 t adds <code>+362 m/s</code> for Brand.</div>',
            "Jettisoning TARS's craft (22 t, approx) and Cooper's (14 t, approx) at periapsis yields 2,422.5 m/s of staged delta-v (+362.1 m/s over "
            "unstaged), while Cooper's radial Kerr geodesic crosses the outer horizon x_+ = 1.612e-7 r_g in 187.2 s of proper time.",
        ),
        (
            ev["horizon"],
            ev["rescue"],
            ix_08.morse,
            "4-D tesseract projection & ITU Morse watch signal",
            '<div class="eq-main"><b>x</b><sub>3D</sub> = <b>x</b><sub>xyz</sub> · d₄ / (d₄ − w), &nbsp; '
            '<b>R</b> = <b>R</b><sub>zw</sub><b>R</b><sub>yw</sub><b>R</b><sub>xw</sub> ∈ SO(4), &nbsp; '
            '"STAY" = ···  −  ·−  −·−− (39 ITU units)</div>'
            '<div class="eq-notes">Inside the 16-vertex, 32-edge hypercube (where external Earth time <code>t</code> is undefined), '
            'ITU-R M.1677 Morse timing (dot = 1, dash = 3, gaps = 1/3/7) encodes <code>"STAY"</code> in 35 units (<code>15.75 s</code> at <code>0.45 s/unit</code>).</div>',
            "Inside the bulk tesseract (16 vertices in {-1,+1}^4, 32 edges of length 2.0 preserved under SO(4) rotations), Cooper transmits "
            "TARS's quantum data and the 10-pulse, 35-unit ITU Morse sequence 'STAY' (15.75 s at 0.45 s/unit) onto Murph's watch second hand.",
        ),
        (
            ev["rescue"],
            end_tau,
            ix_09.oneill_spin,
            "Cooper Station O'Neill cylinder spin & 124-year age ledger",
            '<div class="eq-main">ω = √(g<sub>target</sub> g₀ / R) = 0.0783 rad/s (0.748 RPM), &nbsp; '
            'v<sub>rim</sub> = ω R = 125.3 m/s, &nbsp; age₀ = 124 y − Δt<sub>Earth</sub></div>'
            '<div class="eq-notes">An O\'Neill cylinder of radius <code>R = 1,600 m</code> (3.2 km diameter, 16 km length) produces '
            '<code>1.00 g</code> at the rim; reconciling Cooper\'s 124-year calendar age at wake implies <code>Δt<sub>Earth</sub> ≈ 77.6 y</code> elapsed.</div>',
            "Cooper wakes aboard Cooper Station, a 1,600 m-radius O'Neill cylinder spinning at 0.748 RPM (125.3 m/s rim speed) for 1.00 g "
            "artificial gravity: after 77.56 Earth years vs 2.18 proper years, Cooper is 124.0 years old by the calendar (~48.6 y biological).",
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
# Rich physics tracks computed from ix_01 .. ix_09
# ---------------------------------------------------------------------------
def track_launch(ev: dict) -> dict:
    r_e = R_EARTH / 1000.0
    asc = ix_01.simulate_ranger_launch()
    rdv = ix_01.simulate_endurance_rendezvous()

    # Ascent samples (0 .. ev["orbit"] == 540 s, stride 2 -> 271 points)
    idx_a = np.unique(np.r_[np.arange(0, len(asc["t"]), 2), len(asc["t"]) - 1])
    tau_asc = retime(asc["t"][idx_a], [0.0, float(asc["t"][-1])], [ev["launch"], ev["orbit"]])
    alt_asc = asc["alt_km"][idx_a]
    dr_asc = asc["downrange_km"][idx_a]
    spd_asc = asc["speed"][idx_a]
    acc_asc = asc["accel_g"][idx_a]
    pit_asc = asc["pitch_deg"][idx_a]

    stages = [
        dict(
            id=str(st["id"]),
            tau=round(float(retime(float(st["t"]), [0.0, float(asc["t"][-1])], [ev["launch"], ev["orbit"]])), 1),
            t=round(float(st["t"]), 1),
            label=str(st["label"]),
            approx=True,
        )
        for st in asc["stages"]
    ]

    # CW rendezvous samples retimed onto [ev["orbit"], ev["endurance-dock"]] (stride 2 -> 301 points)
    idx_r = np.unique(np.r_[np.arange(0, len(rdv["t"]), 2), len(rdv["t"]) - 1])
    t_rdv_end = float(rdv["t"][-1])
    tau_rdv = retime(rdv["t"][idx_r], [0.0, t_rdv_end], [ev["orbit"], ev["endurance-dock"]])
    x_m_rdv = rdv["x_m"][idx_r]
    y_m_rdv = rdv["y_m"][idx_r]
    rng_rdv = rdv["range_m"][idx_r]
    rate_rdv = rdv["range_rate"][idx_r]
    rdv_marks = {
        k: round(float(retime(float(v), [0.0, t_rdv_end], [ev["orbit"], ev["endurance-dock"]])), 1)
        for k, v in rdv["marks"].items()
    }

    # Combined Earth-centred inertial track spanning [0, ev["depart-earth"]] for full Phase 1 canvas
    tau_coast = np.linspace(ev["endurance-dock"], ev["depart-earth"], 45)[1:]
    tau_full = np.concatenate([tau_asc, tau_rdv[1:], tau_coast])

    alt_full = np.concatenate([
        alt_asc,
        400.0 + y_m_rdv[1:] / 1000.0,
        np.full_like(tau_coast, 400.0),
    ])
    v_leo = float(spd_asc[-1])
    dr_after = dr_asc[-1] + (v_leo / 1000.0) * (R_EARTH / (R_EARTH + 400_000.0)) * (tau_full[len(tau_asc):] - ev["orbit"])
    dr_full = np.concatenate([dr_asc, dr_after])
    spd_full = np.concatenate([spd_asc, np.full(len(tau_full) - len(tau_asc), v_leo)])
    acc_full = np.concatenate([acc_asc, np.zeros(len(tau_full) - len(tau_asc))])
    pit_full = np.concatenate([pit_asc, np.zeros(len(tau_full) - len(tau_asc))])

    theta0 = -0.4 * math.pi
    theta_full = theta0 + dr_full / r_e
    r_full = r_e + alt_full
    x_eci = r_full * np.cos(theta_full)
    y_eci = r_full * np.sin(theta_full)

    ascent_dict = dict(
        tau=r1(tau_asc, 1),
        t=r1(asc["t"][idx_a], 1),
        alt_km=r1(alt_asc, 2),
        downrange_km=r1(dr_asc, 2),
        speed=r1(spd_asc, 1),
        accel_g=r1(acc_asc, 3),
        pitch_deg=r1(pit_asc, 2),
        stages=stages,
        approx=True,
    )
    rendezvous_dict = dict(
        tau=r1(tau_rdv, 1),
        t=r1(rdv["t"][idx_r], 1),
        x_m=r1(x_m_rdv, 2),
        y_m=r1(y_m_rdv, 2),
        range_m=r1(rng_rdv, 2),
        range=r1(rng_rdv, 2),
        range_rate=r1(rate_rdv, 3),
        marks=rdv_marks,
        approx=True,
    )

    return dict(
        frame="Earth-centred inertial (km) & Endurance LVLH rendezvous (m)",
        r_earth_km=round(r_e, 1),
        target_alt_km=400.0,
        tau=r1(tau_full, 1),
        x=r1(x_eci, 1),
        y=r1(y_eci, 1),
        alt_km=r1(alt_full, 2),
        downrange_km=r1(dr_full, 2),
        speed=r1(spd_full, 1),
        accel_g=r1(acc_full, 3),
        pitch_deg=r1(pit_full, 2),
        stages=stages,
        ascent=ascent_dict,
        rendezvous=rendezvous_dict,
        cw_tau=rendezvous_dict["tau"],
        x_m=rendezvous_dict["x_m"],
        y_m=rendezvous_dict["y_m"],
        range_m=rendezvous_dict["range_m"],
        range=rendezvous_dict["range"],
        range_rate=rendezvous_dict["range_rate"],
        cw_marks=rdv_marks,
        approx=True,
        telemetry=[
            tele("speed", "Inertial speed", "m/s", tau_full, spd_full, 0),
            tele("alt", "Altitude", "km", tau_full, alt_full, 1),
            tele("accel_g", "Sensed thrust acceleration", "g", tau_full, acc_full, 2),
            tele("range_m", "Range to Endurance hub", "m", tau_rdv, rng_rdv, 1),
        ],
        note="Ranger 3-stage gravity-turn ascent to a 400 km circular orbit (ix_01) and Clohessy-Wiltshire LVLH docking with the Endurance (approx).",
    )


def track_solar(ev: dict) -> dict:
    st = ix_02.saturn_transfer(tof=SATURN_TRIP_S, n_steps=260)
    t_sim = st["t"]
    tau_trans = retime(t_sim, [0.0, float(t_sim[-1])], [ev["depart-earth"], ev["saturn"]])

    # Append Saturn arrival to wormhole-enter (+3 d coast in Saturn system)
    tau_all = np.append(tau_trans, ev["wormhole-enter"])
    dt_wh = ev["wormhole-enter"] - ev["saturn"]
    omega_e = math.sqrt(MU_SUN / (A_EARTH**3))
    omega_m = math.sqrt(MU_SUN / (A_MARS**3))
    omega_s = math.sqrt(MU_SUN / (A_SATURN**3))

    def extend_body(x_arr: np.ndarray, y_arr: np.ndarray, r_m: float, omega: float) -> tuple[np.ndarray, np.ndarray]:
        th_last = math.atan2(float(y_arr[-1]), float(x_arr[-1])) + omega * dt_wh
        r_au_b = r_m / AU
        return np.append(x_arr, r_au_b * math.cos(th_last)), np.append(y_arr, r_au_b * math.sin(th_last))

    earth_x, earth_y = extend_body(st["earth_x_au"], st["earth_y_au"], A_EARTH, omega_e)
    mars_x, mars_y = extend_body(st["mars_x_au"], st["mars_y_au"], A_MARS, omega_m)
    sat_x, sat_y = extend_body(st["saturn_x_au"], st["saturn_y_au"], A_SATURN, omega_s)
    x_au = np.append(st["x_au"], sat_x[-1])
    y_au = np.append(st["y_au"], sat_y[-1])

    r_au = np.hypot(x_au, y_au)
    # Heliocentric speed (km/s) along the hyperbolic transfer arc
    vx_m_s = np.gradient(st["x_au"] * AU, t_sim)
    vy_m_s = np.gradient(st["y_au"] * AU, t_sim)
    v_sat_kms = math.sqrt(MU_SUN / A_SATURN) / 1000.0
    spd_kms = np.append(np.hypot(vx_m_s, vy_m_s) / 1000.0, v_sat_kms)

    idx_mars = int(np.argmin(np.abs(np.hypot(st["x_au"], st["y_au"]) * AU - A_MARS)))
    mars_cross_tau = round(float(tau_trans[idx_mars]), 1)

    return dict(
        frame="Heliocentric ecliptic plane, AU (universal-variable Lambert transfer)",
        tau=r1(tau_all, 1),
        x=r1(x_au, 4),
        y=r1(y_au, 4),
        x_au=r1(x_au, 4),
        y_au=r1(y_au, 4),
        r_au=r1(r_au, 4),
        speed_kms=r1(spd_kms, 2),
        earth_x_au=r1(earth_x, 4),
        earth_y_au=r1(earth_y, 4),
        mars_x_au=r1(mars_x, 4),
        mars_y_au=r1(mars_y, 4),
        saturn_x_au=r1(sat_x, 4),
        saturn_y_au=r1(sat_y, 4),
        v_inf_depart=round(float(st["v_inf_depart"]), 2),
        v_inf_arrive=round(float(st["v_inf_arrive"]), 2),
        v_inf_depart_m_s=round(float(st["v_inf_depart"]), 2),
        v_inf_arrive_m_s=round(float(st["v_inf_arrive"]), 2),
        v_inf_depart_kms=round(float(st["v_inf_depart"]) / 1000.0, 3),
        v_inf_arrive_kms=round(float(st["v_inf_arrive"]) / 1000.0, 3),
        c3=round(float(st["c3"]), 1),
        c3_m2_s2=round(float(st["c3"]), 1),
        c3_km2_s2=round(float(st["c3"]) / 1e6, 2),
        dv_from_leo=round(float(st["dv_from_leo"]), 2),
        dv_from_leo_m_s=round(float(st["dv_from_leo"]), 2),
        dv_from_leo_kms=round(float(st["dv_from_leo"]) / 1000.0, 3),
        hohmann_tof=round(float(st["hohmann_tof"]), 1),
        hohmann_tof_s=round(float(st["hohmann_tof"]), 1),
        hohmann_tof_y=round(float(st["hohmann_tof"]) / YEAR, 3),
        mars_flyby_tau=mars_cross_tau,
        approx=True,
        telemetry=[
            tele("r_au", "Sun distance", "AU", tau_all, r_au, 2),
            tele("speed_kms", "Heliocentric speed", "km/s", tau_all, spd_kms, 1),
        ],
        note=(
            f"Two-year fast hyperbolic Lambert transfer to Saturn (9.58 AU): "
            f"departure v_inf = {st['v_inf_depart']/1e3:.2f} km/s, arrival v_inf = {st['v_inf_arrive']/1e3:.2f} km/s "
            f"(vs {st['hohmann_tof']/YEAR:.2f} y Hohmann)."
        ),
    )


def _lens_tables() -> dict:
    """Exact Ellis-wormhole lensing tables (ix_03.sky_direction) for the camera approaching the throat."""
    tabs = ix_03.lensing_tables()
    return dict(
        fov_deg=ix_03.LENS_FOV_DEG,
        keyframes=[dict(l_km=round(abs(t["l0_m"]) / 1000.0, 3), side=[int(v) for v in t["side"]], psi=r1(t["psi"], 4))
                   for t in tabs],
        note="theta from the image centre (0..fov, uniform) -> side (1 = the other galaxy) and sky angle psi; negative psi = opposite side of the image",
    )


def _gargantua_render() -> dict:
    """The ray-traced image of Gargantua (ix_04.render_gargantua, cached as a PNG) as a data URI."""
    path = ix_04.gargantua_image_path()
    data = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return dict(src="data:image/png;base64," + data, half_width_rg=ix_04.RENDER_HALF_WIDTH,
                aspect=2.0, spin=ix_04.RENDER_SPIN, incl_deg=ix_04.RENDER_INCL_DEG,
                note="Ray-traced at a = 0.999 (the film's 1 - 1.3e-14 is numerically intractable); thin disk with redshift and Doppler beaming")


def track_wormhole(ev: dict) -> dict:
    emb = ix_03.embedding_profile(n=201)
    tr_wh = ix_03.transit(n=201)

    taus = retime(tr_wh["t"], [0.0, float(tr_wh["t"][-1])], [ev["wormhole-enter"], ev["wormhole-exit"]])
    l_km = tr_wh["l"] / 1000.0
    r_km = tr_wh["r"] / 1000.0
    z_km = tr_wh["z"] / 1000.0
    rho_m = float(tr_wh["rho"])

    b_curve = np.array([1.005, 1.01, 1.02, 1.05, 1.1, 1.2, 1.35, 1.5, 1.75, 2.0, 2.5, 3.0]) * rho_m
    defl_curve = ix_03.deflection_angle(b_curve, rho=rho_m)

    embedding_dict = dict(
        l_m=r1(emb["l"], 1),
        r_m=r1(emb["r"], 1),
        z_m=r1(emb["z"], 1),
        l_km=r1(emb["l"] / 1000.0, 3),
        r_km=r1(emb["r"] / 1000.0, 3),
        z_km=r1(emb["z"] / 1000.0, 3),
        rho_m=rho_m,
        rho_km=rho_m / 1000.0,
        approx=True,
    )
    transit_dict = dict(
        tau=r1(taus, 1),
        t=r1(tr_wh["t"], 1),
        l_m=r1(tr_wh["l"], 1),
        r_m=r1(tr_wh["r"], 1),
        z_m=r1(tr_wh["z"], 1),
        l_km=r1(l_km, 3),
        r_km=r1(r_km, 3),
        z_km=r1(z_km, 3),
        v_m_s=float(tr_wh["v"]),
        rho_m=rho_m,
        approx=True,
    )

    return dict(
        frame="Ellis wormhole embedding & equatorial lensing coordinates, km",
        rho_m=rho_m,
        rho_km=rho_m / 1000.0,
        v_transit_m_s=float(tr_wh["v"]),
        tau=r1(taus, 1),
        x=r1(l_km, 3),
        y=r1(z_km, 3),
        l_m=r1(tr_wh["l"], 1),
        r_m=r1(tr_wh["r"], 1),
        z_m=r1(tr_wh["z"], 1),
        l_km=r1(l_km, 3),
        r_km=r1(r_km, 3),
        z_km=r1(z_km, 3),
        embedding=embedding_dict,
        transit=transit_dict,
        lens=_lens_tables(),
        deflection_curve=dict(
            b_rho=r1(b_curve / rho_m, 4),
            b_m=r1(b_curve, 1),
            angle_rad=r1(defl_curve, 4),
            angle_deg=r1(np.degrees(defl_curve), 2),
        ),
        approx=True,
        telemetry=[
            tele("l_km", "Proper throat coordinate l", "km", taus, l_km, 2),
            tele("r_km", "Circumferential radius r(l)", "km", taus, r_km, 2),
        ],
        note="Transit through the Ellis wormhole throat r(l) = sqrt(rho^2 + l^2) with rho = 1.0 km and null geodesic lensing fan (ix_03, approx).",
    )


def track_gargantua(ev: dict) -> dict:
    radii_raw = ix_04.gargantua_radii()
    mil_orb = ix_04.miller_orbit()
    orbits_raw = ix_04.planet_orbits(n_pts=181)
    disk_raw = ix_04.disk_profile(n=120)

    r_park = float(radii_raw["parking_rg"])
    dil_park = float(circular_dilation(r_park, GARGANTUA_DELTA))

    radii_dict = {k: round(float(v), 9 if "rg" in k or k in ("horizon", "photon", "isco", "miller", "parking") else 2) for k, v in radii_raw.items()}
    miller_orbit_dict = {k: round(float(v), 9 if k == "r_rg" else 4) for k, v in mil_orb.items()}

    planet_orbits_dict = {}
    for key, orb in orbits_raw.items():
        entry = dict(
            name=str(orb["name"]),
            x_rg=r1(orb["x_rg"], 4),
            y_rg=r1(orb["y_rg"], 4),
            a_rg=round(float(orb["a_rg"]), 7),
            e=round(float(orb["e"]), 4),
            r_visit_rg=round(float(orb["r_visit_rg"]), 7),
            approx=bool(orb["approx"]),
        )
        if "r_peri_rg" in orb:
            entry["r_peri_rg"] = round(float(orb["r_peri_rg"]), 2)
            entry["r_apo_rg"] = round(float(orb["r_apo_rg"]), 2)
        planet_orbits_dict[key] = entry

    disk_dict = dict(
        r_rg=r1(disk_raw["r_rg"], 5),
        r_m=r1(disk_raw["r_m"], 0),
        temperature_k=r1(disk_raw["temperature_k"], 1),
        brightness=r1(disk_raw["brightness"], 4),
        r_in_rg=round(float(disk_raw["r_in_rg"]), 7),
        r_out_rg=round(float(disk_raw["r_out_rg"]), 2),
        approx=True,
    )

    # Endurance trajectory across Phase 4 (wormhole-exit -> parking -> miller-depart)
    # and Phase 6 (redock -> choose-mann -> mann-arrive at MANN_ORBIT_RG = 40 r_g)
    tau_p4_app = np.linspace(ev["wormhole-exit"], ev["parking"], 50, endpoint=False)
    tau_p4_park = np.linspace(ev["parking"], ev["miller-depart"], 35, endpoint=False)
    tau_p5_park = np.linspace(ev["miller-depart"], ev["redock"], 30, endpoint=False)
    tau_p6_hold = np.linspace(ev["redock"], ev["choose-mann"], 25, endpoint=False)
    tau_p6_trans = np.linspace(ev["choose-mann"], ev["mann-arrive"], 80)
    taus = np.concatenate([tau_p4_app, tau_p4_park, tau_p5_park, tau_p6_hold, tau_p6_trans])

    # Segment A: spiral capture from 132 r_g into r_park (99.21 r_g)
    u_app = (tau_p4_app - ev["wormhole-exit"]) / max(1.0, ev["parking"] - ev["wormhole-exit"])
    s_app = 0.5 * (1.0 - np.cos(np.pi * u_app))
    r_app = 132.0 + (r_park - 132.0) * s_app
    th_app = -0.55 * math.pi + 0.75 * math.pi * u_app

    # Segment B: circular parking orbit at r_park during parking, Miller wait, and choose-mann
    tau_circ = np.concatenate([tau_p4_park, tau_p5_park, tau_p6_hold])
    u_circ = (tau_circ - ev["parking"]) / max(1.0, ev["choose-mann"] - ev["parking"])
    r_circ = np.full_like(tau_circ, r_park)
    th_circ = 0.20 * math.pi + 1.65 * math.pi * u_circ

    # Segment C: transfer from r_park (angle 1.85*pi) to Mann's orbit at r = MANN_ORBIT_RG (40 r_g)
    mann_x_arr = np.asarray(orbits_raw["mann"]["x_rg"], float)
    mann_y_arr = np.asarray(orbits_raw["mann"]["y_rg"], float)
    mann_r_arr = np.hypot(mann_x_arr, mann_y_arr)
    idx_mann_visit = int(np.argmin(np.abs(mann_r_arr - MANN_ORBIT_RG)))
    th_mann_target = math.atan2(float(mann_y_arr[idx_mann_visit]), float(mann_x_arr[idx_mann_visit])) + 2.0 * math.pi
    r_mann_target = float(mann_r_arr[idx_mann_visit])

    u_trans = (tau_p6_trans - ev["choose-mann"]) / max(1.0, ev["mann-arrive"] - ev["choose-mann"])
    s_trans = 0.5 * (1.0 - np.cos(np.pi * u_trans))
    r_trans = r_park + (r_mann_target - r_park) * s_trans
    th_trans = 1.85 * math.pi + (th_mann_target - 1.85 * math.pi) * s_trans

    r_arr = np.concatenate([r_app, r_circ, r_trans])
    th_arr = np.concatenate([th_app, th_circ, th_trans])
    x_rg = r_arr * np.cos(th_arr)
    y_rg = r_arr * np.sin(th_arr)
    d_arr = np.asarray(circular_dilation(r_arr, GARGANTUA_DELTA), float)

    return dict(
        frame="Gargantua equatorial plane, r_g = GM/c² (~0.987 AU)",
        r_park_rg=round(r_park, 4),
        dil_park=round(dil_park, 5),
        tau=r1(taus, 1),
        x=r1(x_rg, 3),
        y=r1(y_rg, 3),
        x_rg=r1(x_rg, 3),
        y_rg=r1(y_rg, 3),
        r_rg=r1(r_arr, 3),
        dil=r1(d_arr, 5),
        radii=radii_dict,
        miller_orbit=miller_orbit_dict,
        planet_orbits=planet_orbits_dict,
        disk_profile=disk_dict,
        approx=True,
        telemetry=[
            tele("r_rg", "Orbital radius", "r_g", taus, r_arr, 1),
            tele("dil", "Time dilation dt/dτ", "×", taus, d_arr, 4),
        ],
        render=_gargantua_render(),
        note="Gargantua Kerr system (M = 10^8 M_sun, a = 1 - 1.3e-14): Endurance parking orbit at 99.21 r_g and 60-day transfer to Mann's elliptical orbit (ix_04).",
    )


def track_miller(ev: dict) -> dict:
    ex = ix_05.excursion_profile()
    m = ex["marks"]
    td = ix_05.tidal_estimate()

    # Thinned samples of the module's profile; Earth time from its own integral
    tau_rel = ex["tau"][_thin(ex["tau"], list(m.values()), keep_every=24)]
    dil_arr = np.interp(tau_rel, ex["tau"], ex["dil"])
    t_earth_s = np.interp(tau_rel, ex["tau"], ex["t_earth"])
    t_earth_y = t_earth_s / YEAR
    r_rg_arr = np.interp(tau_rel, ex["tau"], ex["r_rg"])
    x_off_arr = np.interp(tau_rel, ex["tau"], ex["x"])
    taus = ev["miller-depart"] + tau_rel
    trn = ex["transfer"]
    rw = ix_05.rocking_waves()

    # Wave profile evaluated across the excursion proper-time samples
    wp_time = ix_05.wave_profile(tau_rel)
    wp_spatial = ix_05.wave_profile()
    c_wave = float(wp_time["speed_m_s"])
    # Positions over time of Wave 1 and Wave 2 crests relative to the Ranger (m and km; >0 approaching, 0 at impact)
    crest1_x_m = c_wave * (float(m["doyle"]) - tau_rel)
    crest2_x_m = c_wave * (float(m["liftoff"]) - tau_rel)

    idx_sp = np.unique(np.r_[np.arange(0, len(wp_spatial["x_m"]), 2), len(wp_spatial["x_m"]) - 1])
    wave_dict = dict(
        tau=r1(taus, 1),
        height_m=r1(wp_time["height_m"], 2),
        crest1_x_m=r1(crest1_x_m, 1),
        crest1_x_km=r1(crest1_x_m / 1000.0, 3),
        crest2_x_m=r1(crest2_x_m, 1),
        crest2_x_km=r1(crest2_x_m / 1000.0, 3),
        x_m=r1(wp_spatial["x_m"][idx_sp], 1),
        x_km=r1(wp_spatial["x_km"][idx_sp], 3),
        spatial_height_m=r1(wp_spatial["spatial_height_m"][idx_sp], 2),
        peak_height_m=round(float(wp_spatial["peak_height_m"]), 1),
        trough_depth_m=round(float(wp_spatial["trough_depth_m"]), 2),
        speed_m_s=round(c_wave, 2),
        period_s=round(float(wp_spatial["period_s"]), 2),
        wavelength_m=round(float(wp_spatial["wavelength_m"]), 1),
        wavelength_km=round(float(wp_spatial["wavelength_m"]) / 1000.0, 2),
        tau_crest1=round(float(ev["doyle"]), 1),
        tau_crest2=round(float(ev["miller-liftoff"]), 1),
        approx=True,
    )

    tidal_dict = {
        k: (bool(v) if isinstance(v, bool) else round(float(v), 7 if "rg" in k or "gradient" in k else 4))
        for k, v in td.items()
    }

    marks_mission = {
        "depart": round(float(ev["miller-depart"]), 1),
        "landing": round(float(ev["miller-landing"]), 1),
        "wave1": round(float(ev["wave1"]), 1),
        "doyle": round(float(ev["doyle"]), 1),
        "liftoff": round(float(ev["miller-liftoff"]), 1),
        "arrive": round(float(ev["miller-arrive"]), 1),
        "leave": round(float(ev["miller-leave"]), 1),
        "redock": round(float(ev["redock"]), 1),
    }
    marks_rel = {k: round(float(v), 2) for k, v in m.items()}

    # Visual trajectory between parking ring (r=99.21) and Miller orbit (visual r=28.0) for 2-D scope
    u = (taus - ev["miller-depart"]) / max(1.0, ev["redock"] - ev["miller-depart"])
    r_park_vis = float(ex["r_parking_rg"])
    r_mil_vis = 28.0
    log_r_norm = (np.log(r_rg_arr) - math.log(float(ex["r_miller_rg"]))) / (
        math.log(r_park_vis) - math.log(float(ex["r_miller_rg"]))
    )
    r_vis = r_mil_vis + (r_park_vis - r_mil_vis) * np.clip(log_r_norm, 0.0, 1.0)
    theta = 0.45 + u * 2.4 * math.pi
    x_vis = r_vis * np.cos(theta)
    y_vis = r_vis * np.sin(theta)

    return dict(
        frame="Miller's planet excursion (r = 1.0000376 r_g, dt/dτ = 61,362) & 1.2 km tidal waves",
        r_miller_rg=round(float(ex["r_miller_rg"]), 7),
        r_parking_rg=round(float(ex["r_parking_rg"]), 4),
        dil_parking=round(float(ex["dil_parking"]), 5),
        dil_surface=round(float(ex["dil_surface"]), 2),
        descent_tau_s=round(float(ex["descent_tau_s"]), 1),
        surface_tau_s=round(float(ex["surface_tau_s"]), 2),
        ascent_tau_s=round(float(ex["ascent_tau_s"]), 1),
        total_tau_s=round(float(ex["total_tau_s"]), 2),
        total_earth_s=round(float(t_earth_s[-1]), 1),
        tau=r1(taus, 1),
        tau_rel_s=r1(tau_rel, 1),
        x=r1(x_vis, 2),
        y=r1(y_vis, 2),
        r_rg=r1(r_rg_arr, 7),
        x_offset_rg=[float(f"{v:.6g}") for v in x_off_arr],
        dil=r1(dil_arr, 2),
        t_earth=r1(t_earth_s, 1),
        t_earth_s=r1(t_earth_s, 1),
        t_earth_y=r1(t_earth_y, 4),
        marks=marks_mission,
        marks_rel_s=marks_rel,
        wave_profile=wave_dict,
        tidal=tidal_dict,
        transfer=dict(
            coast_tau_s=round(trn["coast_tau_s"], 1), coast_earth_s=round(trn["coast_earth_s"], 1),
            dv_leave_c=round(trn["budget"]["dv1_c"], 4), dv_arrive_c=round(trn["budget"]["dv2_c"], 4),
            energy_to_shed=round(trn["budget"]["energy_to_shed"], 4),
            assist_mass_suns=trn["assist_arrive"]["mass_suns"],
            assist_closest_km=round(trn["assist_arrive"]["r_closest_m"] / 1e3, 0),
            assist_tidal_g=round(trn["assist_arrive"]["tidal_stretch_g"], 2), approx=True,
        ),
        rocking=dict(
            interval_s=round(rw["interval_s"], 1), period_s=round(rw["rocking_period_s"], 1),
            amplitude_deg=round(rw["rocking_amplitude_deg"], 4), b_minus_a_over_c=round(rw["b_minus_a_over_c"], 5),
            bore_speed_m_s=round(rw["bore_speed_m_s"], 1), approx=True,
        ),
        approx=True,
        telemetry=[
            tele("dil", "Time dilation dt/dτ", "×", taus, dil_arr, 0),
            tele("t_earth_y", "Earth time elapsed on excursion", "y", taus, t_earth_y, 2),
            tele("wave_h", "Water height at Ranger", "m", taus, wp_time["height_m"], 1),
        ],
        note=f"To Miller's planet and back: {trn['coast_tau_s'] / DAY:.1f}-day Kerr free falls each way joined by slingshots, and {ex['surface_tau_s'] / 3600:.1f} h on the surface; 23 y 4 mo 8 d pass on Earth (ix_05).",
    )


def track_mann(ev: dict) -> dict:
    kin = ix_06.spin_kinematics()
    sim = ix_06.simulate_spin_docking()
    esc = ix_06.escape_from_mann()

    m_sim = sim["marks"]
    t_latch_sim = float(m_sim["latch"])     # 50.0 s -> ev["spin-dock"]
    t_esc_end = float(esc["t"][-1])         # 140.0 s -> ev["escape"]
    sim_knots = [0.0, t_latch_sim, t_esc_end]
    real_knots = [ev["explosion"], ev["spin-dock"], ev["escape"]]

    # Decimate spin-docking simulation (1901 pts -> ~320 pts) and extend to t_esc_end (post-despin 0 RPM)
    idx_s = np.unique(np.r_[np.arange(0, len(sim["t"]), 6), len(sim["t"]) - 1])
    for mk_t in m_sim.values():
        idx_mk = int(np.argmin(np.abs(sim["t"] - float(mk_t))))
        idx_s = np.unique(np.append(idx_s, idx_mk))

    t_sim_sub = np.append(sim["t"][idx_s], t_esc_end)
    end_ang = np.append(sim["endurance_angle"][idx_s], sim["endurance_angle"][-1])
    ran_ang = np.append(sim["ranger_angle"][idx_s], sim["ranger_angle"][-1])
    end_rpm = np.append(sim["endurance_rpm"][idx_s], 0.0)
    ran_rpm = np.append(sim["ranger_rpm"][idx_s], 0.0)
    err_deg = np.append(sim["error_deg"][idx_s], 0.0)
    tau_spin = retime(t_sim_sub, sim_knots, real_knots)

    spin_marks = {
        "explosion": round(float(ev["explosion"]), 1),
        "match": round(float(retime(float(m_sim["match"]), sim_knots, real_knots)), 1),
        "latch": round(float(ev["spin-dock"]), 1),
        "despin": round(float(retime(float(m_sim["despin"]), sim_knots, real_knots)), 1),
        "escape": round(float(ev["escape"]), 1),
    }

    # Escape pullout series retimed onto [ev["explosion"], ev["spin-dock"], ev["escape"]] (stride 2 -> 200 pts)
    idx_e = np.unique(np.r_[np.arange(0, len(esc["t"]), 2), len(esc["t"]) - 1])
    idx_min = int(np.argmin(esc["alt_m"]))
    idx_e = np.unique(np.append(idx_e, idx_min))
    t_esc_sub = esc["t"][idx_e]
    tau_esc = retime(t_esc_sub, sim_knots, real_knots)
    alt_km_esc = esc["alt_km"][idx_e]
    alt_m_esc = esc["alt_m"][idx_e]
    v_rad_esc = esc["v_radial_m_s"][idx_e]
    thr_g_esc = esc["thrust_g"][idx_e]
    burn_start_tau = round(float(retime(float(esc["burn_start_s"]), sim_knots, real_knots)), 1)
    tau_min_alt = round(float(retime(float(esc["t_min_alt_s"]), sim_knots, real_knots)), 1)

    kin_dict = {k: round(float(v), 4) for k, v in kin.items()}
    spin_docking_dict = dict(
        tau=r1(tau_spin, 2),
        t=r1(t_sim_sub, 2),
        endurance_angle=r1(end_ang, 3),
        ranger_angle=r1(ran_ang, 3),
        endurance_rpm=r1(end_rpm, 2),
        ranger_rpm=r1(ran_rpm, 2),
        error_deg=r1(err_deg, 3),
        marks=spin_marks,
        marks_sim_s={k: round(float(v), 2) for k, v in m_sim.items()},
        kinematics=kin_dict,
        approx=True,
    )
    escape_dict = dict(
        tau=r1(tau_esc, 2),
        t=r1(t_esc_sub, 2),
        alt_km=r1(alt_km_esc, 3),
        alt_m=r1(alt_m_esc, 1),
        v_radial_m_s=r1(v_rad_esc, 2),
        thrust_g=r1(thr_g_esc, 3),
        burn_start_tau=burn_start_tau,
        burn_start_s=round(float(esc["burn_start_s"]), 1),
        min_alt_km=round(float(esc["min_alt_km"]), 3),
        min_alt_m=round(float(esc["min_alt_m"]), 1),
        tau_min_alt=tau_min_alt,
        t_min_alt_s=round(float(esc["t_min_alt_s"]), 2),
        approx=True,
    )

    # Full-phase orbital track spanning [ev["mann-arrive"], ev["slingshot-start"]]
    taus_phase = np.unique(
        np.concatenate([
            np.linspace(ev["mann-arrive"], ev["explosion"], 50, endpoint=False),
            tau_esc,
            np.linspace(ev["escape"], ev["slingshot-start"], 40)[1:],
        ])
    )
    u_ph = (taus_phase - ev["mann-arrive"]) / max(1.0, ev["slingshot-start"] - ev["mann-arrive"])
    theta_ph = -0.3 * math.pi + u_ph * 1.8 * math.pi
    alt_interp = np.where(
        taus_phase < ev["explosion"],
        float(alt_km_esc[0]),
        np.where(
            taus_phase <= ev["escape"],
            np.interp(taus_phase, tau_esc, alt_km_esc),
            float(alt_km_esc[-1]) + 35.0 * ((taus_phase - ev["escape"]) / max(1.0, ev["slingshot-start"] - ev["escape"])),
        ),
    )
    r_vis = 24.0 + 0.52 * alt_interp
    x_vis = -32.0 + r_vis * np.cos(theta_ph)
    y_vis = -18.0 + r_vis * np.sin(theta_ph)

    return dict(
        frame="Mann's planet local orbital frame (km) & 68 RPM spin-docking axis",
        tau=r1(taus_phase, 1),
        x=r1(x_vis, 2),
        y=r1(y_vis, 2),
        alt_km_phase=r1(alt_interp, 2),
        kinematics=kin_dict,
        spin_docking=spin_docking_dict,
        escape=escape_dict,
        spin_tau=spin_docking_dict["tau"],
        endurance_angle=spin_docking_dict["endurance_angle"],
        ranger_angle=spin_docking_dict["ranger_angle"],
        endurance_rpm=spin_docking_dict["endurance_rpm"],
        ranger_rpm=spin_docking_dict["ranger_rpm"],
        error_deg=spin_docking_dict["error_deg"],
        escape_tau=escape_dict["tau"],
        alt_km=escape_dict["alt_km"],
        alt_m=escape_dict["alt_m"],
        v_radial_m_s=escape_dict["v_radial_m_s"],
        thrust_g=escape_dict["thrust_g"],
        marks=spin_marks,
        approx=True,
        telemetry=[
            tele("ranger_rpm", "Ranger spin rate", "RPM", tau_spin, ran_rpm, 1, tau_nd=2),
            tele("error_deg", "Docking alignment error", "°", tau_spin, np.abs(err_deg), 1, tau_nd=2),
            tele("alt_km", "Stratosphere altitude", "km", tau_esc, alt_km_esc, 1, tau_nd=2),
        ],
        note="Mann's planet airlock blowout (68 RPM, 165.5 g at rim), Cooper's PD spin-docking latch, and 1.15 g atmospheric pull-out (engines lit at 34.1 km, lowest point 15.6 km) (ix_06).",
    )


def track_slingshot(ev: dict) -> dict:
    sp = ix_07.slingshot_pass()
    pl = ix_07.cooper_plunge()
    mb = ix_07.mass_drop_boost()

    m_sp = sp["marks"]
    idx_p = _thin(sp["tau"], list(m_sp.values()), keep_every=24)

    tau_sp_sub = sp["tau"][idx_p]
    # 1:1 in time until Brand climbs out; her 19-hour climb is then squeezed (for drawing only) into
    # the seconds before Cooper reaches the horizon, where his timeline leaves for the tesseract.
    sim_knots_sp = [
        0.0,
        float(m_sp["periapsis"]),
        float(m_sp["tars_detach"]),
        float(m_sp["cooper_detach"]),
        float(m_sp["skim_end"]),
        float(sp["tau"][-1]),
    ]
    real_knots_sp = [
        ev["slingshot-start"],
        ev["periapsis"],
        ev["tars-detach"],
        ev["cooper-detach"],
        ev["brand-climb"],
        ev["horizon"],
    ]
    taus = retime(tau_sp_sub, sim_knots_sp, real_knots_sp)
    ok = np.concatenate([[True], np.diff(np.round(taus, 1)) > 0])     # the squeezed climb is sampled sparsely
    idx_p, tau_sp_sub, taus = idx_p[ok], tau_sp_sub[ok], taus[ok]

    r_rg_sub = sp["r_rg"][idx_p]
    x_off_sub = sp["x_offset_rg"][idx_p]
    phi_sub = sp["phi"][idx_p]
    x_rg_sub = sp["x_rg"][idx_p]
    y_rg_sub = sp["y_rg"][idx_p]
    dil_sub = sp["dil"][idx_p]
    t_earth_sub = sp["t_earth"][idx_p]
    t_earth_y_sub = t_earth_sub / YEAR

    # Visual radial scaling so the near-ISCO skim (r ~ 1.000038 r_g) is resolved outside Gargantua's disc
    log_x_norm = (np.log(x_off_sub) - math.log(float(sp["r_periapsis_rg"] - 1.0))) / (
        math.log(float(sp["r_parking_rg"] - 1.0)) - math.log(float(sp["r_periapsis_rg"] - 1.0))
    )
    r_vis = 18.0 + (48.0 - 18.0) * np.clip(log_x_norm, 0.0, 1.0)
    x_vis = r_vis * np.cos(phi_sub)
    y_vis = r_vis * np.sin(phi_sub)

    # Cooper's plunge from cooper-detach to horizon (stride 2 -> 200 points)
    idx_pl = np.unique(np.r_[np.arange(0, len(pl["tau"]), 2), len(pl["tau"]) - 1])
    tau_pl_rel = pl["tau"][idx_pl]
    tau_pl = retime(tau_pl_rel, [0.0, float(pl["tau"][-1])], [ev["cooper-detach"], ev["horizon"]])

    keep_c = taus <= ev["cooper-detach"] + 1e-6
    coop_tau = np.concatenate([taus[keep_c], tau_pl[1:-1]])
    coop_x = np.concatenate([x_off_sub[keep_c], pl["x_offset_rg"][idx_pl][1:-1]])
    coop_dil = np.concatenate([dil_sub[keep_c], pl["dil"][idx_pl][1:-1]])

    plunge_dict = dict(
        tau=r1(tau_pl, 2),
        t_rel_s=r1(tau_pl_rel, 2),
        r_rg=r1(pl["r_rg"][idx_pl], 9),
        x_offset_rg=r1(pl["x_offset_rg"][idx_pl], 9),
        v_radial_c=r1(pl["v_radial_c"][idx_pl], 6),
        r_horizon_rg=round(float(pl["r_horizon_rg"]), 9),
        x_horizon_rg=float(pl["x_horizon_rg"]),
        r_start_rg=round(float(pl["r_start_rg"]), 9),
        x_start_rg=float(pl["x_start_rg"]),
        horizon_tau_s=round(float(pl["horizon_tau_s"]), 3),
        specific_energy=round(float(pl["specific_energy"]), 4),
        specific_ang_mom=round(float(pl["specific_ang_mom"]), 6),
        approx=True,
    )

    marks_mission = {
        "slingshot_start": round(float(ev["slingshot-start"]), 1),
        "periapsis": round(float(ev["periapsis"]), 1),
        "tars_detach": round(float(ev["tars-detach"]), 1),
        "cooper_detach": round(float(ev["cooper-detach"]), 1),
        "brand_climb": round(float(ev["brand-climb"]), 1),
        "horizon": round(float(ev["horizon"]), 1),
    }

    pass_dict = dict(
        tau=r1(taus, 1),
        tau_pass_s=r1(tau_sp_sub, 1),
        x_rg=r1(x_rg_sub, 4),
        y_rg=r1(y_rg_sub, 4),
        r_rg=r1(r_rg_sub, 7),
        x_offset_rg=r1(x_off_sub, 8),
        phi=r1(phi_sub, 4),
        dil=r1(dil_sub, 2),
        t_earth=r1(t_earth_sub, 1),
        t_earth_y=r1(t_earth_y_sub, 4),
        r_periapsis_rg=round(float(sp["r_periapsis_rg"]), 7),
        r_parking_rg=round(float(sp["r_parking_rg"]), 4),
        dil_parking=round(float(sp["dil_parking"]), 5),
        dil_periapsis=round(float(sp["dil_periapsis"]), 2),
        net_earth_cost_s=round(float(sp["net_earth_cost_s"]), 1),
        net_earth_cost_y=round(float(sp["net_earth_cost_s"]) / YEAR, 4),
        baseline_earth_s=round(float(sp["baseline_earth_s"]), 2),
        skimming_fraction=round(float(sp["skimming_fraction"]), 5),
        marks=marks_mission,
        approx=True,
    )

    mass_drop_dict = {
        k: (bool(v) if isinstance(v, bool) else round(float(v), 3))
        for k, v in mb.items()
    }

    return dict(
        frame="Gargantua equatorial slingshot pass (x = r/r_g − 1) & Kerr horizon plunge",
        tau=r1(taus, 1),
        tau_pass_s=r1(tau_sp_sub, 1),
        x=r1(x_vis, 2),
        y=r1(y_vis, 2),
        x_rg=r1(x_rg_sub, 4),
        y_rg=r1(y_rg_sub, 4),
        r_rg=r1(r_rg_sub, 7),
        x_offset_rg=r1(x_off_sub, 8),
        phi=r1(phi_sub, 4),
        dil=r1(dil_sub, 2),
        t_earth=r1(t_earth_sub, 1),
        t_earth_y=r1(t_earth_y_sub, 4),
        r_periapsis_rg=round(float(sp["r_periapsis_rg"]), 7),
        r_parking_rg=round(float(sp["r_parking_rg"]), 4),
        net_earth_cost_s=round(float(sp["net_earth_cost_s"]), 1),
        net_earth_cost_y=round(float(sp["net_earth_cost_s"]) / YEAR, 4),
        marks=marks_mission,
        pass_profile=pass_dict,
        cooper_plunge=plunge_dict,
        mass_drop_boost=mass_drop_dict,
        orbit_changes=dict(
            dive_from_rg=sp["dive_from_rg"], climb_to_rg=sp["climb_to_rg"],
            dive_tau_s=round(sp["dive_tau_s"], 1), dive_earth_s=round(sp["dive_earth_s"], 1),
            skim_tau_s=round(sp["skim_tau_s"], 1), climb_tau_s=round(sp["climb_tau_s"], 1),
            dv_leave_mann_c=round(sp["dv_leave_mann_c"], 4), dv_match_c=round(sp["dv_match_c"], 4),
            dv_climb_c=round(sp["dv_climb_c"], 4), energy_to_shed=round(sp["energy_to_shed"], 4),
            assist_closest_km=round(sp["assist_match"]["r_closest_m"] / 1e3, 0),
            assist_tidal_g=round(sp["assist_match"]["tidal_stretch_g"], 2), approx=True,
        ),
        approx=True,
        telemetry=[
            # Cooper's own path: the pass until he detaches, then his fall (last sample, at r_+, dropped)
            tele("logx", "Height log10(r/r_g − 1), Cooper", "", coop_tau, np.log10(coop_x), 2),
            tele("logdil", "log10 dt/dτ, Cooper", "", coop_tau, np.log10(coop_dil), 2),
            tele("t_earth_y", "Slingshot Earth time (Endurance)", "y", taus, t_earth_y_sub, 2),
        ],
        note=f"Kerr free fall from {sp['dive_from_rg']:.0f} r_g to Miller's depth ({sp['dive_tau_s'] / 3600:.0f} h), a {sp['skim_tau_s'] / 3600:.1f} h skim of the critical orbit, Brand's climb: 51 years on Earth in all; Cooper's fall to r_+ takes 187 s (ix_07).",
    )


def track_tesseract(ev: dict) -> dict:
    tess = ix_08.tesseract_edges()
    morse_stay = ix_08.morse("STAY")
    ws = ix_08.watch_signal("STAY")

    verts_list = [[round(float(c), 1) for c in row] for row in tess["vertices"]]
    edges_list = [[int(i), int(j)] for i, j in tess["edges"]]

    # Pre-rotated projected 4-D -> 2-D frames across [ev["horizon"], ev["rescue"]]
    n_frames = 64
    taus = np.linspace(ev["horizon"], ev["rescue"], n_frames)
    u = (taus - ev["horizon"]) / max(1.0, ev["rescue"] - ev["horizon"])
    frames = []
    cx_path = np.zeros(n_frames)
    cy_path = np.zeros(n_frames)
    for k, (tau_k, uk) in enumerate(zip(taus, u)):
        axw = float(2.0 * math.pi * uk)
        ayw = float(1.35 * math.pi * uk + 0.25)
        azw = float(0.85 * math.pi * uk + 0.15)
        rot = ix_08.rotate4(tess["vertices"], a_xw=axw, a_yw=ayw, a_zw=azw)
        proj = ix_08.project_4d_to_2d(rot["points"])
        cx_path[k] = float(proj["x"][15])
        cy_path[k] = float(proj["y"][15])
        frames.append(
            dict(
                tau=round(float(tau_k), 1),
                a_xw=round(axw, 4),
                a_yw=round(ayw, 4),
                a_zw=round(azw, 4),
                x=r1(proj["x"], 3),
                y=r1(proj["y"], 3),
                w=r1(rot["points"][:, 3], 3),
                scale_4d=r1(proj["scale_4d"], 3),
            )
        )

    # Retime the ITU Morse "STAY" watch waveform onto the watch transmission window
    t_ws_end = float(ws["t_s"][-1])
    tau_ws = retime(ws["t_s"], [0.0, t_ws_end], [ev["watch"], ev["tesseract-close"]])
    pulse_start_tau = retime(ws["pulse_start_s"], [0.0, t_ws_end], [ev["watch"], ev["tesseract-close"]])
    pulse_end_tau = retime(ws["pulse_end_s"], [0.0, t_ws_end], [ev["watch"], ev["tesseract-close"]])

    # Strict monotonic telemetry series for the Morse watch signal across [ev["horizon"], ev["rescue"]]
    tau_sig = np.unique(
        np.concatenate([
            [ev["horizon"], ev["tesseract"]],
            np.linspace(ev["watch"], ev["tesseract-close"], 160),
            [ev["rescue"]],
        ])
    )
    t_rel_sig = np.clip((tau_sig - ev["watch"]) / max(1.0, ev["tesseract-close"] - ev["watch"]), 0.0, 1.0) * t_ws_end
    sig_vals = np.zeros(len(tau_sig), dtype=bool)
    in_watch = (tau_sig >= ev["watch"]) & (tau_sig <= ev["tesseract-close"])
    for p0, p1 in zip(ws["pulse_start_s"], ws["pulse_end_s"]):
        sig_vals |= ((t_rel_sig >= p0) & (t_rel_sig <= p1) & in_watch)
    sig_vals = sig_vals.astype(float)

    tesseract_edges_dict = dict(
        vertices=verts_list,
        edges=edges_list,
        n_vertices=int(tess["n_vertices"]),
        n_edges=int(tess["n_edges"]),
    )
    rotation_params_dict = dict(
        d4=float(ix_08.DEFAULT_D4),
        d3=float(ix_08.DEFAULT_D3),
        pitch_rad=0.38,
        yaw_rad=0.52,
        omega_xw_rad_s=round(2.0 * math.pi / max(1.0, ev["rescue"] - ev["horizon"]), 6),
        omega_yw_rad_s=round(1.35 * math.pi / max(1.0, ev["rescue"] - ev["horizon"]), 6),
        omega_zw_rad_s=round(0.85 * math.pi / max(1.0, ev["rescue"] - ev["horizon"]), 6),
        approx=True,
    )
    morse_list = [dict(on=bool(on), units=int(units)) for on, units in morse_stay]
    watch_signal_dict = dict(
        text=str(ws["text"]),
        unit_s=float(ws["unit_s"]),
        total_units=int(ws["total_units"]),
        total_duration_s=round(float(ws["total_duration_s"]), 2),
        morse=morse_list,
        pulse_start_s=r1(ws["pulse_start_s"], 3),
        pulse_end_s=r1(ws["pulse_end_s"], 3),
        pulse_duration_s=r1(ws["pulse_duration_s"], 3),
        twitch_times_s=r1(ws["twitch_times_s"], 3),
        t_s=r1(ws["t_s"], 3),
        signal=r1(ws["signal"], 1),
        tau=r1(tau_ws, 2),
        pulse_start_tau=r1(pulse_start_tau, 2),
        pulse_end_tau=r1(pulse_end_tau, 2),
        approx=True,
    )

    return dict(
        frame="4-D hypercube SO(4) projection onto 2-D scope (Earth time undefined)",
        tau=r1(taus, 1),
        x=r1(cx_path, 3),
        y=r1(cy_path, 3),
        tesseract_edges=tesseract_edges_dict,
        vertices=verts_list,
        edges=edges_list,
        rotation_params=rotation_params_dict,
        frames=frames,
        morse_stay=morse_list,
        morse=[[bool(on), int(units)] for on, units in morse_stay],
        watch_signal=watch_signal_dict,
        approx=True,
        telemetry=[
            tele("signal", "Watch second-hand ITU Morse ('STAY')", "", tau_sig, sig_vals, 0),
        ],
        note="Inside the 4-D bulk tesseract (16 vertices, 32 edges): Cooper encodes 'STAY' (35 ITU units = 15.75 s) and TARS's quantum data onto Murph's watch (ix_08).",
    )


def track_station(ev: dict) -> dict:
    end_tau = ev["depart-edmunds"] + 3600.0
    spin_raw = ix_09.oneill_spin()
    st_raw = ix_09.station()

    taus = np.linspace(ev["rescue"], end_tau, 120)
    u = (taus - ev["rescue"]) / max(1.0, end_tau - ev["rescue"])
    theta = -0.3 * math.pi + u * 1.2 * math.pi
    x = -6.5 + 14.0 * np.cos(theta)
    y = 2.5 + 14.0 * np.sin(theta)

    # Radial gravity profile from docking hub (0 g) during rescue approach to 1.0 g rim at wake
    u_approach = np.clip((taus - ev["rescue"]) / max(1.0, ev["wake"] - ev["rescue"]), 0.0, 1.0)
    g_cent = np.where(taus < ev["wake"], 0.5 * (1.0 - np.cos(np.pi * u_approach)) * float(spin_raw["centripetal_g"]), float(spin_raw["centripetal_g"]))

    oneill_spin_dict = {k: round(float(v), 5) for k, v in spin_raw.items()}
    idx_r = np.unique(np.r_[np.arange(0, len(st_raw["radial_r_m"]), 4), len(st_raw["radial_r_m"]) - 1])
    idx_b = np.unique(np.r_[np.arange(0, len(st_raw["baseball_t_s"]), 3), len(st_raw["baseball_t_s"]) - 1])

    station_dict = dict(
        name=str(st_raw["name"]),
        radius_m=round(float(st_raw["radius_m"]), 1),
        diameter_m=round(float(st_raw["diameter_m"]), 1),
        length_m=round(float(st_raw["length_m"]), 1),
        surface_area_km2=round(float(st_raw["surface_area_km2"]), 2),
        omega=round(float(st_raw["omega"]), 5),
        rpm=round(float(st_raw["rpm"]), 4),
        rim_speed=round(float(st_raw["rim_speed"]), 2),
        period_s=round(float(st_raw["period_s"]), 2),
        rim_g=round(float(st_raw["rim_g"]), 4),
        radial_r_m=r1(st_raw["radial_r_m"][idx_r], 1),
        radial_g=r1(st_raw["radial_g"][idx_r], 4),
        baseball=dict(
            t_s=r1(st_raw["baseball_t_s"][idx_b], 2),
            x_m=r1(st_raw["baseball_x_m"][idx_b], 2),
            y_m=r1(st_raw["baseball_y_m"][idx_b], 2),
            alt_m=r1(st_raw["baseball_alt_m"][idx_b], 2),
        ),
        approx=True,
    )

    return dict(
        frame="Saturn orbit & Cooper Station O'Neill cylinder (R = 1.6 km, 0.748 RPM -> 1.00 g)",
        tau=r1(taus, 1),
        x=r1(x, 2),
        y=r1(y, 2),
        oneill_spin=oneill_spin_dict,
        station=station_dict,
        radius_m=station_dict["radius_m"],
        diameter_m=station_dict["diameter_m"],
        length_m=station_dict["length_m"],
        rpm=station_dict["rpm"],
        rim_speed_m_s=station_dict["rim_speed"],
        period_s=station_dict["period_s"],
        approx=True,
        telemetry=[
            tele("g_cent", "Gravity Cooper feels", "g", taus, g_cent, 2),
        ],
        note="Cooper wakes aboard Cooper Station (R = 1,600 m, L = 16 km, 0.748 RPM for 1.00 g) at age 124 by Earth's calendar, reunites with Murph, and departs for Edmunds' planet (ix_09).",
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
# Schema, physics verification & invariant validation
# ---------------------------------------------------------------------------
def verify_clock_numbers(d: dict) -> tuple[float, float, float]:
    """Compute and verify the Miller excursion Earth time and slingshot net Earth cost from d['clock']."""
    ev = {e["id"]: e["tau"] for e in d["events"]}
    clk = d["clock"]

    t_mil_dep = _sample_clock_t(clk, ev["miller-depart"])
    t_mil_redock = _sample_clock_t(clk, ev["redock"])
    dt_miller_earth_s = t_mil_redock - t_mil_dep

    # The Endurance's full pass (Brand's clock) must cost 51 y net of the parking-orbit baseline, and
    # Cooper's clock must follow that pass exactly until he detaches.
    pp = d["tracks"]["slingshot"]["pass_profile"]
    dil_park = float(circular_dilation(endurance_parking_radius(GARGANTUA_DELTA), GARGANTUA_DELTA))
    slg_net_cost_s = float(pp["t_earth"][-1]) - dil_park * float(pp["tau_pass_s"][-1])
    t_slg_start = _sample_clock_t(clk, ev["slingshot-start"])
    t_detach = _sample_clock_t(clk, ev["cooper-detach"])
    pass_at_detach = float(np.interp(ix_07.slingshot_pass()["marks"]["cooper_detach"], pp["tau_pass_s"], pp["t_earth"]))
    if abs((t_detach - t_slg_start) - pass_at_detach) > 0.01 * YEAR:
        raise ValueError("Cooper's clock does not follow the slingshot pass up to his detach")
    slg_rel_err = abs(slg_net_cost_s - SLINGSHOT_COST_S) / SLINGSHOT_COST_S
    return dt_miller_earth_s, slg_net_cost_s, slg_rel_err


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

    # Clock arrays aligned, monotonic, and matching Miller / Slingshot physics requirements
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

    dt_miller_earth_s, slg_net_cost_s, slg_rel_err = verify_clock_numbers(d)
    assert abs(dt_miller_earth_s - ROMILLY_WAIT_S) <= DAY, (
        f"Miller Earth elapsed time {dt_miller_earth_s} differs from ROMILLY_WAIT_S ({ROMILLY_WAIT_S}) by > 1 day"
    )
    assert fmt_duration(dt_miller_earth_s) == "23 y 4 mo 8 d", (
        f"Expected Miller Earth time '23 y 4 mo 8 d', got {fmt_duration(dt_miller_earth_s)!r}"
    )
    assert slg_rel_err <= 0.005, (
        f"Slingshot net cost {slg_net_cost_s / YEAR:.4f} y outside 0.5% of 51 y (rel_err={slg_rel_err:.4%})"
    )

    # Captions sorted and speakers valid
    allowed_who = {"Narration", "Cooper", "Brand", "TARS", "Romilly", "Doyle", "Mann", "Murph", "CASE"}
    cap_taus = [c["tau"] for c in d["captions"]]
    assert cap_taus == sorted(cap_taus) and cap_taus[0] >= 0.0 and cap_taus[-1] <= tau_end, "captions out of order or range"
    for c in d["captions"]:
        assert c["who"] in allowed_who, f"invalid caption speaker {c['who']}"

    # Tracks present for all 9 scenes, aligned arrays, monotonic tau, valid telemetry
    expected_scenes = {"launch", "solar", "wormhole", "gargantua", "miller", "mann", "slingshot", "tesseract", "station"}
    T = d["tracks"]
    assert set(T.keys()) == expected_scenes, f"tracks keys mismatch: {set(T.keys())}"

    def check_aligned_monotonic(label: str, obj: dict, tau_key: str, val_keys: tuple[str, ...]) -> None:
        taus = obj[tau_key]
        n = len(taus)
        assert n >= 2, f"{label}.{tau_key} must have at least 2 points"
        assert all(b > a for a, b in zip(taus, taus[1:])), f"{label}.{tau_key} not strictly increasing"
        for vk in val_keys:
            assert vk in obj, f"{label} missing {vk}"
            assert len(obj[vk]) == n, f"{label}.{vk} length {len(obj[vk])} != {n}"

    for sname, tr in T.items():
        check_aligned_monotonic(f"tracks.{sname}", tr, "tau", ("x", "y"))
        assert "telemetry" in tr and len(tr["telemetry"]) >= 1, f"{sname} missing telemetry"
        for sr in tr["telemetry"]:
            check_aligned_monotonic(f"tracks.{sname}.telemetry.{sr['key']}", sr, "tau", ("v",))
            assert 0.0 <= sr["tau"][0] and sr["tau"][-1] <= tau_end, (sname, sr["key"])
            assert all(math.isfinite(x) for x in sr["v"]), (sname, sr["key"])

    # Per-scene rich array alignment checks
    check_aligned_monotonic("tracks.launch", T["launch"], "tau", ("alt_km", "downrange_km", "speed", "accel_g", "pitch_deg"))
    check_aligned_monotonic("tracks.launch.ascent", T["launch"]["ascent"], "tau", ("t", "alt_km", "downrange_km", "speed", "accel_g", "pitch_deg"))
    check_aligned_monotonic("tracks.launch.rendezvous", T["launch"]["rendezvous"], "tau", ("t", "x_m", "y_m", "range_m", "range", "range_rate"))
    check_aligned_monotonic("tracks.solar", T["solar"], "tau", ("x_au", "y_au", "earth_x_au", "earth_y_au", "mars_x_au", "mars_y_au", "saturn_x_au", "saturn_y_au"))
    check_aligned_monotonic("tracks.wormhole", T["wormhole"], "tau", ("l_m", "r_m", "z_m", "l_km", "r_km", "z_km"))
    check_aligned_monotonic("tracks.wormhole.embedding", T["wormhole"]["embedding"], "l_m", ("r_m", "z_m", "l_km", "r_km", "z_km"))
    lens = T["wormhole"]["lens"]
    assert len(lens["keyframes"]) >= 5
    for kf in lens["keyframes"]:
        assert len(kf["side"]) == len(kf["psi"]) > 50
    assert T["gargantua"]["render"]["src"].startswith("data:image/png;base64,")
    check_aligned_monotonic("tracks.gargantua", T["gargantua"], "tau", ("x_rg", "y_rg", "r_rg", "dil"))
    check_aligned_monotonic("tracks.gargantua.disk_profile", T["gargantua"]["disk_profile"], "r_rg", ("r_m", "temperature_k", "brightness"))
    for ok_name, orb in T["gargantua"]["planet_orbits"].items():
        assert len(orb["x_rg"]) == len(orb["y_rg"]) > 10, ok_name
    check_aligned_monotonic("tracks.miller", T["miller"], "tau", ("r_rg", "dil", "t_earth", "t_earth_y"))
    check_aligned_monotonic("tracks.miller.wave_profile", T["miller"]["wave_profile"], "tau", ("height_m", "crest1_x_m", "crest2_x_m"))
    check_aligned_monotonic("tracks.miller.wave_profile.spatial", T["miller"]["wave_profile"], "x_m", ("x_km", "spatial_height_m"))
    check_aligned_monotonic("tracks.mann.spin_docking", T["mann"]["spin_docking"], "tau", ("endurance_angle", "ranger_angle", "endurance_rpm", "ranger_rpm", "error_deg"))
    check_aligned_monotonic("tracks.mann.escape", T["mann"]["escape"], "tau", ("alt_km", "alt_m", "v_radial_m_s", "thrust_g"))
    check_aligned_monotonic("tracks.slingshot", T["slingshot"], "tau", ("x_rg", "y_rg", "r_rg", "dil", "t_earth", "t_earth_y"))
    check_aligned_monotonic("tracks.slingshot.cooper_plunge", T["slingshot"]["cooper_plunge"], "tau", ("r_rg", "x_offset_rg", "v_radial_c"))
    assert len(T["tesseract"]["tesseract_edges"]["vertices"]) == 16 and len(T["tesseract"]["tesseract_edges"]["edges"]) == 32
    assert len(T["tesseract"]["frames"]) == len(T["tesseract"]["tau"])
    assert len(T["tesseract"]["watch_signal"]["t_s"]) == len(T["tesseract"]["watch_signal"]["signal"]) > 4
    check_aligned_monotonic("tracks.station.station", T["station"]["station"], "radial_r_m", ("radial_g",))
    check_aligned_monotonic("tracks.station.station.baseball", T["station"]["station"]["baseball"], "t_s", ("x_m", "y_m", "alt_m"))

    # Code entries contiguous in tau with no gaps
    cs = d["code"]
    assert 12 <= len(cs) <= 18, f"expected ~12-16 code entries, got {len(cs)}"
    assert cs[0]["tau_start"] == 0.0 and abs(cs[-1]["tau_end"] - tau_end) < 1e-6, "code entries do not span [0, tau_end]"
    for c in cs:
        for req_k in ("tau_start", "tau_end", "module", "func", "file", "line0", "lines", "steps", "title", "equation_html", "explain"):
            assert req_k in c, f"code entry missing {req_k}"
        assert len(c["lines"]) >= 4 and len(c["steps"]) >= 1, f"code entry {c['func']} has empty lines/steps"
    for a, b in zip(cs, cs[1:]):
        assert a["tau_end"] == b["tau_start"] and a["tau_start"] < a["tau_end"], (a["func"], b["func"])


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
    dt_miller_earth_s, slg_net_cost_s, slg_rel_err = verify_clock_numbers(data)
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
        f"verified clock: Miller excursion Earth time = {fmt_duration(dt_miller_earth_s)} "
        f"(error {abs(dt_miller_earth_s - ROMILLY_WAIT_S):.2f} s <= 1 day); "
        f"slingshot net cost = {slg_net_cost_s / YEAR:.4f} y ({fmt_duration(slg_net_cost_s)}, error {slg_rel_err * 100:.4f}% <= 0.5%)"
    )
    print(
        f"wrote {out.relative_to(REPO)} ({out.stat().st_size / 1e6:.2f} MB, JSON {len(blob) / 1e6:.2f} MB): "
        f"{len(data['events'])} events, {len(data['captions'])} captions, "
        f"{len(data['code'])} physics steps, playback {data['timemap'][-1][1]:.0f} s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

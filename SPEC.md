# Interstellar Explained: build spec

This is the shared contract for everyone building this repo. Read it in full before you change anything.

## Goal

Build a sibling project to `../apollo-11-explained` (read it: same author, same structure, same
quality bar) for **Cooper's whole mission in *Interstellar* (2014)**, from launch off Earth through
the wormhole, Miller's planet, Mann's planet, the Gargantua slingshot and the tesseract, to waking on
Cooper Station. There are two parts:

1. **`explained/`**: Python physics walkthroughs, one module per mission phase. Each one computes the
   real physics behind that phase (Kerr black hole time dilation, Lambert transfer, wormhole geometry,
   spin docking...), prints a short narrated walkthrough, and saves figures to `explained/figures/`.
   They mirror `../apollo-11-explained/explained/*.py` in style: a module docstring that explains, typed
   functions, `main()` printing a walkthrough, `if __name__ == "__main__": main()`.
2. **`explained/live/`**: a single self-contained offline HTML "mission replay" viewer, built by
   `explained/live/build.py` from the module outputs. It mirrors `../apollo-11-explained/explained/live/`
   (copy and adapt its infrastructure: fonts, CSS, transport/scrubber, canvas + FX helpers, HUD strip
   charts, smoke test). Output: `explained/live/interstellar_live.html`.

## Decisions already made (do not revisit)

- **The master clock is Cooper's own proper time `tau`** (seconds since launch), not Earth time. Earth
  time `t(tau)` is derived by integrating the time-dilation factor `dt/dtau`. The whole point of the viewer
  is to show these two clocks running apart.
- **Right-hand panels:** (a) a **Clocks** panel in place of Apollo's DSKYs; (b) a **Physics** panel in place
  of Apollo's AGC code panel, showing the Python that computes the current physics, with tabs
  "Python" | "Equation" and a plain-language explanation.
- **No film audio, images, logos or verbatim dialogue.** The voice strip becomes **paraphrased captions**
  ("Brand: one hour here is seven years back on Earth" is a paraphrase of a fact and is fine; do not
  transcribe dialogue). Numbers stated in the film are facts and can be cited.
- Every value that is not stated in the film or computed by a module carries `approx: true` in the data
  and is called "approx" in the UI, as Apollo's viewer does.
- Sources to cite: the film (2014) and Kip Thorne, *The Science of Interstellar* (2014).
- Licence: MIT for everything (all of it is original work).
- Python 3.14 venv at `.venv/` (`.venv/bin/python`). Dependencies: numpy, scipy, matplotlib, pytest
  **only**. No network access is needed. Front end: vanilla JS in the same style as Apollo (one IIFE scope,
  files concatenated in name order by `build.py`), no frameworks, no CDN; it must work from `file://`.

## Shared physics: `explained/common.py` (already written; do not change its existing API)

Constants (SI): `G, C, M_SUN, AU, YEAR, DAY, HOUR, G0, MU_SUN, MU_EARTH, R_EARTH, A_EARTH, A_MARS,
A_SATURN, MU_SATURN, R_SATURN`. Gargantua: `M_GARG, RG_GARG` (GM/c², about 1 AU), `TG_GARG` (GM/c³, about 493 s),
`GARGANTUA_DELTA = 1.3e-14` (spin a = 1 − delta). Film facts: `MILLER_DILATION` (about 61,362, i.e. 1 h = 7 y),
`ROMILLY_WAIT_S` (23 y 4 mo 8 d), `SLINGSHOT_COST_S` (51 y), `SATURN_TRIP_S` (2 y), `ENDURANCE_SPIN_RPM` (68),
`COOPER_FINAL_AGE_Y` (124), `MURPH_AGE_AT_LAUNCH_Y` (10), `TOM_AGE_AT_LAUNCH_Y` (15), `ROMILLY_AGED_S` (approx).
Kerr helpers (geometric units M = 1, spin passed as `delta`): `r_horizon, r_photon_prograde, r_isco_prograde,
circular_dilation(r, delta)`, `circular_omega`, `solve_circular_radius_for_dilation(target, delta)`,
`endurance_parking_radius()` (about 99.2 r_g, dilation 1.0154), `fmt_duration`.
Verified: Miller's orbit is at r = 1.0000376 r_g (just outside the ISCO at 1.0000373), dilation 61,362, and
its orbital period is 1.72 h by a far-away clock, which matches Thorne's 1.7 h.

You may **add** helpers to `common.py` only if you are the module-A builder; module-B builders must not edit
it (put shared helpers in your own module).

## Physics modules (`explained/ix_NN_*.py`)

Each module: a docstring explaining the physics and which film moment it covers; public functions below
(return plain dicts of numpy arrays/floats, SI units unless a key name says otherwise, e.g. `_km`, `_rg`,
`_deg`); `main()` prints a ~20–40 line narrated walkthrough with the key numbers and saves 1–2 figures
named `figures/ix_NN_<name>.png` (matplotlib, dark style, readable labels, `matplotlib.use("Agg")`).
Each has a `explained/tests/test_ix_NN_*.py` with physics sanity checks. Durations not stated in the
film are module-level constants with an `# approx` comment.

| Module | Phase | Required public functions (names are binding; add more if useful) |
|---|---|---|
| `ix_00_relativity.py` | Prologue: clocks | `lorentz_gamma(v)`, `schwarzschild_static_dilation(r_rg)`, `earth_time(tau, dil)` (cumulative trapezoid, returns `t` with `t[0]=0`), `dilation_table()` (dict of named places to dilation: Earth orbit, Endurance parking, Mann's planet, Miller's planet, ISCO); figure: dilation vs radius, Schwarzschild vs Gargantua, log axes, with places marked |
| `ix_01_launch.py` | Ranger launch, docking with Endurance in low Earth orbit | `simulate_ranger_launch()` returns `t, alt_km, downrange_km, speed, accel_g, pitch_deg, stages[{id,t,label}]` (2-D gravity turn, multi-stage, to a ~400 km circular orbit, approx vehicle); `simulate_endurance_rendezvous()` returns `t, x_m, y_m` (Clohessy–Wiltshire LVLH, Ranger relative to Endurance), `range_m, range_rate`, `marks{}` ending in docking |
| `ix_02_saturn_transfer.py` | Two years to Saturn | `lambert(r1, r2, tof, mu, prograde=True)` (universal variables); `saturn_transfer(tof=SATURN_TRIP_S)` returns heliocentric `t, x_au, y_au` of the Endurance, plus `earth_x_au/earth_y_au`, `mars_*`, `saturn_*` positions on the same `t`, `v_inf_depart, v_inf_arrive, c3, dv_from_leo, hohmann_tof` (circular coplanar planets; Saturn phased to meet the craft); figure |
| `ix_03_wormhole.py` | Through the wormhole near Saturn | Ellis-type wormhole r(l) = sqrt(rho² + l²) with throat radius `RHO_M = 1000 # approx`: `embedding_profile()` returns `l, r, z`; `transit(v=...)` returns `t, l, r`; `deflection_angle(b)` (null geodesic bending vs impact parameter, numeric integral) and `lensing_rays()` (a fan of rays for drawing, each with `x, y` polylines and `side` = which universe it ends in); figure: embedding diagram plus lensing |
| `ix_04_gargantua.py` | Gargantua system | `gargantua_radii()` returns horizon, photon, ISCO, Miller, Endurance parking (r_g and metres); `miller_orbit()` returns radius, dilation, far/local period; `planet_orbits()` returns illustrative orbits for Miller, Mann, Edmunds and the Endurance parking orbit (`x_rg, y_rg` polylines, `approx` flags; Mann's is a long ellipse per Thorne); `disk_profile()` (radii/temperature-ish brightness for drawing the accretion disk, approx); figure: to-scale radii diagram plus dilation curve |
| `ix_05_miller.py` | Miller's planet | `excursion_profile()` returns `tau, dil, t_earth` from the Ranger leaving the Endurance to re-docking, with `marks{depart, landing, wave1, doyle, liftoff, redock}` (Cooper-time seconds from departure). The dilation ramps smoothly (log-space) between the parking value and `MILLER_DILATION` during descent and ascent; the **surface duration is solved so the Earth-time total equals `ROMILLY_WAIT_S` exactly**. Also `tidal_estimate()` (Newtonian tidal acceleration across the planet vs its gravity, labelled as an estimate) and `wave_profile(tau)` (a ~1.2 km wave train for drawing, approx) |
| `ix_06_mann.py` | Mann's planet, the explosion, the spin docking | `spin_kinematics(rpm=68, radius_m=RING_R # approx)` returns omega, rim speed, centripetal g; `simulate_spin_docking()` returns `t, endurance_angle, ranger_angle, endurance_rpm, ranger_rpm, error_deg` plus `marks{match, latch, despin}` (Ranger spins up to match with a PD controller, latches, then both despin); `escape_from_mann()` returns an illustrative altitude vs time as the docked engines pull the Endurance out of a decaying orbit |
| `ix_07_slingshot.py` | Gargantua slingshot, TARS and Cooper detach | `slingshot_pass()` returns `tau, t_earth, dil, r_rg, phi, x_rg, y_rg` for a dive near Gargantua whose **Earth-time cost (minus what the same Cooper-time would cost in the parking orbit) is `SLINGSHOT_COST_S` ± 0.5%**, plus `marks{periapsis, tars_detach, cooper_detach}`. Preferred: equatorial Kerr geodesic integration (use x = r − 1 style variables to keep precision near r ≈ 1); acceptable fallback, clearly documented: a smooth dive r(tau) with dilation from `circular_dilation`, depth and duration solved for 51 y (about 7.3 h at Miller depth). Also `cooper_plunge()` (r(tau) to the horizon, finite proper time) and `mass_drop_boost(m_endurance, m_ranger, m_lander)` (Δv from shedding mass, the "leave something behind" law; masses approx) |
| `ix_08_tesseract.py` | The tesseract | `tesseract_edges()`, `rotate4(points, a_xw, a_yw, a_zw)`, `project_4d_to_2d(points, d4, d3)` for drawing a rotating hypercube; `morse(text)` returning `[(on: bool, units: int), ...]` (standard ITU timing: dot 1, dash 3, gap 1, letter gap 3, word gap 7); `watch_signal(text, unit_s)` returning second-hand twitch times; worked example: "STAY" from the books |
| `ix_09_cooper_station.py` | Cooper Station | `oneill_spin(radius_m, g_target=1.0)` returns omega, rpm, rim speed; `station()` with approx dimensions; `final_ages(t_earth_total_s, tau_total_s, cooper_age_final_y=124)` returns Cooper's implied age at launch, and Murph's and Tom's ages at the end |

Also: `explained/mission.py` (runs every module's `main()` in order, with `--list`, `--only`, like Apollo's),
`explained/README.md` (module guide, table like Apollo's), `explained/requirements.txt`
(numpy, scipy, matplotlib), `requirements-dev.txt` (`-r requirements.txt`, pytest), `pytest.ini`,
`conftest.py` (adds `explained/` to `sys.path`).

## Mission timeline (Cooper time `tau`)

Values marked † are approx (film gives no number). The Miller and slingshot internals come from ix_05 and ix_07.

| id | tau | label |
|---|---|---|
| launch | 0 | Ranger lifts off from the NASA base |
| orbit | 9 min † | Orbit |
| endurance-dock | 3 h † | Ranger docks with the Endurance |
| depart-earth | 6 h † | Endurance leaves Earth orbit |
| hypersleep | 1 d † | Crew into hypersleep |
| saturn | 2 y (film) | Arrival at Saturn |
| wormhole-enter | +3 d † | Into the wormhole |
| wormhole-exit | +10 min † | Out near Gargantua |
| parking | +2 d † | Endurance parks in orbit about 99 r_g out (ix_04) |
| miller-depart … redock | from ix_05 | Ranger to Miller's planet: landing, first wave, Doyle lost, liftoff, back to a Romilly 23 years older |
| choose-mann | +2 h † | Fuel for one more planet: Mann's |
| mann-arrive | +60 d † | Arrive at Mann's planet |
| mann-wake | +3 h † | Mann revived |
| betrayal | +1 d † | Mann's attack on Cooper; Mann's data is fake |
| kipp | +1 h † | Romilly killed at KIPP |
| explosion | +2 h † | Mann's docking attempt blows a hole in the Endurance |
| spin-dock | +10 min † | Cooper matches the 68 RPM spin and docks (ix_06) |
| escape | +20 min † | Pulling the Endurance out of Mann's orbit |
| slingshot-start | +1 d † | Fall toward Gargantua |
| periapsis, tars-detach, cooper-detach | from ix_07 | Slingshot: 51 years pass on Earth; TARS and Cooper drop away |
| horizon | from ix_07 | Cooper crosses the horizon |
| tesseract | +5 min † | Inside the tesseract (Earth time undefined here) |
| watch | +30 min † | Quantum data to Murph through the watch |
| tesseract-close | +20 min † | The tesseract closes |
| rescue | +1 d † | Found near Saturn by a Cooper Station ranger |
| wake | +3 d † | Wakes on Cooper Station: 124 years old |
| murph | +2 d † | Reunion with Murph |
| depart-edmunds | +1 d † | Cooper takes a ranger toward Edmunds' planet |

Earth time `t(tau)`: dilation 1 before the wormhole; `endurance_parking` dilation while parked or
transiting in the Gargantua system; ix_05 profile on the Miller excursion; Mann's planet: the ix_04/ix_00
value for Mann's orbit; ix_07 profile on the slingshot; **undefined from `horizon` to `rescue`** (show "—"
and "outside time"); at `rescue` Earth time resumes at (Earth time at the end of the slingshot pass + 1 y †).
Cooper's age at launch is then implied by 124 y at `wake` (ix_09 `final_ages`), and is approx.

Phases (scene, playback seconds at 1×, total about 6.5 min):
`launch` (launch, 30), `to-saturn` (solar, 30), `wormhole` (wormhole, 30), `gargantua` (gargantua, 20),
`miller` (miller, 70), `return` (gargantua: Romilly, the choice, transit to Mann; 25), `mann` (mann, 60),
`slingshot` (slingshot, 50), `tesseract` (tesseract, 40), `station` (station, 35).

## Viewer data (`D`, embedded JSON); document it fully in `explained/live/DATA.md`

```
meta:     {title, subtitle, cooper_age0_y, cooper_age0_approx, murph_age0_y, tom_age0_y, sources[]}
timemap:  [[tau_s, play_s], ...]       strictly increasing in both; dense around events
clock:    {tau[], t[], dil[], undefined: [{tau0, tau1}]}   t = Earth s since launch (null inside undefined windows)
phases:   [{id, name, tau_start, tau_end, scene}]
events:   [{id, tau, label, short, note, approx}]
captions: [{tau, who, text, approx}]    paraphrased; who in Narration|Cooper|Brand|TARS|Romilly|Doyle|Mann|Murph|CASE
people:   [{id, name, age0_y, clock: "earth"|"cooper", approx}]   Murph, Tom, Cooper; Professor Brand dies on Earth (event in captions)
code:     [{tau_start, tau_end, module, func, file, line0, lines[], steps[], title, equation_html, explain}]
tracks:   {launch:{}, solar:{}, wormhole:{}, gargantua:{}, miller:{}, mann:{}, slingshot:{}, tesseract:{}, station:{}}
```
Rename Apollo's `get` to `tau` throughout. Deep links: `#<event-id>`, `#t=<playback s>`, `#tau=<seconds>`.

## Viewer UI

Layout as Apollo (header with clocks, mission progress bar; left: trajectory canvas plus event strip plus caption
strip; right: Clocks panel above Physics panel; bottom: transport with phase bands and event ticks). Header: brand
"Interstellar Explained" / "Cooper's mission, Endurance"; **Cooper's clock** (big, `Y d HH:MM:SS`) and **Earth**
(`23 y 4 mo 8 d` style); phase "n of 10" plus current event.

**Clocks panel:** two big readouts (Cooper / Earth), the live dilation factor `dt/dtau` with a log meter from 1 to 1e5
and a line "1 hour for Cooper = X on Earth"; ages: Murph, Tom (Earth clock), Cooper biological (Cooper clock),
Cooper by the calendar (Earth clock); inside the tesseract window the Earth readouts show "—" and "outside time".

**Physics panel:** module/function title, file:line, the Python source excerpt (pulled with `inspect` from the
modules, like Apollo's `py_excerpt`) with a stepping highlight, an "Equation" tab (HTML/Unicode, no MathJax),
and an explanation paragraph.

Palette: keep Apollo's dark navy panels and fonts; accent amber (Gargantua's disk), secondary ice blue; alarm red for
dangers (wave, explosion). Keyboard and transport exactly as Apollo (Space, arrows, 1–4, F, Esc, ?), with M removed
since there's no audio.

## Commands that must work

```bash
.venv/bin/python explained/mission.py                 # all walkthroughs, writes figures
cd explained && ../.venv/bin/python -m pytest tests -q
.venv/bin/python explained/live/build.py              # writes explained/live/interstellar_live.html
.venv/bin/python explained/live/smoke.py              # headless Chrome: every event + default load, canvas ink > threshold, no JS errors
```
Chrome: `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`.

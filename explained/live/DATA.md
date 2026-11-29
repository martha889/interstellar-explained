# Interstellar Explained Live Viewer Data Schema (`D`)

The mission replay viewer (`explained/live/interstellar_live.html`) embeds a single JSON payload inside `<script id="mission-data" type="application/json">`, parsed into the global `D` object by `00-core.js` (with `T = D.tracks`, `EVENTS = D.events`, `EV = {id: event}`).

All mission timestamps `tau` are **Cooper's proper time in seconds since launch** (`tau = 0`). Earth coordinate time `t` is derived by integrating the relativistic time-dilation factor `dt/dtau` using `ix_00_relativity.earth_time()`. Values not stated in the film or computed directly from a film-stated fact carry `approx: true`.

---

## Top-Level Keys of `D`

| Key | Shape / Type | Units | `approx` | Description |
|---|---|---|---|---|
| `meta` | `object` | years (`_y`) | `cooper_age0_approx: true` | Page metadata, initial ages at launch, wake ages from `ix_09.final_ages()`, and cited references. |
| `timemap` | `[[tau_s, play_s], ...]` | `[s, s]` | — | Piecewise-linear mapping between Cooper's proper time `tau_s` (s) and 1× playback time `play_s` (s, `390.0 s` total). Strictly increasing in both columns and dense around short-duration events inside multi-day/year phases. |
| `clock` | `{tau[], t[], dil[], undefined: [{tau0, tau1}]}` | `tau`: s, `t`: Earth s (`null` inside `undefined`), `dil`: dimensionless (`dt/dtau`) | — | Aligned relativistic clock arrays built from `ix_00.dilation_table()`, `common.endurance_parking_radius()`, `ix_05.excursion_profile()`, `ix_07.slingshot_pass()` (Cooper rides it until `cooper-detach`) and `ix_07.cooper_plunge()` (his fall, where `dil` diverges at the horizon). Cooper's far-away Earth reading is shown until it reaches the date the Endurance (Brand) finishes the full 51-year pass, about 6 s before the horizon; from there to `rescue` `t` is `null` and the UI displays `"—"` and `"outside time"`. At `rescue`, `t` resumes at Brand's pass-end date + 1 y (approx). |
| `phases` | `[{id, name, tau_start, tau_end, scene, playback_s}]` | `tau_*`: s, `playback_s`: s | — | 10 contiguous mission phases covering `[0, TAU_END]`, mapping each interval to one of the 9 canvas scenes (`launch`, `solar`, `wormhole`, `gargantua`, `miller`, `mann`, `slingshot`, `tesseract`, `station`). |
| `events` | `[{id, tau, label, short, note, approx}]` | `tau`: s | `approx: bool` | 39 sorted mission milestones along Cooper's proper time `tau`. Deep-linkable via `#<event-id>`, `#t=<play_s>`, or `#tau=<seconds>`. Event `tau` values for `miller-arrive`, `miller-landing`, `wave1`, `doyle`, `miller-liftoff`, `miller-leave`, `redock` come from `ix_05.excursion_profile()["marks"]`; `periapsis` (arrival on the critical orbit), `tars-detach`, `cooper-detach`, `brand-climb` from `ix_07.slingshot_pass()["marks"]`; and `horizon` from `cooper-detach + ix_07.cooper_plunge()["tau"][-1]`. |
| `captions` | `[{tau, who, text, approx}]` | `tau`: s | `approx: bool` | Paraphrased mission moments and physics facts sorted by `tau` (no verbatim film dialogue). `who` is one of `Narration`, `Cooper`, `Brand`, `TARS`, `Romilly`, `Doyle`, `Mann`, `Murph`, `CASE`. |
| `people` | `[{id, name, age0_y, clock: "earth"\|"cooper", approx}]` | `age0_y`: years | `approx: bool` | Crew and family age definitions (`murph`: `10.0 y`, `approx: false`; `tom`: `15.0 y`, `approx: false` on `"earth"` clock; `cooper`: `46.44 y`, `approx: true` on `"cooper"` biological clock and `"earth"` calendar clock). |
| `code` | `[{tau_start, tau_end, module, func, file, line0, lines[], steps[], title, equation_html, explain}]` | `tau_*`: s, `line0`: 1-based line number, `steps[]`: 0-based line indices | — | 16 contiguous Physics-panel excerpts spanning `[0, TAU_END]` with no gaps, pulled via `inspect` (`py_excerpt()`) from `explained/ix_00_relativity.py` .. `ix_09_cooper_station.py`. |
| `tracks` | `{launch, solar, wormhole, gargantua, miller, mann, slingshot, tesseract, station}` | per scene (below) | per scene | Rich per-scene physics trajectories, polylines, marks, and HUD strip-chart telemetry produced by `track_<scene>()` in `explained/live/build.py`. |

---

## `D.meta` Fields

| Field | Type | Units | `approx` | Description |
|---|---|---|---|---|
| `title` | `string` | — | `false` | Viewer title (`"Interstellar Explained: Cooper's mission, live"`). |
| `subtitle` | `string` | — | `false` | Header subtitle (`"Cooper's mission, Endurance"`). |
| `cooper_age0_y` | `number` | years | `true` | Cooper's implied age at launch (`~46.44 y`), computed by `ix_09.final_ages()` from `COOPER_FINAL_AGE_Y = 124.0` minus elapsed Earth years at `wake`. |
| `cooper_age0_approx` | `boolean` | — | `true` | Always `true` (film states 124 y at wake, not launch age). |
| `cooper_final_age_y` | `number` | years | `false` | Cooper's Earth-calendar age at `wake` (`124.0 y`, film-stated). |
| `cooper_bio_age_at_wake_y` | `number` | years | `true` | Cooper's biological proper age at `wake` (`cooper_age0_y + tau_wake / YEAR ≈ 48.62 y`). |
| `murph_age0_y` | `number` | years | `false` | Murph's age at launch (`10.0 y`, film-stated). |
| `murph_age_at_wake_y` | `number` | years | `true` | Murph's age on Earth's clock when Cooper wakes (`~87.56 y`). |
| `tom_age0_y` | `number` | years | `false` | Tom's age at launch (`15.0 y`, film-stated). |
| `tom_age_at_wake_y` | `number` | years | `true` | Tom's age on Earth's clock when Cooper wakes (`~92.56 y`). |
| `t_earth_at_wake_y` | `number` | years | `true` | Total Earth coordinate time elapsed from launch to `wake` (`~77.56 y`). |
| `tau_at_wake_y` | `number` | years | `true` | Total Cooper proper time elapsed from launch to `wake` (`~2.18 y`). |
| `sources` | `string[]` | — | `false` | Citations for *Interstellar* (2014) and Kip Thorne, *The Science of Interstellar* (2014). |

---

## Common Per-Scene `D.tracks.<scene>` Conventions

Every scene object in `D.tracks` provides:
- `frame` (`string`): Coordinate frame subtitle displayed in the trajectory panel header.
- `tau` (`number[]`, s): Strictly increasing Cooper proper-time sample array.
- `x`, `y` (`number[]`): Primary 2-D trajectory coordinates aligned with `tau` (`len(x) == len(y) == len(tau)`).
- `approx` (`boolean`): Whether the trajectory/scene parameters include modelled approximations.
- `telemetry` (`[{key, label, unit, tau[], v[]}, ...]`): Strip-chart series rendered by `HUD.strips(sceneName, tau)` in `36-hud.js`, where each series has its own strictly increasing `tau` (s) and aligned finite value array `v`.
- `note` (`string`): Explanatory caption rendered in the upper-left corner of the scope canvas.

---

## Per-Scene Schema Details

### 1. `D.tracks.launch` (`ix_01_launch.py`)
Covers Phase 1 (`launch`, `0 <= tau <= ev["depart-earth"]`): Ranger 1's 3-stage gravity-turn ascent to a 400 km circular LEO (`simulate_ranger_launch()`) and Clohessy–Wiltshire LVLH orbital rendezvous with the Endurance (`simulate_endurance_rendezvous()`, retimed onto `[ev["orbit"], ev["endurance-dock"]]`).

| Key | Type / Shape | Units | `approx` | Description |
|---|---|---|---|---|
| `r_earth_km` | `number` | km | `false` | Mean Earth radius (`6371.0 km`). |
| `target_alt_km` | `number` | km | `true` | Endurance LEO parking orbit altitude (`400.0 km`). |
| `tau` | `number[N]` | s | `true` | Full Phase 1 proper-time grid (`0 .. ev["depart-earth"]`). |
| `x`, `y` | `number[N]` | km | `true` | Earth-centred inertial (ECI) coordinates aligned with `tau`. |
| `alt_km` | `number[N]` | km | `true` | Altitude above Earth's surface aligned with `tau`. |
| `downrange_km` | `number[N]` | km | `true` | Surface arc distance downrange from launch pad aligned with `tau`. |
| `speed` | `number[N]` | m/s | `true` | Inertial speed magnitude aligned with `tau` (`7668.6 m/s` at insertion). |
| `accel_g` | `number[N]` | g (`9.80665 m/s²`) | `true` | Sensed thrust-minus-drag acceleration aligned with `tau` (capped at `3.50 g`). |
| `pitch_deg` | `number[N]` | deg | `true` | Vehicle pitch angle above local horizontal aligned with `tau`. |
| `stages` | `[{id, tau, t, label, approx}]` | `tau`, `t`: s | `true` | Booster staging milestones (`liftoff` at `0 s`, `meco` at `150 s`, `seco` at `390 s`, `orbit` at `540 s`). |
| `ascent` | `{tau[], t[], alt_km[], downrange_km[], speed[], accel_g[], pitch_deg[], stages[], approx}` | `tau, t`: s; `alt_km, downrange_km`: km; `speed`: m/s; `accel_g`: g; `pitch_deg`: deg | `true` | Powered ascent sub-series spanning `[0, ev["orbit"]]` (`271` samples). |
| `rendezvous` | `{tau[], t[], x_m[], y_m[], range_m[], range[], range_rate[], marks{}, approx}` | `tau, t`: s; `x_m, y_m, range_m, range`: m; `range_rate`: m/s | `true` | Clohessy–Wiltshire LVLH relative trajectory retimed onto `[ev["orbit"], ev["endurance-dock"]]` (`x_m` along-track V-bar from `-3200 m` to `0 m`, `y_m` radial R-bar from `-750 m` to `0 m`). `marks` contains retimed mission `tau` (s) for `{ti_burn, midcourse, braking_gate, final_approach, docking}`. |
| `cw_tau`, `x_m`, `y_m`, `range_m`, `range`, `range_rate`, `cw_marks` | top-level aliases | same as `rendezvous` | `true` | Top-level convenience aliases for `rendezvous.*`. |
| `telemetry` | `speed` (m/s), `alt` (km), `accel_g` (g), `range_m` (m) | s vs unit | `true` | HUD strip-chart series for launch and docking. |

---

### 2. `D.tracks.solar` (`ix_02_saturn_transfer.py`)
Covers Phase 2 (`to-saturn`, `ev["depart-earth"] <= tau <= ev["wormhole-enter"]`): the Endurance's 2-year hyperbolic heliocentric Lambert transfer from Earth (`1.000 AU`) past Mars (`1.524 AU`) to Saturn (`9.5826 AU`) from `saturn_transfer()`.

| Key | Type / Shape | Units | `approx` | Description |
|---|---|---|---|---|
| `tau` | `number[N]` | s | `true` | Mission proper time from `ev["depart-earth"]` through `ev["saturn"]` to `ev["wormhole-enter"]`. |
| `x`, `y` / `x_au`, `y_au` | `number[N]` | AU | `true` | Endurance heliocentric ecliptic coordinates aligned with `tau`. |
| `r_au` | `number[N]` | AU | `true` | Heliocentric radial distance `hypot(x_au, y_au)` aligned with `tau`. |
| `speed_kms` | `number[N]` | km/s | `true` | Endurance heliocentric speed magnitude aligned with `tau`. |
| `earth_x_au`, `earth_y_au` | `number[N]` | AU | `true` | Earth heliocentric position on the same `tau` grid (`1.000 AU` circular orbit). |
| `mars_x_au`, `mars_y_au` | `number[N]` | AU | `true` | Mars heliocentric position on the same `tau` grid (`1.5237 AU`, phased for the day-52 flyby). |
| `saturn_x_au`, `saturn_y_au` | `number[N]` | AU | `true` | Saturn heliocentric position on the same `tau` grid (`9.5826 AU`, phased to meet the Endurance at `ev["saturn"]`). |
| `v_inf_depart`, `v_inf_depart_m_s` | `number` | m/s | `true` | Earth departure hyperbolic excess speed (`14,938.94 m/s`). |
| `v_inf_depart_kms` | `number` | km/s | `true` | Earth departure hyperbolic excess speed (`14.939 km/s`). |
| `v_inf_arrive`, `v_inf_arrive_m_s` | `number` | m/s | `true` | Saturn arrival hyperbolic excess speed (`18,883.91 m/s`). |
| `v_inf_arrive_kms` | `number` | km/s | `true` | Saturn arrival hyperbolic excess speed (`18.884 km/s`). |
| `c3`, `c3_m2_s2` | `number` | m²/s² | `true` | Characteristic departure energy `C3 = v_inf_depart²` (`2.2317×10⁸ m²/s²`). |
| `c3_km2_s2` | `number` | km²/s² | `true` | Characteristic departure energy (`223.17 km²/s²`). |
| `dv_from_leo`, `dv_from_leo_m_s` | `number` | m/s | `true` | Oberth trans-Saturn injection delta-v from 400 km LEO (`9,930.89 m/s`). |
| `dv_from_leo_kms` | `number` | km/s | `true` | Oberth trans-Saturn injection delta-v (`9.931 km/s`). |
| `hohmann_tof`, `hohmann_tof_s` | `number` | s | `false` | Reference minimum-energy Earth–Saturn Hohmann transfer duration (`1.922×10⁸ s`). |
| `hohmann_tof_y` | `number` | years | `false` | Reference Hohmann transfer duration (`6.090 years`). |
| `mars_flyby_tau` | `number` | s | `true` | Mission `tau` when the Endurance crosses Mars's orbital radius (`r = 1.524 AU`). |
| `telemetry` | `r_au` (AU), `speed_kms` (km/s) | s vs unit | `true` | HUD strip-chart series for heliocentric distance and speed. |

---

### 3. `D.tracks.wormhole` (`ix_03_wormhole.py`)
Covers Phase 3 (`wormhole`, `ev["wormhole-enter"] <= tau <= ev["wormhole-exit"]`): the Bronnikov–Ellis wormhole embedding surface `r(l) = sqrt(rho² + l²)`, proper axial transit `l(tau)`, and exact lensing tables for the camera.

| Key | Type / Shape | Units | `approx` | Description |
|---|---|---|---|---|
| `rho_m`, `rho_km` | `number` | m, km | `true` | Wormhole throat radius (`1000.0 m = 1.0 km`, 2 km diameter sphere). |
| `v_transit_m_s` | `number` | m/s | `true` | Proper axial transit speed through the throat (`50.0 m/s`). |
| `tau` | `number[N]` | s | `true` | Mission proper time across `[ev["wormhole-enter"], ev["wormhole-exit"]]`. |
| `x`, `y` | `number[N]` | km | `true` | Primary transit display coordinates (`x = l_km`, `y = z_km`) aligned with `tau`. |
| `l_m`, `r_m`, `z_m` | `number[N]` | m | `true` | Proper throat coordinate `l(tau)` (`-15,000 .. +15,000 m`), circumferential radius `r(l)`, and embedding height `z(l) = rho arcsinh(l/rho)` aligned with `tau`. |
| `l_km`, `r_km`, `z_km` | `number[N]` | km | `true` | Same transit coordinates in kilometres aligned with `tau`. |
| `embedding` | `{l_m[], r_m[], z_m[], l_km[], r_km[], z_km[], rho_m, rho_km, approx}` | m, km | `true` | Static catenoid-like embedding cross-section (`201` samples across `l in [-4rho, +4rho]`, with exact throat sample `l = 0, r = rho`). |
| `transit` | `{tau[], t[], l_m[], r_m[], z_m[], l_km[], r_km[], z_km[], v_m_s, rho_m, approx}` | s, m, km, m/s | `true` | Structured transit profile sub-object from `ix_03.transit()`. |
| `lens` | `{fov_deg, keyframes: [{l_km, side[256], psi[256]}], note}` | `fov_deg`: deg; `l_km`: km; `psi`: rad | `false` | Exact Ellis lensing from `ix_03.lensing_tables()`: for 13 camera distances (15 km to the throat) and 256 angles `theta` from the image centre (uniform `0..fov_deg`), `side` is 1 if the ray passes through to the other galaxy and 0 if it swings back into ours, and `psi` is the sky angle it shows (from straight ahead through the throat, or from the direction past the wormhole); negative `psi` means the opposite side of the image. Beyond the throat the page mirrors the tables and swaps the skies. |
| `deflection_curve` | `{b_rho[], b_m[], angle_rad[], angle_deg[]}` | `b_rho`: b/ρ; `b_m`: m; `angle_*`: rad, deg | `true` | Sampled light-bending curve from `ix_03.deflection_angle(b)` showing logarithmic divergence as `b -> rho+`. |
| `telemetry` | `l_km` (km), `r_km` (km) | s vs km | `true` | HUD strip-chart series for throat coordinate `l` and circumferential radius `r(l)`. |

---

### 4. `D.tracks.gargantua` (`ix_04_gargantua.py`)
Covers Phase 4 (`gargantua`, `ev["wormhole-exit"] <= tau <= ev["miller-depart"]`) and Phase 6 (`return`, `ev["redock"] <= tau <= ev["mann-arrive"]`): Gargantua's ordered Kerr radii, planetary orbits, accretion disk profile, and the Endurance's trajectory while parking (`99.21 r_g`) and transferring to Mann's elliptical orbit (`40.0 r_g`).

| Key | Type / Shape | Units | `approx` | Description |
|---|---|---|---|---|
| `r_park_rg` | `number` | `r_g` (`GM/c²`) | `true` | Endurance circular parking orbit radius (`99.2089 r_g`). |
| `dil_park` | `number` | dimensionless | `true` | Time dilation factor at the parking orbit (`1.01545`). |
| `tau` | `number[N]` | s | `true` | Mission proper time spanning `[ev["wormhole-exit"], ev["mann-arrive"]]`. |
| `x`, `y` / `x_rg`, `y_rg` | `number[N]` | `r_g` | `true` | Endurance equatorial coordinates around Gargantua aligned with `tau`. |
| `r_rg` | `number[N]` | `r_g` | `true` | Endurance radial distance from Gargantua aligned with `tau`. |
| `dil` | `number[N]` | dimensionless | `true` | Instantaneous circular-orbit dilation factor `dt/dtau` at `r_rg` aligned with `tau`. |
| `radii` | `{horizon_rg, photon_rg, isco_rg, miller_rg, parking_rg, horizon_m, photon_m, isco_m, miller_m, parking_m, rg_m, horizon, photon, isco, miller, parking}` | `_rg`: `r_g`; `_m`: m | `parking*`: `true`, others: `false` | Five strictly ordered equatorial Kerr radii from `ix_04.gargantua_radii()` (`r_+ = 1.000000161 < r_ph = 1.000000186 < r_ISCO = 1.000037309 < r_Miller = 1.000037645 < r_park = 99.2089 r_g`, with `1 r_g = 1.477×10¹¹ m`). |
| `miller_orbit` | `{r_rg, r_m, dilation, omega_rad_s, period_far_s, period_far_h, period_local_s}` | `r_rg`: `r_g`; `r_m`: m; `omega_rad_s`: rad/s; `period_*_s`: s; `period_far_h`: h | `false` | Relativistic kinematics of Miller's orbit from `ix_04.miller_orbit()` (`dt/dtau = 61,362`, `period_far_h = 1.72 h`, `period_local_s = 0.101 s`). |
| `planet_orbits` | `{miller, parking, mann, edmunds}` | `x_rg[], y_rg[], a_rg, r_*`: `r_g` | `miller`: `false`, others: `true` | Closed orbital polylines (`181` points each) from `ix_04.planet_orbits()`, each with `{name, x_rg[], y_rg[], a_rg, e, r_visit_rg, approx}` (plus `r_peri_rg: 14.0, r_apo_rg: 260.0` on `mann`). |
| `disk_profile` | `{r_rg[], r_m[], temperature_k[], brightness[], r_in_rg, r_out_rg, approx}` | `r_rg`: `r_g`; `r_m`: m; `temperature_k`: K; `brightness`: normalized `[0,1]` | `true` | Thin Novikov–Thorne optical accretion disk profile from `ix_04.disk_profile()` (`r_in = 1.0000373 r_g` to `r_out = 18.0 r_g`, peak `4,600 K`). |
| `render` | `{src, half_width_rg, aspect, spin, incl_deg, note}` | `half_width_rg`: `r_g` on the sky | `false` | The ray-traced image of Gargantua from `ix_04.render_gargantua()` (cached as `figures/ix_04_gargantua_render.png`) as a PNG data URI: 900 × 450 px, ±16 r_g wide, camera 84° from the spin axis, traced at spin 0.999. Shadow opaque black, disk alpha follows its brightness, escaping rays transparent. Also used by the slingshot scene. |
| `telemetry` | `r_rg` (`r_g`), `dil` (`×`) | s vs unit | `true` | HUD strip-chart series for orbital radius and time dilation. |

---

### 5. `D.tracks.miller` (`ix_05_miller.py`)
Covers Phase 5 (`miller`, `ev["miller-depart"] <= tau <= ev["redock"]`): the Ranger's excursion to Miller's water world (`r = 1.0000376 r_g`, `dt/dtau = 61,362`), where the surface duration is solved so total Earth elapsed time equals `ROMILLY_WAIT_S` (`23 y 4 mo 8 d`), plus the 1.2 km solitary tidal wave train and Newtonian tidal estimates.

| Key | Type / Shape | Units | `approx` | Description |
|---|---|---|---|---|
| `r_miller_rg`, `r_parking_rg` | `number` | `r_g` | `false`, `true` | Miller's orbital radius (`1.0000376 r_g`) and Endurance parking radius (`99.2089 r_g`). |
| `dil_parking`, `dil_surface` | `number` | dimensionless | `true`, `false` | Parking dilation (`1.01545`) and Miller surface dilation (`61,362.0`). |
| `descent_tau_s`, `surface_tau_s`, `ascent_tau_s`, `total_tau_s` | `number` | s | `false` | Cooper proper-time durations: 6.49 d free fall each way, 2 h 25 min on the surface, 13.1 d in all. |
| `total_earth_s` | `number` | s | `false` | Total Earth coordinate time elapsed across the excursion (`737,035,200.0 s == 23 y 4 mo 8 d`). |
| `tau` | `number[N]` | s | `true` | Mission proper-time samples across `[ev["miller-depart"], ev["redock"]]`. |
| `tau_rel_s` | `number[N]` | s | `true` | Proper time elapsed since `miller-depart` (`0 .. 14,983.4 s`) aligned with `tau`. |
| `x`, `y` | `number[N]` | visual `r_g` | `true` | 2-D visual trajectory coordinates between the parking ring (`99.2`) and Miller's visual ring (`28.0`) aligned with `tau`. |
| `r_rg`, `x_offset_rg` | `number[N]` | `r_g` | `false` | Radius and `x = r/r_g − 1` along the excursion: Kerr free fall from 99.18 r_g to 1.0000376 r_g, Miller's orbit, and the mirror-image climb (`ix_05.excursion_profile()`). |
| `dil` | `number[N]` | dimensionless | `true` | Instantaneous dilation factor `dt/dtau` aligned with `tau`. |
| `t_earth`, `t_earth_s` | `number[N]` | s | `false` | Earth seconds elapsed since `miller-depart`, from the module's own integral (each fall costs about 2.04 y). |
| `t_earth_y` | `number[N]` | years | `true` | Cumulative Earth years elapsed since `miller-depart` (`0 .. 23.3552 y`) aligned with `tau`. |
| `marks` | `{depart, arrive, landing, wave1, doyle, liftoff, leave, redock}` | s (mission `tau`) | `true` | Mission `tau` of the excursion milestones (`arrive`/`leave`: the slingshots at Miller's depth). |
| `marks_rel_s` | same keys | s (since depart) | `true` | Relative proper-time seconds from `ix_05.excursion_profile()["marks"]`. |
| `wave_profile` | `{tau[], height_m[], crest1_x_m[], crest1_x_km[], crest2_x_m[], crest2_x_km[], x_m[], x_km[], spatial_height_m[], peak_height_m, trough_depth_m, speed_m_s, period_s, wavelength_m, wavelength_km, tau_crest1, tau_crest2, approx}` | `tau, period_s, tau_*`: s; `*_m`: m; `*_km`: km; `speed_m_s`: m/s | `true` | Solitary tidal wave train from `ix_05.wave_profile()`. `height_m` is water elevation at the Ranger vs `tau`; `crest1_x_m` and `crest2_x_m` are the horizontal positions of Wave 1 and Wave 2 crests relative to the Ranger vs `tau` (`> 0` approaching at `123.72 m/s`, `0` at impact `ev["doyle"]` and `ev["miller-liftoff"]`); `x_m, x_km, spatial_height_m` give the spatial cross-section (`251` points). |
| `tidal` | `{tidal_gradient_s2, newtonian_gradient_s2, min_density_kg_m3, min_density_vs_earth, density_kg_m3, planet_radius_m, surface_gravity_g, tidal_accel_m_s2, tidal_to_gravity_ratio, equilibrium_bulge_m, orbital_period_far_s, orbital_period_local_s, ...}` | SI & `r_g`, `g` | `true` | General-relativistic tides at Miller's orbit from `ix_05.tidal_estimate()`: stretch 1.24×10⁻⁵ s⁻², minimum density 44 g/cm³ (8× Earth's), and, at twice that (approx), a 516 km planet with a 172 km tidal bulge. |
| `transfer`, `rocking` | `{coast_tau_s, coast_earth_s, dv_leave_c, dv_arrive_c, energy_to_shed, assist_*}`, `{interval_s, period_s, amplitude_deg, b_minus_a_over_c, bore_speed_m_s}` | s, c, deg, m/s | `true` | The free fall and slingshots (`ix_05.ranger_transfer()`), and Thorne's rocking planet (`ix_05.rocking_waves()`): a 0.40° rocking, a wave every ~100 min. |
| `telemetry` | `dil` (`×`), `t_earth_y` (`y`), `wave_h` (`m`) | s vs unit | `true` | HUD strip-chart series for dilation, elapsed Earth years, and water height at the Ranger. |

---

### 6. `D.tracks.mann` (`ix_06_mann.py`)
Covers Phase 7 (`mann`, `ev["mann-arrive"] <= tau <= ev["slingshot-start"]`): orbital operations at Mann's ice world (`dt/dtau = 1.03943`), the airlock blowout that sets the Endurance spinning at `68.0 RPM`, Cooper's PD roll-synchronized spin docking (`simulate_spin_docking()`), and the docked main-engine pullout from Mann's upper stratosphere (`escape_from_mann()`), retimed onto `[ev["explosion"], ev["spin-dock"], ev["escape"]]`.

| Key | Type / Shape | Units | `approx` | Description |
|---|---|---|---|---|
| `tau` | `number[N]` | s | `true` | Full Phase 7 proper-time grid (`ev["mann-arrive"] .. ev["slingshot-start"]`). |
| `x`, `y` | `number[N]` | km (local orbital display) | `true` | 2-D orbital trajectory around Mann's planet aligned with `tau`. |
| `alt_km_phase` | `number[N]` | km | `true` | Stratosphere altitude across the full phase aligned with `tau`. |
| `kinematics` | `{rpm, radius_m, omega, omega_rad_s, rim_speed, rim_speed_m_s, centripetal_accel_m_s2, centripetal_g, pilot_offset_m, pilot_g}` | `rpm`: RPM; `radius_m, pilot_offset_m`: m; `omega*`: rad/s; `rim_speed*`: m/s; `*_g`: g | `rpm`: `false` (`68.0`), others: `true` | Endurance ring spin kinematics from `ix_06.spin_kinematics()` (`omega = 7.1209 rad/s`, `rim_speed = 227.87 m/s`, `165.46 g` at `32 m` rim, `8.27 g` at `1.6 m` cockpit offset). |
| `spin_docking` | `{tau[], t[], endurance_angle[], ranger_angle[], endurance_rpm[], ranger_rpm[], error_deg[], marks{}, marks_sim_s{}, kinematics{}, approx}` | `tau, t`: s; `*_angle`: rad; `*_rpm`: RPM; `error_deg`: deg | `true` | PD spin-matching and despin series from `ix_06.simulate_spin_docking()` (`error_deg` wrapped to ±180°), retimed onto `[ev["explosion"], ev["spin-dock"], ev["escape"]]` (`latch` at `ev["spin-dock"]` with `|error_deg| < 0.01°`). |
| `escape` | `{tau[], t[], alt_km[], alt_m[], v_radial_m_s[], thrust_g[], burn_start_tau, burn_start_s, min_alt_km, min_alt_m, tau_min_alt, t_min_alt_s, approx}` | `tau, t, *_s`: s; `alt_km, min_alt_km`: km; `alt_m, min_alt_m`: m; `v_radial_m_s`: m/s; `thrust_g`: g | `true` | Atmospheric decay and 1.15 g main-engine pullout series from `ix_06.escape_from_mann()`, retimed onto `[ev["explosion"], ev["spin-dock"], ev["escape"]]` (pullout nadir `34.12 km`). |
| `spin_tau`, `endurance_angle`, `ranger_angle`, `endurance_rpm`, `ranger_rpm`, `error_deg` | `number[M]` | s, rad, RPM, deg | `true` | Top-level convenience aliases for `spin_docking.*` (aligned with `spin_tau`). |
| `escape_tau`, `alt_km`, `alt_m`, `v_radial_m_s`, `thrust_g` | `number[K]` | s, km, m, m/s, g | `true` | Top-level convenience aliases for `escape.*` (aligned with `escape_tau`). |
| `marks` | `{explosion, match, latch, despin, escape}` | s (mission `tau`) | `true` | Retimed mission `tau` timestamps for the spin-docking sequence. |
| `telemetry` | `ranger_rpm` (RPM), `error_deg` (`°`), `alt_km` (km) | s vs unit | `true` | HUD strip-chart series for Ranger spin rate, phase error, and altitude. |

---

### 7. `D.tracks.slingshot` (`ix_07_slingshot.py`)
Covers Phase 8 (`slingshot`, `ev["slingshot-start"] <= tau <= ev["horizon"]`): the powered Oberth slingshot dive skimming Gargantua at Miller depth (`x = r/r_g - 1 = 3.76×10⁻⁵`, net Earth-time cost `51.00 years` from `slingshot_pass()`), TARS's and Cooper's mass-shedding staging (`mass_drop_boost()`), and Cooper's equatorial Kerr radial geodesic plunge across the outer event horizon `r_+` (`cooper_plunge()`).

| Key | Type / Shape | Units | `approx` | Description |
|---|---|---|---|---|
| `tau` | `number[N]` | s | `true` | Mission proper time retimed across `[ev["slingshot-start"], ev["periapsis"], ev["tars-detach"], ev["cooper-detach"], ev["horizon"]]`. |
| `tau_pass_s` | `number[N]` | s | `false` | Proper time along the Endurance's pass: 42 h fall, 6.7 h skim, and Brand's climb back past Mann's distance. |
| `x`, `y` | `number[N]` | visual `r_g` | `true` | Log-scaled 2-D visual trajectory coordinates around Gargantua's disc aligned with `tau`. |
| `x_rg`, `y_rg` | `number[N]` | `r_g` | `true` | True equatorial Boyer–Lindquist trajectory coordinates (`r_rg cos phi, r_rg sin phi`) aligned with `tau`. |
| `r_rg` | `number[N]` | `r_g` | `true` | Kerr radial coordinate `r / r_g = 1 + x_offset_rg` aligned with `tau`. |
| `x_offset_rg` | `number[N]` | `r_g` | `true` | Precision radial offset `x = r/r_g - 1` (from 39 r_g down to 3.7636×10⁻⁵ and back out) aligned with `tau`. |
| `phi` | `number[N]` | rad | `true` | Azimuth along the pass, wrapped to `0 .. 2π` (the skim circles hundreds of thousands of times) aligned with `tau`. |
| `dil` | `number[N]` | dimensionless | `true` | Instantaneous dilation factor `dt/dtau` (`1.01545 .. 61,362`) aligned with `tau`. |
| `t_earth`, `t_earth_y` | `number[N]` | s, years | `true` | Cumulative Earth time elapsed on the slingshot pass (`0 .. 51.0012 y`) aligned with `tau`. |
| `r_periapsis_rg`, `r_parking_rg` | `number` | `r_g` | `false`, `true` | Slingshot periapsis radius (`1.0000376 r_g`) and parking radius (`99.2089 r_g`). |
| `net_earth_cost_s`, `net_earth_cost_y` | `number` | s, years | `false` | Net Earth-time cost above parking baseline (`1,609,437,602.0 s = 51.0000 y`, film-stated 51 y within `< 0.0001%`). |
| `marks` | `{slingshot_start, periapsis, tars_detach, cooper_detach, brand_climb, horizon}` | s (mission `tau`) | `true` | Mission `tau` timestamps for all 5 slingshot/plunge milestones. |
| `pass_profile` | `object` | same as above | `true` | Structured sub-object holding the full `ix_07.slingshot_pass()` series and scalar parameters (`skimming_fraction`, `baseline_earth_s`, `dil_periapsis`). |
| `cooper_plunge` | `{tau[], t_rel_s[], r_rg[], x_offset_rg[], v_radial_c[], r_horizon_rg, x_horizon_rg, r_start_rg, x_start_rg, horizon_tau_s, specific_energy, specific_ang_mom, approx}` | `tau, t_rel_s, horizon_tau_s`: s; `r_*, x_*`: `r_g`; `v_radial_c`: `c` | `true` | Exact equatorial Kerr radial geodesic plunge from `ix_07.cooper_plunge()`, retimed onto `[ev["cooper-detach"], ev["horizon"]]` (`200` samples, crossing `x_+ = 1.612×10⁻⁷ r_g` in `187.204 s` proper time). |
| `mass_drop_boost` | `{dv_m_s, dv_without_drop_m_s, dv_gain_from_drop_m_s, dv_stage1_tars_m_s, dv_stage2_cooper_m_s, dv_stage3_endurance_m_s, v_exhaust_m_s, m_endurance_kg, m_ranger_kg, m_lander_kg, mass_shed_kg, mass_ratio_shed, approx}` | `*_m_s`: m/s; `*_kg`: kg | `true` | Tsiolkovsky staging breakdown from `ix_07.mass_drop_boost()` (`2,422.5 m/s` staged vs `2,060.4 m/s` unstaged, `+362.1 m/s` gain from shedding Lander 1 and Ranger 2). |
| `orbit_changes` | `{dive_from_rg, climb_to_rg, dive_tau_s, dive_earth_s, skim_tau_s, climb_tau_s, dv_leave_mann_c, dv_match_c, dv_climb_c, energy_to_shed, assist_*}` | `r_g`, s, c | `true` | The pass's structure from `ix_07.slingshot_pass()`: 42 h Kerr free fall, 6.7 h skim of the critical orbit, Brand's climb, and the slingshots joining them (0.11, 0.30, 0.32 c). Brand's 19 h climb is squeezed, for drawing only, into the seconds between `brand-climb` and `horizon`. |
| `telemetry` | `logx` (log10 of `r/r_g − 1`), `logdil` (log10 `dt/dτ`), `t_earth_y` (`y`) | s vs unit | `true` | HUD strip-chart series. `logx` and `logdil` follow Cooper: the pass until `cooper-detach`, then his fall (the sample on `r_+` is dropped). `t_earth_y` is the Endurance's full pass. |

---

### 8. `D.tracks.tesseract` (`ix_08_tesseract.py`)
Covers Phase 9 (`tesseract`, `ev["horizon"] <= tau <= ev["rescue"]`, inside the undefined Earth-time window): the 4-D hypercube (`tesseract_edges()`), SO(4) rotations (`rotate4()`), two-stage perspective projection (`project_4d_to_2d()`), and the ITU-R M.1677 Morse watch signal (`morse("STAY")` and `watch_signal("STAY")`).

| Key | Type / Shape | Units | `approx` | Description |
|---|---|---|---|---|
| `tau` | `number[64]` | s | `true` | Mission proper-time grid across `[ev["horizon"], ev["rescue"]]`. |
| `x`, `y` | `number[64]` | projected 2-D units | `true` | Primary 2-D projected worldline path aligned with `tau`. |
| `tesseract_edges` | `{vertices: number[16][4], edges: number[32][2], n_vertices: 16, n_edges: 32}` | 4-D hypercube coordinates (`{-1, +1}^4`) | `false` | Exact 4-D unit hypercube topology from `ix_08.tesseract_edges()` (16 vertices of norm `2.0`, 32 edges of Euclidean length `2.0`). |
| `vertices`, `edges` | top-level aliases | same as `tesseract_edges` | `false` | Top-level convenience aliases for `tesseract_edges.vertices` and `tesseract_edges.edges`. |
| `rotation_params` | `{d4, d3, pitch_rad, yaw_rad, omega_xw_rad_s, omega_yw_rad_s, omega_zw_rad_s, approx}` | `d4, d3`: camera distances; `*_rad`: rad; `omega_*`: rad/s | `true` | 4-D -> 3-D -> 2-D perspective camera distances (`d4 = 3.2`, `d3 = 4.0`) and SO(4) angular rates in the `(x,w)`, `(y,w)`, `(z,w)` planes. |
| `frames` | `[{tau, a_xw, a_yw, a_zw, x: number[16], y: number[16], w: number[16], scale_4d: number[16]}, ...]` | `tau`: s; `a_*`: rad; `x, y, w`: projected coords | `true` | 64 pre-rotated and projected hypercube keyframes across `[ev["horizon"], ev["rescue"]]` computed by `ix_08.rotate4()` and `ix_08.project_4d_to_2d()`. |
| `morse_stay` | `[{on: bool, units: int}, ...]` | ITU dot units | `false` | 19-interval ITU-R M.1677 Morse schedule for `"STAY"` (`S: ...`, `T: -`, `A: .-`, `Y: -.--`, `39` total dot units) from `ix_08.morse("STAY")`. |
| `morse` | `[[bool, int], ...]` | ITU dot units | `false` | Raw `[on, units]` tuple list for `"STAY"`. |
| `watch_signal` | `{text, unit_s, total_units, total_duration_s, morse[], pulse_start_s[], pulse_end_s[], pulse_duration_s[], twitch_times_s[], t_s[], signal[], tau[], pulse_start_tau[], pulse_end_tau[], approx}` | `*_s`: s; `tau*`: mission `tau` (s); `signal`: `0\|1` | `unit_s, tau*`: `true`, ITU units: `false` | Second-hand twitch timestamps and step waveform from `ix_08.watch_signal("STAY", unit_s=0.45)` (`10` active pulses, `39` units = `17.55 s`), plus retimed mission `tau` arrays across `[ev["watch"], ev["tesseract-close"]]`. |
| `telemetry` | `signal` (`0\|1`) | s vs pulse state | `true` | HUD strip-chart series for the watch second-hand Morse pulse train. |

---

### 9. `D.tracks.station` (`ix_09_cooper_station.py`)
Covers Phase 10 (`station`, `ev["rescue"] <= tau <= TAU_END`): Cooper's recovery near Saturn, waking aboard the rotating O'Neill cylinder habitat Cooper Station at calendar age `124.0 y`, reunion with Murph, and departure for Edmunds' planet.

| Key | Type / Shape | Units | `approx` | Description |
|---|---|---|---|---|
| `tau` | `number[N]` | s | `true` | Mission proper-time grid across `[ev["rescue"], TAU_END]`. |
| `x`, `y` | `number[N]` | Saturn-system display units | `true` | Cooper Station orbital trajectory near Saturn aligned with `tau`. |
| `oneill_spin` | `{radius_m, g_target, omega, omega_rad_s, rpm, rim_speed, rim_speed_m_s, period_s, centripetal_accel_m_s2, centripetal_g, rim_g}` | `radius_m`: m; `g_target, *_g`: g; `omega*`: rad/s; `rpm`: RPM; `rim_speed*`: m/s; `period_s`: s; `centripetal_accel_m_s2`: m/s² | `true` | O'Neill cylinder artificial-gravity kinematics from `ix_09.oneill_spin(radius_m=1600, g_target=1.0)` (`omega = 0.07829 rad/s`, `0.7476 RPM`, `v_rim = 125.26 m/s`, `T = 80.26 s`). |
| `station` | `{name, radius_m, diameter_m, length_m, surface_area_km2, omega, rpm, rim_speed, period_s, rim_g, radial_r_m[], radial_g[], baseball: {t_s[], x_m[], y_m[], alt_m[]}, approx}` | `*_m`: m; `surface_area_km2`: km²; `radial_g, rim_g`: g; `t_s, period_s`: s | `true` | Cooper Station dimensions (`R = 1,600 m`, `D = 3,200 m`, `L = 16,000 m`, `160.85 km²`), hub-to-rim gravity gradient (`radial_r_m`, `radial_g`), and the Coriolis-deflected pop-fly baseball trajectory (`baseball`) from `ix_09.station()`. |
| `radius_m`, `diameter_m`, `length_m`, `rpm`, `rim_speed_m_s`, `period_s` | `number` | m, RPM, m/s, s | `true` | Top-level convenience aliases for `station.*`. |
| `telemetry` | `g_cent` (`g`) | s vs g | `true` | HUD strip-chart series for centripetal habitat gravity (`0 g` at docking hub to `1.00 g` at farmhouse rim). |

---

## Validation (`validate(d)` in `build.py`)

`build.py` runs `validate(d)` before writing `interstellar_live.html` and verifies:
1. `timemap` is strictly increasing in both `tau_s` and `play_s`.
2. `events` are sorted by `tau`, fall within `[0, TAU_END]`, and carry all required keys.
3. `phases` are contiguous and span `[0, TAU_END]`.
4. `clock.tau`, `clock.t`, and `clock.dil` have identical lengths; `clock.tau` is strictly increasing; `clock.t` is `null` inside `clock.undefined` windows and finite everywhere else.
5. **Physics clock verifications**:
   - Earth time elapsed in `clock` between `miller-depart` and `redock` equals `23 y 4 mo 8 d` (`ROMILLY_WAIT_S` within 1 day; actual error `0.00 s`).
   - Net Earth-time cost of the Gargantua slingshot pass (above the parking-orbit baseline) equals `51 y` (`SLINGSHOT_COST_S`) within `0.5%` (actual error `< 0.0001%`).
6. `captions` are sorted by `tau`, fall within `[0, TAU_END]`, and use only the allowed speaker names.
7. `tracks` contains all 9 scenes, with strictly increasing `tau`, aligned primary and sub-object arrays (`ascent`, `rendezvous`, `solar` planet tracks, `wormhole` embedding/transit/lens tables, `gargantua` render, `gargantua` orbits/disk, `miller` excursion/waves/tidal, `mann` spin docking/escape, `slingshot` pass/plunge, `tesseract` 4-D frames/watch signal, `station` radial gravity/baseball), and valid monotonic HUD `telemetry` series.
8. `code` contains 16 contiguous entries spanning `[0, TAU_END]` with no gaps and non-empty `lines` and `steps`.

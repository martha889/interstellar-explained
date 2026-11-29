# Interstellar Explained: the physics of Cooper's mission, made readable

This project models the orbital mechanics, general relativity, and rotational dynamics of Cooper's mission in *Interstellar* (2014) across ten Python walkthroughs and an offline mission viewer. Physical models, black hole parameters, and orbital geometries are drawn directly from the film and Kip Thorne's companion text, *The Science of Interstellar* (2014). Where the film is silent on specific parameters (such as booster staging dry masses, wormhole throat radius, or planet orbital eccentricities), numerical values are flagged as approximations (`approx` / †). No film dialogue or proprietary assets are reproduced; events and communications are summarized in factual, paraphrased narrative.

---

## How to Run

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r explained/requirements.txt
python explained/mission.py
```

Useful CLI flags for [`mission.py`](mission.py):

```bash
python explained/mission.py --list          # List all prologue and mission phases
python explained/mission.py --no-intro      # Skip the ix_00 relativistic clocks prologue
python explained/mission.py --only 05       # Run a single phase by number, short ID, or module name
```

---

## Live Mission Viewer

[`live/`](live/) contains an interactive offline replay viewer that synchronizes Cooper's proper time clock with Earth elapsed time. The viewer is built by running:

```bash
python explained/live/build.py
```

The build script compiles simulation telemetry and source excerpts into a single, offline HTML file at [`live/interstellar_live.html`](live/interstellar_live.html). The interface operates without external dependencies or network access and features three synchronized panels:

- **Trajectory canvas**: A dynamic 2-D visualizer displaying the spacecraft's path across each phase, including low Earth orbit ascent and rendezvous, the 2-year heliocentric transfer past Mars to Saturn, Ellis wormhole throat passage and ray-traced gravitational lensing, equatorial Kerr black hole orbits around Gargantua, 68 RPM spin-synchronization docking, and the 4-D tesseract projection.
- **Clocks panel**: Displays Cooper's proper time ($\tau$) side-by-side with coordinate Earth time ($t$), tracking the instantaneous gravitational and kinematic dilation factor $dt/d\tau$ on a logarithmic scale from 1 to $10^5$, alongside biological and calendar ages for Cooper, Murph, and Tom.
- **Physics panel**: Shows the active Python physics function executing at that mission timestamp, accompanied by mathematical equations and technical explanations.

---

## Tests

Unit tests and physics sanity checks are located in [`tests/`](tests/). Run the test suite from the `explained/` directory:

```bash
cd explained && python -m pytest tests -q
```

---

## Mission Timeline & Module Index

| Phase | Cooper Time ($\tau$) | Earth Time ($t$) | Physics | Module | Figures |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Prologue: Relativistic Clocks** | Reference benchmark | $dt/d\tau = 1.0000$ to $61{,}872$ | Special & general relativistic time dilation, Kerr ISCO dilation, trapezoid clock integration | [ix_00_relativity.py](ix_00_relativity.py) | [dilation_curve](figures/ix_00_dilation_curve.png) |
| **1. Ranger Launch & LEO Rendezvous** | $0$ to $50.0\text{ min}$ | $0$ to $50.0\text{ min}$ ($dt/d\tau = 1.0000$) | 2-D multi-stage gravity turn, Clohessy-Wiltshire relative motion & docking | [ix_01_launch.py](ix_01_launch.py) | [launch_and_rendezvous](figures/ix_01_launch_and_rendezvous.png) |
| **2. Two Years to Saturn** | $0$ to $2.00\text{ yr}$ | $0$ to $2.00\text{ yr}$ ($dt/d\tau = 1.0000$) | Universal-variable Lambert solver, fast hyperbolic heliocentric transfer vs. Hohmann | [ix_02_saturn_transfer.py](ix_02_saturn_transfer.py) | [saturn_transfer](figures/ix_02_saturn_transfer.png) |
| **3. Through the Wormhole** | $\tau \approx 2.00\text{ yr}$ ($+10\text{ min}$) | $t \approx 2.00\text{ yr}$ ($+10\text{ min}$) | Ellis metric, embedding diagram, light bending, exact lensing tables for the camera | [ix_03_wormhole.py](ix_03_wormhole.py) | [wormhole](figures/ix_03_wormhole.png) |
| **4. The Gargantua System** | $\tau \approx 2.00$ to $2.02\text{ yr}$ | $t \approx 2.00$ to $2.02\text{ yr}$ ($dt/d\tau = 1.0154^\dagger$) | Near-extremal Kerr radii, planetary orbits, a Kerr light-ray tracer | [ix_04_gargantua.py](ix_04_gargantua.py) | [gargantua](figures/ix_04_gargantua.png), [render](figures/ix_04_gargantua_render.png) |
| **5. Miller's Planet Excursion** | $\tau: 13.1\text{ d}$ ($6.5\text{ d}$ falls each way, $2.4\text{ h}$ on the surface) | $\Delta t = 23\text{ y } 4\text{ mo } 8\text{ d}$ ($dt/d\tau = 61{,}362$ on the surface) | Kerr free-fall legs, slingshots, general-relativistic tides, the rocking planet | [ix_05_miller.py](ix_05_miller.py) | [miller_excursion](figures/ix_05_miller_excursion.png) |
| **6. Mann's Planet & Spin Docking** | $\tau \approx 2.19\text{ yr}$ | $t \approx 25.38\text{ yr}$ ($dt/d\tau = 1.0394^\dagger$) | Endurance 68 RPM centripetal kinematics, PD closed-loop spin match, dual-engine atmospheric pullout | [ix_06_mann.py](ix_06_mann.py) | [mann_spin_docking](figures/ix_06_mann_spin_docking.png) |
| **7. Gargantua Slingshot & Plunge** | $\tau: 42\text{ h}$ fall, $6.7\text{ h}$ skim, $187\text{ s}$ plunge | $\Delta t = 51.00\text{ yr}$ (the Endurance's whole pass) | Kerr free fall, slingshots, a skim solved for 51 years, staging, horizon plunge | [ix_07_slingshot.py](ix_07_slingshot.py) | [gargantua_slingshot](figures/ix_07_gargantua_slingshot.png) |
| **8. Inside the Tesseract** | $\tau \approx 2.20\text{ yr}$ ($55\text{ min}^\dagger$) | Undefined (outside classical spacetime) | 4-D hypercube topology, $SO(4)$ rotation invariance, ITU-R M.1677 Morse schedule encoding | [ix_08_tesseract.py](ix_08_tesseract.py) | [tesseract_morse](figures/ix_08_tesseract_morse.png) |
| **9. Cooper Station** | $\tau = 2.20\text{ yr}$ ($48.17\text{ yr}$ biological) | $t = 78.03\text{ yr}$ ($124.0\text{ yr}$ calendar) | O'Neill cylinder artificial gravity kinematics, Coriolis trajectories, mission age ledger | [ix_09_cooper_station.py](ix_09_cooper_station.py) | [cooper_station](figures/ix_09_cooper_station.png) |

---

## Module Guide

### `ix_00_relativity.py` — Prologue: Relativistic Clocks & Time Dilation
This module benchmarks special-relativistic kinematic speed dilation against general-relativistic gravitational dilation around non-rotating and near-extremal Kerr black holes. At $v = 0.60\,c$ ($179{,}875\text{ km/s}$), kinematic dilation is $\gamma = 1.2500$, rising to $\gamma = 7.0888$ at $v = 0.99\,c$ ($296{,}795\text{ km/s}$); achieving Miller's planet's $61{,}362\times$ factor through velocity alone would require $v = (1 - 1.33\times 10^{-10})\,c$. Around a non-spinning Schwarzschild hole ($a=0$), the innermost stable circular orbit sits at $r_\text{ISCO} = 6.0\,r_g$ with circular dilation $dt/d\tau = 1/\sqrt{1 - 3/6} \approx 1.4142$, and static hovering at the photon orbit $r = 3.0\,r_g$ yields only $1.7321$. In contrast, Gargantua's spin parameter $a/M = 1 - 1.3\times 10^{-14}$ pulls the prograde ISCO inward to $1.0000373\,r_g$ ($dt/d\tau = 61{,}871.7$), enabling circular orbits at $1.0000376\,r_g$ with $dt/d\tau = 61{,}362.0$ (Earth orbit $1.0000$, Endurance parking at $99.2\,r_g^\dagger$ gives $1.0154$, and Mann's planet at $40.0\,r_g^\dagger$ gives $1.0394$). Integrating $3.00\text{ hours}$ of proper time at Miller's dilation via trapezoidal integration yields $\Delta t_\text{Earth} = 21.00\text{ years}$.

![Relativistic dilation curves around Schwarzschild and Kerr black holes](figures/ix_00_dilation_curve.png)

### `ix_01_launch.py` — Ranger Launch & LEO Rendezvous with Endurance
This module models the Ranger's launch from a subterranean NASA silo into low Earth orbit and subsequent rendezvous with the parked Endurance. The launch simulation flies a 2-D gravity-turn trajectory over $540\text{ s}$ ($9.0\text{ min}$, approx) across three stages: Stage 1 burns for $150\text{ s}$ to MECO, Stage 2 burns to SECO at $390\text{ s}$ jettisoning the atmospheric shroud, and the Ranger orbital maneuvering system executes circularization at $540\text{ s}$. The booster reaches an orbital altitude of $386.57\text{ km}$ (target $400.0\text{ km}$) with downrange travel of $1{,}928.3\text{ km}$, insertion speed of $7{,}679.0\text{ m/s}$ ($99.98\%$ of circular velocity $7{,}680.2\text{ m/s}$), peak acceleration of $3.50\,g$, and pitch angle of $2.41^\circ$. Terminal orbital rendezvous in the local-vertical local-horizontal (LVLH) frame is solved using the Clohessy-Wiltshire equations from an initial offset of $x_0 = -3{,}200\text{ m}$ (V-bar) and $y_0 = -750\text{ m}$ (R-bar, initial range $3{,}286.7\text{ m}$), reaching a braking gate at $t = 2{,}400\text{ s}$ ($x = -180\text{ m}$) and soft docking contact at $t = 3{,}000\text{ s}$ ($50.0\text{ min}$) with final range under $1\text{ mm}$ ($0.0000\text{ m}$) and relative velocity $0.0000\text{ m/s}$.

![Ranger launch ascent trajectory and Clohessy-Wiltshire rendezvous](figures/ix_01_launch_and_rendezvous.png)

### `ix_02_saturn_transfer.py` — Two Years to Saturn (Heliocentric Lambert Transfer)
This module models the interplanetary transit from Earth ($1.00\text{ AU}$) to Saturn ($9.5826\text{ AU}$) to evaluate the propulsion required for the film's 2.00-year flight duration ($63{,}115{,}200\text{ s}$). A minimum-energy Hohmann transfer orbit ($a_H = 5.2913\text{ AU}$) requires a transit duration of $6.09\text{ years}$ ($192{,}055{,}059\text{ s}$), departing LEO with $\Delta v = 7.29\text{ km/s}$ ($v_\infty = 10.30\text{ km/s}$, $C_3 = 106.0\text{ km}^2/\text{s}^2$) and arriving with $v_\infty = 5.44\text{ km/s}$ relative to Saturn. To complete the crossing in exactly $2.00\text{ years}$, the Endurance executes a fast heliocentric hyperbolic arc solved via universal-variable Lambert targeting. This trajectory requires an impulsive LEO departure $\Delta v = 10.34\text{ km/s}$ (approx, $v_\infty = 14.38\text{ km/s}$, $C_3 = 206.7\text{ km}^2/\text{s}^2$), crosses the orbit of Mars at $t = 63.9\text{ days}$ at heliocentric distance $r = 1.531\text{ AU}$, and intercepts Saturn at $r = 9.5826\text{ AU}$ with an arrival hyperbolic excess speed of $v_\infty = 19.11\text{ km/s}$.

![Heliocentric transfer geometry from Earth to Saturn](figures/ix_02_saturn_transfer.png)

### `ix_03_wormhole.py` — Through the Wormhole Near Saturn
The Ellis wormhole, r(l) = √(ρ² + l²), with a throat radius of 1 km (approx; the film gives no number). Besides the embedding diagram and the light-bending angle, the module computes exactly what a camera near the throat sees: for each direction on the image, a light ray with impact parameter b = r(l₀) sin θ either passes the throat (b < ρ) and shows the other galaxy, or swings around it (b > ρ) and shows our own sky, bent. The angle it sweeps, ∫ b dr / (√(r² − ρ²) √(r² − b²)), fixes which point of which sky you see. `lensing_tables()` gives these tables for the camera from 15 km out to the throat; the viewer turns them into lensed frames, so Saturn also appears as a thin arc near the rim. Tests check the flat-space limit and that the sphere's edge sits at asin(ρ / r(l₀)).

![Ellis wormhole embedding diagram and null geodesic gravitational lensing](figures/ix_03_wormhole.png)

### `ix_04_gargantua.py` — The Gargantua System (Near-Extremal Kerr Black Hole)
Gargantua's scales (100 million Suns, r_g ≈ 0.99 AU, spin 1 − 1.3×10⁻¹⁴), its radii (horizon, photon orbit, innermost stable orbit, Miller's orbit, the Endurance's parking orbit at about 99 r_g), and Miller's 1.72-hour orbit by a far-away clock (Thorne: 1.7 h). It also contains a light-ray tracer: photons are traced backwards from a camera through the Kerr metric with Hamilton's equations, and each one that crosses the thin disk takes the disk's colour, shifted by g = 1 / (u^t (1 − ΩL)) (gravitational redshift plus Doppler) and brightened as g⁴. The image is rendered at spin 0.999, since the film's near-maximum spin can't be traced numerically; it shows the far side of the disk bent over the shadow and the approaching side brighter, which the film's render left out. A test checks the traced shadow of a non-spinning hole against its exact radius, 3√3 r_g.

![Gargantua ray-traced at spin 0.999, with its thin disk](figures/ix_04_gargantua_render.png)

![Gargantua's radii and the planets' orbits](figures/ix_04_gargantua.png)

### `ix_05_miller.py` — Miller's Planet Excursion & Extreme Time Dilation
The trip to Miller's planet and back. The Ranger's fall from the parking orbit (99.2 r_g) to Miller's depth (r = 1.0000376 r_g) is a real orbit of the spinning black hole: 6.5 days of Cooper's time and, because the orbit lingers near its closest point, 2.04 years on Earth each way. Leaving the parking orbit needs 0.08 c and matching Miller's orbit 0.31 c, shedding 42% of the Ranger's energy; no rocket can do either, so each is modelled as a slingshot around a smaller black hole of about 10⁴ Suns, as Thorne suggests (a Newtonian flyby, approx; the gentlest turn keeps tidal stretch on the Ranger near 2.4 g). The surface stay, 2 h 25 min, is solved so the excursion costs exactly 23 years, 4 months and 8 days. The tides use the general-relativistic tidal field of a circular Kerr orbit: to hold together, Miller's planet needs a density of at least 44 g/cm³, 8 times Earth's, which the film doesn't address. Thorne's rocking planet explains the waves: its tidal bulge is 172 km high, so rocking by 0.40° raises 1.2 km waves, one as Doyle is lost and the next as the Ranger lifts off.

![Miller's planet excursion timeline and tidal wave physics](figures/ix_05_miller_excursion.png)

### `ix_06_mann.py` — Mann's Planet — 68 RPM Spin Docking & Atmospheric Pullout
This module models the rotational dynamics of the damaged Endurance following Dr. Mann's failed airlock docking, the synchronization flight of Ranger 2, and the recovery from Mann's upper atmosphere. The blown airlock induces an uncontrolled rotation of $68.0\text{ RPM}$ ($\omega = 7.1209\text{ rad/s}$). Across the station's $32.0\text{ m}$ outer ring radius (approx), tangential rim velocity reaches $227.9\text{ m/s}$, producing centripetal acceleration of $165.5\,g$ ($1{,}622.7\text{ m/s}^2$) at the ring and $8.3\,g$ at pilot stations located $1.6\text{ m}$ off-axis. Cooper aligns Ranger 2 from an initial $0\text{ RPM}$ and $+180.0^\circ$ phase error using a proportional-derivative attitude control loop on the phase error wrapped to $\pm180^\circ$ (only the clamp alignment matters, not the turns lost while spinning up). With roll thrusters limited to $0.26\text{ rad/s}^2$ (approx), the Ranger spins up over about $30\text{ s}$, briefly overshooting to $72.6\text{ RPM}$ to catch the clamps up; at $t = 35\text{ s}$ it turns at $68.18\text{ RPM}$ with $|\Delta\theta| = 1.3^\circ$, mechanical latching engages at $t = 50\text{ s}$ ($|\Delta\theta| = 0.00000^\circ$), and retro-thrusters despin the joined assembly to $0.00\text{ RPM}$ at $t = 85\text{ s}$. Starting from initial altitude $46.0\text{ km}$ descending at $-210.0\text{ m/s}$ in Mann's upper atmosphere (approx), main engines ignite at $t = 55\text{ s}$ producing $1.15\,g$ net vertical acceleration, arresting descent at minimum pullout altitude $15.6\text{ km}$ ($51{,}293\text{ ft}$) at $t = 114.4\text{ s}$ and climbing through $18.2\text{ km}$ at $+200.4\text{ m/s}$.

![Endurance 68 RPM spin-docking telemetry and atmospheric pullout trajectory](figures/ix_06_mann_spin_docking.png)

### `ix_07_slingshot.py` — Gargantua Slingshot, Mass Shedding & Horizon Plunge
The slingshot that costs 51 years. Lingering where one hour costs seven years means riding the circular orbit there, so the pass is built from real orbits joined by changes of orbit: a 42-hour free fall from Mann's distance (about 40 r_g) to Miller's depth (2.04 years on Earth), a slingshot that sheds 0.30 c (41% of the ship's energy) to put the Endurance on the critical orbit, a 6.7-hour skim solved so the whole pass costs exactly 51 years, then Brand's 0.32 c slingshot toward Edmunds' planet. TARS and Cooper detach near the end of the skim; the rocket boost from shedding their mass (1.7 km/s) is tiny next to the slingshots. Cooper's own fall to the horizon is an exact Kerr geodesic: 187 seconds by his clock, while the far-away reading of his time runs to infinity.

![Gargantua slingshot trajectory, mass shedding staging, and horizon plunge](figures/ix_07_gargantua_slingshot.png)

### `ix_08_tesseract.py` — Inside the Tesseract: 4-D Projection & Morse Watch Signal
This module models the geometry of the bulk-constructed four-dimensional hypercube (tesseract) and the transmission of quantum gravity data to Earth using ITU-R M.1677 international Morse code. The 4-D tesseract comprises 16 vertices in $\{-1, +1\}^4$ with Euclidean norm $\|v\| = 2.0000$ and 32 unit edges of length $2.0000$. Under an $SO(4)$ rotation ($a_{xw} = 0.65\text{ rad}$, $a_{yw} = 0.40\text{ rad}$, $a_{zw} = 0.25\text{ rad}$), matrix orthogonality error $\|R^T R - I\|_\text{max}$ is bounded at $1.11\times 10^{-16}$ with vertex norm preservation error $2.22\times 10^{-16}$, projecting onto 2-D coordinates via perspective distances $d_4 = 3.2$ and $d_3 = 4.0$ (4-D depth scale range $[0.631, 2.416]$). To transmit gravitational data through Murph's wristwatch second hand, signal schedules follow ITU timing rules: dot = 1 unit, dash = 3 units, intra-character space = 1 unit, letter space = 3 units, and word space = 7 units. At $0.45\text{ s}$ per unit, the bookshelf message `"STAY"` encodes into 19 intervals, 10 active pulses, and 35 total units ($15.75\text{ s}$ duration), generating pulse twitch start times at $[0.0, 0.9, 1.8, 3.6, 6.3, 7.2, 9.9, 11.7, 12.6, 14.4]\text{ s}$ (ITU standard `"SOS"` spans 27 units, 9 pulses, $12.15\text{ s}$).

![4-D hypercube projection and ITU Morse code watch transmission](figures/ix_08_tesseract_morse.png)

### `ix_09_cooper_station.py` — Cooper Station: O'Neill Cylinder & Final Age Ledger
This module analyzes the artificial gravity mechanics of Cooper Station—an O'Neill cylinder colony orbiting Saturn named for Murph—and reconciles the cumulative mission clock. The cylinder design specifies radius $R = 1{,}600\text{ m}$ (diameter $3.2\text{ km}$), length $16.0\text{ km}$ (approx), and interior land area $160.8\text{ km}^2$. Rotation at $\omega = \sqrt{g_0/R} = 0.07829\text{ rad/s}$ ($0.748\text{ RPM}$, rotation period $80.3\text{ s}$) produces verified $1.000000\,g$ at the cylinder rim ($0.00\,g$ along the non-rotating central docking hub) with tangential rim velocity $125.26\text{ m/s}$ ($450.9\text{ km/h}$). Projectiles launched vertically ("pop-fly") experience Coriolis curvature, rising to a ceiling of $53.9\text{ m}$ before bending backward relative to ground rotation. Reconciling mission time across all phases (Saturn transfer $2.00\text{ yr}$, Miller excursion $23.36\text{ yr}$, Mann transit/stay $\approx 0.17\text{ yr}^\dagger$, slingshot dive $51.00\text{ yr}$, return transit $\approx 1.50\text{ yr}^\dagger$) yields total Earth elapsed time of $78.03\text{ years}$ against Cooper proper time of $2.20\text{ years}$ ($804.5\text{ days}$), a divergence of $75.83\text{ years}$. Cooper wakes at calendar age $124.0\text{ years}$ (biological age $48.17\text{ years}$), implying a launch age of $45.97\text{ years}$ (approx). At reunion, Murph ($10\text{ yr}$ at launch) is $88.03\text{ years}$ old on Cooper Station, while Tom ($15\text{ yr}$ at launch) reached $93.03\text{ years}$ on Earth.

![Cooper Station O'Neill cylinder kinematics and mission age ledger](figures/ix_09_cooper_station.png)

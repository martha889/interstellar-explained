# Interstellar Explained: the physics of Cooper's mission, made readable

Cooper's whole mission in *Interstellar* (2014), from launch off Earth to waking on Cooper Station, worked through with readable Python physics and replayed in an interactive mission viewer. The viewer runs on two clocks: Cooper's own time, and Earth's.

**[Watch the live mission replay →](https://martha889.github.io/interstellar-explained/)**

[![Interstellar Explained: the Ranger on Miller's planet as the first wave arrives, with Cooper's clock, Earth's clock and the Python computing the time dilation](explained/live/screenshot.png)](https://martha889.github.io/interstellar-explained/)

## What's inside

### Live mission viewer

Replay the mission on Cooper's clock, his own proper time since launch. Earth's clock runs alongside it and pulls away wherever gravity slows Cooper's time. The left panel draws each phase:

- the Ranger's climb to orbit and docking with the Endurance
- the two-year transfer to Saturn
- the trip through the wormhole
- the Gargantua system
- the landing and the wave on Miller's planet
- the 68 RPM spin docking at Mann's planet
- the slingshot that costs 51 years on Earth
- the tesseract
- Cooper Station

The right side has two panels:

- **Clocks:** both clocks, the live time-dilation factor on a log meter, and Murph's, Tom's and Cooper's ages.
- **Physics:** the Python that computes the current moment, with its equation and a plain explanation.

Captions paraphrase what happens. No film dialogue, audio or imagery is used. The viewer works offline as one HTML file.

Jump to a moment: [Launch](https://martha889.github.io/interstellar-explained/#launch) · [Saturn](https://martha889.github.io/interstellar-explained/#saturn) · [Wormhole](https://martha889.github.io/interstellar-explained/#wormhole-enter) · [Miller's planet](https://martha889.github.io/interstellar-explained/#miller-landing) · [The wave](https://martha889.github.io/interstellar-explained/#wave1) · [Romilly, 23 years later](https://martha889.github.io/interstellar-explained/#redock) · [Spin docking](https://martha889.github.io/interstellar-explained/#spin-dock) · [Slingshot](https://martha889.github.io/interstellar-explained/#periapsis) · [Event horizon](https://martha889.github.io/interstellar-explained/#horizon) · [Tesseract](https://martha889.github.io/interstellar-explained/#watch) · [Cooper Station](https://martha889.github.io/interstellar-explained/#wake)

### Python walkthroughs

[`explained/`](explained/) holds one module per phase, each with tests and figures:

- relativistic clocks
- the Ranger launch and Clohessy–Wiltshire docking
- a Lambert transfer to Saturn
- the Ellis wormhole and exactly what you'd see through it
- Gargantua's Kerr geometry, and a light-ray tracer for its image
- Miller's planet
- Mann's planet and the spin docking
- the slingshot and Cooper's plunge
- the tesseract and the Morse watch
- Cooper Station

See [`explained/README.md`](explained/README.md) for the module guide.

## The numbers

Gargantua follows Kip Thorne's *The Science of Interstellar*: 100 million solar masses, spinning at 1 − 1.3 × 10⁻¹⁴ of the maximum. With that spin:

| Quantity | Value | Where it comes from |
|---|---|---|
| Miller's orbit | 1.0000376 r_g | Just outside the innermost stable orbit (1.0000373 r_g) |
| Time dilation on Miller's planet | 61,362 | One hour there equals seven years on Earth |
| Miller's orbital period | 1.72 h | Thorne gives 1.7 h |
| Endurance's parking orbit | about 99 r_g | Clocks there run 1.5% slow |
| Ranger's fall to Miller's depth | 6.5 days each way | A real orbit of the spinning black hole; each fall costs 2 years on Earth |
| Braking onto Miller's orbit | 0.31 c | Sheds 42% of the Ranger's energy; no rocket can, so it's a slingshot around a smaller black hole, as Thorne suggests |
| Ranger's stay on Miller's planet | 2 h 25 min | Makes the excursion cost exactly Romilly's 23 years, 4 months, 8 days |
| Miller's planet's density | at least 44 g/cm³ | 8 times Earth's, or Gargantua's tides would pull it apart; the film doesn't address this |
| The waves | 1.2 km, every ~100 min | Thorne's rocking planet: its 172 km tidal bulge shifts as it rocks by 0.4° |
| Slingshot | 42 h fall, 6.7 h skim | Riding the critical orbit for 6.7 hours makes the whole pass cost exactly 51 years |
| Cooper's age at launch | about 46 | Implied by his age of 124 on Cooper Station |
| Murph's age at the reunion | about 88 | Same calculation |

Gargantua's image is ray-traced in Python (at spin 0.999; the near-maximum spin can't be traced numerically), and the wormhole view comes from exact light-bending tables for the Ellis wormhole.

Every number the film doesn't state is marked *approx* in the code and in the viewer.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r explained/requirements.txt
python explained/mission.py                    # narrated walkthrough of every phase, writes the figures
python explained/live/build.py                 # builds explained/live/interstellar_live.html
open explained/live/interstellar_live.html     # works offline
```

Tests: `pip install -r explained/requirements-dev.txt`, then `cd explained && python -m pytest tests -q`. The viewer has a headless-Chrome smoke test: `python explained/live/smoke.py` (add `--shots DIR` to save screenshots, or `--sweep N` to test N points across the mission).

## How the viewer is built

[`explained/live/build.py`](explained/live/build.py) runs the physics modules and builds Earth's clock by integrating the dilation factor along Cooper's path. It places every event on Cooper's timeline and quotes the matching Python source. It then writes everything into one self-contained HTML page. The data format is documented in [`explained/live/DATA.md`](explained/live/DATA.md) and the drawing helpers in [`explained/live/src/FX_API.md`](explained/live/src/FX_API.md). A [GitHub Actions workflow](.github/workflows/pages.yml) rebuilds and deploys the page on every push to `main`.

## Sources

- *Interstellar* (2014), directed by Christopher Nolan, written by Jonathan Nolan and Christopher Nolan. This is an unofficial fan project, not affiliated with the film's makers.
- Kip Thorne, *The Science of Interstellar* (W. W. Norton, 2014).
- Bardeen, Press & Teukolsky (1972) for the Kerr orbit formulas.

A sibling project, [Apollo 11 Explained](https://github.com/martha889/apollo-11-explained), does the same for the Apollo Guidance Computer.

## Licence

[MIT](LICENSE).

# Interstellar Explained Live Viewer Data Schema (`D`)

The mission replay viewer (`explained/live/interstellar_live.html`) embeds a single JSON payload inside `<script id="mission-data" type="application/json">`, parsed into the global `D` object by `00-core.js`.

All mission timestamps `tau` are **Cooper's proper time in seconds since launch** (`tau = 0`). Earth coordinate time `t` is derived by integrating the relativistic time-dilation factor `dt/dtau`. Values not stated in the film or computed directly by a physics module carry `approx: true`.

---

## Top-Level Keys of `D`

| Key | Shape / Type | Description |
|---|---|---|
| `meta` | `{title, subtitle, cooper_age0_y, cooper_age0_approx, murph_age0_y, tom_age0_y, sources[]}` | Page metadata, initial ages at launch (years), and cited references (the 2014 film and Kip Thorne, *The Science of Interstellar*, 2014). Cooper's age at launch (`cooper_age0_y`) is implied by his calendar age of 124 years at `wake` (`approx: true`). |
| `timemap` | `[[tau_s, play_s], ...]` | Piecewise-linear mapping between Cooper's proper time `tau_s` (seconds) and 1× playback time `play_s` (seconds, ~390 s total). Strictly increasing in both columns and dense around short-duration events inside multi-day/year phases. |
| `clock` | `{tau[], t[], dil[], undefined: [{tau0, tau1}]}` | Aligned arrays of Cooper's proper time `tau` (s), Earth coordinate time `t` (s since launch, or `null` inside `undefined` windows), and instantaneous dilation factor `dil` (`dt/dtau`). Inside `undefined` windows (`horizon` to `rescue`), the UI displays `"—"` and `"outside time"`. |
| `phases` | `[{id, name, tau_start, tau_end, scene, playback_s}]` | 10 contiguous mission phases covering `[0, TAU_END]`, mapping each interval to one of the 9 canvas scenes (`launch`, `solar`, `wormhole`, `gargantua`, `miller`, `mann`, `slingshot`, `tesseract`, `station`). |
| `events` | `[{id, tau, label, short, note, approx}]` | Sorted mission milestones along Cooper's proper time `tau`. Deep-linkable via `#<event-id>`, `#t=<play_s>`, or `#tau=<seconds>`. |
| `captions` | `[{tau, who, text, approx}]` | Paraphrased mission moments and physics facts sorted by `tau` (no verbatim film dialogue). `who` is one of `Narration`, `Cooper`, `Brand`, `TARS`, `Romilly`, `Doyle`, `Mann`, `Murph`, `CASE`. |
| `people` | `[{id, name, age0_y, clock: "earth"\|"cooper", approx}]` | Crew and family age definitions (`murph`, `tom` on `"earth"` clock; `cooper` on `"cooper"` biological clock and `"earth"` calendar clock). |
| `code` | `[{tau_start, tau_end, module, func, file, line0, lines[], steps[], title, equation_html, explain}]` | Excerpts for the right-hand Physics panel, pulled via `inspect` from `explained/*.py`. Includes 0-based `steps[]` line indices for the stepping highlight, an HTML/Unicode `equation_html` tab, and a plain-language `explain` paragraph. |
| `tracks` | `{launch:{}, solar:{}, wormhole:{}, gargantua:{}, miller:{}, mann:{}, slingshot:{}, tesseract:{}, station:{}}` | Per-scene trajectory and HUD strip-chart data produced by `track_<scene>()` in `explained/live/build.py`. |

---

## Per-Scene `tracks.<scene>` Conventions

Each scene entry in `D.tracks` contains:
- `frame`: Coordinate frame subtitle displayed in the trajectory panel header.
- `tau`: Monotonically increasing proper-time sample array (seconds).
- `x`, `y`: Primary trajectory coordinates aligned with `tau`.
- `telemetry`: Optional list of `{key, label, unit, tau[], v[]}` strip-chart series rendered by `HUD.strips(sceneName, tau)` in `36-hud.js`.
- `note`: Short explanatory note rendered in the upper-left corner of the scope canvas.

---

## Validation (`validate(d)` in `build.py`)

`build.py` runs `validate(d)` before writing `interstellar_live.html` and verifies:
1. `timemap` is strictly increasing in both `tau_s` and `play_s`.
2. `events` are sorted by `tau`, fall within `[0, TAU_END]`, and carry all required keys.
3. `phases` are contiguous and span `[0, TAU_END]`.
4. `clock.tau`, `clock.t`, and `clock.dil` have identical lengths; `clock.tau` is strictly increasing; `clock.t` is `null` inside `clock.undefined` windows and finite everywhere else.
5. `captions` are sorted by `tau`, fall within `[0, TAU_END]`, and use only the allowed speaker names.
6. `tracks` contains all 9 scenes, with aligned `tau`/`x`/`y` arrays and monotonic `tau`.
7. `code` entries contain all required schema fields.

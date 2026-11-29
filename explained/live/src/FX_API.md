# Interstellar Explained Live Canvas & FX API Reference

All helpers in `30-canvas.js` and the `FX` object in `35-fx.js` share the single IIFE scope.
- **Master Clock**: Every scene function is called as `SCENES[name](tau, dt)`, where `tau` is **Cooper's proper time in seconds since launch** and `dt` is the frame time step in seconds.
- **Coordinates & Units**: Screen positions (`x`, `y`) and radii (`r`, `rpx`) are in **CSS pixels** (`0..W`, `0..H`, origin top-left, **canvas `+y` is down**, `+x` is right; HiDPI scaling `DPR` is already applied to `ctx`).
- **Angles**: `ang` is in **radians** (`0` = right `+x`, `Math.PI / 2` = down `+y`, `-Math.PI / 2` = up `-y`, matching `Math.atan2(dy, dx)`).
- **Reduced Motion**: When the global `reduceMotion` is `true`, all `FX` calls degrade automatically to static renders or no-ops.

---

## 1. Core & Clock Helpers (`00-core.js`)

### `sampleTrack(tauArr, keys, tau)`
Linearly interpolates multiple arrays aligned with `tauArr` at proper time `tau`, returning an object with each requested key plus `i` (segment index) and `f` (`0..1` segment fraction).
```js
var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
```

### `sampleClock(tau)`
Interpolates `D.clock` at proper time `tau`, returning `{ tau, t, dil, undefined }`, where `t` is Earth coordinate time in seconds (`null` inside `D.clock.undefined` windows) and `dil` is `dt/dtau`.

### `fmtTau(tau)` / `fmtEarth(t)`
Formats Cooper's proper time as `'Y d HH:MM:SS'` (`d` = integer days since launch) and Earth coordinate time as `'Y y M mo D d'` (or `'—'` when `t === null`).

---

## 2. `FX` Object (`35-fx.js`)

### `FX.trail(xs, ys, X, Y, i0, iHead, fHead, color, opts)`
Draws a comet trajectory trail from index `i0` to the exact interpolated head `(iHead, fHead)` where width and alpha ramp up toward the spacecraft, with a soft glow near the head.
- **Units**: `xs, ys` world arrays; `X, Y` world-to-CSS-px functions; `i0, iHead` integer indices; `fHead` fraction `0..1` (`s.f` from `sampleTrack`); `opts`: `{ width: 2.4, tail: 60, alpha: 1, baseAlpha: 0.25, glow: true }`.
```js
var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.ice, { width: 2.4, tail: 50 });
```

### `FX.exhaust(x, y, ang, power01, opts)`
Renders a flickering additive (`'lighter'`) core flame (hot white to amber) and spawns throttle-scaled pooled exhaust particles streaming behind the spacecraft.
- **Units**: `x, y` CSS px; `ang` craft forward/thrust heading in radians (exhaust shoots along `ang + Math.PI`; pass `opts.nozzleAngle: true` if `ang` is already the nozzle exit direction); `power01` throttle `0..1`; `opts`: `{ color: C.amber, scale: 1, offset: 5, spread: 0.42, nozzleAngle: false }`.

### `FX.craft(kind, x, y, ang, scale, opts)`
Draws a crisp vector spacecraft silhouette centered at `(x, y)` rotated by `ang`, optionally firing its engine plume.
- **Kinds**:
  - `'ranger'`: Sleek aerodynamic lifting-body wedge spacecraft with forward chine, angled cockpit canopy, and twin aft nozzles.
  - `'endurance'`: Ring of 12 habitat/engine modules around a central docking hub connected by 4 radial spoke tunnels.
  - `'lander'`: Boxy heavy cargo lander with structural frame, dorsal cargo bay, and dual aft thrusters.
  - `'rocket'`: Multi-stage heavy launch booster with interstage rings and Ranger fairing atop.
  - `'probe'` / `'capsule'`: Compact circular probe glyph.
- **Units**: `x, y` CSS px; `ang` nose heading in radians (`0` = `+x` right; pass `opts.upright: true` if `ang = 0` means nose up `-y`); `scale` multiplier (`1` = 24 px) or pixel size (`16..48`); `opts`: boolean (`engineOn`), number (`throttle 0..1`), or `{ engine: bool, throttle: 0..1, upright: bool, color: hex }`.
```js
FX.craft("endurance", ex, ey, rotAng, 1.2);
FX.craft("ranger", px, py, ang, 1.0, { engine: true, throttle: 0.9 });
```

### `FX.ping(x, y, color)` / `FX.flash(color, strength)` / `FX.shake(strength)` / `FX.dust(x, y, strength, burst)` / `FX.glowDot(x, y, r, color)`
Visual telemetry and environmental effects in CSS px:
- `FX.ping(x, y, color)`: Spawns an expanding dual-ring telemetry pulse at `(x, y)`.
- `FX.flash(color, strength)`: Brief full-canvas tint overlay (`strength` `0..0.45`).
- `FX.shake(strength)`: Decaying camera shake in CSS px (`strength` `0..14`).
- `FX.dust(x, y, strength, burst)`: Sprays low-angle surface dust/spray particles left and right from `(x, y)`.
- `FX.glowDot(x, y, r, color)`: Draws an immediate glowing telemetry dot with core radius `r` and radial halo.

### `FX.vignette()` / `FX.scanline(opts)` / `FX.grid(opts)`
Post-scene scope overlays covering `0..W, 0..H` CSS px (`FX.vignette()` is called automatically by `90-main.js` after every scene).

---

## 3. Canvas Helpers (`30-canvas.js`)

### `smooth(target, scene, dt)` & `mapXf(v)`
Critically damped spring camera easing per numeric property of `target` (`dt` in seconds); snaps immediately when `scene` changes or under `reduceMotion`. `mapXf(v)` maps `{ cx, cy, span }` world coordinates to CSS px `{ X, Y, s }`.
```js
var v = smooth({ cx: 0, cy: 0, span: 240 }, "gargantua", dt);
var M = mapXf(v);
```

### `drawStars()`
Draws a cached 3-layer starfield with a faint diagonal Milky Way band, subtle camera-view parallax, and gentle star twinkle across `0..W, 0..H` CSS px.

### `body(x, y, rpx, color, name)`
Renders procedural Earth (continents, ocean, atmosphere glow), Saturn (with rings), Gargantua (black hole shadow with warped amber accretion disk & photon ring), or shaded planetary discs with an uppercase label.

### `polyline(xs, ys, X, Y, i0, i1, color, width, dash, alpha)`
Strokes `xs[i0..i1], ys[i0..i1]` mapped through `X, Y` in CSS px; solid paths automatically receive a soft dual-layer glow underlay.

### `marker(x, y, color, name, opts)`
Draws a spacecraft reticle at `(x, y)` CSS px with soft glow, pulsing halo ring, and uppercase label over a dark pill backing (`opts`: `{ dx: 10, dy: -10, align: "left" }`).

### `chart(v, xl, yl)` / `readout(rows)` / `note(text)` / `scaleBar(unitPerPx, unitLabel)`
- `chart(v, xl, yl)`: Draws a recessed 2-D profile chart frame for `{ x0, x1, y0, y1 }` and returns `{ X, Y, m, pw, ph, done }`.
- `readout(rows)`: Top-right block of `[label, value, optionalColor]` telemetry rows.
- `note(text)`: Top-left wrapped explanatory note (up to 3 lines).
- `scaleBar(unitPerPx, unitLabel)`: Bottom-left automatic scale bar (default unit `"km"`).

  // ---------- FX: particles, trails, spacecraft glyphs, overlays ----------
  var FX = (function () {
    var MAX_P = 600;
    var pActive = new Uint8Array(MAX_P);
    var pKind = new Uint8Array(MAX_P); // 0 = exhaust, 1 = dust/spray
    var px = new Float32Array(MAX_P);
    var py = new Float32Array(MAX_P);
    var vx = new Float32Array(MAX_P);
    var vy = new Float32Array(MAX_P);
    var pAge = new Float32Array(MAX_P);
    var pLife = new Float32Array(MAX_P);
    var pR0 = new Float32Array(MAX_P);
    var pR1 = new Float32Array(MAX_P);
    var pCursor = 0, activeCount = 0;
    var frameId = 1, exhaustDrawnFrame = 0, dustDrawnFrame = 0;

    // Pings (expanding event rings)
    var MAX_PINGS = 16;
    var pings = [];
    for (var pi = 0; pi < MAX_PINGS; pi++) {
      pings.push({ active: false, x: 0, y: 0, age: 0, life: 0.9, color: "#f2b13c" });
    }
    var activePings = 0;

    // Full-canvas flash & decaying camera shake
    var flashAlpha = 0, flashColor = "#f2b13c";
    var shakeAmp = 0, shakeClock = 0;
    var lastMarkX = 0, lastMarkY = 0, lastMarkValid = false;

    // Deterministic fast PRNG for particle variation
    var fxSeed = 918273;
    function frnd() {
      fxSeed = (fxSeed * 1664525 + 1013904223) >>> 0;
      return fxSeed / 4294967296;
    }

    function spawnParticle(kind, x, y, svx, svy, life, r0, r1) {
      if (reduceMotion) return;
      var idx = pCursor;
      pCursor = (pCursor + 1) % MAX_P;
      if (!pActive[idx]) activeCount++;
      pActive[idx] = 1;
      pKind[idx] = kind;
      px[idx] = x;
      py[idx] = y;
      vx[idx] = svx;
      vy[idx] = svy;
      pAge[idx] = 0;
      pLife[idx] = life;
      pR0[idx] = r0;
      pR1[idx] = r1;
    }

    function reset() {
      for (var i = 0; i < MAX_P; i++) pActive[i] = 0;
      activeCount = 0;
      for (var j = 0; j < MAX_PINGS; j++) pings[j].active = false;
      activePings = 0;
      flashAlpha = 0;
      shakeAmp = 0;
      api.shakeX = 0;
      api.shakeY = 0;
      if (!state.playing) {
        view = null;
        viewMoving = false;
      }
      lastMarkValid = false;
    }

    function tick(dt) {
      frameId++;
      if (reduceMotion) {
        if (activeCount > 0 || activePings > 0 || flashAlpha > 0 || shakeAmp > 0) reset();
        return false;
      }
      var step = dt > 0 ? Math.min(0.1, dt) : 0;
      if (step <= 0) return isActive();

      if (activeCount > 0) {
        var alive = 0;
        for (var i = 0; i < MAX_P; i++) {
          if (!pActive[i]) continue;
          var age = pAge[i] + step;
          if (age >= pLife[i]) {
            pActive[i] = 0;
            continue;
          }
          pAge[i] = age;
          px[i] += vx[i] * step;
          py[i] += vy[i] * step;
          if (pKind[i] === 1) {
            vy[i] += 18 * step;
            vx[i] *= (1 - 1.8 * step);
          } else {
            vx[i] *= (1 - 1.2 * step);
            vy[i] *= (1 - 1.2 * step);
          }
          alive++;
        }
        activeCount = alive;
      }

      if (activePings > 0) {
        var pAlive = 0;
        for (var j = 0; j < MAX_PINGS; j++) {
          var pg = pings[j];
          if (!pg.active) continue;
          pg.age += step;
          if (pg.age >= pg.life) {
            pg.active = false;
            continue;
          }
          pAlive++;
        }
        activePings = pAlive;
      }

      if (flashAlpha > 0) {
        flashAlpha -= step * 0.85;
        if (flashAlpha < 0.004) flashAlpha = 0;
      }

      if (shakeAmp > 0.05) {
        shakeClock += step * 52;
        shakeAmp *= Math.exp(-step * 7.2);
        if (shakeAmp < 0.05) {
          shakeAmp = 0;
          api.shakeX = 0;
          api.shakeY = 0;
        } else {
          api.shakeX = Math.sin(shakeClock * 1.7) * Math.cos(shakeClock * 0.9) * shakeAmp;
          api.shakeY = Math.cos(shakeClock * 2.1) * Math.sin(shakeClock * 1.3) * shakeAmp;
        }
      } else {
        shakeAmp = 0;
        api.shakeX = 0;
        api.shakeY = 0;
      }
      return isActive();
    }

    function isActive() {
      if (reduceMotion) return false;
      return activeCount > 0 || activePings > 0 || flashAlpha > 0.004 || shakeAmp > 0.05;
    }

    function drawExhaustParticles() {
      if (exhaustDrawnFrame === frameId || activeCount === 0 || reduceMotion) return;
      exhaustDrawnFrame = frameId;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (var i = 0; i < MAX_P; i++) {
        if (!pActive[i] || pKind[i] !== 0) continue;
        var u = Math.max(0, Math.min(1, pAge[i] / pLife[i]));
        var r = Math.max(0.1, pR0[i] + (pR1[i] - pR0[i]) * u);
        var alpha = (1 - u) * (1 - u) * 0.72;
        if (u < 0.24) ctx.fillStyle = "#fff9e6";
        else if (u < 0.62) ctx.fillStyle = "#ffb840";
        else ctx.fillStyle = "#e05219";
        ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
        ctx.beginPath();
        ctx.arc(px[i], py[i], r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    function drawDustParticles() {
      if (dustDrawnFrame === frameId || activeCount === 0 || reduceMotion) return;
      dustDrawnFrame = frameId;
      ctx.save();
      ctx.fillStyle = C.mann || "#c8d6e8";
      for (var i = 0; i < MAX_P; i++) {
        if (!pActive[i] || pKind[i] !== 1) continue;
        var u = Math.max(0, Math.min(1, pAge[i] / pLife[i]));
        var r = Math.max(0.1, pR0[i] + (pR1[i] - pR0[i]) * u);
        ctx.globalAlpha = Math.max(0, Math.min(1, (1 - u) * 0.42));
        ctx.beginPath();
        ctx.arc(px[i], py[i], r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    // Comet trail ending at exact interpolated head position
    function trail(xs, ys, X, Y, i0, iHead, fHead, color, opts) {
      if (!xs || !ys || !xs.length) return;
      opts = opts || {};
      i0 = Math.max(0, i0 | 0);
      iHead = Math.max(i0, Math.min(xs.length - 1, iHead | 0));
      var f = fHead == null ? 0 : Math.max(0, Math.min(1, fHead));
      if (iHead <= i0 && f <= 1e-5) return;

      var iNext = Math.min(xs.length - 1, iHead + 1);
      var hx = X(xs[iHead] + (xs[iNext] - xs[iHead]) * f);
      var hy = Y(ys[iHead] + (ys[iNext] - ys[iHead]) * f);
      var w = opts.width || 2.4;
      var col = color || C.ice;
      var baseA = opts.baseAlpha == null ? 0.25 : opts.baseAlpha;

      ctx.save();
      ctx.strokeStyle = col;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.setLineDash([]);

      if (baseA > 0 && iHead > i0) {
        ctx.beginPath();
        ctx.moveTo(X(xs[i0]), Y(ys[i0]));
        for (var i = i0 + 1; i <= iHead; i++) ctx.lineTo(X(xs[i]), Y(ys[i]));
        ctx.lineTo(hx, hy);
        ctx.lineWidth = Math.max(1, w * 0.55);
        ctx.globalAlpha = baseA;
        ctx.stroke();
      }

      var span = Math.max(1, iHead - i0);
      var tailCount = opts.tail || Math.min(84, Math.max(16, Math.round(span * 0.42)));
      var tStart = Math.max(i0, iHead - tailCount);
      var totalPts = iHead - tStart;
      var bands = Math.min(8, Math.max(1, totalPts + (f > 0 ? 1 : 0)));

      for (var b = 0; b < bands; b++) {
        var b0 = Math.floor(tStart + (totalPts * b) / bands);
        var b1 = Math.floor(tStart + (totalPts * (b + 1)) / bands);
        var isLast = b === bands - 1;
        if (b1 <= b0 && !isLast) continue;
        var frac = (b + 1) / bands;
        ctx.beginPath();
        ctx.moveTo(X(xs[b0]), Y(ys[b0]));
        for (var k = b0 + 1; k <= b1; k++) ctx.lineTo(X(xs[k]), Y(ys[k]));
        if (isLast && f > 0) ctx.lineTo(hx, hy);

        var segW = w * (0.42 + 0.72 * frac);
        var segA = (opts.alpha == null ? 1 : opts.alpha) * (0.14 + 0.86 * frac * frac);
        if (frac > 0.6 && opts.glow !== false) {
          ctx.lineWidth = segW * 3.1;
          ctx.globalAlpha = segA * 0.20;
          ctx.stroke();
        }
        ctx.lineWidth = segW;
        ctx.globalAlpha = segA;
        ctx.stroke();
      }

      var tipStart = Math.max(i0, iHead - 2);
      ctx.beginPath();
      ctx.moveTo(X(xs[tipStart]), Y(ys[tipStart]));
      for (var m = tipStart + 1; m <= iHead; m++) ctx.lineTo(X(xs[m]), Y(ys[m]));
      ctx.lineTo(hx, hy);
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = Math.max(0.9, w * 0.45);
      ctx.globalAlpha = (opts.alpha == null ? 1 : opts.alpha) * 0.55;
      ctx.stroke();
      ctx.restore();
    }

    // Throttle-scaled engine exhaust & pooled particles
    function exhaust(x, y, ang, power01, opts) {
      var pwr = power01 == null ? 1 : Math.max(0, Math.min(1.5, power01));
      if (pwr <= 0.005) return;
      opts = opts || {};
      var scale = opts.scale || 1;
      var col = opts.color || C.amber;
      var offset = opts.offset == null ? 5 * scale : opts.offset;
      var outAng = opts.nozzleAngle ? ang : ang + Math.PI;
      api._mark(x, y, col);

      if (reduceMotion) {
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(outAng);
        var sLen = (14 + 14 * pwr) * scale, sWid = (2.8 + 1.8 * pwr) * scale;
        ctx.beginPath();
        ctx.moveTo(offset, -sWid);
        ctx.lineTo(offset + sLen, 0);
        ctx.lineTo(offset, sWid);
        ctx.closePath();
        ctx.fillStyle = col;
        ctx.globalAlpha = 0.82;
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(offset, -sWid * 0.5);
        ctx.lineTo(offset + sLen * 0.55, 0);
        ctx.lineTo(offset, sWid * 0.5);
        ctx.closePath();
        ctx.fillStyle = "#fff8e7";
        ctx.globalAlpha = 0.9;
        ctx.fill();
        ctx.restore();
        return;
      }

      var ca = Math.cos(outAng), sa = Math.sin(outAng);
      var nx = x + ca * offset, ny = y + sa * offset;
      if (state.playing) {
        var count = Math.max(1, Math.round(pwr * 3));
        for (var i = 0; i < count; i++) {
          var spread = (frnd() - 0.5) * (opts.spread || 0.42);
          var pa = outAng + spread;
          var spd = (36 + frnd() * 58) * (0.55 + 0.65 * pwr) * scale;
          var life = (0.18 + frnd() * 0.24) * (0.75 + 0.35 * scale);
          var r0 = (1.4 + frnd() * 1.1) * scale * (0.7 + 0.4 * pwr);
          var r1 = r0 * (2.1 + frnd() * 0.9);
          spawnParticle(0, nx + (frnd() - 0.5) * 2, ny + (frnd() - 0.5) * 2, Math.cos(pa) * spd, Math.sin(pa) * spd, life, r0, r1);
        }
      }

      drawExhaustParticles();

      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(outAng);
      ctx.globalCompositeOperation = "lighter";

      var phase = state.playing ? (performance.now() * 0.018) : (state.play * 13.7);
      var flick = 0.88 + 0.22 * Math.sin(phase * 3.1);
      var len = (15 + 19 * pwr) * scale * flick;
      var wid = (3.1 + 2.2 * pwr) * scale;

      var pg = ctx.createRadialGradient(offset + len * 0.22, 0, 1, offset + len * 0.35, 0, len * 0.88);
      pg.addColorStop(0, col);
      pg.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = pg;
      ctx.globalAlpha = 0.44 * Math.min(1, pwr + 0.2);
      ctx.beginPath();
      ctx.arc(offset + len * 0.3, 0, len * 0.78, 0, Math.PI * 2);
      ctx.fill();

      for (var ep = 0; ep < 7; ep++) {
        var eu = ((ep / 7) + (phase * 0.08) % (1 / 7));
        var ex = offset + eu * len * 1.25;
        var ey = Math.sin(ep * 2.7 + phase) * wid * (0.35 + eu * 0.85);
        var er = (1.3 + eu * 2.8) * scale * (0.65 + 0.35 * pwr);
        ctx.fillStyle = eu < 0.3 ? "#fff9e6" : eu < 0.68 ? "#ffb840" : "#e05219";
        ctx.globalAlpha = (1 - eu) * (1 - eu) * 0.62;
        ctx.beginPath();
        ctx.arc(ex, ey, er, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.beginPath();
      ctx.moveTo(offset, -wid);
      ctx.quadraticCurveTo(offset + len * 0.55, -wid * 0.45, offset + len, Math.sin(phase * 1.9) * 1.2);
      ctx.quadraticCurveTo(offset + len * 0.55, wid * 0.45, offset, wid);
      ctx.closePath();
      ctx.fillStyle = col;
      ctx.globalAlpha = 0.80;
      ctx.fill();

      var coreLen = len * (0.54 + 0.08 * Math.cos(phase * 2.3));
      ctx.beginPath();
      ctx.moveTo(offset, -wid * 0.52);
      ctx.lineTo(offset + coreLen, 0);
      ctx.lineTo(offset, wid * 0.52);
      ctx.closePath();
      ctx.fillStyle = "#fff9eb";
      ctx.globalAlpha = 0.95;
      ctx.fill();

      ctx.restore();
    }

    // Vector spacecraft silhouettes for Interstellar:
    // 'ranger', 'endurance' (ring of 12 modules around a central hub), 'lander', 'rocket', plus generic 'probe'/'station'
    // Angle convention: ang = 0 points right (+x); pass opts.upright = true if ang = 0 means nose up (-y).
    function craft(kind, x, y, ang, scale, opts) {
      var k = String(kind || "ranger").toLowerCase();
      var s = (scale == null || scale <= 0) ? 1 : (scale >= 8 ? scale / 24 : scale);
      var eng = false, pwr = 0.9, upright = false, col = null;
      if (typeof opts === "boolean") {
        eng = opts;
      } else if (typeof opts === "number") {
        eng = opts > 0; pwr = opts;
      } else if (opts) {
        if (opts.throttle != null) { eng = opts.throttle > 0; pwr = opts.throttle; }
        else if (opts.power != null) { eng = opts.power > 0; pwr = opts.power; }
        else { eng = !!(opts.engine || opts.engineOn || opts.burning || opts.burn || opts.plume); }
        upright = !!opts.upright;
        col = opts.color || null;
      }
      var rot = (ang || 0) - (upright ? Math.PI * 0.5 : 0);
      var defaultCol = (k === "endurance" || k === "lander") ? C.amber : C.ice;
      api._mark(x, y, col || defaultCol);

      if (eng) {
        var nozOff = (k === "rocket" ? 13 : k === "endurance" ? 12 : k === "lander" ? 10 : 9.5) * s;
        exhaust(x, y, rot, pwr, { scale: s, offset: nozOff, color: C.amber });
      }

      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(rot);
      ctx.scale(s, s);
      ctx.lineJoin = "round";
      ctx.lineCap = "round";

      var strokeDark = C.bg || "#0d121b";
      var hullWhite = "#e8f0fa";
      var metalCol = "#93a6bf";
      var accentCol = col || defaultCol;

      if (k === "endurance") {
        // Ring of 12 habitat/engine modules around a central docking hub
        var ringR = 10.5;
        // 4 radial spoke tunnels connecting central hub to the ring
        ctx.strokeStyle = metalCol;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        for (var sp = 0; sp < 4; sp++) {
          var sa = sp * Math.PI * 0.5;
          ctx.moveTo(0, 0);
          ctx.lineTo(Math.cos(sa) * ringR, Math.sin(sa) * ringR);
        }
        ctx.stroke();

        // Connecting structural ring backbone
        ctx.strokeStyle = "#5c6f87";
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.arc(0, 0, ringR, 0, Math.PI * 2);
        ctx.stroke();

        // 12 perimeter modules
        for (var m = 0; m < 12; m++) {
          var ma = (m / 12) * Math.PI * 2;
          ctx.save();
          ctx.translate(Math.cos(ma) * ringR, Math.sin(ma) * ringR);
          ctx.rotate(ma);
          ctx.fillStyle = (m % 3 === 0) ? accentCol : hullWhite;
          ctx.strokeStyle = strokeDark;
          ctx.lineWidth = 0.9;
          ctx.fillRect(-1.8, -2.2, 3.6, 4.4);
          ctx.strokeRect(-1.8, -2.2, 3.6, 4.4);
          ctx.restore();
        }

        // Central docking hub
        ctx.fillStyle = hullWhite;
        ctx.strokeStyle = strokeDark;
        ctx.lineWidth = 1.1;
        ctx.beginPath();
        ctx.arc(0, 0, 3.1, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = accentCol;
        ctx.beginPath();
        ctx.arc(0, 0, 1.3, 0, Math.PI * 2);
        ctx.fill();
      } else if (k === "rocket") {
        // Multi-stage heavy launcher with Ranger atop
        ctx.fillStyle = "#5b677a";
        ctx.fillRect(-14, -3.4, 2.5, 1.8);
        ctx.fillRect(-14, -0.9, 2.5, 1.8);
        ctx.fillRect(-14, 1.6, 2.5, 1.8);

        ctx.fillStyle = hullWhite;
        ctx.strokeStyle = strokeDark;
        ctx.lineWidth = 1.1;
        ctx.beginPath();
        ctx.moveTo(-11.5, -3.8);
        ctx.lineTo(3.5, -3.8);
        ctx.lineTo(5.2, -2.8);
        ctx.lineTo(8.5, -2.8);
        ctx.lineTo(13.2, 0);
        ctx.lineTo(8.5, 2.8);
        ctx.lineTo(5.2, 2.8);
        ctx.lineTo(3.5, 3.8);
        ctx.lineTo(-11.5, 3.8);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();

        // Interstage bands & Ranger fairing markings
        ctx.fillStyle = strokeDark;
        ctx.fillRect(-4.2, -3.7, 1.8, 7.4);
        ctx.fillRect(3.6, -2.8, 1.4, 5.6);
        ctx.fillStyle = accentCol;
        ctx.beginPath();
        ctx.moveTo(8.5, -2.5);
        ctx.lineTo(13.0, 0);
        ctx.lineTo(8.5, 2.5);
        ctx.closePath();
        ctx.fill();
      } else if (k === "lander") {
        // Heavy boxy cargo lander with dorsal frame and landing legs
        ctx.fillStyle = "#5b677a";
        ctx.fillRect(-10.5, -2.8, 2.2, 1.8);
        ctx.fillRect(-10.5, 1.0, 2.2, 1.8);

        ctx.fillStyle = metalCol;
        ctx.strokeStyle = strokeDark;
        ctx.lineWidth = 1.1;
        ctx.fillRect(-8.5, -5.2, 15.0, 10.4);
        ctx.strokeRect(-8.5, -5.2, 15.0, 10.4);

        // Cargo bay & forward cabin
        ctx.fillStyle = accentCol;
        ctx.fillRect(-5.5, -3.6, 8.2, 7.2);
        ctx.fillStyle = hullWhite;
        ctx.beginPath();
        ctx.moveTo(6.5, -4.8);
        ctx.lineTo(10.5, -2.4);
        ctx.lineTo(10.5, 2.4);
        ctx.lineTo(6.5, 4.8);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();

        // Cockpit viewport
        ctx.fillStyle = strokeDark;
        ctx.fillRect(7.2, -2.0, 2.0, 4.0);
      } else if (k === "probe" || k === "capsule") {
        // Compact probe / capsule glyph
        ctx.fillStyle = accentCol;
        ctx.strokeStyle = strokeDark;
        ctx.lineWidth = 1.1;
        ctx.beginPath();
        ctx.arc(0, 0, 5.8, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = hullWhite;
        ctx.beginPath();
        ctx.arc(1.5, 0, 2.2, 0, Math.PI * 2);
        ctx.fill();
      } else {
        // Default: 'ranger' — sleek faceted lifting-body wedge spacecraft
        // Twin aft thrusters
        ctx.fillStyle = "#5b677a";
        ctx.fillRect(-10.5, -3.2, 2.4, 2.1);
        ctx.fillRect(-10.5, 1.1, 2.4, 2.1);

        // Delta lifting-body fuselage with swept chines
        ctx.fillStyle = hullWhite;
        ctx.strokeStyle = strokeDark;
        ctx.lineWidth = 1.1;
        ctx.beginPath();
        ctx.moveTo(-8.8, -6.2);
        ctx.lineTo(1.5, -4.4);
        ctx.lineTo(11.8, -0.9);
        ctx.lineTo(11.8, 0.9);
        ctx.lineTo(1.5, 4.4);
        ctx.lineTo(-8.8, 6.2);
        ctx.lineTo(-7.4, 0);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();

        // Dark thermal protection spine & forward chine accent
        ctx.fillStyle = accentCol;
        ctx.beginPath();
        ctx.moveTo(-6.2, -3.4);
        ctx.lineTo(3.2, -2.2);
        ctx.lineTo(9.4, 0);
        ctx.lineTo(3.2, 2.2);
        ctx.lineTo(-6.2, 3.4);
        ctx.closePath();
        ctx.fill();

        // Faceted cockpit canopy windows
        ctx.fillStyle = strokeDark;
        ctx.beginPath();
        ctx.moveTo(2.4, -2.0);
        ctx.lineTo(6.2, -0.8);
        ctx.lineTo(6.2, 0.8);
        ctx.lineTo(2.4, 2.0);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
    }

    function ping(x, y, color) {
      if (reduceMotion) return;
      for (var i = 0; i < MAX_PINGS; i++) {
        if (!pings[i].active) {
          pings[i].active = true;
          pings[i].x = x;
          pings[i].y = y;
          pings[i].age = 0;
          pings[i].life = 0.95;
          pings[i].color = color || C.amber;
          activePings++;
          state.dirty = true;
          return;
        }
      }
    }

    function flash(color, strength) {
      if (reduceMotion) return;
      flashColor = color || C.amber;
      flashAlpha = Math.max(flashAlpha, Math.min(0.45, strength == null ? 0.16 : strength));
      state.dirty = true;
    }

    function shake(strength) {
      if (reduceMotion) return;
      shakeAmp = Math.max(shakeAmp, Math.min(14, strength == null ? 4 : strength));
      state.dirty = true;
    }

    function dust(x, y, strength, burst) {
      var str = strength == null ? 1 : Math.max(0, Math.min(2, strength));
      if (str <= 0.01) return;
      ctx.save();
      ctx.fillStyle = C.mann || "#c8d6e8";
      ctx.globalAlpha = 0.20 * Math.min(1, str);
      ctx.beginPath();
      ctx.ellipse(x, y, 24 * str, 3.8 * str, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      if (reduceMotion) return;

      var count = (state.playing || burst) ? Math.max(2, Math.round(5 * str)) : 0;
      for (var i = 0; i < count; i++) {
        var dir = (i % 2 === 0 ? 1 : -1) * (0.5 + frnd() * 0.7);
        var svx = dir * (24 + frnd() * 44) * str;
        var svy = -(3 + frnd() * 12) * str;
        var life = 0.38 + frnd() * 0.42;
        var r0 = 1.5 + frnd() * 1.5;
        var r1 = r0 * (2.4 + frnd() * 1.2);
        spawnParticle(1, x + dir * 4, y, svx, svy, life, r0, r1);
      }
      drawDustParticles();
    }

    function glowDot(x, y, r, color) {
      var rad = Math.max(0.1, r || 3.5);
      var col = color || C.amber;
      var g = ctx.createRadialGradient(x, y, rad * 0.2, x, y, rad * 3.2);
      g.addColorStop(0, col);
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.save();
      ctx.globalAlpha = 0.34;
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(x, y, rad * 3.2, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = 1;
      ctx.fillStyle = col;
      ctx.beginPath(); ctx.arc(x, y, rad, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#ffffff";
      ctx.globalAlpha = 0.82;
      ctx.beginPath(); ctx.arc(x, y, rad * 0.42, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }

    var vigCache = null, scanCache = null;
    function vignette() {
      drawExhaustParticles();
      drawDustParticles();

      if (!reduceMotion && activePings > 0) {
        ctx.save();
        for (var i = 0; i < MAX_PINGS; i++) {
          var pg = pings[i];
          if (!pg.active) continue;
          var u = Math.max(0, Math.min(1, pg.age / Math.max(1e-4, pg.life)));
          var ease = 1 - Math.pow(1 - u, 3);
          var r1 = Math.max(0, 5 + ease * 44);
          ctx.strokeStyle = pg.color;
          ctx.globalAlpha = Math.max(0, Math.min(1, (1 - u) * 0.82));
          ctx.lineWidth = 2.2 * (1 - u * 0.6);
          ctx.beginPath(); ctx.arc(pg.x, pg.y, r1, 0, Math.PI * 2); ctx.stroke();
          if (u > 0.14) {
            var u2 = Math.max(0, Math.min(1, (u - 0.14) / 0.86));
            var r2 = Math.max(0, 4 + (1 - Math.pow(1 - u2, 2)) * 30);
            ctx.globalAlpha = Math.max(0, Math.min(1, (1 - u2) * 0.48));
            ctx.lineWidth = 1.3;
            ctx.beginPath(); ctx.arc(pg.x, pg.y, r2, 0, Math.PI * 2); ctx.stroke();
          }
        }
        ctx.restore();
      }

      if (!reduceMotion && flashAlpha > 0.004) {
        ctx.save();
        ctx.fillStyle = flashColor;
        ctx.globalAlpha = flashAlpha;
        ctx.fillRect(0, 0, W, H);
        ctx.restore();
      }

      var cw = Math.round(W), ch = Math.round(H);
      if (!vigCache || vigCache.w !== cw || vigCache.h !== ch) {
        var vc = document.createElement("canvas");
        vc.width = Math.max(1, cw); vc.height = Math.max(1, ch);
        var vg = vc.getContext("2d");
        var cx = cw * 0.5, cy = ch * 0.5;
        var maxR = Math.hypot(cx, cy);
        var rad = vg.createRadialGradient(cx, cy, maxR * 0.56, cx, cy, maxR * 1.02);
        rad.addColorStop(0, "rgba(7, 10, 16, 0)");
        rad.addColorStop(0.65, "rgba(7, 10, 16, 0.12)");
        rad.addColorStop(1, "rgba(4, 7, 12, 0.46)");
        vg.fillStyle = rad;
        vg.fillRect(0, 0, cw, ch);
        vigCache = { w: cw, h: ch, canvas: vc };
      }
      ctx.drawImage(vigCache.canvas, 0, 0, W, H);
    }

    function scanline(opts) {
      opts = opts || {};
      var cw = Math.round(W), ch = Math.round(H);
      if (!scanCache || scanCache.w !== cw || scanCache.h !== ch) {
        var sc = document.createElement("canvas");
        sc.width = Math.max(1, cw); sc.height = Math.max(1, ch);
        var sg = sc.getContext("2d");
        sg.fillStyle = "rgba(160, 195, 255, 0.025)";
        for (var y = 0; y < ch; y += 3) sg.fillRect(0, y, cw, 1);
        scanCache = { w: cw, h: ch, canvas: sc };
      }
      ctx.save();
      if (opts.alpha != null) ctx.globalAlpha = opts.alpha;
      ctx.drawImage(scanCache.canvas, 0, 0, W, H);
      ctx.restore();
    }

    function grid(opts) {
      opts = opts || {};
      var step = opts.step || 80;
      ctx.save();
      ctx.strokeStyle = opts.color || C.line;
      ctx.globalAlpha = opts.alpha == null ? 0.16 : opts.alpha;
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (var x = step; x < W; x += step) {
        for (var y = step; y < H; y += step) {
          ctx.moveTo(x - 3, y); ctx.lineTo(x + 3, y);
          ctx.moveTo(x, y - 3); ctx.lineTo(x, y + 3);
        }
      }
      ctx.stroke();
      ctx.restore();
    }

    function onEvent(ev) {
      if (!ev || reduceMotion) return;
      var ex = lastMarkValid ? lastMarkX : W * 0.5;
      var ey = lastMarkValid ? lastMarkY : H * 0.5;
      var id = ev.id || "";
      if (id === "wave1" || id === "doyle" || id === "betrayal" || id === "kipp" || id === "explosion" || id === "horizon") {
        ping(ex, ey, C.alarm);
        flash(C.alarm, 0.18);
        shake(4.8);
      } else if (id === "launch" || id === "wormhole-enter" || id === "wormhole-exit" || id === "miller-landing" || id === "miller-liftoff" || id === "spin-dock" || id === "escape" || id === "periapsis" || id === "cooper-detach") {
        ping(ex, ey, C.amber);
        flash(C.amber, 0.12);
        shake(3.4);
      } else {
        ping(ex, ey, C.ice);
        flash(C.ice, 0.06);
      }
    }

    var api = {
      tick: tick,
      reset: reset,
      isActive: isActive,
      trail: trail,
      exhaust: exhaust,
      craft: craft,
      ping: ping,
      flash: flash,
      shake: shake,
      dust: dust,
      glowDot: glowDot,
      vignette: vignette,
      scanline: scanline,
      scanlines: scanline,
      grid: grid,
      onEvent: onEvent,
      shakeX: 0,
      shakeY: 0,
      _mark: function (x, y) {
        lastMarkX = x;
        lastMarkY = y;
        lastMarkValid = true;
      }
    };
    return api;
  })();

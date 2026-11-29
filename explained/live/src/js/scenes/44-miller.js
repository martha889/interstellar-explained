  // ---------- Scene: miller (44-miller.js) ----------
  var s44_prevTau = null;
  var s44_skyGargCache = {};

  function s44_crossed(tEv, tau, prevTau) {
    if (!state.playing || prevTau === null || tEv == null) return false;
    var dp = tauToPlay(tau) - tauToPlay(prevTau);
    return prevTau < tEv && tau >= tEv && dp > 0 && dp < 0.85 * (state.speed || 1);
  }

  function s44_pillTag(txt, x, y, col, align, bgAlpha) {
    ctx.save();
    ctx.font = "600 11px Barlow Condensed, Arial Narrow, sans-serif";
    var up = txt.toUpperCase();
    var tw = ctx.measureText(up).width;
    var padX = 5, bh = 15, bw = tw + padX * 2;
    var al = align || "left";
    var bx = al === "right" ? x - tw - padX : al === "center" ? x - tw * 0.5 - padX : x - padX;
    var by = y - 11;
    ctx.fillStyle = "rgba(10, 15, 23, " + (bgAlpha == null ? 0.84 : bgAlpha) + ")";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(bx, by, bw, bh, 3);
    else ctx.rect(bx, by, bw, bh);
    ctx.fill();
    ctx.strokeStyle = col;
    ctx.globalAlpha = 0.40;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
    text(up, x, y, { size: 11, weight: 600, color: col, font: "Barlow Condensed, Arial Narrow, sans-serif", align: al });
  }

  // Cached offscreen Gargantua render for Miller's sky & orbital view
  function s44_getGargantuaSprite(rShadowPx, dpr) {
    var rBucket = Math.max(12, Math.round(rShadowPx));
    var key = rBucket + ":" + dpr;
    if (s44_skyGargCache[key]) return s44_skyGargCache[key];

    var padFactor = 2.9;
    var halfCss = Math.ceil(rBucket * padFactor);
    var sizeCss = halfCss * 2;
    var c = document.createElement("canvas");
    c.width = Math.round(sizeCss * dpr);
    c.height = Math.round(sizeCss * dpr);
    var g = c.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);

    var cx = halfCss, cy = halfCss, R = rBucket;
    g.save();
    g.translate(cx, cy);
    g.rotate(-0.18);

    // Outer accretion glow
    var corona = g.createRadialGradient(0, 0, R * 0.8, 0, 0, R * 2.8);
    corona.addColorStop(0, "rgba(255, 236, 185, 0.45)");
    corona.addColorStop(0.32, "rgba(242, 177, 60, 0.24)");
    corona.addColorStop(0.68, "rgba(210, 90, 22, 0.08)");
    corona.addColorStop(1, "rgba(0, 0, 0, 0)");
    g.fillStyle = corona;
    g.beginPath();
    g.arc(0, 0, R * 2.8, 0, Math.PI * 2);
    g.fill();

    // Gravitationally lensed upper and lower arches
    var arches = [
      { rx: R * 1.44, ry: R * 1.35, yOff: -R * 0.03, w: R * 0.30, a0: Math.PI * 1.03, a1: Math.PI * 1.97, alpha: 0.40, col: "#e07222" },
      { rx: R * 1.24, ry: R * 1.19, yOff: -R * 0.02, w: R * 0.19, a0: Math.PI * 1.02, a1: Math.PI * 1.98, alpha: 0.72, col: "#f2b13c" },
      { rx: R * 1.10, ry: R * 1.08, yOff: -R * 0.01, w: R * 0.09, a0: Math.PI * 1.01, a1: Math.PI * 1.99, alpha: 0.94, col: "#fff4d4" },
      { rx: R * 1.30, ry: R * 1.22, yOff: R * 0.025, w: R * 0.22, a0: Math.PI * 0.03, a1: Math.PI * 0.97, alpha: 0.34, col: "#d9681e" },
      { rx: R * 1.15, ry: R * 1.10, yOff: R * 0.015, w: R * 0.13, a0: Math.PI * 0.02, a1: Math.PI * 0.98, alpha: 0.66, col: "#f2b13c" }
    ];
    for (var i = 0; i < arches.length; i++) {
      var ar = arches[i];
      g.strokeStyle = ar.col;
      g.globalAlpha = ar.alpha;
      g.lineWidth = Math.max(1.2, ar.w);
      g.lineCap = "round";
      g.beginPath();
      g.ellipse(0, ar.yOff, ar.rx, ar.ry, 0, ar.a0, ar.a1);
      g.stroke();
    }

    // Black hole event-horizon shadow
    g.globalAlpha = 1;
    g.fillStyle = "#03050a";
    g.beginPath();
    g.arc(0, 0, R, 0, Math.PI * 2);
    g.fill();

    // Photon ring
    g.strokeStyle = "#fff6de";
    g.lineWidth = Math.max(1.2, R * 0.065);
    g.beginPath();
    g.arc(0, 0, R * 1.01, 0, Math.PI * 2);
    g.stroke();

    // Warped foreground equatorial accretion disk
    var dg = g.createLinearGradient(-R * 2.55, 0, R * 2.55, 0);
    dg.addColorStop(0, "rgba(205, 82, 20, 0)");
    dg.addColorStop(0.15, "rgba(235, 138, 42, 0.65)");
    dg.addColorStop(0.35, "rgba(255, 245, 215, 0.98)");
    dg.addColorStop(0.52, "rgba(255, 232, 172, 0.92)");
    dg.addColorStop(0.72, "rgba(242, 177, 60, 0.85)");
    dg.addColorStop(0.88, "rgba(205, 82, 20, 0.45)");
    dg.addColorStop(1, "rgba(180, 60, 14, 0)");

    g.strokeStyle = dg;
    g.lineWidth = Math.max(2.5, R * 0.24);
    g.globalAlpha = 0.55;
    g.beginPath();
    g.ellipse(0, R * 0.04, R * 2.5, R * 0.20, 0, 0, Math.PI * 2);
    g.stroke();

    g.lineWidth = Math.max(1.6, R * 0.12);
    g.globalAlpha = 0.96;
    g.beginPath();
    g.ellipse(0, R * 0.04, R * 2.2, R * 0.13, 0, -Math.PI * 0.1, Math.PI * 1.1);
    g.stroke();

    g.restore();
    var item = { canvas: c, halfCss: halfCss, padFactor: padFactor };
    s44_skyGargCache[key] = item;
    return item;
  }

  // Prominent on-canvas "EARTH YEARS PASSING" counter card driven by D.clock and excursion t_earth_y
  function s44_drawEarthClockCounter(tau, tauRel, earthYears, dil, stageLabel, isAlarm) {
    var x = 14, y = 54;
    var w = W < 520 ? 196 : 234;
    var h = 74;

    ctx.save();
    ctx.fillStyle = "rgba(9, 14, 22, 0.88)";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, w, h, 5);
    else ctx.rect(x, y, w, h);
    ctx.fill();
    ctx.strokeStyle = isAlarm ? C.alarm : C.amber;
    ctx.globalAlpha = isAlarm ? 0.85 : 0.65;
    ctx.lineWidth = 1.3;
    ctx.stroke();
    ctx.restore();

    // Header label
    text("EARTH YEARS PASSING (EXCURSION Δt)", x + 9, y + 14, {
      size: 10,
      weight: 600,
      color: isAlarm ? C.alarm : C.amber,
      font: "Barlow Condensed, Arial Narrow, sans-serif"
    });

    // Big racing Earth years counter
    var yWhole = Math.floor(earthYears);
    var remMo = Math.floor((earthYears - yWhole) * 12);
    var remDays = Math.floor(((earthYears - yWhole) * 365.25) % 30.4375);
    var bigStr = "+" + earthYears.toFixed(2) + " Y";
    text(bigStr, x + 9, y + 38, {
      size: 22,
      weight: 600,
      color: C.ice,
      font: "IBM Plex Mono, monospace"
    });

    // Breakdown in y / mo / d + Cooper proper time elapsed
    var calStr = yWhole + "y " + remMo + "m " + remDays + "d";
    var coopMin = Math.floor(tauRel / 60);
    var coopSec = Math.floor(tauRel % 60);
    var coopH = Math.floor(coopMin / 60);
    var coopM = coopMin % 60;
    var coopStr = "Cooper τ: " + coopH + "h " + pad(coopM, 2) + "m " + pad(coopSec, 2) + "s";

    text(calStr, x + w - 9, y + 29, {
      size: 11.5,
      weight: 500,
      color: C.fg,
      font: "IBM Plex Mono, monospace",
      align: "right"
    });
    text(coopStr, x + w - 9, y + 43, {
      size: 10,
      weight: 400,
      color: C.muted,
      font: "IBM Plex Mono, monospace",
      align: "right"
    });

    // 23.36-year progress odometer bar with 1-year tick marks
    var bx = x + 9, by = y + 51, bw = w - 18, bh = 8;
    var totalY = 23.3552;
    var frac = Math.max(0, Math.min(1, earthYears / totalY));

    ctx.save();
    ctx.fillStyle = "rgba(24, 33, 50, 0.9)";
    ctx.fillRect(bx, by, bw, bh);
    var barGrad = ctx.createLinearGradient(bx, 0, bx + bw, 0);
    barGrad.addColorStop(0, C.ice);
    barGrad.addColorStop(0.6, C.amber);
    barGrad.addColorStop(1, C.alarm);
    ctx.fillStyle = barGrad;
    ctx.fillRect(bx, by, bw * frac, bh);

    // 23 individual year ticks along the bar
    ctx.strokeStyle = "rgba(13, 18, 27, 0.75)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (var yr = 1; yr <= 23; yr++) {
      var tx = bx + (yr / totalY) * bw;
      ctx.moveTo(tx, by);
      ctx.lineTo(tx, by + bh);
    }
    ctx.stroke();
    ctx.strokeStyle = C.line;
    ctx.strokeRect(bx + 0.5, by + 0.5, bw - 1, bh - 1);
    ctx.restore();

    text("1 HR HERE = 7.00 Y ON EARTH", bx, y + 69, {
      size: 9.5,
      weight: 600,
      color: C.muted,
      font: "Barlow Condensed, Arial Narrow, sans-serif"
    });
    text("ROMILLY WAIT: 23y 4m 8d", bx + bw, y + 69, {
      size: 9.5,
      weight: 600,
      color: C.amber,
      font: "Barlow Condensed, Arial Narrow, sans-serif",
      align: "right"
    });
  }

  // Stage A: Orbital descent from parking orbit (99.2 r_g) to Miller's planet (1.000038 r_g) & final ascent
  function s44_drawOrbitalDescent(tr, s, tau, dt, isAscent) {
    var v = smooth({ cx: 14, cy: 18, span: W < 540 ? 225 : 205 }, "miller-orbit", dt);
    var M = mapXf(v);
    var gx = M.X(0), gy = M.Y(0);

    var rPark = 99.2, rMil = 28.0; // visual radius for Miller's tight orbit in tr.x, tr.y

    // Iso-dilation rings around Gargantua
    var isoRings = [
      { r: rPark, lbl: "99.2 r_g · dt/dτ = 1.015× (ENDURANCE PARKING)", col: C.amber, alpha: 0.34, dash: [4, 5] },
      { r: 56.0, lbl: "10 r_g · dt/dτ ≈ 1.4×", col: C.muted, alpha: 0.20, dash: [2, 5] },
      { r: 38.0, lbl: "1.5 r_g · dt/dτ ≈ 120×", col: C.ice, alpha: 0.22, dash: [2, 4] },
      { r: rMil, lbl: "1.000038 r_g · dt/dτ = 61,362× (MILLER'S ORBIT)", col: C.miller, alpha: 0.65, dash: [] }
    ];
    for (var i = 0; i < isoRings.length; i++) {
      var ir = isoRings[i];
      ctx.save();
      ctx.strokeStyle = ir.col;
      ctx.globalAlpha = ir.alpha;
      ctx.lineWidth = ir.r === rMil ? 1.5 : 1.1;
      ctx.setLineDash(ir.dash);
      ctx.beginPath();
      ctx.arc(gx, gy, ir.r * M.s, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Looming Gargantua at center
    var rShadowPx = Math.max(14, 15.5 * M.s);
    var sp = s44_getGargantuaSprite(rShadowPx, DPR);
    var drawHalf = rShadowPx * sp.padFactor;
    ctx.drawImage(sp.canvas, gx - drawHalf, gy - drawHalf, drawHalf * 2, drawHalf * 2);
    label("GARGANTUA (10⁸ M☉)", gx, gy + rShadowPx * 1.45 + 14, C.amber, "center");

    // Miller's planet at landing/liftoff point on rMil ring
    var iLand = 120; // tau_rel = 1800s
    var mx = M.X(tr.x ? tr.x[iLand] : rMil);
    var my = M.Y(tr.y ? tr.y[iLand] : 0);
    body(mx, my, 6.8, C.miller, "");
    s44_pillTag("MILLER'S WATER WORLD (1.000038 r_g · 61,362×)", mx + 12, my + 4, C.miller, "left", 0.85);

    // Endurance waiting in parking orbit
    var ex = M.X(tr.x ? tr.x[0] : rPark * 0.9);
    var ey = M.Y(tr.y ? tr.y[0] : rPark * 0.43);
    FX.craft("endurance", ex, ey, (tau * 0.3) % (Math.PI * 2), 1.05);
    marker(ex, ey, C.amber, "Endurance (Romilly)", { dx: -12, dy: -12, align: "right" });

    // Ranger descent/ascent spiral path & comet trail
    polyline(tr.x, tr.y, M.X, M.Y, 0, tr.x.length - 1, C.ice, 1.1, [3, 5], 0.32);
    FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.ice, { width: 2.4, tail: 44, baseAlpha: 0.30 });

    var px = M.X(s.x), py = M.Y(s.y);
    var j = Math.min(s.i + 1, tr.x.length - 1);
    var i0 = Math.max(0, j - 1);
    var ang = Math.atan2(M.Y(tr.y[j]) - M.Y(tr.y[i0]), M.X(tr.x[j]) - M.X(tr.x[i0]));

    FX.craft("ranger", px, py, ang, 1.08, { engine: true, throttle: 0.82 });
    marker(px, py, C.ice, isAscent ? "Ranger 1 (Ascent)" : "Ranger 1 (Descent)", {
      dx: px > gx ? 12 : -12,
      dy: -12,
      align: px > gx ? "left" : "right"
    });

    // Bottom-left scale note
    s44_pillTag("RADIAL SCALE COMPRESSED (99.2 r_g → 1.000038 r_g)", 14, H - 16, C.muted, "left", 0.78);
  }

  // Helper to draw a solitary tidal wave profile at horizontal offset crestKm relative to the Ranger
  function s44_drawTidalWave(crestKm, gy, lx, sScale, labelTag, isImpact) {
    // Map relative distance in km (-150..+420 km) into screen X coordinates around Ranger at lx
    // When crestKm > 0, wave approaches from the right (x > lx), moving left toward lx
    if (crestKm < -180 || crestKm > 480) return;

    // Non-linear perspective compression so wave is visible at 338 km (landing), towering at 112 km (wave1), and at lx at 0 km (doyle/liftoff)
    var dir = crestKm >= 0 ? 1 : -1;
    var absKm = Math.abs(crestKm);
    var normD = Math.pow(Math.min(1, absKm / 380), 0.72);
    var spanRight = W - lx - 28;
    var wx = lx + dir * normD * spanRight;

    // Apparent wave height scales with proximity (perspective) up to full 1.2 km wall of water
    var prox = Math.max(0.22, 1 - 0.76 * Math.min(1, absKm / 390));
    var maxWaveH = Math.min(H * 0.50, 215 * sScale);
    var waveH = maxWaveH * prox;
    var halfW = (68 + 115 * prox) * sScale;

    ctx.save();
    // Solitary sech^2 wave silhouette (steep left-facing front wall, broader trailing slope)
    ctx.beginPath();
    var xStart = Math.max(-40, wx - halfW * 1.15);
    var xEnd = Math.min(W + 40, wx + halfW * 1.65);
    ctx.moveTo(xStart, gy + 2);
    var steps = 44;
    for (var i = 0; i <= steps; i++) {
      var u = i / steps;
      var x = xStart + (xEnd - xStart) * u;
      var dx = (x - wx) / (x < wx ? halfW * 0.48 : halfW * 0.92);
      var sech = 2 / (Math.exp(dx) + Math.exp(-dx));
      var h = waveH * sech * sech;
      ctx.lineTo(x, gy - h);
    }
    ctx.lineTo(xEnd, gy + 2);
    ctx.closePath();

    var wg = ctx.createLinearGradient(wx, gy - waveH, wx, gy + 4);
    wg.addColorStop(0, isImpact ? "rgba(190, 232, 255, 0.94)" : "rgba(145, 205, 242, 0.88)");
    wg.addColorStop(0.22, "rgba(62, 128, 178, 0.88)");
    wg.addColorStop(0.65, "rgba(24, 62, 98, 0.94)");
    wg.addColorStop(1, "rgba(12, 32, 54, 0.98)");
    ctx.fillStyle = wg;
    ctx.fill();

    // Glowing foam crest & internal wave striations
    ctx.strokeStyle = isImpact ? "#ffffff" : "rgba(215, 242, 255, 0.88)";
    ctx.lineWidth = isImpact ? 2.4 : 1.8;
    ctx.beginPath();
    for (var j = 6; j <= steps - 6; j++) {
      var u2 = j / steps;
      var x2 = xStart + (xEnd - xStart) * u2;
      var dx2 = (x2 - wx) / (x2 < wx ? halfW * 0.48 : halfW * 0.92);
      var sech2 = 2 / (Math.exp(dx2) + Math.exp(-dx2));
      var h2 = waveH * sech2 * sech2;
      if (j === 6) ctx.moveTo(x2, gy - h2);
      else ctx.lineTo(x2, gy - h2);
    }
    ctx.stroke();

    // Vertical 1.2 km scale callout on the wave when prominent
    if (waveH > 45 && wx > 40 && wx < W - 24) {
      var dimX = Math.min(W - 30, Math.max(50, wx));
      ctx.strokeStyle = isImpact ? C.alarm : C.ice;
      ctx.lineWidth = 1.1;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(dimX, gy);
      ctx.lineTo(dimX, gy - waveH);
      ctx.stroke();
      ctx.setLineDash([]);

      var tagCol = isImpact ? C.alarm : C.ice;
      var tagAlign = dimX > W * 0.68 ? "right" : "center";
      var tagX = tagAlign === "right" ? dimX - 6 : dimX;
      s44_pillTag(labelTag, tagX, Math.max(46, gy - waveH - 8), tagCol, tagAlign, 0.88);
    }
    ctx.restore();

    return { wx: wx, waveH: waveH };
  }

  SCENES.miller = function (tau, dt) {
    var tr = (T && T.miller) || {};
    var wp = tr.wave_profile || {};
    var marks = tr.marks || {
      depart: 63551400.0,
      landing: 63553200.0,
      wave1: 63555021.3,
      doyle: 63555932.0,
      liftoff: 63564583.4,
      redock: 63566383.4
    };

    var s = sampleTrack(
      tr.tau,
      [
        ["x", tr.x],
        ["y", tr.y],
        ["r_rg", tr.r_rg],
        ["dil", tr.dil],
        ["t_earth_y", tr.t_earth_y],
        ["tau_rel", tr.tau_rel_s],
        ["wh", wp.height_m || tr.tau_rel_s],
        ["c1", wp.crest1_x_km || tr.tau_rel_s],
        ["c2", wp.crest2_x_km || tr.tau_rel_s]
      ],
      tau
    );

    var clk = sampleClock(tau);
    var liveDil = s.dil || clk.dil || 61362;
    var earthY = Math.max(0, s.t_earth_y || 0);
    var tauRel = Math.max(0, s.tau_rel || (tau - marks.depart));

    // One-shot FX triggers when crossing Miller milestones during playback
    if (s44_crossed(marks.landing, tau, s44_prevTau)) {
      FX.ping(W * 0.28, H * 0.73, C.ice);
      FX.dust(W * 0.28, H * 0.73, 1.35, true);
      FX.flash(C.ice, 0.12);
    }
    if (s44_crossed(marks.wave1, tau, s44_prevTau)) {
      FX.ping(W * 0.64, H * 0.45, C.alarm);
      FX.flash(C.alarm, 0.16);
      FX.shake(4.5);
    }
    if (s44_crossed(marks.doyle, tau, s44_prevTau)) {
      FX.ping(W * 0.28, H * 0.55, C.alarm);
      FX.flash(C.alarm, 0.28);
      FX.shake(7.2);
    }
    if (s44_crossed(marks.liftoff, tau, s44_prevTau)) {
      FX.ping(W * 0.28, H * 0.62, C.amber);
      FX.flash(C.amber, 0.18);
      FX.shake(5.5);
      FX.dust(W * 0.28, H * 0.73, 1.65, true);
    }
    s44_prevTau = tau;

    drawStars();

    var inDescent = tau < marks.landing - 0.5;
    var inLateAscent = tau > marks.liftoff + 750;
    var isDoyleWindow = Math.abs(tau - marks.doyle) < 550;
    var isWave1Window = tau >= marks.wave1 - 120 && tau < marks.doyle + 350;

    if (inDescent || inLateAscent) {
      s44_drawOrbitalDescent(tr, s, tau, dt, inLateAscent);
    } else {
      // ---------- Stage B: Surface Side View on Miller's Water World ----------
      var gy = Math.round(H * 0.74);
      var sc = Math.min(W, H) / 420;
      var lx = Math.round(W * 0.28);

      // 1. Atmospheric sky glow & Gargantua HUGE in the sky above the ocean horizon
      var skyGrad = ctx.createLinearGradient(0, 0, 0, gy);
      skyGrad.addColorStop(0, "rgba(10, 16, 28, 0.25)");
      skyGrad.addColorStop(0.55, "rgba(28, 46, 72, 0.42)");
      skyGrad.addColorStop(1, "rgba(72, 108, 148, 0.52)");
      ctx.fillStyle = skyGrad;
      ctx.fillRect(0, 0, W, gy);

      var gargX = Math.round(W * 0.50);
      var gargR = Math.max(32, Math.round(Math.min(W, H) * 0.175));
      var gargY = Math.round(gy - gargR * 0.92);
      var gSp = s44_getGargantuaSprite(gargR, DPR);
      var gHalf = gargR * gSp.padFactor;

      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, W, gy);
      ctx.clip();
      ctx.drawImage(gSp.canvas, gargX - gHalf, gargY - gHalf, gHalf * 2, gHalf * 2);
      ctx.restore();
      text("GARGANTUA IN MILLER'S SKY (dt/dτ = 61,362×)", gargX, Math.max(24, gargY - gargR * 1.48), {
        size: 10.5,
        weight: 600,
        color: C.amber,
        font: "Barlow Condensed, Arial Narrow, sans-serif",
        align: "center"
      });

      // 2. Shallow knee-deep ocean with flat horizon & Gargantua amber reflection
      var seaGrad = ctx.createLinearGradient(0, gy, 0, H);
      seaGrad.addColorStop(0, "#3a6e96");
      seaGrad.addColorStop(0.28, "#22496b");
      seaGrad.addColorStop(0.75, "#132c44");
      seaGrad.addColorStop(1, "#0b1a2a");
      ctx.fillStyle = seaGrad;
      ctx.fillRect(0, gy, W, H - gy);

      // Accretion disk reflection column on the shallow water
      var refGrad = ctx.createRadialGradient(gargX, gy + 8, 6, gargX, gy + 24, gargR * 2.2);
      refGrad.addColorStop(0, "rgba(255, 224, 155, 0.35)");
      refGrad.addColorStop(0.45, "rgba(242, 177, 60, 0.14)");
      refGrad.addColorStop(1, "rgba(242, 177, 60, 0)");
      ctx.fillStyle = refGrad;
      ctx.fillRect(0, gy, W, H - gy);

      // Flat horizon line
      ctx.strokeStyle = "rgba(185, 224, 255, 0.65)";
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.moveTo(0, gy + 0.5);
      ctx.lineTo(W, gy + 0.5);
      ctx.stroke();

      // Horizontal water ripple striations
      ctx.save();
      ctx.strokeStyle = "rgba(165, 215, 250, 0.18)";
      ctx.lineWidth = 1;
      var ripPhase = reduceMotion ? 0 : (tauRel * 0.8) % 12;
      for (var ry = gy + 6; ry < H - 14; ry += 11) {
        var rw = 36 + (ry - gy) * 1.2;
        var rxOff = ((ry * 37) % Math.max(100, Math.round(W * 0.7))) + ripPhase;
        ctx.beginPath();
        ctx.moveTo(rxOff - rw, ry);
        ctx.lineTo(rxOff + rw, ry);
        ctx.moveTo((rxOff + W * 0.45) % W - rw * 0.7, ry + 4);
        ctx.lineTo((rxOff + W * 0.45) % W + rw * 0.7, ry + 4);
        ctx.stroke();
      }
      ctx.restore();

      // 3. Miller's Wreckage in the shallow water to the right of the Ranger
      var wreckX = Math.round(W * 0.54), wreckY = gy + 4;
      ctx.save();
      ctx.translate(wreckX, wreckY);
      ctx.scale(sc, sc);
      // Submerged shadow
      ctx.fillStyle = "rgba(6, 12, 20, 0.65)";
      ctx.beginPath();
      ctx.ellipse(0, 3, 28, 4.5, 0, 0, Math.PI * 2);
      ctx.fill();
      // Broken angled hull ribs & composite panels
      ctx.fillStyle = "#b8c6d8";
      ctx.strokeStyle = "#1a2536";
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      ctx.moveTo(-18, 2);
      ctx.lineTo(-9, -12);
      ctx.lineTo(4, -7);
      ctx.lineTo(2, 2);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = "#d98a2b";
      ctx.beginPath();
      ctx.moveTo(5, 2);
      ctx.lineTo(12, -9);
      ctx.lineTo(21, -4);
      ctx.lineTo(17, 2);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();

      // Beacon ping on Miller's wreckage before Wave 1 hits
      if (tau < marks.doyle) {
        FX.glowDot(wreckX - 3 * sc, wreckY - 10 * sc, 2.8, C.amber);
      }
      label("MILLER'S WRECKAGE (0.7 m WATER)", wreckX, wreckY + 17, C.muted, "center");

      // 4. The 1.2 km Solitary Tidal Wave Train (Wave 1 & Wave 2 from track)
      var c1Km = s.c1 != null ? s.c1 : 112.6;
      var c2Km = s.c2 != null ? s.c2 : 1070.0;
      var wave1Label = c1Km > 15
        ? "WAVE 1 · 1.2 KM (" + Math.round(c1Km) + " KM OUT · 124 m/s)"
        : "WAVE 1 IMPACT · 1,200 M CREST";
      var wave2Label = c2Km > 15
        ? "WAVE 2 · 1.2 KM (" + Math.round(c2Km) + " KM OUT)"
        : "WAVE 2 CREST · 1,200 M";

      s44_drawTidalWave(c1Km, gy, lx, sc, wave1Label, Math.abs(c1Km) < 28);
      if (tau > marks.doyle + 200) {
        s44_drawTidalWave(c2Km, gy, lx, sc, wave2Label, Math.abs(c2Km) < 28);
      }

      // 5. Ranger position, attitude, flooded-engine wait, and liftoff climb
      var waveLiftPx = 0;
      if (s.wh > 2.0 && tau < marks.liftoff) {
        waveLiftPx = Math.min(H * 0.42, (s.wh / 1200.0) * 185 * sc);
      }
      var climbPx = 0;
      var isLiftingOff = tau >= marks.liftoff;
      if (isLiftingOff) {
        var dtLift = Math.max(0, tau - marks.liftoff);
        climbPx = Math.min(H * 0.50, Math.pow(dtLift / 120, 0.82) * 145 * sc);
      }

      var rangerY = gy - 4 * sc - waveLiftPx - climbPx;
      var rangerPitch = 0;
      if (isLiftingOff) {
        rangerPitch = -0.45; // nose pitched up climbing away from Wave 2
      } else if (waveLiftPx > 8) {
        rangerPitch = c1Km >= 0 ? -0.52 : 0.38; // pitching up the front face of Wave 1
      }

      // Landing / Liftoff water spray beneath Ranger
      if (Math.abs(tau - marks.landing) < 260 || isLiftingOff) {
        FX.dust(lx, gy, isLiftingOff ? 1.55 : 0.95);
        ctx.save();
        ctx.fillStyle = "rgba(210, 238, 255, 0.35)";
        ctx.beginPath();
        ctx.ellipse(lx, gy + 1, 34 * sc, 4.5 * sc, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      var engFiring = isLiftingOff || (tau - marks.landing < 90);
      FX.craft("ranger", lx, rangerY, rangerPitch, 1.35 * sc, {
        engine: engFiring,
        throttle: isLiftingOff ? 1.0 : 0.55
      });

      var rangerTag = isLiftingOff
        ? "RANGER 1 · LIFTOFF"
        : (tau >= marks.doyle ? "RANGER 1 (ENGINES FLOODED)" : "RANGER 1 (LANDED)");
      var rangerCol = isDoyleWindow ? C.alarm : (isLiftingOff ? C.amber : C.ice);
      s44_pillTag(rangerTag, lx, rangerY - 15 * sc, rangerCol, "center", 0.86);

      // 6. The Doyle Moment: Alarm-red expanding pulse & alert banner at tau ≈ marks.doyle
      if (tau >= marks.doyle - 80 && tau <= marks.doyle + 950) {
        var dtDoyle = Math.max(0, tau - marks.doyle);
        var pulseU = reduceMotion ? 0.45 : ((dtDoyle * 0.015) % 1);
        var dX = lx + 26 * sc, dY = gy - 2 * sc;

        ctx.save();
        // Expanding alarm-red rings
        for (var ri = 0; ri < 2; ri++) {
          var ru = (pulseU + ri * 0.5) % 1;
          var rr = (10 + ru * 46) * sc;
          ctx.strokeStyle = C.alarm;
          ctx.lineWidth = 2.2 - ru * 1.1;
          ctx.globalAlpha = (1 - ru) * 0.9;
          ctx.beginPath();
          ctx.arc(dX, dY, rr, 0, Math.PI * 2);
          ctx.stroke();
        }
        ctx.restore();
        FX.glowDot(dX, dY, 4.2, C.alarm);
        s44_pillTag("DOYLE LOST TO 1.2 KM WAVE", dX + 10, dY + 15, C.alarm, "left", 0.92);
      }

      // 7. Engines-Flooded Wait Status & Drainage Progress Bar (marks.doyle < tau < marks.liftoff)
      if (tau >= marks.doyle && tau < marks.liftoff) {
        var waitSpan = Math.max(1, marks.liftoff - marks.doyle);
        var drainFrac = Math.max(0, Math.min(1, (tau - marks.doyle) / waitSpan));
        var wxCard = lx, wyCard = Math.min(H - 54, gy + 26);
        var cw2 = 216, ch2 = 34;

        ctx.save();
        ctx.fillStyle = "rgba(22, 11, 15, 0.88)";
        ctx.beginPath();
        if (ctx.roundRect) ctx.roundRect(wxCard - cw2 * 0.5, wyCard, cw2, ch2, 4);
        else ctx.rect(wxCard - cw2 * 0.5, wyCard, cw2, ch2);
        ctx.fill();
        ctx.strokeStyle = isDoyleWindow ? C.alarm : C.amber;
        ctx.lineWidth = 1.2;
        ctx.stroke();

        text(
          isDoyleWindow ? "ALERT: DOYLE LOST · INTAKES FLOODED" : "ENGINES FLOODED · DRAINING (" + Math.round(drainFrac * 100) + "%)",
          wxCard,
          wyCard + 13,
          {
            size: 10.5,
            weight: 700,
            color: isDoyleWindow ? C.alarm : C.amber,
            font: "Barlow Condensed, Arial Narrow, sans-serif",
            align: "center"
          }
        );

        // Drain progress bar
        var pbx = wxCard - cw2 * 0.5 + 10, pby = wyCard + 19, pbw = cw2 - 20, pbh = 7;
        ctx.fillStyle = "rgba(12, 18, 28, 0.9)";
        ctx.fillRect(pbx, pby, pbw, pbh);
        ctx.fillStyle = drainFrac > 0.85 ? C.el : C.amber;
        ctx.fillRect(pbx, pby, pbw * drainFrac, pbh);
        ctx.strokeStyle = C.line;
        ctx.strokeRect(pbx + 0.5, pby + 0.5, pbw - 1, pbh - 1);
        ctx.restore();
      }

      // Bottom-left tidal & surface gravity reference tag
      s44_pillTag("SURFACE GRAVITY 1.30 g · SHALLOW OCEAN 0.7 m · WAVES 1.2 KM (NOT TO SCALE)", 14, H - 16, C.muted, "left", 0.78);
    }

    // 8. Prominent On-Canvas "Earth Years Passing" Counter (always visible throughout Miller scene)
    var mkA = T.miller.marks.arrive, mkL = T.miller.marks.leave;
    var stageName = (mkA && Math.abs(tau - mkA) < 1800)
      ? "SLINGSHOT ONTO MILLER'S ORBIT"
      : (mkL && Math.abs(tau - mkL) < 1800)
      ? "SLINGSHOT OUT"
      : inDescent
      ? "FREE FALL TO MILLER'S DEPTH"
      : inLateAscent
      ? "FREE FALL BACK UP"
      : tau >= marks.liftoff
      ? "EMERGENCY LIFTOFF"
      : tau >= marks.doyle
      ? "ENGINES FLOODED WAIT"
      : tau >= marks.wave1
      ? "1.2 KM WAVE APPROACH"
      : "SURFACE LANDING";
    s44_drawEarthClockCounter(tau, tauRel, earthY, liveDil, stageName, isDoyleWindow || isWave1Window);

    // 9. Top-right Readout & Top-left Frame Note
    var waveDistKm = (tau < marks.doyle + 300) ? s.c1 : s.c2;
    var waveStr = Math.abs(waveDistKm) < 5
      ? "CREST AT RANGER (1.2 km)"
      : (waveDistKm > 0 ? Math.round(waveDistKm) + " km approaching" : Math.round(Math.abs(waveDistKm)) + " km passed");

    var trn = T.miller.transfer || {};
    var onSurface = tau >= marks.landing && tau < marks.liftoff + 600;
    readout([
      ["Dilation dt/dτ", Math.round(liveDil).toLocaleString("en-US") + "×", C.amber],
      ["Excursion Δt", "+" + earthY.toFixed(2) + " Earth y", C.ice],
      ["Earth clock", fmtEarth(clk.t), C.ice],
      onSurface ? ["Wave train", waveStr, (isDoyleWindow || isWave1Window) ? C.alarm : C.fg]
                : ["Slingshots", (trn.dv_leave_c || 0.08).toFixed(2) + " c out, " + (trn.dv_arrive_c || 0.31).toFixed(2) + " c to match (approx)", C.ice],
      ["Status", stageName, isDoyleWindow ? C.alarm : C.amber]
    ]);

    note(
      "Miller's planet (r = 1.000038 r_g, dt/dτ = 61,362): " + ((T.miller.transfer || {}).coast_tau_s / 86400 || 6.5).toFixed(1) + "-day Kerr free falls each way, slingshots at the bottom, " +
      (T.miller.surface_tau_s / 3600).toFixed(1) + " h on the surface: 23 y 4 mo 8 d on Earth (ix_05). Side view and wave shape illustrative."
    );
  };

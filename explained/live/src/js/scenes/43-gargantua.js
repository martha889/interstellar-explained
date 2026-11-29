  // ---------- Scene: gargantua (43-gargantua.js) ----------
  var s43_prevTau = null;
  var s43_gargCache = {};

  function s43_crossed(tEv, tau, prevTau) {
    if (!state.playing || prevTau === null || tEv == null) return false;
    var dp = tauToPlay(tau) - tauToPlay(prevTau);
    return prevTau < tEv && tau >= tEv && dp > 0 && dp < 0.8 * (state.speed || 1);
  }

  // Log-ish radial compression from physical Kerr radius r_rg (1..600 r_g) to visual world units.
  // Preserves exact polar angle theta = atan2(y_rg, x_rg) so orbits and trajectories intersect truly.
  function s43_compressR(rRg) {
    if (rRg <= 1.0001) return 24.5;
    return 24.5 + 21.8 * Math.log(1 + (rRg - 1.0) / 2.8);
  }

  function s43_compressXY(xRg, yRg) {
    var r = Math.hypot(xRg, yRg);
    if (r < 1e-9) return [0, 0];
    var rv = s43_compressR(r);
    var k = rv / r;
    return [xRg * k, yRg * k];
  }

  function s43_compressArrays(xs, ys) {
    var n = Math.min(xs ? xs.length : 0, ys ? ys.length : 0);
    var ox = new Array(n), oy = new Array(n);
    for (var i = 0; i < n; i++) {
      var pt = s43_compressXY(xs[i], ys[i]);
      ox[i] = pt[0];
      oy[i] = pt[1];
    }
    return { x: ox, y: oy };
  }

  function s43_ensureMeta(tr) {
    if (tr._s43Meta) return tr._s43Meta;
    var traj = s43_compressArrays(tr.x_rg || tr.x || [], tr.y_rg || tr.y || []);
    var po = tr.planet_orbits || {};
    var orbits = {};
    ["miller", "parking", "mann", "edmunds"].forEach(function (k) {
      if (po[k] && po[k].x_rg && po[k].y_rg) {
        orbits[k] = s43_compressArrays(po[k].x_rg, po[k].y_rg);
      }
    });

    // Find index of redock and choose-mann in tr.tau
    var iRedock = 0, iChoose = 0, iPark = 0;
    var tPark = EV.parking ? EV.parking.tau : 63547800;
    var tRedock = EV.redock ? EV.redock.tau : 63566383.4;
    var tChoose = EV["choose-mann"] ? EV["choose-mann"].tau : 63573583.4;
    var taus = tr.tau || [];
    for (var i = 0; i < taus.length; i++) {
      if (taus[i] <= tPark + 1) iPark = i;
      if (taus[i] <= tRedock + 1) iRedock = i;
      if (taus[i] <= tChoose + 1) iChoose = i;
    }

    tr._s43Meta = {
      trajX: traj.x,
      trajY: traj.y,
      orbits: orbits,
      iPark: iPark,
      iRedock: iRedock,
      iChoose: iChoose
    };
    return tr._s43Meta;
  }

  // Offscreen cached renderer for Gargantua: black shadow, thin photon ring, edge-on accretion disk,
  // and gravitationally lensed upper/lower disk arches per Kip Thorne's description.
  function s43_getGargantuaSprite(rShadowPx, dpr) {
    var rBucket = Math.max(12, Math.round(rShadowPx));
    var key = rBucket + ":" + dpr;
    if (s43_gargCache[key]) return s43_gargCache[key];

    var padFactor = 3.2;
    var halfCss = Math.ceil(rBucket * padFactor);
    var sizeCss = halfCss * 2;
    var c = document.createElement("canvas");
    c.width = Math.round(sizeCss * dpr);
    c.height = Math.round(sizeCss * dpr);
    var g = c.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);

    var cx = halfCss, cy = halfCss, R = rBucket;
    var tilt = -0.14; // slight viewer inclination above equatorial plane

    g.save();
    g.translate(cx, cy);
    g.rotate(tilt);

    // 1. Wide outer relativistic warm corona
    var corona = g.createRadialGradient(0, 0, R * 0.75, 0, 0, R * 2.95);
    corona.addColorStop(0, "rgba(255, 232, 178, 0.42)");
    corona.addColorStop(0.28, "rgba(242, 177, 60, 0.24)");
    corona.addColorStop(0.62, "rgba(210, 92, 24, 0.08)");
    corona.addColorStop(1, "rgba(0, 0, 0, 0)");
    g.fillStyle = corona;
    g.beginPath();
    g.arc(0, 0, R * 2.95, 0, Math.PI * 2);
    g.fill();

    // 2. Gravitationally lensed upper arch (far side of disk bent over north pole)
    // and lower arch (under-side image bent beneath south pole)
    var arches = [
      { rx: R * 1.48, ry: R * 1.38, yOff: -R * 0.04, w: R * 0.34, a0: Math.PI * 1.04, a1: Math.PI * 1.96, alpha: 0.38, col: "#e07222" },
      { rx: R * 1.28, ry: R * 1.22, yOff: -R * 0.03, w: R * 0.22, a0: Math.PI * 1.03, a1: Math.PI * 1.97, alpha: 0.65, col: "#f2b13c" },
      { rx: R * 1.12, ry: R * 1.09, yOff: -R * 0.015, w: R * 0.11, a0: Math.PI * 1.02, a1: Math.PI * 1.98, alpha: 0.92, col: "#fff3d1" },
      // Lower lensed arch
      { rx: R * 1.34, ry: R * 1.24, yOff: R * 0.03, w: R * 0.26, a0: Math.PI * 0.04, a1: Math.PI * 0.96, alpha: 0.32, col: "#d9681e" },
      { rx: R * 1.18, ry: R * 1.13, yOff: R * 0.02, w: R * 0.16, a0: Math.PI * 0.03, a1: Math.PI * 0.97, alpha: 0.58, col: "#f2b13c" },
      { rx: R * 1.08, ry: R * 1.05, yOff: R * 0.01, w: R * 0.08, a0: Math.PI * 0.02, a1: Math.PI * 0.98, alpha: 0.84, col: "#ffecc0" }
    ];
    for (var ai = 0; ai < arches.length; ai++) {
      var ar = arches[ai];
      g.save();
      g.strokeStyle = ar.col;
      g.globalAlpha = ar.alpha;
      g.lineWidth = Math.max(1.2, ar.w);
      g.lineCap = "round";
      g.beginPath();
      g.ellipse(0, ar.yOff, ar.rx, ar.ry, 0, ar.a0, ar.a1);
      g.stroke();
      g.restore();
    }

    // 3. Relativistic Doppler-brightened left wing glow (approaching side of disk)
    var doppler = g.createRadialGradient(-R * 1.35, 0, R * 0.1, -R * 1.15, 0, R * 1.4);
    doppler.addColorStop(0, "rgba(255, 250, 232, 0.34)");
    doppler.addColorStop(0.5, "rgba(245, 190, 82, 0.12)");
    doppler.addColorStop(1, "rgba(0, 0, 0, 0)");
    g.fillStyle = doppler;
    g.beginPath();
    g.arc(-R * 1.15, 0, R * 1.4, 0, Math.PI * 2);
    g.fill();

    // 4. Black hole event-horizon shadow
    g.fillStyle = "#020307";
    g.beginPath();
    g.arc(0, 0, R, 0, Math.PI * 2);
    g.fill();

    // 5. Razor-thin photon ring hugging the black shadow boundary (r_ph = 1.000000186 r_g)
    g.save();
    g.strokeStyle = "#fff6de";
    g.lineWidth = Math.max(1.1, R * 0.075);
    g.globalAlpha = 0.95;
    g.beginPath();
    g.arc(0, 0, R * 1.01, 0, Math.PI * 2);
    g.stroke();
    // Extra hot approaching-limb highlight on left photon ring
    g.strokeStyle = "#ffffff";
    g.lineWidth = Math.max(1.0, R * 0.055);
    g.beginPath();
    g.arc(0, 0, R * 1.01, Math.PI * 0.6, Math.PI * 1.4);
    g.stroke();
    g.restore();

    // 6. Nearly edge-on equatorial accretion disk passing in front of the shadow
    var diskGrad = g.createLinearGradient(-R * 2.65, 0, R * 2.65, 0);
    diskGrad.addColorStop(0, "rgba(205, 82, 20, 0)");
    diskGrad.addColorStop(0.14, "rgba(232, 132, 38, 0.58)");
    diskGrad.addColorStop(0.32, "rgba(255, 244, 212, 0.98)"); // Doppler-boosted approaching side
    diskGrad.addColorStop(0.50, "rgba(255, 232, 175, 0.92)");
    diskGrad.addColorStop(0.70, "rgba(242, 177, 60, 0.86)");
    diskGrad.addColorStop(0.87, "rgba(205, 82, 20, 0.45)");
    diskGrad.addColorStop(1, "rgba(180, 60, 14, 0)");

    // Soft outer disk plane
    g.save();
    g.strokeStyle = diskGrad;
    g.lineWidth = Math.max(2.6, R * 0.28);
    g.globalAlpha = 0.52;
    g.beginPath();
    g.ellipse(0, R * 0.04, R * 2.55, R * 0.22, 0, 0, Math.PI * 2);
    g.stroke();

    // Bright thin core disk plane across foreground
    g.lineWidth = Math.max(1.6, R * 0.13);
    g.globalAlpha = 0.96;
    g.beginPath();
    g.ellipse(0, R * 0.04, R * 2.25, R * 0.14, 0, -Math.PI * 0.12, Math.PI * 1.12);
    g.stroke();

    // Hot white-gold inner ISCO rim in foreground
    g.strokeStyle = "#fff8e6";
    g.lineWidth = Math.max(1.1, R * 0.065);
    g.globalAlpha = 0.92;
    g.beginPath();
    g.ellipse(0, R * 0.035, R * 1.38, R * 0.075, 0, 0.05, Math.PI - 0.05);
    g.stroke();
    g.restore();

    g.restore();

    var item = { canvas: c, halfCss: halfCss, rBucket: rBucket, padFactor: padFactor };
    s43_gargCache[key] = item;
    return item;
  }

  function s43_pillTag(txt, x, y, col, align, bgAlpha) {
    ctx.save();
    ctx.font = "600 11px Barlow Condensed, Arial Narrow, sans-serif";
    var up = txt.toUpperCase();
    var tw = ctx.measureText(up).width;
    var padX = 5, bh = 15, bw = tw + padX * 2;
    var al = align || "left";
    var bx = al === "right" ? x - tw - padX : al === "center" ? x - tw * 0.5 - padX : x - padX;
    var by = y - 11;
    ctx.fillStyle = "rgba(11, 16, 24, " + (bgAlpha == null ? 0.82 : bgAlpha) + ")";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(bx, by, bw, bh, 3);
    else ctx.rect(bx, by, bw, bh);
    ctx.fill();
    ctx.strokeStyle = col;
    ctx.globalAlpha = 0.36;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
    text(up, x, y, { size: 11, weight: 600, color: col, font: "Barlow Condensed, Arial Narrow, sans-serif", align: al });
  }

  function s43_drawCompressedScaleRuler(M) {
    var x0 = 14, y0 = H - 16;
    var ticks = [
      { r: 1, lbl: "1" },
      { r: 14, lbl: "14" },
      { r: 40, lbl: "40" },
      { r: 99.2, lbl: "99" },
      { r: 260, lbl: "260" },
      { r: 600, lbl: "600 r_g" }
    ];
    var rMinPx = s43_compressR(1) * M.s;
    var rMaxPx = s43_compressR(600) * M.s;
    var barW = Math.min(220, Math.max(125, (rMaxPx - rMinPx) * 0.85));
    var scaleK = barW / Math.max(1, rMaxPx - rMinPx);

    ctx.save();
    ctx.fillStyle = "rgba(11, 16, 25, 0.78)";
    var boxW = barW + 36;
    if (ctx.roundRect) {
      ctx.beginPath();
      ctx.roundRect(x0 - 6, y0 - 29, boxW, 35, 4);
      ctx.fill();
    } else {
      ctx.fillRect(x0 - 6, y0 - 29, boxW, 35);
    }
    ctx.strokeStyle = C.line;
    ctx.lineWidth = 1;
    ctx.stroke();

    text("RADIAL SCALE COMPRESSED (LOG r/r_g)", x0, y0 - 17, {
      size: 10,
      weight: 600,
      color: C.amber,
      font: "Barlow Condensed, Arial Narrow, sans-serif"
    });

    ctx.strokeStyle = C.muted;
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    ctx.moveTo(x0, y0 - 4);
    ctx.lineTo(x0 + barW, y0 - 4);
    for (var i = 0; i < ticks.length; i++) {
      var tx = x0 + (s43_compressR(ticks[i].r) * M.s - rMinPx) * scaleK;
      ctx.moveTo(tx, y0 - 8);
      ctx.lineTo(tx, y0 - 4);
      text(ticks[i].lbl, tx, y0 + 4, {
        size: 9.5,
        font: "IBM Plex Mono, monospace",
        color: C.muted,
        align: i === 0 ? "left" : i === ticks.length - 1 ? "right" : "center"
      });
    }
    ctx.stroke();
    ctx.restore();
  }

  SCENES.gargantua = function (tau, dt) {
    var tr = (T && T.gargantua) || {};
    var meta = s43_ensureMeta(tr);
    var tRedock = EV.redock ? EV.redock.tau : 63566383.4;
    var tChoose = EV["choose-mann"] ? EV["choose-mann"].tau : 63573583.4;
    var tPark = EV.parking ? EV.parking.tau : 63547800;
    var tMilDep = EV["miller-depart"] ? EV["miller-depart"].tau : 63551400;
    var isReturn = tau >= tRedock - 1;

    drawStars();

    // Camera frames all 4 compressed orbits cleanly while shifting subtly for the return transfer
    var baseSpan = W < 540 ? 315 : 292;
    var tgt = isReturn
      ? { cx: -6, cy: -4, span: baseSpan }
      : { cx: 0, cy: -6, span: baseSpan };
    var v = smooth(tgt, "gargantua", dt);
    var M = mapXf(v);
    var gx = M.X(0), gy = M.Y(0);

    // 1. Subtle relativistic potential well gradient around Gargantua
    ctx.save();
    var wellR = s43_compressR(110) * M.s;
    var wg = ctx.createRadialGradient(gx, gy, 4, gx, gy, wellR);
    wg.addColorStop(0, "rgba(242, 177, 60, 0.11)");
    wg.addColorStop(0.45, "rgba(242, 177, 60, 0.035)");
    wg.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = wg;
    ctx.beginPath();
    ctx.arc(gx, gy, wellR, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // 2. Planet orbits from track (drawn with log-ish radial compression)
    var orbs = meta.orbits;
    if (orbs.edmunds) {
      polyline(orbs.edmunds.x, orbs.edmunds.y, M.X, M.Y, 0, orbs.edmunds.x.length - 1, C.muted, 1.1, [2, 6], 0.34);
    }
    if (orbs.mann) {
      polyline(orbs.mann.x, orbs.mann.y, M.X, M.Y, 0, orbs.mann.x.length - 1, C.mann, 1.35, [5, 5], isReturn ? 0.62 : 0.36);
    }
    if (orbs.parking) {
      polyline(orbs.parking.x, orbs.parking.y, M.X, M.Y, 0, orbs.parking.x.length - 1, C.amber, 1.3, [4, 5], 0.48);
    }
    if (orbs.miller) {
      polyline(orbs.miller.x, orbs.miller.y, M.X, M.Y, 0, orbs.miller.x.length - 1, C.miller, 1.5, null, 0.72);
    }

    // 3. Cached offscreen Gargantua render (black shadow, photon ring, gravitationally lensed disk)
    var rShadowPx = Math.max(11, 10.2 * M.s);
    if (!skyGargantuaRT(gx, gy, rShadowPx * 1.15, 0)) {   // ray-traced image (ix_04); sprite until it decodes
      var sp = s43_getGargantuaSprite(rShadowPx, DPR);
      var drawHalf = rShadowPx * sp.padFactor;
      ctx.drawImage(sp.canvas, gx - drawHalf, gy - drawHalf, drawHalf * 2, drawHalf * 2);
    }
    label("GARGANTUA (10⁸ M☉ · a = 1 − 1.3×10⁻¹⁴)", gx, gy + rShadowPx * 1.45 + 14, C.amber, "center");
    text("ray-traced at a = 0.999 (ix_04)", gx, gy + rShadowPx * 1.45 + 27, { size: 9.5, color: C.faint, align: "center" });

    // 4. Wormhole exit gateway marker at start of track (-20.65, -130.38 -> 132 r_g)
    if (meta.trajX.length > 0) {
      var wx = M.X(meta.trajX[0]), wy = M.Y(meta.trajY[0]);
      ctx.save();
      var whG = ctx.createRadialGradient(wx, wy, 1, wx, wy, 11);
      whG.addColorStop(0, "rgba(180, 225, 255, 0.9)");
      whG.addColorStop(0.5, "rgba(108, 195, 255, 0.35)");
      whG.addColorStop(1, "rgba(108, 195, 255, 0)");
      ctx.fillStyle = whG;
      ctx.beginPath();
      ctx.arc(wx, wy, 11, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = C.ice;
      ctx.lineWidth = 1.3;
      ctx.beginPath();
      ctx.arc(wx, wy, 4.5, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
      s43_pillTag("WORMHOLE EXIT (132 r_g)", wx - 8, wy + 15, C.ice, "right", 0.78);
    }

    // 5. Planet bodies & non-overlapping labels on their compressed orbits
    // (a) Miller's planet on tight inner ring (1.000038 r_g, dt/dτ = 61,362×)
    var rMilVis = s43_compressR(1.0000376);
    var milAng = isReturn ? -0.45 : (0.58 + (tau - 63375000) * 0.0000045);
    var milX = M.X(rMilVis * Math.cos(milAng));
    var milY = M.Y(rMilVis * Math.sin(milAng));
    body(milX, milY, 4.4, C.miller, "");
    var milLabelX = gx + rMilVis * M.s + 10;
    var milLabelY = gy - 6;
    s43_pillTag("MILLER'S PLANET (1.000038 r_g · 61,362×)", milLabelX, milLabelY, C.miller, "left", 0.84);

    // (b) Mann's planet at visit point (-28.83, 27.78 -> 40.0 r_g) on its long ellipse (14..260 r_g)
    var mannVisit = s43_compressXY(-28.83, 27.78);
    var mnx = M.X(mannVisit[0]), mny = M.Y(mannVisit[1]);
    body(mnx, mny, 5.2, C.mann, "");
    s43_pillTag("MANN'S PLANET (40 r_g · e = 0.90)", mnx - 10, mny - 9, C.mann, "right", 0.84);

    // Mann apoapsis annotation on the far left of its ellipse
    if (orbs.mann && W >= 520) {
      var apoPt = s43_compressXY(-239.68, -108.0);
      var apx = M.X(apoPt[0]), apy = M.Y(apoPt[1]);
      if (apx > 16 && apy < H - 56) {
        text("MANN APOAPSIS (260 r_g)", apx + 6, apy, {
          size: 10,
          weight: 600,
          color: C.muted,
          font: "Barlow Condensed, Arial Narrow, sans-serif"
        });
      }
    }

    // (c) Edmunds' planet on wide outer ring (600 r_g)
    var rEdmVis = s43_compressR(600.0);
    var edmAng = 2.38; // upper-left outer ring, clear of top-left note and bottom-left scale
    var edx = M.X(rEdmVis * Math.cos(edmAng));
    var edy = M.Y(rEdmVis * Math.sin(edmAng));
    body(edx, edy, 4.8, C.el || "#9bf28a", "");
    s43_pillTag("EDMUNDS' PLANET (600 r_g · approx)", edx + 9, edy - 6, C.el || "#9bf28a", "left", 0.82);

    // Parking orbit tag on right rim
    var rParkVis = s43_compressR(tr.r_park_rg || 99.18);
    var pkTagX = M.X(rParkVis * Math.cos(-0.18));
    var pkTagY = M.Y(rParkVis * Math.sin(-0.18));
    text("PARKING ORBIT (99.2 r_g · 1.0154×)", pkTagX + 8, pkTagY + 4, {
      size: 10.5,
      weight: 600,
      color: C.amber,
      font: "Barlow Condensed, Arial Narrow, sans-serif"
    });

    // 6. Endurance trajectory & live interpolated state
    var px = gx, py = gy, ang = 0, rRg = tr.r_park_rg || 99.2, dil = tr.dil_park || 1.01545;
    if (tr.tau && meta.trajX.length > 1) {
      var s = sampleTrack(
        tr.tau,
        [
          ["vx", meta.trajX],
          ["vy", meta.trajY],
          ["r", tr.r_rg],
          ["dil", tr.dil]
        ],
        tau
      );
      rRg = s.r;
      dil = s.dil;
      px = M.X(s.vx);
      py = M.Y(s.vy);

      var iStart = isReturn ? meta.iRedock : 0;
      var iEnd = isReturn ? meta.trajX.length - 1 : meta.iRedock;
      polyline(meta.trajX, meta.trajY, M.X, M.Y, iStart, iEnd, C.amber, 1.1, [3, 5], 0.28);
      FX.trail(meta.trajX, meta.trajY, M.X, M.Y, iStart, s.i, s.f, C.amber, {
        width: 2.3,
        tail: 42,
        baseAlpha: 0.28
      });

      var j = Math.min(s.i + 1, meta.trajX.length - 1);
      var i0 = Math.max(0, j - 1);
      ang = Math.atan2(M.Y(meta.trajY[j]) - M.Y(meta.trajY[i0]), M.X(meta.trajX[j]) - M.X(meta.trajX[i0]));
    }

    // One-shot event pings when crossing milestones during playback
    if (EV["wormhole-exit"] && s43_crossed(EV["wormhole-exit"].tau, tau, s43_prevTau)) {
      FX.ping(px, py, C.ice);
      FX.flash(C.ice, 0.12);
    }
    if (EV.parking && s43_crossed(EV.parking.tau, tau, s43_prevTau)) {
      FX.ping(px, py, C.amber);
    }
    if (EV.redock && s43_crossed(EV.redock.tau, tau, s43_prevTau)) {
      FX.ping(px, py, C.amber);
      FX.flash(C.amber, 0.12);
    }
    if (EV["choose-mann"] && s43_crossed(EV["choose-mann"].tau, tau, s43_prevTau)) {
      FX.ping(px, py, C.mann);
      FX.flash(C.mann, 0.10);
    }
    s43_prevTau = tau;

    // 7. Phase-specific visual storytelling moments
    // (a) Around miller-depart (or redock): show Ranger descending/returning between Endurance and Miller's orbit
    if (!isReturn && tau >= tPark) {
      var uDep = Math.max(0, Math.min(1, (tau - tPark) / Math.max(1, tMilDep - tPark)));
      if (uDep > 0.15) {
        ctx.save();
        ctx.strokeStyle = C.miller;
        ctx.lineWidth = 1.2;
        ctx.setLineDash([3, 4]);
        ctx.globalAlpha = 0.6;
        ctx.beginPath();
        ctx.moveTo(px, py);
        ctx.lineTo(milX, milY);
        ctx.stroke();
        ctx.restore();
        var rx = px + (milX - px) * 0.24;
        var ry = py + (milY - py) * 0.24;
        var rAng = Math.atan2(milY - py, milX - px);
        FX.craft("ranger", rx, ry, rAng, 0.82, { engine: true, throttle: 0.65 });
      }
    }

    // (b) Return phase: Redock callout & Choose-Mann decision comparison (Mann vs Edmunds)
    if (isReturn && tau < tChoose + 180000) {
      var redockPt = [M.X(meta.trajX[meta.iRedock]), M.Y(meta.trajY[meta.iRedock])];
      FX.glowDot(redockPt[0], redockPt[1], 3.2, C.ice);
      s43_pillTag("REDOCK · ROMILLY +23 y 4 mo 8 d", redockPt[0] - 10, redockPt[1] + 18, C.ice, "right", 0.85);
    }
    if (isReturn && tau >= tChoose) {
      // Faint rejected dashed line toward Edmunds vs active transfer to Mann
      ctx.save();
      var chPt = [M.X(meta.trajX[meta.iChoose]), M.Y(meta.trajY[meta.iChoose])];
      ctx.strokeStyle = C.muted;
      ctx.lineWidth = 1;
      ctx.setLineDash([2, 5]);
      ctx.globalAlpha = 0.35;
      ctx.beginPath();
      ctx.moveTo(chPt[0], chPt[1]);
      ctx.lineTo(edx, edy);
      ctx.stroke();
      ctx.restore();
      FX.glowDot(M.X(meta.trajX[meta.iChoose]), M.Y(meta.trajY[meta.iChoose]), 3.2, C.amber);
    }

    // 8. Draw Endurance craft & marker
    var isTransferring = (tau < tPark) || (tau >= tChoose);
    var spinAng = (tau * 0.45) % (Math.PI * 2);
    FX.craft("endurance", px, py, spinAng, 1.15);
    if (isTransferring) {
      FX.exhaust(px, py, ang, 0.65, { color: C.amber, scale: 0.9, offset: 11 });
    }
    var lblRight = px > W * 0.62;
    var lblTop = py < 95;
    marker(px, py, C.amber, isReturn ? (tau >= tChoose ? "Endurance (to Mann)" : "Endurance (Redock)") : "Endurance", {
      dx: lblRight ? -12 : 12,
      dy: lblTop ? 18 : -12,
      align: lblRight ? "right" : "left"
    });

    // 9. Compressed radial scale ruler & label at bottom-left
    s43_drawCompressedScaleRuler(M);

    // 10. Live telemetry readout block (top-right) & frame note (top-left)
    var clk = sampleClock(tau);
    var liveDil = clk.dil || dil || 1.01545;
    var stageStr = isReturn
      ? (tau >= tChoose ? "TRANSFER TO MANN" : "REDOCK (+23.4 Y)")
      : (tau < tPark ? "WORMHOLE ARRIVAL" : "PARKING ORBIT");

    readout([
      ["Endurance r", rRg.toFixed(1) + " r_g"],
      ["Dilation dt/dτ", liveDil.toFixed(4) + "×", C.amber],
      ["Miller dt/dτ", "61,362× (1h = 7y)", C.miller],
      ["Earth time", fmtEarth(clk.t), C.ice],
      ["Stage", stageStr, isReturn ? C.mann : C.amber]
    ]);

    note(
      "Gargantua equatorial plane (r_g = GM/c² ≈ 0.99 AU): gravitationally lensed disk (illustrative) & Kerr orbits with compressed radial scale (Miller exact; parking, Mann, Edmunds approx)."
    );
  };

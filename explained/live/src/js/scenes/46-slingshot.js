  // ---------- Scene: slingshot (46-slingshot.js) ----------
  var s46_prevTau = null;
  var s46_gargCache = {};

  function s46_crossed(tEv, tau, prevTau) {
    if (!state.playing || prevTau === null || tEv == null) return false;
    var dp = tauToPlay(tau) - tauToPlay(prevTau);
    return prevTau < tEv && tau >= tEv && dp > 0 && dp < 0.85 * (state.speed || 1);
  }

  function s46_rVisFromX(xOff, xHoriz, xPeri, xPark) {
    var R_HORIZ = 8.2, R_PERI = 18.0, R_PARK = 48.0;
    var safeX = Math.max(xHoriz * 0.95, xOff);
    if (safeX >= xPeri) {
      var uOut = (Math.log(safeX) - Math.log(xPeri)) / Math.max(1e-9, Math.log(xPark) - Math.log(xPeri));
      return R_PERI + (R_PARK - R_PERI) * Math.max(0, Math.min(1.08, uOut));
    }
    var uIn = (Math.log(safeX) - Math.log(xHoriz)) / Math.max(1e-9, Math.log(xPeri) - Math.log(xHoriz));
    return R_HORIZ + (R_PERI - R_HORIZ) * Math.max(0, Math.min(1, uIn));
  }

  function s46_ensureMeta(tr) {
    if (tr._s46Meta) return tr._s46Meta;
    var pl = tr.cooper_plunge || {};
    var xPeri = Math.max(1e-7, (tr.r_periapsis_rg || 1.0000376) - 1);
    var xPark = Math.max(1.0, (tr.r_parking_rg || 99.1767) - 1);
    var xHoriz = pl.x_horizon_rg || 1.61245e-7;

    var marks = tr.marks || {};
    var tStart = marks.slingshot_start || (EV["slingshot-start"] && EV["slingshot-start"].tau) || tr.tau[0];
    var tPeri = marks.periapsis || (EV.periapsis && EV.periapsis.tau) || tStart;
    var tTars = marks.tars_detach || (EV["tars-detach"] && EV["tars-detach"].tau) || tPeri;
    var tCoop = marks.cooper_detach || (EV["cooper-detach"] && EV["cooper-detach"].tau) || tTars;
    var tHoriz = marks.horizon || (EV.horizon && EV.horizon.tau) || tr.tau[tr.tau.length - 1];

    var ptPeri = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y], ["phi", tr.phi], ["xOff", tr.x_offset_rg]], tPeri);
    var ptTars = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y], ["phi", tr.phi], ["xOff", tr.x_offset_rg]], tTars);
    var ptCoop = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y], ["phi", tr.phi], ["xOff", tr.x_offset_rg]], tCoop);

    // Precompute Cooper's Kerr horizon plunge polyline in log(r/r_g - 1) space from cooper_plunge track
    var plTau = pl.tau || [tCoop, tHoriz];
    var plXOff = pl.x_offset_rg || [xPeri, xHoriz];
    var plVc = pl.v_radial_c || [0.000116, 0.000081];
    var plTRel = pl.t_rel_s || [0, 187.2];
    var nPl = plTau.length;
    var plX = new Array(nPl);
    var plY = new Array(nPl);
    var plRVis = new Array(nPl);
    var plPhi = new Array(nPl);
    var phi0 = isFinite(ptCoop.phi) ? ptCoop.phi : 0.142;

    for (var i = 0; i < nPl; i++) {
      var u = nPl > 1 ? i / (nPl - 1) : 1;
      var rv = s46_rVisFromX(plXOff[i], xHoriz, xPeri, xPark);
      // Prograde frame-dragging sweeps plunging trajectory counter-clockwise toward horizon r_+
      var ph = phi0 + (0.92 * Math.pow(u, 1.15));
      plRVis[i] = rv;
      plPhi[i] = ph;
      plX[i] = rv * Math.cos(ph);
      plY[i] = rv * Math.sin(ph);
    }

    // Precompute TARS Lander 1 inward spiral polyline from tars-detach to horizon
    var nTars = 64;
    var tarsTau = new Array(nTars);
    var tarsX = new Array(nTars);
    var tarsY = new Array(nTars);
    var phiT0 = isFinite(ptTars.phi) ? ptTars.phi : 0.064;
    var tTarsEnd = tCoop + (tHoriz - tCoop) * 0.65;
    for (var j = 0; j < nTars; j++) {
      var ut = j / (nTars - 1);
      tarsTau[j] = tTars + ut * (tTarsEnd - tTars);
      var xOffT = xPeri * Math.pow(xHoriz / xPeri, Math.pow(ut, 1.18));
      var rvT = s46_rVisFromX(xOffT, xHoriz, xPeri, xPark);
      var phT = phiT0 - 0.12 * Math.sin(ut * Math.PI) + 0.78 * Math.pow(ut, 1.1);
      tarsX[j] = rvT * Math.cos(phT);
      tarsY[j] = rvT * Math.sin(phT);
    }

    var clkStart = sampleClock(tStart);
    var tEarthStart = (clkStart && clkStart.t !== null) ? clkStart.t : 0;

    tr._s46Meta = {
      xHoriz: xHoriz,
      xPeri: xPeri,
      xPark: xPark,
      tStart: tStart,
      tPeri: tPeri,
      tTars: tTars,
      tCoop: tCoop,
      tHoriz: tHoriz,
      tTarsEnd: tTarsEnd,
      ptPeri: ptPeri,
      ptTars: ptTars,
      ptCoop: ptCoop,
      plTau: plTau,
      plXOff: plXOff,
      plVc: plVc,
      plTRel: plTRel,
      plX: plX,
      plY: plY,
      plRVis: plRVis,
      plPhi: plPhi,
      tarsTau: tarsTau,
      tarsX: tarsX,
      tarsY: tarsY,
      tEarthStart: tEarthStart
    };
    return tr._s46Meta;
  }

  function s46_getGargSprite(rHorizPx, dpr) {
    var bucket = rHorizPx < 24 ? 22 : rHorizPx < 36 ? 32 : rHorizPx < 52 ? 46 : rHorizPx < 72 ? 64 : 88;
    var key = bucket + ":" + dpr;
    if (s46_gargCache[key]) return s46_gargCache[key];

    var padFactor = 3.2;
    var R = Math.round(bucket * dpr);
    var half = Math.ceil(R * padFactor);
    var size = half * 2;
    var c = document.createElement("canvas");
    c.width = size;
    c.height = size;
    var g = c.getContext("2d");

    // 1. Wide ambient relativistic halo
    var amb = g.createRadialGradient(half, half, R * 0.7, half, half, R * 3.05);
    amb.addColorStop(0, "rgba(255, 215, 130, 0.34)");
    amb.addColorStop(0.32, "rgba(242, 165, 55, 0.22)");
    amb.addColorStop(0.64, "rgba(195, 78, 22, 0.08)");
    amb.addColorStop(1, "rgba(0, 0, 0, 0)");
    g.fillStyle = amb;
    g.beginPath();
    g.arc(half, half, R * 3.05, 0, Math.PI * 2);
    g.fill();

    // 2. Back-side gravitational lensed disk arches (over top and under bottom of shadow)
    g.save();
    g.translate(half, half);
    g.rotate(-0.16);

    // Upper lensed arch
    var ug = g.createRadialGradient(0, -R * 0.12, R * 0.82, 0, -R * 0.18, R * 1.62);
    ug.addColorStop(0, "rgba(255, 238, 192, 0.85)");
    ug.addColorStop(0.35, "rgba(242, 177, 60, 0.55)");
    ug.addColorStop(0.75, "rgba(205, 88, 24, 0.16)");
    ug.addColorStop(1, "rgba(0, 0, 0, 0)");
    g.strokeStyle = ug;
    g.lineWidth = R * 0.38;
    g.beginPath();
    g.ellipse(0, 0, R * 1.38, R * 1.18, 0, Math.PI * 1.06, Math.PI * 1.94);
    g.stroke();

    // Lower lensed arch
    var lg = g.createRadialGradient(0, R * 0.12, R * 0.82, 0, R * 0.18, R * 1.56);
    lg.addColorStop(0, "rgba(255, 226, 172, 0.68)");
    lg.addColorStop(0.4, "rgba(235, 155, 48, 0.42)");
    lg.addColorStop(0.8, "rgba(190, 75, 20, 0.12)");
    lg.addColorStop(1, "rgba(0, 0, 0, 0)");
    g.strokeStyle = lg;
    g.lineWidth = R * 0.30;
    g.beginPath();
    g.ellipse(0, 0, R * 1.34, R * 1.10, 0, Math.PI * 0.08, Math.PI * 0.92);
    g.stroke();

    // 3. Equatorial thin accretion disk (back half)
    var dg = g.createLinearGradient(-R * 2.5, 0, R * 2.5, 0);
    dg.addColorStop(0, "rgba(215, 92, 26, 0.18)");
    dg.addColorStop(0.24, "rgba(242, 177, 60, 0.72)");
    dg.addColorStop(0.5, "rgba(255, 244, 214, 0.92)");
    dg.addColorStop(0.78, "rgba(255, 210, 125, 0.85)");
    dg.addColorStop(1, "rgba(235, 130, 38, 0.22)");

    g.strokeStyle = dg;
    g.lineWidth = R * 0.26;
    g.beginPath();
    g.ellipse(0, 0, R * 2.25, R * 0.44, 0, Math.PI, Math.PI * 2);
    g.stroke();

    // 4. Event horizon black shadow disc (r_+)
    g.fillStyle = "#030509";
    g.beginPath();
    g.arc(0, 0, R, 0, Math.PI * 2);
    g.fill();

    // Razor-sharp inner photon ring
    var prg = g.createLinearGradient(-R, -R * 0.5, R, R * 0.5);
    prg.addColorStop(0, "rgba(242, 165, 55, 0.72)");
    prg.addColorStop(0.5, "rgba(255, 248, 224, 0.96)");
    prg.addColorStop(1, "rgba(255, 208, 120, 0.88)");
    g.strokeStyle = prg;
    g.lineWidth = Math.max(1.4, R * 0.055);
    g.beginPath();
    g.arc(0, 0, R * 1.01, 0, Math.PI * 2);
    g.stroke();

    // 5. Equatorial thin accretion disk (front half crossing in front of shadow)
    g.strokeStyle = dg;
    g.lineWidth = R * 0.28;
    g.beginPath();
    g.ellipse(0, 0, R * 2.28, R * 0.44, 0, 0, Math.PI);
    g.stroke();

    g.strokeStyle = "rgba(255, 250, 232, 0.85)";
    g.lineWidth = Math.max(1.2, R * 0.075);
    g.beginPath();
    g.ellipse(0, 0, R * 2.16, R * 0.39, 0, 0.08 * Math.PI, 0.92 * Math.PI);
    g.stroke();

    g.restore();

    var item = { canvas: c, padFactor: padFactor };
    s46_gargCache[key] = item;
    return item;
  }

  function s46_pillCallout(ax, ay, lx, ly, txt, subTxt, color, align, highlight) {
    ctx.save();
    var al = align || "left";
    ctx.font = "600 11.5px Barlow Condensed, Arial Narrow, sans-serif";
    var up = txt.toUpperCase();
    var tw1 = ctx.measureText(up).width;
    var tw2 = 0;
    if (subTxt) {
      ctx.font = "400 10px IBM Plex Mono, monospace";
      tw2 = ctx.measureText(subTxt).width;
    }
    var tw = Math.max(tw1, tw2);
    var padX = 6;
    var bh = subTxt ? 27 : 16;
    var bw = tw + padX * 2;
    var bx = al === "right" ? lx - tw - padX : al === "center" ? lx - tw * 0.5 - padX : lx - padX;
    var by = ly - 12;

    // Leader line from anchor (ax, ay) to pill edge
    var edgeX = al === "right" ? bx + bw : al === "center" ? bx + bw * 0.5 : bx;
    var edgeY = by + bh * 0.5;
    if (Math.hypot(edgeX - ax, edgeY - ay) > 6) {
      ctx.strokeStyle = color;
      ctx.globalAlpha = highlight ? 0.72 : 0.40;
      ctx.lineWidth = highlight ? 1.3 : 1.0;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(edgeX, edgeY);
      ctx.stroke();
    }

    ctx.fillStyle = highlight ? "rgba(14, 20, 31, 0.92)" : "rgba(10, 15, 24, 0.82)";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(bx, by, bw, bh, 3.5);
    else ctx.rect(bx, by, bw, bh);
    ctx.fill();

    ctx.strokeStyle = color;
    ctx.globalAlpha = highlight ? 0.75 : 0.35;
    ctx.lineWidth = highlight ? 1.3 : 1.0;
    ctx.stroke();
    ctx.restore();

    text(up, lx, ly, {
      size: 11.5,
      weight: 600,
      color: color,
      font: "Barlow Condensed, Arial Narrow, sans-serif",
      align: al
    });
    if (subTxt) {
      text(subTxt, lx, ly + 11.5, {
        size: 10,
        weight: 400,
        color: C.muted,
        font: "IBM Plex Mono, monospace",
        align: al
      });
    }
  }

  SCENES.slingshot = function (tau, dt) {
    var tr = (T && T.slingshot) || {};
    drawStars();

    if (!tr.tau || !tr.x || !tr.y || tr.tau.length < 2) {
      body(W * 0.5, H * 0.5, 48, C.amber, "Gargantua");
      return;
    }

    var meta = s46_ensureMeta(tr);
    var s = sampleTrack(
      tr.tau,
      [
        ["x", tr.x],
        ["y", tr.y],
        ["r_rg", tr.r_rg],
        ["xOff", tr.x_offset_rg],
        ["phi", tr.phi],
        ["dil", tr.dil],
        ["tEarthY", tr.t_earth_y]
      ],
      tau
    );

    // Camera smoothly frames the dive, zooming in around periapsis, detach, and Cooper's horizon plunge
    var inSkimWindow = tau >= meta.tPeri - 1800 && tau <= meta.tHoriz + 10;
    var uZoom = 0;
    if (tau >= meta.tPeri - 2800) {
      uZoom = Math.max(0, Math.min(1, (tau - (meta.tPeri - 2800)) / 2200));
      uZoom = uZoom * uZoom * (3 - 2 * uZoom);
    }
    var wideSpan = W < 540 ? 118 : 108;
    var closeSpan = W < 540 ? 84 : 74;
    var tgt = {
      cx: -1 * (1 - uZoom) + 5.5 * uZoom,
      cy: 0 * (1 - uZoom) + 1.5 * uZoom,
      span: wideSpan * (1 - uZoom) + closeSpan * uZoom
    };
    var v = smooth(tgt, "slingshot", dt);
    var M = mapXf(v);

    var gx = M.X(0), gy = M.Y(0);
    var rHorizPx = 8.2 * M.s;
    var rPeriPx = 18.0 * M.s;

    // 1. Concentric logarithmic (r/r_g - 1) reference rings & radial log-scale gauge on the open -x side
    var logRings = [
      { xOff: meta.xHoriz, rVis: 8.2, lbl: "1.6e-7", tag: "HORIZON r_+", col: C.alarm, dash: [2, 3], alpha: 0.75 },
      { xOff: 1e-6, rVis: s46_rVisFromX(1e-6, meta.xHoriz, meta.xPeri, meta.xPark), lbl: "10⁻⁶", col: C.line, dash: [2, 4], alpha: 0.36 },
      { xOff: meta.xPeri, rVis: 18.0, lbl: "3.8×10⁻⁵", tag: "PERIAPSIS / ISCO", col: C.amber, dash: [4, 4], alpha: 0.62 },
      { xOff: 1e-3, rVis: s46_rVisFromX(1e-3, meta.xHoriz, meta.xPeri, meta.xPark), lbl: "10⁻³", col: C.line, dash: [3, 5], alpha: 0.34 },
      { xOff: 1e-1, rVis: s46_rVisFromX(1e-1, meta.xHoriz, meta.xPeri, meta.xPark), lbl: "10⁻¹", col: C.line, dash: [3, 5], alpha: 0.30 },
      { xOff: 1.0, rVis: s46_rVisFromX(1.0, meta.xHoriz, meta.xPeri, meta.xPark), lbl: "1 r_g", col: C.line, dash: [3, 5], alpha: 0.30 },
      { xOff: meta.xPark, rVis: 48.0, lbl: "98.2 r_g", tag: "PARKING 99.2 r_g", col: C.ice, dash: [4, 6], alpha: 0.26 }
    ];

    ctx.save();
    for (var ri = 0; ri < logRings.length; ri++) {
      var rk = logRings[ri];
      var rpx = rk.rVis * M.s;
      ctx.strokeStyle = rk.col;
      ctx.globalAlpha = rk.alpha;
      ctx.lineWidth = (ri === 0 || ri === 2) ? 1.25 : 1.0;
      ctx.setLineDash(rk.dash);
      ctx.beginPath();
      ctx.arc(gx, gy, rpx, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.setLineDash([]);

    // Radial log-scale ruler along the negative X axis (phi = pi, completely clear of the orbit on +x)
    var maxGaugeR = 48.0 * M.s;
    var gxLeft = Math.max(18, gx - maxGaugeR);
    if (gx - rHorizPx - 24 > gxLeft) {
      ctx.strokeStyle = C.muted;
      ctx.globalAlpha = 0.45;
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      ctx.moveTo(gx - rHorizPx, gy);
      ctx.lineTo(gxLeft, gy);
      ctx.stroke();

      for (var ti = 0; ti < logRings.length; ti++) {
        var trk = logRings[ti];
        var tx = gx - trk.rVis * M.s;
        if (tx < 20 || tx > gx - rHorizPx + 2) continue;
        ctx.strokeStyle = trk.col === C.line ? C.muted : trk.col;
        ctx.globalAlpha = 0.72;
        ctx.beginPath();
        ctx.moveTo(tx, gy - 4);
        ctx.lineTo(tx, gy + 4);
        ctx.stroke();

        // Stagger tick labels above/below the axis ray so they never touch
        var isAbove = (ti % 2 === 0);
        var ty = isAbove ? (gy - 7) : (gy + 14);
        text(trk.lbl, tx, ty, {
          size: 9.5,
          weight: (ti === 0 || ti === 2) ? 600 : 400,
          color: trk.col === C.line ? C.muted : trk.col,
          font: "IBM Plex Mono, monospace",
          align: "center"
        });
      }
      var axisTitleX = Math.max(16, Math.min(gx - rPeriPx - 10, (gxLeft + gx - rHorizPx) * 0.5));
      text("LOG SCALE: x = r/r_g − 1", axisTitleX, gy - 21, {
        size: 10,
        weight: 600,
        color: C.amber,
        font: "Barlow Condensed, Arial Narrow, sans-serif",
        align: "center"
      });
    }
    ctx.restore();

    // 2. Gargantua close-up (cached lensed thin accretion disk + event horizon shadow + photon ring)
    var gSp = s46_getGargSprite(rHorizPx, DPR);
    var drawHalf = rHorizPx * gSp.padFactor;
    ctx.drawImage(gSp.canvas, gx - drawHalf, gy - drawHalf, drawHalf * 2, drawHalf * 2);

    // Subtle animated prograde frame-dragging swirl arcs outside r_+ when motion is enabled
    if (!reduceMotion) {
      var spinPh = (state.playing ? performance.now() * 0.0016 : tau * 0.02);
      ctx.save();
      ctx.strokeStyle = C.amber;
      for (var si = 0; si < 4; si++) {
        var sAng = spinPh + si * Math.PI * 0.5;
        var sR = rHorizPx * (1.18 + (si % 2) * 0.14);
        ctx.globalAlpha = 0.24;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.arc(gx, gy, sR, sAng, sAng + 0.65);
        ctx.stroke();
      }
      ctx.restore();
    }

    label("GARGANTUA (r_+ = 1 + 1.6×10⁻⁷ r_g)", gx, gy + rHorizPx * 1.48 + 14, C.amber, "center");

    // 3. Trajectory paths: Endurance dive & climb-out, TARS inward spiral, Cooper's Kerr horizon plunge
    // Full Endurance pass dashed reference
    polyline(tr.x, tr.y, M.X, M.Y, 0, tr.x.length - 1, C.amber, 1.2, [4, 5], 0.30);

    // Cooper's plunge reference path (faint dashed before cooper-detach, active after)
    var hasPlunge = meta.plX && meta.plX.length > 1;
    if (hasPlunge) {
      polyline(
        meta.plX,
        meta.plY,
        M.X,
        M.Y,
        0,
        meta.plX.length - 1,
        C.ice,
        tau >= meta.tCoop ? 1.4 : 1.1,
        [3, 4],
        tau >= meta.tCoop ? 0.48 : 0.24
      );
    }

    // Active Endurance comet trail
    FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.amber, {
      width: 2.5,
      tail: 52,
      baseAlpha: 0.30
    });

    // 4. One-shot event pings / flashes / shakes during playback + deterministic recent-event rings
    var nowPlay = tauToPlay(tau);
    var evChecks = [
      { id: "periapsis", t: meta.tPeri, pt: meta.ptPeri, col: C.amber, flash: 0.14, shake: 3.2 },
      { id: "tars-detach", t: meta.tTars, pt: meta.ptTars, col: C.amber, flash: 0.12, shake: 2.8 },
      { id: "cooper-detach", t: meta.tCoop, pt: meta.ptCoop, col: C.ice, flash: 0.15, shake: 3.6 },
      { id: "horizon", t: meta.tHoriz, pt: { x: meta.plX[meta.plX.length - 1], y: meta.plY[meta.plY.length - 1] }, col: C.alarm, flash: 0.20, shake: 4.8 }
    ];
    for (var ei = 0; ei < evChecks.length; ei++) {
      var ec = evChecks[ei];
      var ex = M.X(ec.pt.x), ey = M.Y(ec.pt.y);
      if (s46_crossed(ec.t, tau, s46_prevTau)) {
        FX.ping(ex, ey, ec.col);
        FX.flash(ec.col, ec.flash);
        FX.shake(ec.shake);
      }
      var dpEv = nowPlay - tauToPlay(ec.t);
      if (dpEv >= -0.05 && dpEv <= 3.6) {
        var ringU = Math.max(0, Math.min(1, dpEv / 2.2));
        var ringR = 7 + ringU * 24;
        ctx.save();
        ctx.strokeStyle = ec.col;
        ctx.lineWidth = 1.9;
        ctx.globalAlpha = (1 - ringU * 0.65) * 0.85;
        ctx.beginPath();
        ctx.arc(ex, ey, ringR, 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(ex, ey, ringR * 0.55, 0, Math.PI * 2);
        ctx.globalAlpha = 0.5;
        ctx.stroke();
        ctx.restore();
      }
    }
    s46_prevTau = tau;

    // 5. Staggered milestone markers & leader-line callouts at periapsis, tars-detach, cooper-detach
    var pPeriX = M.X(meta.ptPeri.x), pPeriY = M.Y(meta.ptPeri.y);
    var pTarsX = M.X(meta.ptTars.x), pTarsY = M.Y(meta.ptTars.y);
    var pCoopX = M.X(meta.ptCoop.x), pCoopY = M.Y(meta.ptCoop.y);

    FX.glowDot(pPeriX, pPeriY, tau >= meta.tPeri ? 3.8 : 2.6, C.amber);
    FX.glowDot(pTarsX, pTarsY, tau >= meta.tTars ? 3.8 : 2.6, C.amber);
    FX.glowDot(pCoopX, pCoopY, tau >= meta.tCoop ? 4.0 : 2.6, C.ice);

    var calloutBaseX = Math.min(W - 195, Math.max(pPeriX, pTarsX, pCoopX) + 34);
    var nearPeri = Math.abs(tau - meta.tPeri) < 220;
    var nearTars = Math.abs(tau - meta.tTars) < 240;
    var nearCoop = Math.abs(tau - meta.tCoop) < 95;

    s46_pillCallout(
      pPeriX,
      pPeriY,
      calloutBaseX,
      pPeriY + 34,
      "Periapsis · r−1 = 3.8e-5 r_g",
      "dt/dτ = 61,362× (1 h = 7 y)",
      C.amber,
      "left",
      nearPeri
    );
    s46_pillCallout(
      pTarsX,
      pTarsY,
      calloutBaseX + 6,
      pPeriY - 2,
      "TARS detach · Lander 1",
      tau >= meta.tTars ? "Jettisoned (−22 t · +391 m/s)" : "Stage 1 burn at periapsis",
      C.amber,
      "left",
      nearTars
    );
    s46_pillCallout(
      pCoopX,
      pCoopY,
      calloutBaseX,
      pPeriY - 38,
      "Cooper detach · Ranger 2",
      tau >= meta.tCoop ? "Jettisoned (−14 t · +322 m/s)" : "Stage 2 burn for Brand",
      C.ice,
      "left",
      nearCoop
    );

    // 6. TARS's craft (Lander 1) peeling away toward Gargantua after tars-detach
    if (tau >= meta.tTars) {
      var uTarsRaw = (tau - meta.tTars) / Math.max(1, meta.tTarsEnd - meta.tTars);
      // Ensure a clear initial peel-off separation even right at #tars-detach (tau === tTars)
      var uTars = Math.max(0.16, Math.min(1, uTarsRaw));
      var idxTf = uTars * (meta.tarsX.length - 1);
      var iT0 = Math.min(meta.tarsX.length - 2, Math.floor(idxTf));
      var fT = idxTf - iT0;
      var txWorld = meta.tarsX[iT0] + (meta.tarsX[iT0 + 1] - meta.tarsX[iT0]) * fT;
      var tyWorld = meta.tarsY[iT0] + (meta.tarsY[iT0 + 1] - meta.tarsY[iT0]) * fT;
      var txPx = M.X(txWorld), tyPx = M.Y(tyWorld);
      var tangT = Math.atan2(
        M.Y(meta.tarsY[iT0 + 1]) - M.Y(meta.tarsY[iT0]),
        M.X(meta.tarsX[iT0 + 1]) - M.X(meta.tarsX[iT0])
      );

      FX.trail(meta.tarsX, meta.tarsY, M.X, M.Y, 0, iT0, fT, C.amber, {
        width: 1.8,
        tail: 28,
        alpha: 0.78,
        baseAlpha: 0.22
      });
      FX.craft("lander", txPx, tyPx, tangT, 0.88, { engine: uTars < 0.35, throttle: 0.65 });
      if (uTars < 0.92) {
        s46_pillCallout(txPx, tyPx, txPx - 14, tyPx + 18, "TARS · Lander 1", null, C.amber, "right", nearTars);
      }
    }

    // 7. Endurance (with Brand) & Cooper's Ranger 2 plunge to the horizon
    var exPx = M.X(s.x), eyPx = M.Y(s.y);
    var jEnd = Math.min(s.i + 1, tr.x.length - 1);
    var iEnd = Math.max(0, jEnd - 1);
    var endAng = Math.atan2(M.Y(tr.y[jEnd]) - M.Y(tr.y[iEnd]), M.X(tr.x[jEnd]) - M.X(tr.x[iEnd]));

    var plState = null;
    if (tau >= meta.tCoop && hasPlunge) {
      plState = sampleTrack(
        meta.plTau,
        [
          ["x", meta.plX],
          ["y", meta.plY],
          ["xOff", meta.plXOff],
          ["vc", meta.plVc],
          ["tRel", meta.plTRel]
        ],
        tau
      );

      // Ensure visual separation right at #cooper-detach (tau === tCoop) so Ranger 2 and Endurance don't overlap
      var iPl = plState.i, fPl = plState.f;
      if (iPl === 0 && fPl < 0.14) {
        iPl = Math.min(meta.plX.length - 2, 18);
        fPl = 0.5;
      }
      var iPlNext = Math.min(meta.plX.length - 1, iPl + 1);
      var cxWorld = meta.plX[iPl] + (meta.plX[iPlNext] - meta.plX[iPl]) * fPl;
      var cyWorld = meta.plY[iPl] + (meta.plY[iPlNext] - meta.plY[iPl]) * fPl;
      var cxPx = M.X(cxWorld), cyPx = M.Y(cyWorld);
      var cAng = Math.atan2(
        M.Y(meta.plY[iPlNext]) - M.Y(meta.plY[Math.max(0, iPl - 1)]),
        M.X(meta.plX[iPlNext]) - M.X(meta.plX[Math.max(0, iPl - 1)])
      );

      // Push Endurance slightly forward along its outbound escape tangent right at tCoop so both silhouettes read clearly
      if (tau - meta.tCoop < 12) {
        exPx += Math.cos(endAng) * 14;
        eyPx += Math.sin(endAng) * 14;
      }

      // Draw Endurance climbing out with Brand under main-engine burn
      FX.craft("endurance", exPx, eyPx, endAng, 1.08, { engine: true, throttle: 0.95 });
      marker(exPx, eyPx, C.amber, "Brand · Endurance (escaping)", {
        dx: exPx > gx ? 14 : -14,
        dy: -16,
        align: exPx > gx ? "left" : "right"
      });

      // Draw Cooper's glowing plunge trail & Ranger 2 diving to the horizon r_+
      FX.trail(meta.plX, meta.plY, M.X, M.Y, 0, iPl, fPl, C.ice, {
        width: 2.4,
        tail: 48,
        baseAlpha: 0.38
      });
      FX.craft("ranger", cxPx, cyPx, cAng, 0.98, { engine: false });
      marker(cxPx, cyPx, C.ice, "Cooper · Ranger 2 (plunge)", {
        dx: -14,
        dy: -14,
        align: "right"
      });

      // Horizon entry point marker at end of Cooper's plunge curve
      var hEndX = M.X(meta.plX[meta.plX.length - 1]);
      var hEndY = M.Y(meta.plY[meta.plY.length - 1]);
      FX.glowDot(hEndX, hEndY, 3.4, C.alarm);
      label("r_+ CROSSING", hEndX - 8, hEndY - 8, C.alarm, "right");
    } else {
      // Before cooper-detach: Endurance diving into / skimming Gargantua's periapsis
      var isBurning = tau >= meta.tPeri - 600;
      FX.craft("endurance", exPx, eyPx, endAng, 1.12, {
        engine: isBurning,
        throttle: isBurning ? 1.0 : 0.0
      });
      var eName = tau < meta.tTars ? "Endurance (full stack)" : "Endurance + Ranger 2";
      var mAlign = exPx < gx - 20 ? "left" : "right";
      var mDx = mAlign === "left" ? 14 : -14;
      var mDy = eyPx > gy ? 20 : -16;
      marker(exPx, eyPx, C.amber, eName, { dx: mDx, dy: mDy, align: mAlign });
    }

    // 8. Big Earth-years counter racing to +51.00 y using the clock + dilation & plunge telemetry block (bottom-left)
    var clk = sampleClock(tau);
    var costY = s.tEarthY || 0;
    if (clk && !clk.undefined && clk.t !== null) {
      var clkDeltaY = (clk.t - meta.tEarthStart) / YEAR_S;
      if (isFinite(clkDeltaY) && clkDeltaY >= 0) {
        costY = Math.min(51.0012, clkDeltaY);
      }
    }
    var dilNow = (clk && !clk.undefined && clk.dil) ? clk.dil : (s.dil || 1);
    var cardW = W < 540 ? 224 : 264;
    var cardH = plState ? 114 : 96;
    var cardX = 14;
    var cardY = H - cardH - 14;

    ctx.save();
    ctx.fillStyle = "rgba(9, 13, 21, 0.88)";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(cardX, cardY, cardW, cardH, 5);
    else ctx.rect(cardX, cardY, cardW, cardH);
    ctx.fill();
    ctx.strokeStyle = dilNow > 1000 ? C.amber : C.line;
    ctx.globalAlpha = dilNow > 1000 ? 0.72 : 0.80;
    ctx.lineWidth = 1.2;
    ctx.stroke();
    ctx.restore();

    text("SLINGSHOT EARTH-TIME COST", cardX + 10, cardY + 15, {
      size: 10.5,
      weight: 600,
      color: C.muted,
      font: "Barlow Condensed, Arial Narrow, sans-serif"
    });
    text("dt/dτ = " + Math.round(dilNow).toLocaleString("en-US") + "×", cardX + cardW - 10, cardY + 15, {
      size: 10.5,
      weight: 600,
      color: dilNow > 1000 ? C.amber : C.ice,
      font: "IBM Plex Mono, monospace",
      align: "right"
    });

    // Big racing counter (+0.00 -> +51.00 EARTH YEARS)
    var signY = "+" + costY.toFixed(2);
    text(signY, cardX + 10, cardY + 46, {
      size: 28,
      weight: 700,
      color: C.amber,
      font: "IBM Plex Mono, monospace"
    });
    var numW = ctx.measureText(signY).width;
    text("EARTH YEARS", cardX + 16 + numW, cardY + 36, {
      size: 11.5,
      weight: 700,
      color: C.fg,
      font: "Barlow Condensed, Arial Narrow, sans-serif"
    });
    text("OF 51.00 Y PASS", cardX + 16 + numW, cardY + 47, {
      size: 10,
      weight: 500,
      color: C.muted,
      font: "Barlow Condensed, Arial Narrow, sans-serif"
    });

    // Progress bar 0 -> 51.00 y
    var barX = cardX + 10, barY = cardY + 55, barW = cardW - 20, barH = 6;
    var barFrac = Math.max(0, Math.min(1, costY / 51.0));
    ctx.save();
    ctx.fillStyle = "rgba(255, 255, 255, 0.09)";
    ctx.fillRect(barX, barY, barW, barH);
    var bgBar = ctx.createLinearGradient(barX, 0, barX + barW, 0);
    bgBar.addColorStop(0, C.ice);
    bgBar.addColorStop(0.5, C.amber);
    bgBar.addColorStop(1, C.alarm);
    ctx.fillStyle = bgBar;
    ctx.fillRect(barX, barY, Math.max(2, barW * barFrac), barH);
    ctx.restore();

    var subLine1 = dilNow > 10000
      ? "At periapsis depth: 1 h Cooper = 7.00 y on Earth"
      : "Earth calendar: " + (clk.undefined ? "outside time" : fmtEarth(clk.t));
    text(subLine1, cardX + 10, cardY + 75, {
      size: 10.5,
      weight: 500,
      color: C.fg,
      font: "IBM Plex Sans, Helvetica Neue, Arial, sans-serif"
    });

    var mb = tr.mass_drop_boost || {};
    var dvGain = mb.dv_gain_from_drop_m_s || 365.9;
    var dvTot = mb.dv_m_s || 1719.6;
    var subLine2 = tau >= meta.tCoop
      ? "Staging Δv: " + Math.round(dvTot) + " m/s (+" + Math.round(dvGain) + " m/s from 36 t drop)"
      : tau >= meta.tTars
      ? "Stage 1 Lander 1 shed (−22 t); Ranger 2 firing"
      : "Oberth burn target: x_p = r/r_g − 1 = 3.76×10⁻⁵";
    text(subLine2, cardX + 10, cardY + 89, {
      size: 10,
      weight: 400,
      color: C.muted,
      font: "IBM Plex Mono, monospace"
    });

    if (plState) {
      var plRemS = Math.max(0, 187.2 - plState.tRel);
      text(
        "PLUNGE r−1 = " + plState.xOff.toExponential(2) + " r_g · v = " + (plState.vc * 100).toFixed(3) + "% c · T−" + plRemS.toFixed(0) + "s",
        cardX + 10,
        cardY + 105,
        {
          size: 10,
          weight: 500,
          color: C.ice,
          font: "IBM Plex Mono, monospace"
        }
      );
    }

    // 9. Top-right live telemetry readout & top-left frame note
    var activeXOff = plState ? plState.xOff : s.xOff;
    var rows = [
      ["Offset r/r_g − 1", activeXOff < 0.01 ? activeXOff.toExponential(2) + " r_g" : activeXOff.toFixed(2) + " r_g", plState ? C.ice : C.fg],
      ["Dilation dt/dτ", clk.undefined ? "outside time" : Math.round(dilNow).toLocaleString("en-US") + "×", C.amber],
      ["Slingshot Δt", "+" + costY.toFixed(2) + " / 51.00 y", C.amber],
      ["Earth clock", clk.undefined ? "— (outside time)" : fmtEarth(clk.t), C.ice]
    ];
    if (H >= 360) {
      rows.push([
        "Active craft",
        plState ? "Ranger 2 (plunge) + Endurance" : tau >= meta.tTars ? "Endurance + Lander 1 sep" : "Endurance stack",
        plState ? C.ice : C.fg
      ]);
    }
    readout(rows);

    note(
      "Logarithmic radial scale on (r/r_g − 1) from horizon r_+ (1.6×10⁻⁷) through periapsis (3.8×10⁻⁵) to 99.2 r_g (not to linear scale; disk render & plunge azimuth illustrative)."
    );
  };

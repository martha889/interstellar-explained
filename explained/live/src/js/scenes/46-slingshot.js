  // ---------- Scene: slingshot (46-slingshot.js) ----------
  // The slingshot around Gargantua (ix_07). Act 1: a 42-hour free fall (Kerr geodesic) from Mann's
  // distance down to Miller's depth, where a slingshot around a smaller black hole puts the Endurance
  // on the critical circular orbit (approx). Act 2: the skim, where one hour costs seven years on Earth;
  // TARS's craft and then Cooper's detach near the end. Act 3: the camera stays with Cooper as he falls
  // to the horizon (ix_07 cooper_plunge) while Brand slingshots out toward Edmunds' planet.
  //
  // Gargantua is drawn as a thin accretion disk seen nearly edge-on, lensed over the top and under the
  // bottom of the shadow, with Doppler beaming (the approaching side brighter), which the film's render
  // left out. Far away the scene uses the ray-traced image (ix_04); close in it uses this approximation,
  // built once per pixel. Depth follows the module's Kerr orbits; sizes on screen are not to scale.

  var s46_disk = null;
  var s46_LOGX0 = Math.log(98.2) / Math.LN10;          // parking orbit, x = r/r_g - 1
  var s46_LOGXP = Math.log(3.7636e-5) / Math.LN10;     // periapsis (Miller depth)

  function s46_emis(rho, cphi, rin, rout) {
    if (rho < rin || rho > rout) return 0;
    var edgeIn = Math.min(1, (rho - rin) / 0.18), edgeOut = Math.min(1, (rout - rho) / 1.3);
    var base = Math.pow(rin / rho, 2.2) * edgeIn * edgeOut;
    var streak = 0.72 + 0.28 * Math.sin(rho * 17 + 4 * Math.sin(rho * 3.1));
    var dop = 1 - 0.42 * cphi * Math.sqrt(rin / rho);   // cphi < 0: approaching side, brighter
    return base * streak * dop * dop * dop * 1.5;
  }

  // Two layers: back (far side of the disk and its lensed images) and front (near side of the disk).
  function s46_buildDisk() {
    if (s46_disk) return s46_disk;
    var Wd = 1280, Hd = 640, Rs = 112, cx = Wd / 2, cy = Hd / 2;
    var cosI = 0.12, rin = 1.35, rout = 5.4;
    function mk() { var c = document.createElement("canvas"); c.width = Wd; c.height = Hd; return c; }
    var back = mk(), front = mk();
    var bctx = back.getContext("2d"), fctx = front.getContext("2d");
    var bi = bctx.createImageData(Wd, Hd), fi = fctx.createImageData(Wd, Hd), bd = bi.data, fd = fi.data;
    function put(d, o, I) {
      if (I <= 0.003) return;
      var t = Math.min(1.6, I);
      d[o] = 255 * Math.min(1, 0.55 + t * 0.9);
      d[o + 1] = 255 * Math.min(1, 0.22 + t * 0.78);
      d[o + 2] = 255 * Math.min(1, 0.05 + t * 0.62);
      d[o + 3] = 255 * Math.min(1, I * 1.5);
    }
    for (var py = 0; py < Hd; py++) {
      var Y = (py - cy) / Rs;
      for (var px = 0; px < Wd; px++) {
        var X = (px - cx) / Rs, o = (py * Wd + px) * 4;
        var R = Math.sqrt(X * X + Y * Y);
        var rho = Math.sqrt(X * X + (Y / cosI) * (Y / cosI));
        var Id = s46_emis(rho, X / Math.max(rho, 1e-6), rin, rout);
        var Ib = 0;
        if (Y <= 0) Ib = Id;                                   // far half, direct image
        if (R > 1.0) {
          var ca = -Y / R;                                     // 1 at the top, -1 at the bottom
          var q = (R - 1.04) / (0.95 + 0.45 * Math.max(0, ca));
          if (q > 0 && q < 1 && ca > -0.08) Ib += s46_emis(rin + q * (rout - rin), X / R, rin, rout) * Math.pow(ca + 0.08, 0.35) * 0.95;
          var q2 = (R - 1.008) / 0.17;
          if (q2 > 0 && q2 < 1 && ca < 0) Ib += s46_emis(rin + q2 * (rout - rin) * 0.55, X / R, rin, rout) * Math.pow(-ca, 0.6) * 0.55;
        }
        put(bd, o, Ib);
        if (Y > 0) put(fd, o, Id);
      }
    }
    bctx.putImageData(bi, 0, 0);
    fctx.putImageData(fi, 0, 0);
    function bloom(src) {   // soft glow under the sharp layer
      var c = mk(), g = c.getContext("2d");
      g.filter = "blur(7px)"; g.globalAlpha = 0.9; g.drawImage(src, 0, 0);
      g.filter = "none"; g.globalAlpha = 1; g.globalCompositeOperation = "lighter"; g.drawImage(src, 0, 0);
      return c;
    }
    s46_disk = { back: bloom(back), front: bloom(front), Rs: Rs, W: Wd, H: Hd };
    return s46_disk;
  }

  // Gargantua at screen centre (gx, gy) with shadow radius rs (px), tilted by `tilt` radians.
  function s46_gargantua(gx, gy, rs, tilt, glow) {
    var dk = s46_buildDisk(), k = rs / dk.Rs, ga = glow == null ? 1 : glow;
    ctx.save();
    var halo = ctx.createRadialGradient(gx, gy, rs * 0.9, gx, gy, rs * 6);
    halo.addColorStop(0, "rgba(255,190,120,0.16)"); halo.addColorStop(1, "rgba(255,190,120,0)");
    ctx.fillStyle = halo; ctx.fillRect(0, 0, W, H);
    ctx.translate(gx, gy); ctx.rotate(tilt);
    ctx.globalCompositeOperation = "lighter";
    ctx.globalAlpha = ga;
    ctx.drawImage(dk.back, -dk.W / 2 * k, -dk.H / 2 * k, dk.W * k, dk.H * k);
    ctx.globalCompositeOperation = "source-over";
    ctx.globalAlpha = 1;
    ctx.fillStyle = "#000";
    ctx.beginPath(); ctx.arc(0, 0, rs, 0, Math.PI * 2); ctx.fill();
    ctx.globalCompositeOperation = "lighter";
    ctx.strokeStyle = "rgba(255,226,180,0.85)"; ctx.lineWidth = Math.max(1, rs * 0.012);
    ctx.beginPath(); ctx.arc(0, 0, rs * 1.012, 0, Math.PI * 2); ctx.stroke();
    ctx.globalAlpha = ga;
    ctx.drawImage(dk.front, -dk.W / 2 * k, -dk.H / 2 * k, dk.W * k, dk.H * k);
    ctx.restore();
  }

  // Dark scrims so text stays readable over the bright disk.
  function s46_scrims(k) {
    if (k <= 0) return;
    ctx.save();
    var g = ctx.createLinearGradient(0, 0, 0, 150);
    g.addColorStop(0, "rgba(9,12,19," + (0.82 * k).toFixed(3) + ")"); g.addColorStop(1, "rgba(9,12,19,0)");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, 150);
    var g2 = ctx.createLinearGradient(W - 200, 0, W, 0);
    g2.addColorStop(0, "rgba(9,12,19,0)"); g2.addColorStop(1, "rgba(9,12,19," + (0.7 * k).toFixed(3) + ")");
    ctx.fillStyle = g2; ctx.fillRect(W - 200, 0, 200, H);
    ctx.restore();
  }

  // Streaks rushing past: the Endurance is moving at a good fraction of light speed here.
  function s46_streaks(k, now) {
    if (k <= 0.05 || reduceMotion) return;
    ctx.save();
    ctx.strokeStyle = "rgba(255,236,210,1)";
    for (var i = 0; i < 46; i++) {
      var sp = 0.4 + ((i * 0.618) % 1) * 1.2, y = ((i * 97.3) % 1) * H * 0.62 + H * 0.04;
      var x = W - ((now * 0.9 * sp * k + i * 173) % (W + 300)), len = 40 + 140 * sp * k;
      ctx.globalAlpha = 0.1 + 0.22 * k * ((i % 5) / 5); ctx.lineWidth = 0.8 + (i % 3) * 0.4;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + len, y + len * 0.03); ctx.stroke();
    }
    ctx.restore();
  }

  function s46_depthGauge(logx, approxLabel) {
    var x = W - 30, y0 = 150, y1 = H - 150;
    if (y1 - y0 < 120) return;
    var lo = -7, hi = 2.1;
    var Y = function (lx) { return y0 + (hi - lx) / (hi - lo) * (y1 - y0); };
    ctx.save();
    ctx.strokeStyle = C.line; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(x, y0); ctx.lineTo(x, y1); ctx.stroke();
    var g = ctx.createLinearGradient(0, y0, 0, y1);
    g.addColorStop(0, "rgba(108,195,255,0.7)"); g.addColorStop(0.7, "rgba(242,177,60,0.8)"); g.addColorStop(1, "rgba(255,90,79,0.9)");
    ctx.strokeStyle = g; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(x, y0); ctx.lineTo(x, y1); ctx.stroke();
    ctx.restore();
    [[Math.log(98.18) / Math.LN10, "PARKING ORBIT 99 r_g", C.ice], [Math.log(39) / Math.LN10, "MANN'S ORBIT (APPROX)", C.muted],
     [s46_LOGXP, "MILLER DEPTH · 1 h = 7 y", C.amber], [Math.log(1.612e-7) / Math.LN10, "HORIZON r₊", C.alarm]].forEach(function (mk) {
      var yy = Y(mk[0]);
      ctx.fillStyle = mk[2]; ctx.fillRect(x - 5, yy - 0.5, 10, 1.5);
      text(mk[1], x - 9, yy + 3.5, { size: 9.5, weight: 600, color: mk[2], align: "right", font: "Barlow Condensed, sans-serif" });
    });
    var cy = Y(Math.max(lo, Math.min(hi, logx)));
    FX.glowDot(x, cy, 4, approxLabel === "cooper" ? C.alarm : C.amber);
    text("DEPTH  log(r/r_g − 1)", x + 6, y0 - 10, { size: 9.5, weight: 600, color: C.muted, align: "right", font: "Barlow Condensed, sans-serif" });
  }

  function s46_fmtKm(xRg) {
    var km = xRg * 1.4767e8;
    return km >= 1e6 ? (km / 1e6).toFixed(1) + " million km" : km >= 10 ? Math.round(km).toLocaleString("en-US") + " km" : km.toFixed(2) + " km";
  }

  function s46_costPanel(tauNow, t0Earth, dil, accent, cooperFall) {
    var cl = sampleClock(tauNow);
    var pw = Math.min(270, W * 0.42), x0 = 14, y0 = H - 140;
    skyInset(x0, y0, pw, 126, "Cost in Earth time");
    var dy = cl.t != null ? (cl.t - t0Earth) / YEAR_S : null;
    var big = dy != null ? "+" + dy.toFixed(2) : "→ ∞";
    text(big, x0 + 10, y0 + 54, { size: 30, weight: 600, color: accent, font: "IBM Plex Mono, monospace" });
    ctx.font = "600 30px IBM Plex Mono, monospace";
    var bw = ctx.measureText(big).width;
    text("years on Earth", x0 + 18 + bw, y0 + 40, { size: 10.5, color: C.muted });
    text("since the dive began", x0 + 18 + bw, y0 + 53, { size: 10.5, color: C.muted });
    s45_bar(x0 + 10, y0 + 76, pw - 20, cooperFall ? "BRAND'S FULL PASS ENDS AT +51 YEARS" : "THE ENDURANCE'S FULL PASS COSTS 51 YEARS", dy == null ? 51 : dy, 51, dy == null ? "beyond 51 y" : dy.toFixed(1) + " / 51 y", accent);
    var murph = cl.t != null ? 10 + cl.t / YEAR_S : null;
    if (cooperFall && murph == null) {
      text("SEEN FROM FAR AWAY, COOPER NEVER QUITE CROSSES", x0 + 10, y0 + 102, { size: 10, weight: 600, color: C.alarm, font: "Barlow Condensed, sans-serif" });
    } else {
      text("MURPH ON EARTH", x0 + 10, y0 + 102, { size: 10, weight: 600, color: C.muted, font: "Barlow Condensed, sans-serif" });
      text(murph != null ? murph.toFixed(1) + " y old" : "—", x0 + pw - 10, y0 + 102, { size: 12, color: C.ice, align: "right", font: "IBM Plex Mono, monospace" });
    }
    var perMin = dil ? dil * 60 / 86400 : 0;
    text("1 MIN HERE =", x0 + 10, y0 + 118, { size: 10, weight: 600, color: C.muted, font: "Barlow Condensed, sans-serif" });
    text(perMin >= 365.25 ? Math.round(perMin / 365.25).toLocaleString("en-US") + " years on Earth" : perMin >= 1 ? perMin.toFixed(1) + " days on Earth" : (dil ? (dil * 60).toFixed(0) + " s on Earth" : "no limit"), x0 + pw - 10, y0 + 118, { size: 12, color: accent, align: "right", font: "IBM Plex Mono, monospace" });
  }

  // The smaller black hole used for the slingshots: a black disc with a thin photon ring and halo.
  function s46_imbh(x, y, r) {
    ctx.save();
    var g = ctx.createRadialGradient(x, y, r, x, y, r * 4);
    g.addColorStop(0, "rgba(200,220,255,0.22)"); g.addColorStop(1, "rgba(200,220,255,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r * 4, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#000"; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "rgba(235,242,255,0.85)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.arc(x, y, r * 1.08, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  }

  SCENES.slingshot = function (tau, dt) {
    var tr = T.slingshot, pl = tr.cooper_plunge, mb = tr.mass_drop_boost || {};
    var tS = EV["slingshot-start"].tau, tP = EV.periapsis.tau, tT = EV["tars-detach"].tau, tC = EV["cooper-detach"].tau, tH = EV.horizon.tau;
    var m = Math.min(W, H), now = performance.now();
    var t0Earth = sampleClock(tS).t || 0;
    var tB = EV["brand-climb"] ? EV["brand-climb"].tau : tC + 180;
    var act = tau < tP ? 1 : tau < tC ? 2 : 3;

    // depth of the Endurance (acts 1-2) or of Cooper (act 3)
    var xNow, logx;
    if (act < 3) {
      xNow = sampleTrack(tr.tau, [["x", tr.x_offset_rg]], Math.min(tau, tC)).x;
    } else {
      xNow = sampleTrack(pl.tau, [["x", pl.x_offset_rg]], tau).x;
    }
    logx = Math.log(Math.max(1e-8, xNow)) / Math.LN10;
    var u = Math.max(0, Math.min(1, (s46_LOGX0 - logx) / (s46_LOGX0 - s46_LOGXP)));
    var f3 = act === 3 ? Math.max(0, Math.min(1, (tau - tC) / Math.max(1, tH - tC))) : 0;

    // Gargantua's size and place on screen
    var rs = m * 0.07 * Math.exp(u * Math.log(26));
    var topEdge = H * 0.66;
    var e = u * u;
    var gx = W * 0.5 + (1 - u) * W * 0.05, gy = (1 - e) * H * 0.5 + e * (topEdge + rs * 0.98);
    if (act === 3) {
      var fe = Math.pow(f3, 1.4);
      rs = m * 1.82 * (1 + 2.5 * fe);
      topEdge = H * 0.66 - fe * H * 0.82;
      gy = topEdge + rs;
      gx = W * 0.5;
    }
    var tilt = -0.1 * (1 - u) - 0.04;

    drawStars();
    // far away: the ray-traced image (ix_04); close in, where the hole fills the sky, the approximate near view
    var rtA = act === 3 ? 0 : 1 - Math.max(0, Math.min(1, (u - 0.3) / 0.3));
    var tiltNow = tilt + (reduceMotion ? 0 : 0.025 * Math.sin(now / 5200));
    var rtOK = rtA > 0 && skyGargantuaRT(gx, gy, rs, tiltNow, rtA);
    if (!rtOK || rtA < 1) s46_gargantua(gx, gy, rs, tiltNow, (1 - 0.5 * u * u) * (rtOK ? 1 - rtA : 1));
    s46_streaks(act === 3 ? 0.3 : u * u, now);

    // ----- the Endurance, with its docked craft firing -----
    var ef = act === 3 ? 0.25 * f3 + 0.75 * Math.max(0, Math.min(1, (tau - tB) / Math.max(1, tH - tB))) : 0;
    var ex = W * 0.5 - ef * W * 0.3 + (reduceMotion ? 0 : Math.sin(now / 900) * 2);
    var ey = H * 0.38 - ef * H * 0.5 + (reduceMotion ? 0 : Math.cos(now / 1100) * 2);
    var eF = m * 0.42 * (1 - 0.85 * ef);
    var camE = { cx: ex, cy: ey, F: eF, D: 3.4, pitch: 1.18, yaw: 0.55, roll: -0.12 };
    var hub = s45_P(camE, 0, 0, 0.3, 0);
    var burnE = tau < tP - 600 || tau >= tC;
    if (burnE) FX.exhaust(hub.x - eF * 0.05, hub.y, 0, act === 3 ? 1 : 0.7, { color: C.amber, scale: act === 3 ? 1.6 * (1 - ef * 0.7) : 1.1 });
    s45_endurance(camE, 0.4, { broken: true, heat: Math.max(0, u - 0.7) });
    var craftS = Math.max(0.35, eF / (m * 0.42));
    if (tau < tT) {
      FX.craft("lander", hub.x + 6 * craftS, hub.y - 12 * craftS, 0, 0.75 * craftS, { engine: tau < tP - 600, throttle: 0.9 });
    }
    if (tau < tC) {
      FX.craft("ranger", hub.x + 6 * craftS, hub.y + 12 * craftS, 0, 0.75 * craftS, { engine: tau < tP - 600, throttle: 0.9 });
    }
    if (act < 3) marker(ex - m * 0.17, ey - m * 0.07, C.amber, tau < tT ? "Endurance + Lander (TARS) + Ranger (Cooper)" : tau < tC ? "Endurance + Ranger (Cooper)" : "Endurance (Brand)", { dx: -10, dy: -8, align: "right" });
    else if (ef < 0.6) marker(ex - 10, ey + 14, C.amber, tau < tB ? "Brand, still on the critical orbit" : "Brand, slingshot out (+0.32 c)", { dx: -10, dy: 6, align: "right" });

    // ----- TARS's craft falling away -----
    if (tau >= tT) {
      var ft = Math.min(1, (tau - tT) / Math.max(1, tC - tT + (tH - tC) * 0.6));
      var lx = hub.x - ft * W * 0.12, ly = hub.y + ft * (topEdge - hub.y + 20);
      if (act === 3) { lx += 0; ly = Math.min(ly, topEdge + 10); }
      if (ly < topEdge + 8 && ft < 1) {
        ctx.save(); ctx.globalAlpha = 1 - ft * 0.6;
        FX.craft("lander", lx, ly, Math.PI * 0.62, 0.65, false);
        ctx.restore();
        marker(lx, ly, C.amber, "TARS", { dx: -12, dy: -10, align: "right" });
      }
    }
    if (skyCrossed("s46tars", tau, tT)) { FX.shake(6); FX.flash("#ffe0b0", 0.14); FX.ping(hub.x, hub.y, C.amber); }
    if (skyCrossed("s46coop", tau, tC)) { FX.shake(8); FX.flash("#ffe0b0", 0.18); FX.ping(hub.x, hub.y, C.ice); }
    if (tau > tP - 3 * 3600 && tau < tP + 900) {        // the slingshot onto the critical orbit
      var qf = (tP - tau) / (3 * 3600);
      var ix = W * 0.5 + qf * W * 0.55, iy = H * 0.2 + Math.abs(qf) * H * 0.08;
      ctx.save(); ctx.globalAlpha = qf < 0 ? Math.max(0, 1 + qf * 12) : 1;
      s46_imbh(ix, iy, Math.max(5, m * 0.02));
      ctx.restore();
      if (qf > 0.05 && ix < W - 230) label("SMALLER BLACK HOLE (10⁴ SUNS, APPROX)", ix + m * 0.04, iy - 6, C.ice);
    }
    if (skyCrossed("s46peri", tau, tP)) { FX.ping(W * 0.5, H * 0.38, C.ice); FX.flash("#dceaff", 0.18); FX.shake(5); }
    if (skyCrossed("s46brand", tau, tB)) { FX.ping(W * 0.5 - W * 0.3 * Math.max(0, Math.min(1, (tau - tC) / Math.max(1, tH - tC))), H * 0.2, C.amber); }

    // ----- Cooper -----
    if (act === 3) {
      var cx = W * 0.47, cy = H * 0.5;
      var shakeA = f3 > 0.55 ? (f3 - 0.55) * 14 : 0;
      var jx = reduceMotion ? 0 : (Math.random() - 0.5) * shakeA, jy = reduceMotion ? 0 : (Math.random() - 0.5) * shakeA;
      if (f3 < 0.78) {
        FX.craft("ranger", cx + jx, cy + jy, Math.PI / 2 + 0.25 * Math.sin(now / 700), 1.1, false);
        marker(cx + jx, cy + jy, C.ice, "Cooper", { dx: 16, dy: -12 });
      } else {   // the craft breaks up; Cooper ejects
        var b = (f3 - 0.78) / 0.22;
        for (var i = 0; i < 9; i++) {
          var a = i * 0.7 + 0.3, d = b * m * (0.05 + 0.03 * (i % 3));
          ctx.save(); ctx.translate(cx + Math.cos(a) * d, cy + Math.sin(a) * d); ctx.rotate(a + b * 3);
          ctx.fillStyle = i % 2 ? "#c8d6e8" : "#8a98ad"; ctx.fillRect(-5, -2.5, 10, 5);
          ctx.restore();
        }
        FX.glowDot(cx - b * m * 0.04, cy - b * m * 0.06, 3.2, "#ffffff");
        marker(cx - b * m * 0.04, cy - b * m * 0.06, C.ice, "Cooper, ejected", { dx: 14, dy: -12 });
      }
      if (state.playing && !reduceMotion && f3 > 0.55) FX.shake(0.8 + (f3 - 0.55) * 6);
      if (f3 > 0.94) {   // whiteout at the horizon
        ctx.save(); ctx.fillStyle = "rgba(255,248,235," + ((f3 - 0.94) / 0.06 * 0.85).toFixed(3) + ")"; ctx.fillRect(0, 0, W, H); ctx.restore();
      }
    }

    // ----- overlays -----
    s46_scrims(Math.min(1, u * 1.4));
    var cl = sampleClock(tau);
    var dil = cl.dil || 1;
    if (act === 1) s45_banner(tP - tau < 3 * 3600 ? "SLINGSHOT AROUND A SMALLER BLACK HOLE: SHEDDING 0.30 c" : u < 0.6 ? "FREE FALL TOWARD GARGANTUA" : "DEEP IN THE WELL: EARTH'S CLOCK IS RACING", tP - tau < 3 * 3600 ? C.ice : u < 0.6 ? C.ice : C.amber, false);
    else if (act === 2) s45_banner(tau < tT ? "ON THE CRITICAL ORBIT · 1 HOUR HERE = 7 YEARS ON EARTH" : "TARS DETACHES · COOPER NEXT", C.amber, tau >= tT);
    else s45_banner(f3 < 0.78 ? "COOPER FALLS TOWARD THE HORIZON · BRAND GOES ON" : "THE RANGER BREAKS UP · COOPER EJECTS", C.alarm, f3 >= 0.78);
    if (act === 3) s45_redPulse(0.35 + f3 * 0.65);

    s46_costPanel(tau, t0Earth, cl.undefined ? null : dil, act === 3 ? C.alarm : C.amber, act === 3);
    s46_depthGauge(logx, act === 3 ? "cooper" : "endurance");

    var sinceS = tau - tS;
    var rows = [
      [act === 3 ? "Cooper above horizon" : "Height above horizon", s46_fmtKm(Math.max(0, xNow - 1.612e-7)), act === 3 ? C.alarm : C.fg],
      ["Clock rate dt/dτ", cl.undefined ? "→ ∞" : dil >= 100 ? Math.round(dil).toLocaleString("en-US") + "×" : dil.toFixed(3) + "×", C.amber],
      [act === 3 ? "Cooper's time left" : "Real time in the dive", act === 3 ? Math.max(0, tH - tau).toFixed(0) + " s of " + pl.horizon_tau_s.toFixed(0) + " s" : Math.floor(sinceS / 3600) + " h " + pad(Math.floor(sinceS / 60) % 60, 2) + " min"]
    ];
    var oc = tr.orbit_changes || {};
    if (act === 1 && oc.dv_match_c) rows.push(["Slingshot at the bottom", "−" + oc.dv_match_c.toFixed(2) + " c (approx)", C.ice]);
    if (tau >= tT) rows.push(["Δv from shedding mass", "+" + Math.round(tau >= tC ? mb.dv_stage1_tars_m_s + mb.dv_stage2_cooper_m_s : mb.dv_stage1_tars_m_s) + " m/s (approx)", C.ice]);
    readout(rows);
    note(act === 3
      ? "Cooper's fall: " + pl.horizon_tau_s.toFixed(0) + " s by his own clock (Kerr geodesic, ix_07). Seen from far away his clock slows without limit at the horizon, so Earth time runs to infinity. Not to scale."
      : "Kerr free fall to Miller's depth, a slingshot onto the critical orbit, a skim solved so the pass costs 51 years (ix_07). Far view ray-traced (ix_04); near view approximate. Not to scale.");
  };

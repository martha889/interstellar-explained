  // ---------- Scene: solar (41-solar.js) ----------
  // Earth to Saturn in two years: the Lambert transfer from ix_02, to scale in AU, with the
  // minimum-energy Hohmann ellipse ghosted behind it for comparison (6.1 years). The last three
  // days zoom in on Saturn and the wormhole (both enlarged, not to scale).

  var s41_meta = null;

  function s41_prep(tr) {
    if (s41_meta) return s41_meta;
    var aE = 1.0, aS = 9.5826, a = (aE + aS) / 2, e = (aS - aE) / (aS + aE);
    var hx = [], hy = [];
    for (var k = 0; k <= 120; k++) {
      var th = Math.PI * k / 120, r = a * (1 - e * e) / (1 + e * Math.cos(th));
      hx.push(r * Math.cos(th)); hy.push(r * Math.sin(th));
    }
    var marsI = -1;
    for (var i = 0; i < tr.r_au.length; i++) if (tr.r_au[i] >= 1.5237) { marsI = i; break; }
    s41_meta = { hx: hx, hy: hy, marsTau: marsI >= 0 ? tr.tau[marsI] : null, marsI: marsI };
    return s41_meta;
  }

  function s41_orbit(M, rAu, color, alpha, name) {
    ctx.save();
    ctx.strokeStyle = color; ctx.globalAlpha = alpha; ctx.lineWidth = 1;
    ctx.setLineDash([2, 5]);
    ctx.beginPath(); ctx.arc(M.X(0), M.Y(0), rAu * M.s, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
    if (name && rAu * M.s > 40) {
      var a = -Math.PI * 0.62, lx = M.X(rAu * Math.cos(a)), ly = M.Y(rAu * Math.sin(a));
      if (lx > 20 && lx < W - 120 && ly > 70 && ly < H - 30) text(name, lx + 4, ly, { size: 10, color: C.faint });
    }
  }

  function s41_sun(x, y, r) {
    ctx.save();
    var g = ctx.createRadialGradient(x, y, 0, x, y, r * 5);
    g.addColorStop(0, "rgba(255,246,220,1)");
    g.addColorStop(0.18, "rgba(255,214,140,0.9)");
    g.addColorStop(0.4, "rgba(242,177,60,0.25)");
    g.addColorStop(1, "rgba(242,177,60,0)");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(x, y, r * 5, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  SCENES.solar = function (tau, dt) {
    var tr = T.solar;
    var meta = s41_prep(tr);
    var n = tr.tau.length, tauArr = tr.tau[n - 1];
    var tWorm = EV["wormhole-enter"] ? EV["wormhole-enter"].tau : tauArr + 3 * DAY_S;
    var s = sampleTrack(tr.tau, [["x", tr.x_au], ["y", tr.y_au], ["ex", tr.earth_x_au], ["ey", tr.earth_y_au],
      ["mx", tr.mars_x_au], ["my", tr.mars_y_au], ["sx", tr.saturn_x_au], ["sy", tr.saturn_y_au], ["v", tr.speed_kms]], tau);
    var rNow = Math.hypot(s.x, s.y);
    var arrived = tau >= tauArr;
    var u = arrived ? Math.max(0, Math.min(1, (tau - tauArr) / Math.max(1, tWorm - tauArr))) : 0;
    var ue = u * u * (3 - 2 * u);

    // camera: widen with the craft's distance, then close in on Saturn after arrival
    var span0 = Math.max(3.4, Math.min(23.5, rNow * 2.25 + 1.4));
    var cx0 = s.x * 0.42, cy0 = s.y * 0.42;
    var tgt = arrived
      ? { cx: cx0 + (s.sx - cx0) * ue, cy: cy0 + (s.sy - cy0) * ue, span: span0 * Math.pow(0.6 / span0, ue) }
      : { cx: cx0, cy: cy0, span: span0 };
    var v = smooth(tgt, "solar", dt);
    var M = mapXf(v);

    drawStars();
    var zoomed = v.span < 3;

    // orbits
    s41_orbit(M, 1.0, C.earth, 0.45, "Earth orbit");
    s41_orbit(M, 1.5237, "#e06b50", 0.4, "Mars orbit");
    s41_orbit(M, 5.2026, C.muted, 0.22, "Jupiter orbit");
    s41_orbit(M, 9.5826, C.saturn, 0.45, "Saturn orbit");

    // Hohmann ghost and the real transfer
    polyline(meta.hx, meta.hy, M.X, M.Y, 0, meta.hx.length - 1, C.muted, 1.1, [5, 6], 0.45);
    if (!zoomed && v.span > 12) {
      var hi = 70, hlx = M.X(meta.hx[hi]), hly = M.Y(meta.hy[hi]);
      text("Hohmann ellipse: " + (tr.hohmann_tof_y || 6.09).toFixed(1) + " y", hlx - 8, hly - 8, { size: 11, color: C.muted, align: "right" });
    }
    polyline(tr.x_au, tr.y_au, M.X, M.Y, 0, n - 1, C.amber, 1, [3, 5], 0.3);
    FX.trail(tr.x_au, tr.y_au, M.X, M.Y, 0, s.i, s.f, C.amber, { width: 2.4, tail: 70 });

    // bodies
    s41_sun(M.X(0), M.Y(0), Math.max(3, Math.min(7, 0.00465 * M.s * 30)));
    FX.glowDot(M.X(0), M.Y(0), 4, "#fff1cf");
    if (!zoomed) {
      body(M.X(s.ex), M.Y(s.ey), 4.5, C.earth, "");
      label("EARTH", M.X(s.ex) + 8, M.Y(s.ey) + 14, C.earth);
      FX.glowDot(M.X(s.mx), M.Y(s.my), 3, "#e06b50");
      label("MARS", M.X(s.mx) + 7, M.Y(s.my) + 13, "#e06b50");
    }
    var satR = zoomed ? Math.max(9, Math.min(60, 26 + 30 * ue)) : 6;
    skySaturn(M.X(s.sx), M.Y(s.sy), satR, { tilt: 0.3 });
    if (!zoomed) label("SATURN", M.X(s.sx) - 14, M.Y(s.sy) + 20, C.saturn, "right");

    // Mars-orbit crossing
    if (meta.marsTau && skyCrossed("s41mars", tau, meta.marsTau)) FX.ping(M.X(tr.x_au[meta.marsI]), M.Y(tr.y_au[meta.marsI]), "#e06b50");

    // the craft (and, near Saturn, the wormhole beside it)
    var px = M.X(s.x), py = M.Y(s.y);
    if (zoomed) {
      var wx = M.X(s.sx) + satR * 3.4, wy = M.Y(s.sy) - satR * 1.2;
      skyWormhole(wx, wy, Math.max(6, satR * 0.32), true, performance.now() * 0.00005);
      label("WORMHOLE (ENLARGED)", wx + satR * 0.45, wy - satR * 0.42, C.amber);
      px = px + (wx - satR * 1.6 - px) * ue; py = py + (wy + satR * 0.5 - py) * ue;
    }
    var j = Math.min(s.i + 1, n - 1);
    var ang = Math.atan2(M.Y(tr.y_au[j]) - M.Y(tr.y_au[s.i]), M.X(tr.x_au[j]) - M.X(tr.x_au[s.i]));
    FX.craft("endurance", px, py, ang, 0.85);
    marker(px, py, C.amber, "Endurance", { dx: 12, dy: -12 });

    var days = Math.max(0, tau - (EV["depart-earth"] ? EV["depart-earth"].tau : 0)) / DAY_S;
    readout([
      ["Sun distance", rNow.toFixed(2) + " AU"],
      ["Speed (vs Sun)", s.v.toFixed(1) + " km/s"],
      ["Days out", Math.floor(days) + " d"],
      ["Trip time", "2.0 y vs Hohmann " + (tr.hohmann_tof_y || 6.09).toFixed(1) + " y", C.amber],
      ["Crew", days > 715 ? "waking at Saturn" : "hypersleep", C.ice]
    ]);
    note(zoomed
      ? "Saturn and the wormhole, both drawn enlarged (not to scale). The wormhole sits near Saturn's orbit."
      : "To scale in AU: circular, coplanar planet orbits. The Endurance flies a fast Lambert transfer (ix_02) that needs v∞ = " +
        (tr.v_inf_depart_kms || 14.4).toFixed(1) + " km/s; the dashed ellipse is the cheapest (Hohmann) route.");
    if (!zoomed) scaleBar(1 / M.s, "AU");
  };

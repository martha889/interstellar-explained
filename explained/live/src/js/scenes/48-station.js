  // ---------- Scene: station (48-station.js) ----------
  // Cooper Station at Saturn: an O'Neill cylinder spun for 1 g at its rim (ix_09). Shown end-on as a
  // cutaway: the inner landscape lines the rim and "down" points outward, so "up" points at the axis.
  // The spin is drawn at its true rate in wall-clock time (one turn per ~80 s). Station size is approx.

  var s48_spin = 0;

  function s48_station(cx, cy, R, ang) {
    ctx.save();
    // hull
    var g = ctx.createRadialGradient(cx, cy, R * 0.2, cx, cy, R * 1.06);
    g.addColorStop(0, "rgba(108,195,255,0.06)"); g.addColorStop(0.85, "rgba(108,195,255,0.10)"); g.addColorStop(1, "rgba(108,195,255,0)");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, R * 1.06, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "rgba(200,214,232,0.75)"; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();
    // inner landscape: fields, houses, trees on the rim, all rotating together
    ctx.translate(cx, cy); ctx.rotate(ang);
    ctx.fillStyle = "rgba(96, 140, 74, 0.55)";
    ctx.beginPath(); ctx.arc(0, 0, R - 1.5, 0, Math.PI * 2); ctx.arc(0, 0, R * 0.93, 0, Math.PI * 2, true); ctx.fill();
    for (var k = 0; k < 48; k++) {
      var a = k * Math.PI * 2 / 48;
      ctx.save();
      ctx.rotate(a);
      ctx.translate(R * 0.93, 0);
      if (k % 3 === 0) { // a house, roof pointing at the axis
        ctx.fillStyle = "#d9c7a1"; ctx.fillRect(-R * 0.045, -R * 0.022, R * 0.045, R * 0.044);
        ctx.fillStyle = "#a85b45";
        ctx.beginPath(); ctx.moveTo(-R * 0.045, -R * 0.03); ctx.lineTo(-R * 0.075, 0); ctx.lineTo(-R * 0.045, R * 0.03); ctx.fill();
      } else if (k % 3 === 1) { // a tree
        ctx.fillStyle = "#4f7d45";
        ctx.beginPath(); ctx.arc(-R * 0.04, 0, R * 0.022, 0, Math.PI * 2); ctx.fill();
      }
      ctx.restore();
    }
    // spokes and hub
    ctx.strokeStyle = "rgba(200,214,232,0.18)"; ctx.lineWidth = 1;
    for (k = 0; k < 6; k++) {
      ctx.save(); ctx.rotate(k * Math.PI / 3);
      ctx.beginPath(); ctx.moveTo(R * 0.12, 0); ctx.lineTo(R * 0.9, 0); ctx.stroke();
      ctx.restore();
    }
    ctx.fillStyle = "#c8d6e8";
    ctx.beginPath(); ctx.arc(0, 0, R * 0.08, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
    // "up" arrows (fixed on screen): felt gravity points outward, so up points to the axis
    ctx.save();
    ctx.strokeStyle = C.el; ctx.fillStyle = C.el; ctx.lineWidth = 1.5; ctx.globalAlpha = 0.85;
    [-Math.PI / 2, Math.PI / 6, Math.PI * 5 / 6].forEach(function (a) {
      var x0 = cx + Math.cos(a) * R * 0.86, y0 = cy + Math.sin(a) * R * 0.86;
      var x1 = cx + Math.cos(a) * R * 0.62, y1 = cy + Math.sin(a) * R * 0.62;
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
      var h = Math.atan2(y1 - y0, x1 - x0);
      ctx.beginPath(); ctx.moveTo(x1, y1);
      ctx.lineTo(x1 - 7 * Math.cos(h - 0.45), y1 - 7 * Math.sin(h - 0.45));
      ctx.lineTo(x1 - 7 * Math.cos(h + 0.45), y1 - 7 * Math.sin(h + 0.45));
      ctx.fill();
    });
    ctx.restore();
    var la = -Math.PI / 2, lx = cx + Math.cos(la) * R * 0.6, ly = cy + Math.sin(la) * R * 0.6;
    label("UP", lx + 6, ly + 4, C.el);
  }

  SCENES.station = function (tau, dt) {
    var tr = T.station, spin = tr.oneill_spin || {};
    var tRes = EV.rescue.tau, tWake = EV.wake.tau, tMurph = EV.murph.tau, tDep = EV["depart-edmunds"].tau;
    var period = spin.period_s || 80.26;
    if (!reduceMotion) s48_spin += (2 * Math.PI / period) * dt;   // true rate, wall-clock

    drawStars();
    var m = Math.min(W, H);
    skySaturn(W * 0.11, H * 0.86, m * 0.13, { tilt: 0.26, rot: -0.25 });
    label("SATURN", W * 0.11, H * 0.86 - m * 0.13 - 30, C.saturn, "center");
    var wx = W * 0.85, wy = H * 0.24, wr = m * 0.055;
    skyWormhole(wx, wy, wr, true, performance.now() * 0.00004);
    label("WORMHOLE", wx, wy + wr + 16, C.amber, "center");

    var cx = W * 0.55, cy = H * 0.5, R = m * 0.27;
    s48_station(cx, cy, R, s48_spin);
    label("COOPER STATION (CUTAWAY, END-ON)", cx, cy + R + 22, C.ice, "center");

    // rescue: Cooper drifting near the wormhole, a patrol craft brings him in
    if (tau < tWake) {
      var f = Math.max(0, Math.min(1, (tau - tRes) / Math.max(1, tWake - tRes)));
      var dx = wx - wr * 2.4, dy = wy + wr * 1.8;
      var px = dx + (cx + R * 0.9 - dx) * f, py = dy + (cy - R * 0.5 - dy) * f;
      FX.craft("ranger", px, py, Math.atan2(cy - dy, cx - dx), 0.7, { engine: f > 0.02 && f < 0.98, throttle: 0.5 });
      marker(px, py, C.amber, f < 0.05 ? "Cooper, drifting" : "Patrol craft with Cooper", { dx: -12, dy: -12, align: "right" });
      if (skyCrossed("s48res", tau, tRes)) FX.ping(dx, dy, C.amber);
    }
    // departure: Cooper and TARS take a ranger toward the wormhole
    if (tau >= tDep) {
      var g = Math.max(0, Math.min(1, (tau - tDep) / 3600));
      var sx = cx + R * 0.9, sy = cy - R * 0.4;
      var qx = sx + (wx - sx) * g, qy = sy + (wy - sy) * g;
      FX.craft("ranger", qx, qy, Math.atan2(wy - sy, wx - sx), 0.7, { engine: true, throttle: 0.8 });
      marker(qx, qy, C.amber, "Cooper + TARS → Edmunds' planet", { dx: -12, dy: 18, align: "right" });
      if (skyCrossed("s48dep", tau, tDep)) FX.ping(sx, sy, C.amber);
    }
    if (skyCrossed("s48wake", tau, tWake)) FX.ping(cx, cy - R * 0.93, C.el);

    var meta = D.meta;
    var stage = tau < tWake ? "rescue" : tau < tMurph ? "Cooper wakes" : tau < tDep ? "reunion with Murph" : "leaving for Edmunds' planet";
    readout([
      ["Radius", (tr.radius_m || 1600).toLocaleString("en-US") + " m (approx)"],
      ["Spin for 1 g", (spin.rpm || 0.748).toFixed(3) + " RPM (" + period.toFixed(0) + " s/turn)"],
      ["Rim speed", (spin.rim_speed_m_s || 125.3).toFixed(0) + " m/s"],
      ["Cooper's age", "124 by calendar, " + (meta.cooper_bio_age_at_wake_y || 48.6).toFixed(1) + " lived", C.amber],
      ["Murph's age", (meta.murph_age_at_wake_y || 87.6).toFixed(1) + " y", C.ice],
      ["Now", stage]
    ]);
    note("O'Neill cylinder spun so the rim feels 1 g: ω = √(g/R) (ix_09). Spin drawn at its true rate; size approx. Saturn and the wormhole not to scale.");
  };

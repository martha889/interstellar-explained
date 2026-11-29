  // ---------- Scene: launch (40-launch.js) ----------
  SCENES.launch = function (tau, dt) {
    var tr = (T && T.launch) || {};
    drawStars();
    var v = smooth({ cx: 0, cy: 0, span: 18000 }, "launch", dt);
    var M = mapXf(v);
    var rE = tr.r_earth_km || 6371;
    body(M.X(0), M.Y(0), rE * M.s, C.earth, "Earth");

    // Endurance parking orbit ring (~400 km LEO)
    var rLeo = rE + 400;
    ctx.save();
    ctx.strokeStyle = C.amber;
    ctx.globalAlpha = 0.35;
    ctx.lineWidth = 1.2;
    ctx.setLineDash([4, 5]);
    ctx.beginPath();
    ctx.arc(M.X(0), M.Y(0), rLeo * M.s, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    var px, py, ang, altKm, spd;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      polyline(tr.x, tr.y, M.X, M.Y, 0, tr.x.length - 1, C.ice, 1, [4, 5], 0.3);
      FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.ice, { width: 2.2, tail: 40 });
      px = M.X(s.x);
      py = M.Y(s.y);
      var j = Math.min(s.i + 1, tr.x.length - 1);
      ang = Math.atan2(M.Y(tr.y[j]) - M.Y(tr.y[s.i]), M.X(tr.x[j]) - M.X(tr.x[s.i]));
      altKm = Math.max(0, Math.hypot(s.x, s.y) - rE);
      spd = tau < 540 ? (tau / 540) * 7.67 : 7.67;
    } else {
      var u = Math.min(1, Math.max(0, tau / 10800));
      var r = rE + Math.min(400, (tau / 540) * 400);
      var th = -Math.PI * 0.4 + u * Math.PI * 1.4;
      px = M.X(r * Math.cos(th));
      py = M.Y(r * Math.sin(th));
      ang = -(th + Math.PI * 0.5);
      altKm = r - rE;
      spd = Math.min(7.67, (tau / 540) * 7.67);
    }

    var eAng = -Math.PI * 0.4 + Math.min(1, tau / 10800) * Math.PI * 1.4;
    var ex = M.X(rLeo * Math.cos(eAng)), ey = M.Y(rLeo * Math.sin(eAng));
    FX.craft("endurance", ex, ey, 0, 1.0);
    if (tau < 10800) {
      FX.craft(tau < 540 ? "rocket" : "ranger", px, py, ang, 1.0, { engine: tau < 540, throttle: 0.9 });
      marker(px, py, C.ice, "Ranger 1", { dx: 12, dy: -12 });
    } else {
      marker(ex, ey, C.amber, "Endurance + Ranger", { dx: 12, dy: -12 });
    }

    readout([
      ["Altitude", altKm.toFixed(1) + " km"],
      ["Orbital speed", spd.toFixed(2) + " km/s"],
      ["Proper time τ", fmtTau(tau), C.amber]
    ]);
    note(tr.note || "Ranger 1 launches atop a multi-stage booster into a 400 km low Earth parking orbit and docks with the Endurance ring.");
  };

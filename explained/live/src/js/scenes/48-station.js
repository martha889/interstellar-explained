  // ---------- Scene: station (48-station.js) ----------
  SCENES.station = function (tau, dt) {
    var tr = (T && T.station) || {};
    drawStars();
    var v = smooth({ cx: 0, cy: 0, span: 36 }, "station", dt);
    var M = mapXf(v);

    body(M.X(-6.5), M.Y(2.5), 26, C.saturn, "Saturn");

    // Cooper Station O'Neill cylinder orbit ring
    ctx.save();
    ctx.strokeStyle = C.ice;
    ctx.globalAlpha = 0.35;
    ctx.lineWidth = 1.2;
    ctx.setLineDash([4, 5]);
    ctx.beginPath();
    ctx.arc(M.X(-6.5), M.Y(2.5), 14 * M.s, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    var px, py, ang;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.ice, { width: 2.2, tail: 32 });
      px = M.X(s.x);
      py = M.Y(s.y);
      var j = Math.min(s.i + 1, tr.x.length - 1);
      ang = Math.atan2(M.Y(tr.y[j]) - M.Y(tr.y[s.i]), M.X(tr.x[j]) - M.X(tr.x[s.i]));
    } else {
      px = M.X(7.5);
      py = M.Y(2.5);
      ang = 0;
    }

    var sx = M.X(7.5), sy = M.Y(2.5);
    body(sx, sy, 6.5, C.ice, "Cooper Station (1.0 g spin)");

    var tDep = EV["depart-edmunds"] ? EV["depart-edmunds"].tau : Infinity;
    if (tau >= tDep - 3600) {
      FX.craft("ranger", px, py, ang, 1.05, { engine: true, throttle: 0.85 });
      marker(px, py, C.amber, "Cooper · Ranger to Edmunds", { dx: 12, dy: -12 });
    } else {
      FX.craft("ranger", px, py, ang, 1.0);
      marker(px, py, C.amber, "Cooper (124 y by Earth calendar)", { dx: 12, dy: -12 });
    }

    var clk = sampleClock(tau);
    readout([
      ["Cooper calendar age", "124.0 y", C.amber],
      ["Cooper biological", (COOPER_AGE0 + tau / YEAR_S).toFixed(1) + " y (approx)"],
      ["Earth elapsed", fmtEarth(clk.t), C.ice]
    ]);
    note(tr.note || "Recovered near Saturn and brought to Cooper Station, a rotating O'Neill habitat named for Murph. Cooper reunites with Murph and departs for Edmunds' planet.");
  };

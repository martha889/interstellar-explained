  // ---------- Scene: solar (41-solar.js) ----------
  SCENES.solar = function (tau, dt) {
    var tr = (T && T.solar) || {};
    drawStars();
    var v = smooth({ cx: 2.5, cy: 1.5, span: 22 }, "solar", dt);
    var M = mapXf(v);

    // Sun, Earth (1 AU), Mars (1.52 AU), Saturn (9.58 AU)
    body(M.X(0), M.Y(0), 7, C.amber, "Sun");
    [1.0, 1.524, 9.583].forEach(function (rAu, idx) {
      ctx.save();
      ctx.strokeStyle = idx === 2 ? C.saturn : C.line;
      ctx.globalAlpha = idx === 2 ? 0.4 : 0.35;
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 5]);
      ctx.beginPath();
      ctx.arc(M.X(0), M.Y(0), rAu * M.s, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    });

    var px, py, ang, rAuNow;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      polyline(tr.x, tr.y, M.X, M.Y, 0, tr.x.length - 1, C.amber, 1, [4, 5], 0.35);
      FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.amber, { width: 2.3, tail: 50 });
      px = M.X(s.x);
      py = M.Y(s.y);
      var j = Math.min(s.i + 1, tr.x.length - 1);
      ang = Math.atan2(M.Y(tr.y[j]) - M.Y(tr.y[s.i]), M.X(tr.x[j]) - M.X(tr.x[s.i]));
      rAuNow = Math.hypot(s.x, s.y);
    } else {
      var u = Math.max(0, Math.min(1, tau / (2 * YEAR_S)));
      rAuNow = 1.0 + u * 8.583;
      var th = u * Math.PI * 0.72;
      px = M.X(rAuNow * Math.cos(th));
      py = M.Y(rAuNow * Math.sin(th));
      ang = -(th + Math.PI * 0.35);
    }

    body(M.X(1.0), M.Y(0), 4.5, C.earth, "Earth");
    var satAng = Math.PI * 0.72;
    body(M.X(9.583 * Math.cos(satAng)), M.Y(9.583 * Math.sin(satAng)), 9, C.saturn, "Saturn");

    FX.craft("endurance", px, py, ang, 1.05);
    marker(px, py, C.amber, "Endurance", { dx: 12, dy: -12 });

    readout([
      ["Heliocentric r", rAuNow.toFixed(2) + " AU"],
      ["Target", "Saturn (9.58 AU)"],
      ["Dilation dt/dτ", "1.0000×", C.ice]
    ]);
    note(tr.note || "Two-year heliocentric transfer from Earth (1.0 AU) past Mars to Saturn (9.58 AU), where the wormhole orbits.");
  };

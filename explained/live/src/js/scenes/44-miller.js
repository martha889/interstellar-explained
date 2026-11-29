  // ---------- Scene: miller (44-miller.js) ----------
  SCENES.miller = function (tau, dt) {
    var tr = (T && T.miller) || {};
    drawStars();
    var v = smooth({ cx: 0, cy: 0, span: 220 }, "miller", dt);
    var M = mapXf(v);

    var rPark = 99.2, rMil = 28.0; // visual radius for Miller's orbit just outside Gargantua
    ctx.save();
    ctx.strokeStyle = C.amber;
    ctx.globalAlpha = 0.28;
    ctx.setLineDash([4, 5]);
    ctx.beginPath(); ctx.arc(M.X(0), M.Y(0), rPark * M.s, 0, Math.PI * 2); ctx.stroke();
    ctx.strokeStyle = C.miller;
    ctx.globalAlpha = 0.55;
    ctx.setLineDash([]);
    ctx.beginPath(); ctx.arc(M.X(0), M.Y(0), rMil * M.s, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();

    body(M.X(0), M.Y(0), 15, C.amber, "Gargantua");
    var mx = M.X(rMil), my = M.Y(0);
    body(mx, my, 6.5, C.miller, "Miller's planet (r = 1.000038 r_g)");

    var px, py, ang;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      polyline(tr.x, tr.y, M.X, M.Y, 0, tr.x.length - 1, C.ice, 1.1, [3, 4], 0.35);
      FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.ice, { width: 2.2, tail: 36 });
      px = M.X(s.x);
      py = M.Y(s.y);
      var j = Math.min(s.i + 1, tr.x.length - 1);
      ang = Math.atan2(M.Y(tr.y[j]) - M.Y(tr.y[s.i]), M.X(tr.x[j]) - M.X(tr.x[s.i]));
    } else {
      px = mx;
      py = my;
      ang = 0;
    }

    var ex = M.X(rPark * Math.cos(0.45)), ey = M.Y(rPark * Math.sin(0.45));
    FX.craft("endurance", ex, ey, 0, 0.95);
    marker(ex, ey, C.amber, "Endurance (Romilly)", { dx: 10, dy: -10 });

    FX.craft("ranger", px, py, ang, 1.0);
    marker(px, py, C.ice, "Ranger", { dx: 12, dy: 14 });

    var clk = sampleClock(tau);
    var dil = clk.dil || 61362;
    readout([
      ["Dilation dt/dτ", Math.round(dil).toLocaleString("en-US") + "×", C.amber],
      ["1 hr on Miller", "7.00 years on Earth"],
      ["Earth time", fmtEarth(clk.t), C.ice]
    ]);
    note(tr.note || "Deep inside Gargantua's potential well (dt/dτ ≈ 61,362): the tidal wave stall costs 23 years, 4 months, 8 days for Romilly and Earth.");
  };

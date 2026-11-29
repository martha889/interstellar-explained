  // ---------- Scene: gargantua (43-gargantua.js) ----------
  SCENES.gargantua = function (tau, dt) {
    var tr = (T && T.gargantua) || {};
    drawStars();
    var v = smooth({ cx: 0, cy: 0, span: 240 }, "gargantua", dt);
    var M = mapXf(v);

    // Parking orbit (~99.2 r_g) and inner planet orbits
    var rPark = tr.r_park_rg || 99.2;
    [18, 52, rPark].forEach(function (r, idx) {
      ctx.save();
      ctx.strokeStyle = idx === 2 ? C.amber : C.ice;
      ctx.globalAlpha = idx === 2 ? 0.45 : 0.25;
      ctx.lineWidth = idx === 2 ? 1.4 : 1.0;
      ctx.setLineDash(idx === 2 ? [5, 5] : [3, 4]);
      ctx.beginPath();
      ctx.arc(M.X(0), M.Y(0), r * M.s, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    });

    body(M.X(0), M.Y(0), 14, C.amber, "Gargantua (10⁸ M☉)");
    body(M.X(18), M.Y(4), 4, C.miller, "Miller's planet");
    body(M.X(-44), M.Y(26), 4.5, C.mann, "Mann's planet");

    var px, py, ang, rRg;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.amber, { width: 2.2, tail: 45 });
      px = M.X(s.x);
      py = M.Y(s.y);
      var j = Math.min(s.i + 1, tr.x.length - 1);
      ang = Math.atan2(M.Y(tr.y[j]) - M.Y(tr.y[s.i]), M.X(tr.x[j]) - M.X(tr.x[s.i]));
      rRg = Math.hypot(s.x, s.y);
    } else {
      var th = (tau * 0.00004) % (Math.PI * 2);
      rRg = rPark;
      px = M.X(rPark * Math.cos(th));
      py = M.Y(rPark * Math.sin(th));
      ang = -(th + Math.PI * 0.5);
    }

    FX.craft("endurance", px, py, ang, 1.05);
    marker(px, py, C.amber, "Endurance", { dx: 12, dy: -12 });

    var clk = sampleClock(tau);
    readout([
      ["Orbit radius", rRg.toFixed(1) + " r_g"],
      ["Dilation dt/dτ", (clk.dil || 1.0154).toFixed(4) + "×", C.amber],
      ["Earth time", fmtEarth(clk.t), C.ice]
    ]);
    note(tr.note || "Endurance parks at ~99.2 r_g outside Gargantua (dt/dτ ≈ 1.0154) while the crew plans the descent to Miller's planet.");
  };

  // ---------- Scene: slingshot (46-slingshot.js) ----------
  SCENES.slingshot = function (tau, dt) {
    var tr = (T && T.slingshot) || {};
    drawStars();
    var v = smooth({ cx: 0, cy: 0, span: 120 }, "slingshot", dt);
    var M = mapXf(v);

    // Event horizon and photon ring reference circles
    ctx.save();
    ctx.strokeStyle = C.alarm;
    ctx.globalAlpha = 0.55;
    ctx.lineWidth = 1.2;
    ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.arc(M.X(0), M.Y(0), 16 * M.s, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();

    body(M.X(0), M.Y(0), 15 * M.s, C.amber, "Gargantua");

    var px, py, ang;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      polyline(tr.x, tr.y, M.X, M.Y, 0, tr.x.length - 1, C.amber, 1.2, [4, 4], 0.35);
      FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.amber, { width: 2.4, tail: 44 });
      px = M.X(s.x);
      py = M.Y(s.y);
      var j = Math.min(s.i + 1, tr.x.length - 1);
      ang = Math.atan2(M.Y(tr.y[j]) - M.Y(tr.y[s.i]), M.X(tr.x[j]) - M.X(tr.x[s.i]));
    } else {
      var th = -Math.PI * 0.8;
      px = M.X(22 * Math.cos(th));
      py = M.Y(22 * Math.sin(th));
      ang = 0;
    }

    var tDet = EV["cooper-detach"] ? EV["cooper-detach"].tau : Infinity;
    var detached = tau >= tDet;
    if (detached) {
      // Cooper's Ranger plunging to the horizon while Endurance escapes toward Edmunds
      var hx = M.X(0) + (px - M.X(0)) * 0.45;
      var hy = M.Y(0) + (py - M.Y(0)) * 0.45;
      FX.craft("ranger", hx, hy, Math.atan2(M.Y(0) - hy, M.X(0) - hx), 0.95, { engine: false });
      marker(hx, hy, C.ice, "Cooper · Ranger 2", { dx: 10, dy: 14 });
      FX.craft("endurance", px, py, ang, 1.05, { engine: true, throttle: 0.9 });
      marker(px, py, C.amber, "Brand · Endurance", { dx: 12, dy: -12 });
    } else {
      FX.craft("endurance", px, py, ang, 1.1, { engine: true, throttle: 1.0 });
      marker(px, py, C.amber, "Endurance", { dx: 12, dy: -12 });
    }

    var clk = sampleClock(tau);
    readout([
      ["Dilation dt/dτ", clk.undefined ? "outside time" : Math.round(clk.dil || 1).toLocaleString("en-US") + "×", C.amber],
      ["Slingshot cost", "51 years on Earth"],
      ["Earth time", clk.undefined ? "— (outside time)" : fmtEarth(clk.t), C.ice]
    ]);
    note(tr.note || "Powered Oberth slingshot just above Gargantua's ISCO costs 51 Earth years; TARS and Cooper detach to shed mass and send Brand to Edmunds' planet.");
  };

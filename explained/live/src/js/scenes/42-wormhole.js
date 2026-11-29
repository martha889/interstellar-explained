  // ---------- Scene: wormhole (42-wormhole.js) ----------
  SCENES.wormhole = function (tau, dt) {
    var tr = (T && T.wormhole) || {};
    drawStars();
    var v = smooth({ cx: 0, cy: 0, span: 12 }, "wormhole", dt);
    var M = mapXf(v);

    // Ellis wormhole throat & embedding rings
    for (var k = 5; k >= 1; k--) {
      ctx.save();
      ctx.strokeStyle = k === 1 ? C.amber : C.ice;
      ctx.globalAlpha = k === 1 ? 0.85 : 0.18 + (5 - k) * 0.06;
      ctx.lineWidth = k === 1 ? 2.2 : 1.1;
      ctx.beginPath();
      ctx.arc(M.X(0), M.Y(0), (k * 0.85) * M.s, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
    body(M.X(0), M.Y(0), 0.85 * M.s, C.ice, "Wormhole throat");

    var px, py, ang, lVal;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      polyline(tr.x, tr.y, M.X, M.Y, 0, tr.x.length - 1, C.ice, 1.2, [4, 4], 0.35);
      FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.amber, { width: 2.4, tail: 36 });
      px = M.X(s.x);
      py = M.Y(s.y);
      var j = Math.min(s.i + 1, tr.x.length - 1);
      ang = Math.atan2(M.Y(tr.y[j]) - M.Y(tr.y[s.i]), M.X(tr.x[j]) - M.X(tr.x[s.i]));
      lVal = s.x;
    } else {
      var t0 = EV["wormhole-enter"] ? EV["wormhole-enter"].tau : tau;
      var u = Math.max(0, Math.min(1, (tau - t0) / 600));
      lVal = -4.5 + u * 9.0;
      var yVal = Math.sin(u * Math.PI) * 0.6;
      px = M.X(lVal);
      py = M.Y(yVal);
      ang = 0;
    }

    FX.craft("endurance", px, py, ang, 1.1);
    marker(px, py, C.amber, "Endurance", { dx: 12, dy: -12 });

    readout([
      ["Proper distance l", (lVal >= 0 ? "+" : "") + lVal.toFixed(2) + " ρ"],
      ["Throat radius ρ", "1.00 km (approx)"],
      ["Universe", lVal < 0 ? "Solar System" : "Gargantua", C.amber]
    ]);
    note(tr.note || "Ellis wormhole r(l) = √(ρ² + l²) connecting the Saturn orbit to the Gargantua system.");
  };

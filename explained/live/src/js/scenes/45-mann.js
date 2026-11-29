  // ---------- Scene: mann (45-mann.js) ----------
  SCENES.mann = function (tau, dt) {
    var tr = (T && T.mann) || {};
    drawStars();
    var v = smooth({ cx: 0, cy: 0, span: 160 }, "mann", dt);
    var M = mapXf(v);

    body(M.X(-32), M.Y(-18), 24, C.mann, "Mann's ice world");

    var px, py, ang, spinRpm;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      polyline(tr.x, tr.y, M.X, M.Y, 0, tr.x.length - 1, C.ice, 1.1, [3, 4], 0.35);
      FX.trail(tr.x, tr.y, M.X, M.Y, 0, s.i, s.f, C.amber, { width: 2.3, tail: 36 });
      px = M.X(s.x);
      py = M.Y(s.y);
      var j = Math.min(s.i + 1, tr.x.length - 1);
      ang = Math.atan2(M.Y(tr.y[j]) - M.Y(tr.y[s.i]), M.X(tr.x[j]) - M.X(tr.x[s.i]));
    } else {
      px = M.X(18);
      py = M.Y(14);
      ang = (tau * 7.12) % (Math.PI * 2);
    }

    var tExp = EV.explosion ? EV.explosion.tau : Infinity;
    var tEsc = EV.escape ? EV.escape.tau : Infinity;
    var spinning = tau >= tExp && tau <= tEsc;
    spinRpm = spinning ? 68.0 : 4.5;
    var rotAng = (tau * (spinRpm * Math.PI * 2 / 60)) % (Math.PI * 2);

    var ex = M.X(22), ey = M.Y(16);
    FX.craft("endurance", ex, ey, rotAng, 1.35);
    marker(ex, ey, spinning ? C.alarm : C.amber, spinning ? "Endurance (68 RPM)" : "Endurance", { dx: 14, dy: -14 });

    FX.craft("ranger", px, py, spinning ? rotAng : ang, 1.0, { engine: spinning, throttle: 0.85 });
    marker(px, py, C.ice, "Cooper · Ranger", { dx: 12, dy: 16 });

    readout([
      ["Endurance spin", spinRpm.toFixed(1) + " RPM", spinning ? C.alarm : C.amber],
      ["Status", spinning ? "SPIN DOCKING" : "ORBITAL OPS"],
      ["Proper time τ", fmtTau(tau)]
    ]);
    note(tr.note || "After Mann's depressurization blasts the airlock, Cooper spins the Ranger to 68 RPM to match and latch onto the Endurance hub.");
  };

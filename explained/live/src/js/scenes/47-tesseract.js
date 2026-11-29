  // ---------- Scene: tesseract (47-tesseract.js) ----------
  SCENES.tesseract = function (tau, dt) {
    var tr = (T && T.tesseract) || {};
    drawStars();
    var v = smooth({ cx: 0, cy: 0, span: 10 }, "tesseract", dt);
    var M = mapXf(v);

    // 4-D hypercube (tesseract) wireframe projected into 2-D
    var a1 = tau * 0.35, a2 = tau * 0.22;
    var c1 = Math.cos(a1), s1 = Math.sin(a1);
    var c2 = Math.cos(a2), s2 = Math.sin(a2);
    var pts = [];
    for (var i = 0; i < 16; i++) {
      var x = (i & 1) ? 1 : -1;
      var y = (i & 2) ? 1 : -1;
      var z = (i & 4) ? 1 : -1;
      var w = (i & 8) ? 1 : -1;
      // Rotate in x-w and y-z planes
      var rx = x * c1 - w * s1, rw = x * s1 + w * c1;
      var ry = y * c2 - z * s2, rz = y * s2 + z * c2;
      var s4 = 2.4 / (3.2 - rw);
      var s3 = 2.6 / (3.6 - rz * s4);
      pts.push([M.X(rx * s4 * s3 * 2.1), M.Y(ry * s4 * s3 * 2.1)]);
    }

    ctx.save();
    for (var a = 0; a < 16; a++) {
      for (var bit = 0; bit < 4; bit++) {
        var b = a ^ (1 << bit);
        if (b > a) {
          ctx.strokeStyle = bit === 3 ? C.amber : C.ice;
          ctx.globalAlpha = bit === 3 ? 0.72 : 0.45;
          ctx.lineWidth = bit === 3 ? 1.8 : 1.2;
          ctx.beginPath();
          ctx.moveTo(pts[a][0], pts[a][1]);
          ctx.lineTo(pts[b][0], pts[b][1]);
          ctx.stroke();
        }
      }
    }
    ctx.restore();

    body(M.X(0), M.Y(0), 6, C.amber, "Tesseract · Murph's bookshelf");

    var px, py;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var s = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      px = M.X(s.x);
      py = M.Y(s.y);
    } else {
      px = M.X(Math.cos(tau * 0.4) * 1.4);
      py = M.Y(Math.sin(tau * 0.4) * 1.1);
    }
    marker(px, py, C.amber, "Cooper + TARS (Morse: STAY)", { dx: 12, dy: -12 });

    readout([
      ["Earth coordinate t", "— (outside time)", C.amber],
      ["Transmission", "Quantum data via watch"],
      ["Proper time τ", fmtTau(tau)]
    ]);
    note(tr.note || "Inside the five-dimensional bulk tesseract: time in Murph's bedroom is a spatial dimension; Cooper encodes TARS's quantum data into the watch second hand.");
  };

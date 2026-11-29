  // ---------- Scene: wormhole (42-wormhole.js) ----------
  // Through the wormhole near Saturn, with exact Ellis-wormhole lensing (ix_03.sky_direction):
  // every pixel is a light ray; the tables say whether it passes through the throat (and shows the
  // other galaxy) or swings around it (and shows our sky, bent), and at what sky angle. The skies
  // themselves are procedural; Saturn sits in ours, so it also appears as a lensed arc near the rim.
  // The camera's distance l from the throat follows the transit (ix_03.transit); throat size approx.

  var s42_cache = { tex: {}, frames: {} };
  var S42_TEX = 1536, S42_FRAME = 560;

  // An all-sky texture in polar form: the centre is straight ahead, the rim is straight behind.
  function s42_sky(which) {
    if (s42_cache.tex[which]) return s42_cache.tex[which];
    var N = S42_TEX, R = N / 2, cv = document.createElement("canvas");
    cv.width = cv.height = N;
    var c = cv.getContext("2d");
    var warm = which === "far";
    c.fillStyle = warm ? "#0c0a10" : "#060a13";
    c.beginPath(); c.arc(R, R, R, 0, Math.PI * 2); c.fill();
    // a galactic band: a great circle through the sky, drawn as a soft curve in this projection
    c.save();
    c.beginPath(); c.arc(R, R, R, 0, Math.PI * 2); c.clip();
    for (var k = 0; k < 140; k++) {
      var t = k / 140 * Math.PI * 2, psi = Math.PI * (0.5 + 0.38 * Math.sin(t + (warm ? 0.6 : 2.2)));
      var x = R + Math.cos(t) * psi / Math.PI * R, y = R + Math.sin(t) * psi / Math.PI * R;
      var g = c.createRadialGradient(x, y, 0, x, y, R * 0.18);
      g.addColorStop(0, warm ? "rgba(240,170,90,0.10)" : "rgba(130,170,230,0.08)"); g.addColorStop(1, "rgba(0,0,0,0)");
      c.fillStyle = g; c.fillRect(x - R * 0.2, y - R * 0.2, R * 0.4, R * 0.4);
    }
    var seed = warm ? 11 : 5;
    function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
    for (var i = 0; i < 20000; i++) {
      var a = rnd() * Math.PI * 2, ps = Math.acos(1 - 2 * rnd()), br = rnd();     // uniform on the sphere
      var px = R + Math.cos(a) * ps / Math.PI * R, py = R + Math.sin(a) * ps / Math.PI * R;
      c.globalAlpha = 0.35 + 0.65 * br;
      c.fillStyle = warm ? (br > 0.8 ? "#ffe6b8" : "#f3c58e") : (br > 0.8 ? "#e6f1ff" : "#a9c7ee");
      var sz = br > 0.985 ? 2.2 : br > 0.9 ? 1.5 : 1.0;
      c.fillRect(px, py, sz, sz);
    }
    c.globalAlpha = 1;
    if (warm) {             // Gargantua's light, low in the other galaxy's sky
      var gx = R + Math.cos(0.8) * 0.42 * R, gy = R + Math.sin(0.8) * 0.42 * R;
      var gg = c.createRadialGradient(gx, gy, 0, gx, gy, R * 0.16);
      gg.addColorStop(0, "rgba(255,236,200,0.95)"); gg.addColorStop(0.25, "rgba(255,190,110,0.45)"); gg.addColorStop(1, "rgba(255,170,80,0)");
      c.fillStyle = gg; c.beginPath(); c.arc(gx, gy, R * 0.16, 0, Math.PI * 2); c.fill();
    } else {                // Saturn, off to the lower left
      var sx = R + Math.cos(2.4) * 0.42 / Math.PI * R, sy = R + Math.sin(2.4) * 0.42 / Math.PI * R;
      skyCtxSaturn(c, sx, sy, R * 0.026);
    }
    c.restore();
    s42_cache.tex[which] = { cv: cv, data: c.getImageData(0, 0, N, N).data };
    return s42_cache.tex[which];
  }

  function skyCtxSaturn(c, x, y, r) {
    c.save();
    c.translate(x, y); c.rotate(-0.4);
    c.strokeStyle = "rgba(229,196,131,0.75)"; c.lineWidth = r * 0.35;
    c.beginPath(); c.ellipse(0, 0, r * 2.1, r * 0.55, 0, Math.PI, Math.PI * 2); c.stroke();
    var g = c.createLinearGradient(0, -r, 0, r);
    g.addColorStop(0, "#e8cf98"); g.addColorStop(1, "#a9864f");
    c.fillStyle = g; c.beginPath(); c.arc(0, 0, r, 0, Math.PI * 2); c.fill();
    c.beginPath(); c.ellipse(0, 0, r * 2.1, r * 0.55, 0, 0, Math.PI); c.stroke();
    c.restore();
  }

  // One lensed frame for keyframe k; `after` swaps the skies (camera beyond the throat, looking back).
  function s42_frame(k, after) {
    var key = k + (after ? "a" : "b");
    if (s42_cache.frames[key]) return s42_cache.frames[key];
    var lens = T.wormhole.lens, kf = lens.keyframes[k];
    var inner = s42_sky(after ? "our" : "far"), outer = s42_sky(after ? "far" : "our");
    var S = S42_FRAME, cv = document.createElement("canvas");
    cv.width = cv.height = S;
    var c = cv.getContext("2d"), img = c.createImageData(S, S), d = img.data;
    var fov = lens.fov_deg * Math.PI / 180, f = (S / 2) / Math.tan(fov), n = kf.side.length;
    var R = S42_TEX / 2;
    for (var py = 0; py < S; py++) {
      for (var px = 0; px < S; px++) {
        var dx = px - S / 2 + 0.5, dy = py - S / 2 + 0.5, rp = Math.sqrt(dx * dx + dy * dy);
        var th = Math.atan(rp / f), idx = Math.min(n - 1, Math.round(th / fov * (n - 1)));
        var psi = kf.psi[idx], az = Math.atan2(dy, dx);
        if (psi < 0) { psi = -psi; az += Math.PI; }
        var tex = kf.side[idx] ? inner : outer;
        var tx = Math.round(R + Math.cos(az) * psi / Math.PI * (R - 1)), ty = Math.round(R + Math.sin(az) * psi / Math.PI * (R - 1));
        var so = (ty * S42_TEX + tx) * 4, o = (py * S + px) * 4;
        d[o] = tex.data[so]; d[o + 1] = tex.data[so + 1]; d[o + 2] = tex.data[so + 2]; d[o + 3] = 255;
      }
    }
    c.putImageData(img, 0, 0);
    s42_cache.frames[key] = cv;
    return cv;
  }

  function s42_embedInset(tr, l) {
    var emb = tr.embedding;
    var bw = Math.min(210, W * 0.34), bh = 128;
    var box = skyInset(14, H - bh - 14, bw, bh, "Embedding diagram");
    var cx = box.x + box.w / 2, cy = box.y + box.h / 2;
    var zMax = 2.2, rMax = 4.3;
    var kx = (box.w / 2 - 4) / rMax, ky = (box.h / 2 - 2) / zMax;
    ctx.save();
    ctx.strokeStyle = C.ice; ctx.globalAlpha = 0.75; ctx.lineWidth = 1.3;
    [-1, 1].forEach(function (sg) {
      ctx.beginPath();
      for (var i = 0; i < emb.r_km.length; i++) {
        var X = cx + sg * emb.r_km[i] * kx, Y = cy - emb.z_km[i] * ky;
        if (i === 0) ctx.moveTo(X, Y); else ctx.lineTo(X, Y);
      }
      ctx.stroke();
    });
    ctx.restore();
    var lc = Math.max(-4, Math.min(4, l)), rr = Math.sqrt(tr.rho_km * tr.rho_km + lc * lc);
    var zz = tr.rho_km * Math.asinh(lc / tr.rho_km);
    FX.glowDot(cx + rr * kx, cy - zz * ky, 3, C.amber);
    text("Saturn side", cx, box.y + box.h, { size: 10, color: C.muted, align: "center" });
    text("Gargantua side", cx, box.y + 8, { size: 10, color: C.muted, align: "center" });
  }

  SCENES.wormhole = function (tau, dt) {
    var tr = T.wormhole, tt = tr.transit || tr, lens = tr.lens;
    var s = sampleTrack(tt.tau, [["l", tt.l_km], ["r", tt.r_km]], tau);
    var l = s.l, d = Math.abs(l), after = l > 0;
    var kfs = lens.keyframes, nk = kfs.length;
    // keyframes run from far (15 km) to the throat (0); pick the pair around |l| and cross-fade
    var k0 = 0;
    while (k0 < nk - 1 && kfs[k0 + 1].l_km >= d) k0++;
    var k1 = Math.min(nk - 1, k0 + 1);
    var w = 0;
    if (k1 !== k0) {
      var a0 = Math.log(kfs[k0].l_km + 0.05), a1 = Math.log(kfs[k1].l_km + 0.05);
      w = Math.max(0, Math.min(1, (a0 - Math.log(d + 0.05)) / (a0 - a1)));
    }
    var Q = Math.max(W, H);
    ctx.save();
    ctx.fillStyle = "#000"; ctx.fillRect(0, 0, W, H);
    ctx.translate(W / 2, H * 0.46);
    if (!reduceMotion) ctx.rotate(0.05 * Math.sin(tau * 0.004));
    ctx.drawImage(s42_frame(k0, after), -Q / 2, -Q / 2, Q, Q);
    if (w > 0) { ctx.globalAlpha = w; ctx.drawImage(s42_frame(k1, after), -Q / 2, -Q / 2, Q, Q); }
    ctx.restore();

    // where Saturn appears directly (it sits ~24 degrees off the line of sight)
    if (!after && d > 2) {
      var fov = lens.fov_deg * Math.PI / 180, fpx = (Q / 2) / Math.tan(fov);
      var sx = W / 2 + Math.cos(2.4) * Math.tan(0.42) * fpx, sy = H * 0.46 + Math.sin(2.4) * Math.tan(0.42) * fpx;
      if (sx > 20 && sx < W - 20 && sy > 60 && sy < H - 150) label("SATURN", sx, sy - 18, C.saturn, "center");
      var sph = Math.tan(Math.asin(tr.rho_km / Math.sqrt(tr.rho_km * tr.rho_km + d * d))) * fpx;   // apparent radius
      label("THE WORMHOLE: THE OTHER GALAXY, SEEN THROUGH IT", W / 2, H * 0.46 - Math.min(sph, H * 0.4) - 12, C.amber, "center");
    }

    var nearThroat = Math.max(0, 1 - d / 0.6);
    if (nearThroat > 0 && !reduceMotion) {
      ctx.save();
      ctx.fillStyle = "rgba(255,240,215," + (0.55 * nearThroat * nearThroat).toFixed(3) + ")";
      ctx.fillRect(0, 0, W, H);
      ctx.restore();
    }
    var throatTau = tt.tau[Math.floor(tt.tau.length / 2)];
    if (skyCrossed("s42throat", tau, throatTau)) { FX.flash("#ffe2aa", 0.3); FX.shake(3); }

    var ex = W * 0.5, ey = H * 0.74;
    FX.craft("endurance", ex, ey, -Math.PI / 2, 1.0);
    marker(ex, ey, C.amber, after ? "Endurance (looking back)" : "Endurance", { dx: 16, dy: 4 });

    s42_embedInset(tr, l);
    readout([
      ["Distance from throat l", (l < 0 ? "−" : "+") + d.toFixed(2) + " km"],
      ["Circumference radius r", s.r.toFixed(2) + " km"],
      ["Throat radius ρ", tr.rho_km.toFixed(1) + " km (approx)"],
      ["Speed", (tr.v_transit_m_s || 50).toFixed(0) + " m/s (approx)"],
      ["Side", l < 0 ? "Solar System" : "Gargantua's galaxy", l < 0 ? C.ice : C.amber]
    ]);
    note(after
      ? "Looking back through the throat: our own sky, Saturn included, now fills the sphere. Exact Ellis lensing (ix_03); skies procedural."
      : "Every pixel is a light ray traced through the Ellis wormhole (ix_03): inside the sphere, rays pass through to the other galaxy; outside, our sky is bent around it. Skies procedural; throat size approx.");
  };

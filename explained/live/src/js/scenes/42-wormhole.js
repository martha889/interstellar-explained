  // ---------- Scene: wormhole (42-wormhole.js) ----------
  // Through the wormhole near Saturn. A wormhole looks like a sphere, not a hole: inside it you see
  // the other galaxy, squeezed toward the rim by lensing. The camera follows the Endurance's proper
  // distance l(tau) from the throat (ix_03, Ellis wormhole r = sqrt(rho^2 + l^2), rho = 1 km approx).
  // The lensed image is an approximation (a fisheye of a procedural sky), not a ray trace.

  var s42_meta = null;

  function s42_prep(tr) {
    if (s42_meta) return s42_meta;
    var tt = tr.transit || tr, ls = tt.l_km, tauThroat = tt.tau[0];
    for (var i = 1; i < ls.length; i++) if (ls[i - 1] < 0 && ls[i] >= 0) { tauThroat = tt.tau[i]; break; }
    s42_meta = { tauThroat: tauThroat };
    return s42_meta;
  }

  function s42_cover(tex, alpha, scale) {
    var k = Math.max(W, H) * (scale || 1);
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.drawImage(tex, (W - k) / 2, (H - k) / 2, k, k);
    ctx.restore();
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
    // throat ring
    ctx.globalAlpha = 0.5; ctx.setLineDash([2, 3]);
    ctx.beginPath(); ctx.moveTo(cx - tr.rho_km * kx, cy); ctx.lineTo(cx + tr.rho_km * kx, cy); ctx.stroke();
    ctx.restore();
    // the craft on the funnel wall (clamped to the drawn range)
    var lc = Math.max(-4, Math.min(4, l)), rr = Math.sqrt(tr.rho_km * tr.rho_km + lc * lc);
    var zz = tr.rho_km * Math.asinh(lc / tr.rho_km);
    var dx = cx + rr * kx, dy = cy - zz * ky;
    FX.glowDot(dx, dy, 3, C.amber);
    text("Saturn side", cx, box.y + box.h, { size: 10, color: C.muted, align: "center" });
    text("Gargantua side", cx, box.y + 8, { size: 10, color: C.muted, align: "center" });
    text("throat ρ = " + tr.rho_km.toFixed(0) + " km", cx + tr.rho_km * kx + 6, cy + 3, { size: 10, color: C.muted });
  }

  SCENES.wormhole = function (tau, dt) {
    var tr = T.wormhole, tt = tr.transit || tr;
    var meta = s42_prep(tr);
    var s = sampleTrack(tt.tau, [["l", tt.l_km], ["r", tt.r_km]], tau);
    var l = s.l, d = Math.abs(l);
    var cx = W * 0.54, cy = H * 0.46;
    var K = Math.min(W, H) * 0.075 * 15;               // sphere radius in px at |l| = 1 km
    var rpx = K * tr.rho_km / Math.max(0.05, d);
    var big = Math.max(W, H);
    var spin = performance.now() * 0.00004 + (reduceMotion ? 0 : tau * 0.0004);
    var inside = Math.max(0, Math.min(1, (rpx - big * 0.55) / (big * 0.6)));   // 0 outside, 1 deep in the throat

    if (l < 0) {
      drawStars();
      // Saturn in the background, receding off-frame as we close in
      var satR = Math.min(W, H) * 0.2;
      skySaturn(W * 0.1, H * 0.42, satR, { tilt: 0.28, rot: -0.3 });
      if (inside < 1) skyWormhole(cx, cy, Math.min(rpx, big * 1.6), true, spin);
      if (inside > 0) s42_cover(skyFarTexture(512, true), inside, 1.15 + inside * 0.4);
      if (rpx < big * 0.45) {
        label("WORMHOLE: A SPHERE, NOT A HOLE", cx, cy - Math.min(rpx, big) - 12, C.amber, "center");
        text("inside: the other galaxy, bent by lensing", cx, cy + rpx + 18, { size: 11, color: C.muted, align: "center" });
      }
    } else {
      s42_cover(skyFarTexture(512, true), 1, 1.1 + Math.max(0, 1.2 - l) * 0.5);
      var back = K * tr.rho_km / Math.max(0.05, l);
      if (back < big * 1.4) {
        skyWormhole(cx, cy, Math.min(back, big * 1.4), false, -spin);
        if (back < big * 0.45) label("BEHIND: OUR SKY THROUGH THE WORMHOLE", cx, cy - back - 12, C.ice, "center");
      }
      if (inside > 0) s42_cover(skyFarTexture(512, true), inside * 0.8, 1.6);
    }

    // throat passage streaks
    var nearThroat = Math.max(0, 1 - d / 1.2);
    if (nearThroat > 0 && !reduceMotion) {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = "rgba(255, 220, 170, 1)";
      for (var k = 0; k < 60; k++) {
        var a = k * 2.399 + tau * 0.002, r0 = (0.15 + ((k * 0.618) % 1) * 0.9) * big * 0.5;
        ctx.globalAlpha = 0.05 + 0.25 * nearThroat * ((k % 7) / 7);
        ctx.lineWidth = 1 + (k % 3) * 0.5;
        ctx.beginPath();
        ctx.moveTo(W / 2 + Math.cos(a) * r0, H / 2 + Math.sin(a) * r0);
        ctx.lineTo(W / 2 + Math.cos(a) * r0 * (1.25 + nearThroat), H / 2 + Math.sin(a) * r0 * (1.25 + nearThroat));
        ctx.stroke();
      }
      ctx.restore();
    }
    if (skyCrossed("s42throat", tau, meta.tauThroat)) { FX.flash("#ffe2aa", 0.22); FX.shake(3); }

    // the Endurance stays centred-low in frame, flying into the sphere
    var ex = W * 0.5, ey = H * 0.72;
    FX.craft("endurance", ex, ey, -Math.PI / 2, 1.0);
    marker(ex, ey, C.amber, "Endurance", { dx: 16, dy: 4 });

    s42_embedInset(tr, l);
    readout([
      ["Distance from throat l", (l < 0 ? "−" : "+") + d.toFixed(2) + " km"],
      ["Circumference radius r", s.r.toFixed(2) + " km"],
      ["Throat radius ρ", tr.rho_km.toFixed(1) + " km (approx)"],
      ["Speed", (tr.v_transit_m_s || 50).toFixed(0) + " m/s (approx)"],
      ["Side", l < 0 ? "Solar System" : "Gargantua's galaxy", l < 0 ? C.ice : C.amber]
    ]);
    note("Ellis wormhole r = √(ρ² + l²) (ix_03). Lensed image approximate; throat size and speed are approx (the film gives no numbers).");
  };

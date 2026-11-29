  // ---------- Shared sky helpers for the solar, wormhole and station scenes (38-sky.js) ----------
  // Saturn sprite, the lensed wormhole sphere, and an event-crossing helper. All sprites are
  // rendered once into offscreen canvases and reused, so per-frame cost is one drawImage.

  var skyCache = {};

  // Crossing helper: true once when tau passes `at` during playback (for pings/flashes).
  function skyCrossed(key, tau, at) {
    var prev = skyCache["x_" + key];
    skyCache["x_" + key] = tau;
    return state.playing && prev !== undefined && prev < at && tau >= at && tau - prev < 6 * 3600 * 24;
  }

  // Saturn with banded body and tilted rings. (x, y) centre, r = body radius in px.
  function skySaturn(x, y, r, opts) {
    opts = opts || {};
    var tilt = opts.tilt == null ? 0.32 : opts.tilt;   // ring opening (minor/major axis ratio)
    var rot = opts.rot == null ? -0.42 : opts.rot;     // ring roll angle on screen
    var key = "sat_" + Math.max(4, Math.round(r / 2) * 2) + "_" + tilt.toFixed(2);
    var spr = skyCache[key];
    if (!spr) {
      var R = Math.max(4, Math.round(r / 2) * 2), pad = Math.ceil(R * 2.5);
      spr = document.createElement("canvas");
      spr.width = spr.height = pad * 2 * DPR;
      var c = spr.getContext("2d");
      c.scale(DPR, DPR);
      c.translate(pad, pad);
      var ringBands = [[1.24, 1.53, 0.55], [1.53, 1.95, 0.85], [1.99, 2.27, 0.6]];
      function rings(front) {
        ringBands.forEach(function (b) {
          for (var k = 0; k < 6; k++) {
            var rr = R * (b[0] + (b[1] - b[0]) * (k + 0.5) / 6);
            c.beginPath();
            c.ellipse(0, 0, rr, rr * tilt, 0, front ? 0 : Math.PI, front ? Math.PI : Math.PI * 2);
            c.strokeStyle = "rgba(229, 196, 131," + (b[2] * (0.45 + 0.4 * ((k * 37) % 5) / 5)).toFixed(3) + ")";
            c.lineWidth = Math.max(0.6, R * (b[1] - b[0]) / 6);
            c.stroke();
          }
        });
      }
      rings(false);
      // body with latitude bands
      c.save();
      c.beginPath(); c.arc(0, 0, R, 0, Math.PI * 2); c.clip();
      var bg = c.createLinearGradient(0, -R, 0, R);
      bg.addColorStop(0, "#c9a66b"); bg.addColorStop(0.3, "#e8cf98"); bg.addColorStop(0.5, "#d9b67a");
      bg.addColorStop(0.7, "#e6c991"); bg.addColorStop(1, "#a9864f");
      c.fillStyle = bg; c.fillRect(-R, -R, 2 * R, 2 * R);
      for (var b = -6; b <= 6; b++) {
        c.fillStyle = "rgba(120, 86, 40," + (0.05 + 0.06 * Math.abs(Math.sin(b * 1.7))).toFixed(3) + ")";
        c.fillRect(-R, (b / 7) * R - R * 0.03, 2 * R, R * 0.06);
      }
      var sh = c.createRadialGradient(-R * 0.35, -R * 0.35, R * 0.1, 0, 0, R * 1.05);
      sh.addColorStop(0, "rgba(255,255,255,0.10)"); sh.addColorStop(0.65, "rgba(0,0,0,0)"); sh.addColorStop(1, "rgba(0,0,0,0.55)");
      c.fillStyle = sh; c.fillRect(-R, -R, 2 * R, 2 * R);
      c.restore();
      rings(true);
      spr._pad = pad;
      skyCache[key] = spr;
    }
    var p = spr._pad * (r / Math.max(4, Math.round(r / 2) * 2));
    ctx.save();
    ctx.translate(x, y); ctx.rotate(rot);
    ctx.drawImage(spr, -p, -p, p * 2, p * 2);
    ctx.restore();
  }

  // Procedural "other galaxy" sky (warm, with a bright galactic band). Cached per size.
  function skyFarTexture(n, warm) {
    var key = "far_" + n + "_" + (warm ? 1 : 0);
    if (skyCache[key]) return skyCache[key];
    var cv = document.createElement("canvas");
    cv.width = cv.height = n;
    var c = cv.getContext("2d");
    c.fillStyle = warm ? "#0b0a10" : "#070b14";
    c.fillRect(0, 0, n, n);
    var band = c.createLinearGradient(0, n * 0.2, n, n * 0.8);
    band.addColorStop(0, "rgba(0,0,0,0)");
    band.addColorStop(0.5, warm ? "rgba(242,177,60,0.22)" : "rgba(108,195,255,0.18)");
    band.addColorStop(1, "rgba(0,0,0,0)");
    c.fillStyle = band; c.fillRect(0, 0, n, n);
    var seed = warm ? 7 : 3;
    function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
    for (var i = 0; i < n * 1.6; i++) {
      var sx = rnd() * n, sy = rnd() * n, br = rnd();
      var nearBand = Math.exp(-Math.pow(((sx - sy) / n) * 3.2, 2));
      if (rnd() > 0.35 + 0.6 * nearBand) continue;
      c.fillStyle = warm ? (br > 0.7 ? "#ffe1a8" : "#f6c98a") : (br > 0.7 ? "#d9ecff" : "#9fc4ec");
      c.globalAlpha = 0.35 + br * 0.65;
      var s = br > 0.93 ? 2 : 1;
      c.fillRect(sx, sy, s, s);
    }
    c.globalAlpha = 1;
    if (warm) { // a hint of a bright distant source (Gargantua's disk light)
      var gl = c.createRadialGradient(n * 0.62, n * 0.42, 0, n * 0.62, n * 0.42, n * 0.18);
      gl.addColorStop(0, "rgba(255,214,150,0.55)"); gl.addColorStop(1, "rgba(255,214,150,0)");
      c.fillStyle = gl; c.fillRect(0, 0, n, n);
    }
    skyCache[key] = cv;
    return cv;
  }

  // The wormhole sphere: the far sky seen through the throat, compressed toward the rim
  // (light near the rim has been bent the most), plus a thin Einstein-ring glow.
  // warm = true shows the Gargantua-side sky (seen from Saturn); false shows our side.
  function skyWormholeSprite(warm) {
    var key = "wh_" + (warm ? 1 : 0);
    if (skyCache[key]) return skyCache[key];
    var N = 256, R = N / 2 - 6;
    var tex = skyFarTexture(N, warm);
    var tc = tex.getContext("2d").getImageData(0, 0, N, N).data;
    var cv = document.createElement("canvas");
    cv.width = cv.height = N;
    var c = cv.getContext("2d");
    var img = c.createImageData(N, N), d = img.data;
    for (var py = 0; py < N; py++) {
      for (var px = 0; px < N; px++) {
        var dx = px - N / 2, dy = py - N / 2, rr = Math.sqrt(dx * dx + dy * dy) / R;
        var o = (py * N + px) * 4;
        if (rr >= 1) { d[o + 3] = 0; continue; }
        // fisheye: the whole far sky squeezed into the disc, strongest near the rim
        var th = Math.atan2(dy, dx), rs = Math.pow(rr, 0.55) * 0.5 * N * 0.98;
        var sx = Math.min(N - 1, Math.max(0, Math.round(N / 2 + rs * Math.cos(th + rr * 1.4))));
        var sy = Math.min(N - 1, Math.max(0, Math.round(N / 2 + rs * Math.sin(th + rr * 1.4))));
        var so = (sy * N + sx) * 4, limb = 1 - Math.pow(rr, 6) * 0.55;
        d[o] = Math.min(255, tc[so] * 1.9 * limb + 10); d[o + 1] = Math.min(255, tc[so + 1] * 1.9 * limb + 8); d[o + 2] = Math.min(255, tc[so + 2] * 1.9 * limb + 12);
        d[o + 3] = 255 * Math.min(1, (1 - rr) * 40);
      }
    }
    c.putImageData(img, 0, 0);
    var ring = c.createRadialGradient(N / 2, N / 2, R * 0.9, N / 2, N / 2, R * 1.02);
    ring.addColorStop(0, "rgba(255,255,255,0)");
    ring.addColorStop(0.85, warm ? "rgba(255,226,170,0.55)" : "rgba(190,225,255,0.5)");
    ring.addColorStop(1, "rgba(255,255,255,0)");
    c.fillStyle = ring;
    c.beginPath(); c.arc(N / 2, N / 2, R * 1.02, 0, Math.PI * 2); c.fill();
    cv._R = R; cv._N = N;
    skyCache[key] = cv;
    return cv;
  }

  // Draw the wormhole sphere of screen radius r at (x, y), slowly turning.
  function skyWormhole(x, y, r, warm, spin) {
    var spr = skyWormholeSprite(warm), k = r / spr._R;
    ctx.save();
    var halo = ctx.createRadialGradient(x, y, r * 0.95, x, y, r * 1.6);
    halo.addColorStop(0, warm ? "rgba(255,214,150,0.18)" : "rgba(108,195,255,0.16)");
    halo.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = halo;
    ctx.beginPath(); ctx.arc(x, y, r * 1.6, 0, Math.PI * 2); ctx.fill();
    ctx.translate(x, y);
    ctx.rotate(spin || 0);
    ctx.drawImage(spr, -spr._N / 2 * k, -spr._N / 2 * k, spr._N * k, spr._N * k);
    ctx.restore();
  }

  // Draw a small framed inset box; returns its inner rect.
  function skyInset(x, y, w, h, title) {
    ctx.save();
    ctx.fillStyle = "rgba(9, 13, 21, 0.92)";
    ctx.strokeStyle = C.line;
    ctx.lineWidth = 1;
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, w, h, 4); else ctx.rect(x, y, w, h);
    ctx.fill(); ctx.stroke();
    ctx.restore();
    if (title) label(title.toUpperCase(), x + 8, y + 14, C.muted);
    return { x: x + 8, y: y + 22, w: w - 16, h: h - 30 };
  }

  // The ray-traced Gargantua (ix_04.render_gargantua), decoded once from the embedded PNG.
  // Drawn so its shadow has roughly radius rs (px); returns false until the image has decoded.
  var skyRT = null;
  function skyGargantuaRT(gx, gy, rs, tilt, alpha) {
    var rd = T.gargantua && T.gargantua.render;
    if (!rd) return false;
    if (!skyRT) {
      skyRT = new Image();
      skyRT.onload = function () { state.dirty = true; };
      skyRT.src = rd.src;
    }
    if (!skyRT.complete || !skyRT.naturalWidth) return false;
    var halfW = rs * rd.half_width_rg / 4.3;           // the traced shadow spans ~4.3 r_g in radius
    ctx.save();
    ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.translate(gx, gy); ctx.rotate(tilt || 0);
    ctx.drawImage(skyRT, -halfW, -halfW / rd.aspect, halfW * 2, halfW * 2 / rd.aspect);
    ctx.restore();
    return true;
  }

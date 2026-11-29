  // ---------- Scene: mann (45-mann.js) ----------
  // Mann's planet: the landing, the betrayal and the KIPP blast; Mann's failed docking, which blows
  // out part of the ring and leaves the Endurance spinning at about 68 RPM while it falls toward the
  // atmosphere; Cooper rolling his craft to match the spin and latching onto the hub (ix_06 PD
  // model); the despin and the pull-out (ix_06 escape model).
  //
  // The Endurance is drawn in 3-D (12 modules, spokes, hub) in perspective. During Cooper's approach
  // the camera rides behind his craft and rolls with it: as he matches the spin the ring appears to
  // stop and the stars and the horizon whirl instead. Spin is drawn at half its true rate so it stays
  // readable. Rim radius, the pilot's offset from the axis and the approach geometry are approx.

  var S45_VIS = 0.5;                       // spin drawn at half the true rate
  var S45_RPM2RAD = 2 * Math.PI / 60;
  var S45_LOST = { 3: 1, 4: 1, 5: 1 };     // modules blown away by the blast (illustrative)
  var S45_PORT = 4;                        // module whose port Mann docks to
  var s45_vis = { ring: 0, roll: 0, expAng: null, shakeT: 0, lastTau: null };
  var s45_planet = null;
  var s45_geo = null;

  // ---------- geometry ----------
  function s45_buildGeo() {
    if (s45_geo) return s45_geo;
    var mods = [], hr = 0.1, ht = 0.17, hz = 0.13;
    for (var k = 0; k < 12; k++) {
      var a = k * Math.PI / 6, u = [Math.cos(a), Math.sin(a), 0], t = [-Math.sin(a), Math.cos(a), 0];
      var c = [u[0], u[1], 0], corners = [];
      for (var su = -1; su <= 1; su += 2) for (var st = -1; st <= 1; st += 2) for (var sz = -1; sz <= 1; sz += 2) {
        corners.push([c[0] + su * hr * u[0] + st * ht * t[0], c[1] + su * hr * u[1] + st * ht * t[1], sz * hz]);
      }
      mods.push({ k: k, a: a, c: c, corners: corners, faces: [
        { v: [4, 5, 7, 6], n: u }, { v: [0, 1, 3, 2], n: [-u[0], -u[1], 0] },
        { v: [2, 3, 7, 6], n: t }, { v: [0, 1, 5, 4], n: [-t[0], -t[1], 0] },
        { v: [1, 3, 7, 5], n: [0, 0, 1] }, { v: [0, 2, 6, 4], n: [0, 0, -1] }
      ] });
    }
    var hub = [];
    for (var i = 0; i < 20; i++) { var b = i * Math.PI / 10; hub.push([0.17 * Math.cos(b), 0.17 * Math.sin(b)]); }
    s45_geo = { mods: mods, hub: hub };
    return s45_geo;
  }

  // body -> camera (before roll and perspective)
  function s45_rot(cam, x, y, z, spin) {
    var cs = Math.cos(spin), sn = Math.sin(spin);
    var x1 = x * cs - y * sn, y1 = x * sn + y * cs;
    var cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    var y2 = y1 * cp - z * sp, z2 = y1 * sp + z * cp;
    var cw = Math.cos(cam.yaw), sw = Math.sin(cam.yaw);
    return [x1 * cw + z2 * sw, y2, -x1 * sw + z2 * cw];
  }
  // camera space -> screen
  function s45_scr(cam, p) {
    var x = p[0] + (cam.ox || 0), y = p[1] + (cam.oy || 0), z = p[2] + (cam.oz || 0);
    var depth = Math.max(0.06, cam.D - z);
    var cr = Math.cos(cam.roll), sr = Math.sin(cam.roll);
    var k = cam.F / depth;
    return { x: cam.cx + (x * cr - y * sr) * k, y: cam.cy + (x * sr + y * cr) * k, z: depth, k: k };
  }
  function s45_P(cam, x, y, z, spin) { return s45_scr(cam, s45_rot(cam, x, y, z, spin)); }

  var S45_L = (function () { var l = [-0.45, -0.55, 0.7], n = Math.hypot(l[0], l[1], l[2]); return [l[0] / n, l[1] / n, l[2] / n]; })();
  function s45_shadeCol(n, warm) {
    var d = Math.max(0, n[0] * S45_L[0] + n[1] * S45_L[1] + n[2] * S45_L[2]);
    var bounce = Math.max(0, n[1]) * 0.18;                       // pale light from the planet below
    var s = 0.22 + 0.78 * d;
    var r = 200 * s + 30 * bounce + (warm || 0) * 80, g = 214 * s + 40 * bounce + (warm || 0) * 30, b = 232 * s + 55 * bounce;
    return "rgb(" + Math.min(255, r | 0) + "," + Math.min(255, g | 0) + "," + Math.min(255, b | 0) + ")";
  }

  // Draw the Endurance. opts: broken (bool), alpha, heat (0..1 warm glow on the hull)
  function s45_endurance(cam, spin, opts) {
    opts = opts || {};
    var geo = s45_buildGeo(), broken = !!opts.broken;
    ctx.save();
    ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
    var camPos = [-(cam.ox || 0), -(cam.oy || 0), cam.D - (cam.oz || 0)];
    // ring tube
    ctx.lineCap = "round";
    var prev = null;
    for (var i = 0; i <= 72; i++) {
      var a = i * Math.PI / 36, kk = Math.round(a / (Math.PI / 6)) % 12;
      var p = s45_P(cam, Math.cos(a), Math.sin(a), 0, spin);
      var gap = broken && (S45_LOST[kk] || S45_LOST[(kk + 11) % 12] && a % (Math.PI / 6) > Math.PI / 12 && S45_LOST[(kk + 1) % 12]);
      if (prev && !gap) {
        ctx.strokeStyle = "rgba(150,168,192,0.85)"; ctx.lineWidth = Math.max(1, 0.045 * (p.k + prev.k) / 2);
        ctx.beginPath(); ctx.moveTo(prev.x, prev.y); ctx.lineTo(p.x, p.y); ctx.stroke();
      }
      prev = gap ? null : p;
    }
    // spokes
    [0, 3, 6, 9].forEach(function (k) {
      if (broken && S45_LOST[k]) return;
      var a = k * Math.PI / 6, p0 = s45_P(cam, 0.17 * Math.cos(a), 0.17 * Math.sin(a), 0, spin), p1 = s45_P(cam, 0.9 * Math.cos(a), 0.9 * Math.sin(a), 0, spin);
      ctx.strokeStyle = "rgba(170,186,208,0.8)"; ctx.lineWidth = Math.max(1, 0.03 * p1.k);
      ctx.beginPath(); ctx.moveTo(p0.x, p0.y); ctx.lineTo(p1.x, p1.y); ctx.stroke();
    });
    // modules and hub, far to near
    var items = [];
    geo.mods.forEach(function (m) {
      if (broken && S45_LOST[m.k]) return;
      var c = s45_rot(cam, m.c[0], m.c[1], 0, spin);
      items.push({ z: c[2], m: m });
    });
    var hc = s45_rot(cam, 0, 0, 0, spin);
    items.push({ z: hc[2], hub: true });
    items.sort(function (p, q) { return p.z - q.z; });
    items.forEach(function (it) {
      if (it.hub) { s45_hub(cam, spin, opts); return; }
      var m = it.m, pts = m.corners.map(function (c) { return s45_rot(cam, c[0], c[1], c[2], spin); });
      var scr = pts.map(function (p) { return s45_scr(cam, p); });
      m.faces.forEach(function (f) {
        var n = s45_rot(cam, f.n[0], f.n[1], f.n[2], spin);
        var fc = [0, 0, 0];
        f.v.forEach(function (vi) { fc[0] += pts[vi][0] / 4; fc[1] += pts[vi][1] / 4; fc[2] += pts[vi][2] / 4; });
        if (n[0] * (camPos[0] - fc[0]) + n[1] * (camPos[1] - fc[1]) + n[2] * (camPos[2] - fc[2]) <= 0) return;
        ctx.beginPath();
        f.v.forEach(function (vi, j) { if (j) ctx.lineTo(scr[vi].x, scr[vi].y); else ctx.moveTo(scr[vi].x, scr[vi].y); });
        ctx.closePath();
        ctx.fillStyle = s45_shadeCol(n, opts.heat ? opts.heat * 0.5 : 0);
        ctx.fill();
        ctx.strokeStyle = "rgba(10,14,22,0.45)"; ctx.lineWidth = 0.8; ctx.stroke();
      });
      if (opts.portMark && m.k === S45_PORT) {   // the port Mann docks to
        var pp = s45_P(cam, m.c[0], m.c[1], 0.14, spin);
        ctx.fillStyle = opts.portMark; ctx.beginPath(); ctx.arc(pp.x, pp.y, Math.max(2, 0.035 * pp.k), 0, Math.PI * 2); ctx.fill();
      }
    });
    ctx.restore();
  }

  function s45_hub(cam, spin, opts) {
    var geo = s45_buildGeo();
    var front = geo.hub.map(function (h) { return s45_P(cam, h[0], h[1], 0.3, spin); });
    var back = geo.hub.map(function (h) { return s45_P(cam, h[0], h[1], -0.3, spin); });
    ctx.fillStyle = "#56657c";
    for (var i = 0; i < 20; i++) {
      var j = (i + 1) % 20;
      ctx.beginPath(); ctx.moveTo(front[i].x, front[i].y); ctx.lineTo(front[j].x, front[j].y); ctx.lineTo(back[j].x, back[j].y); ctx.lineTo(back[i].x, back[i].y); ctx.closePath();
      ctx.fill();
    }
    var nz = s45_rot(cam, 0, 0, 1, spin), faceFront = nz[2] > 0;
    var cap = faceFront ? front : back;
    ctx.beginPath(); cap.forEach(function (p, i) { if (i) ctx.lineTo(p.x, p.y); else ctx.moveTo(p.x, p.y); }); ctx.closePath();
    ctx.fillStyle = s45_shadeCol(faceFront ? nz : [-nz[0], -nz[1], -nz[2]]); ctx.fill();
    if (faceFront) {   // docking port: collar and four clamps that turn with the hub
      var c = s45_P(cam, 0, 0, 0.31, spin);
      ctx.strokeStyle = opts.clamp || "rgba(40,50,66,0.9)"; ctx.lineWidth = Math.max(1.2, 0.025 * c.k);
      ctx.beginPath(); ctx.arc(c.x, c.y, 0.09 * c.k, 0, Math.PI * 2); ctx.stroke();
      for (var q = 0; q < 4; q++) {
        var a = q * Math.PI / 2, p = s45_P(cam, 0.12 * Math.cos(a), 0.12 * Math.sin(a), 0.31, spin);
        ctx.fillStyle = opts.clamp || C.amber;
        ctx.beginPath(); ctx.arc(p.x, p.y, Math.max(1.6, 0.022 * p.k), 0, Math.PI * 2); ctx.fill();
      }
    }
  }

  // ---------- backdrop ----------
  function s45_planetSprite() {
    if (s45_planet) return s45_planet;
    var N = 512, cv = document.createElement("canvas");
    cv.width = cv.height = N;
    var c = cv.getContext("2d"), R = N / 2;
    var g = c.createRadialGradient(R * 0.8, R * 0.6, R * 0.1, R, R, R);
    g.addColorStop(0, "#eef4fb"); g.addColorStop(0.6, "#b9cadf"); g.addColorStop(0.92, "#6f86a3"); g.addColorStop(1, "#3c4d66");
    c.fillStyle = g;
    c.beginPath(); c.arc(R, R, R, 0, Math.PI * 2); c.fill();
    c.save();
    c.beginPath(); c.arc(R, R, R, 0, Math.PI * 2); c.clip();
    for (var k = 0; k < 26; k++) {
      var y = R + (k / 26 - 0.5) * 2 * R * 0.95;
      c.fillStyle = "rgba(255,255,255," + (0.05 + 0.08 * ((k * 7) % 5) / 5).toFixed(3) + ")";
      c.beginPath();
      c.ellipse(R + Math.sin(k * 2.1) * R * 0.2, y, R * (0.6 + 0.4 * ((k * 3) % 4) / 4), R * 0.025, 0.05 * Math.sin(k), 0, Math.PI * 2);
      c.fill();
    }
    c.restore();
    s45_planet = cv;
    return cv;
  }
  function s45_drawPlanet(cx, cy, R) {
    ctx.save();
    var atm = ctx.createRadialGradient(cx, cy, R * 0.98, cx, cy, R * 1.09);
    atm.addColorStop(0, "rgba(214,228,245,0.8)"); atm.addColorStop(0.35, "rgba(150,185,225,0.35)"); atm.addColorStop(1, "rgba(150,185,225,0)");
    ctx.fillStyle = atm;
    ctx.beginPath(); ctx.arc(cx, cy, R * 1.09, 0, Math.PI * 2); ctx.fill();
    ctx.drawImage(s45_planetSprite(), cx - R, cy - R, 2 * R, 2 * R);
    ctx.restore();
  }
  // Stars and the planet's horizon, rolled with the camera; blurred into arcs when rolling fast.
  function s45_world(roll, rollRate, limbDist) {
    var n = (reduceMotion || Math.abs(rollRate) < 0.4) ? 1 : Math.min(6, 1 + Math.round(Math.abs(rollRate) * 1.4));
    var spread = rollRate / 30;
    for (var i = 0; i < n; i++) {
      var r = roll - spread * i / Math.max(1, n - 1);
      ctx.save();
      ctx.globalAlpha = n === 1 ? 1 : (i === 0 ? 0.7 : 0.35 / n * 3);
      ctx.translate(W / 2, H / 2); ctx.rotate(r); ctx.scale(1.5, 1.5); ctx.translate(-W / 2, -H / 2);
      drawStars();
      ctx.restore();
    }
    var Rp = Math.max(W, H) * 3.2, d = Rp + limbDist;
    s45_drawPlanet(W / 2 - Math.sin(roll) * d, H / 2 + Math.cos(roll) * d, Rp);
  }

  // Cooper's craft seen from behind in the chase camera (nose toward the hub).
  function s45_rangerRear(x, y, s, rcs) {
    ctx.save();
    ctx.translate(x, y);
    var bodyG = ctx.createLinearGradient(0, -s * 0.55, 0, s * 0.34);
    bodyG.addColorStop(0, "#eef3f9"); bodyG.addColorStop(1, "#9fadc0");
    ctx.fillStyle = bodyG; ctx.strokeStyle = "rgba(10,14,22,0.7)"; ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, -s * 0.55); ctx.lineTo(s * 0.95, s * 0.18); ctx.lineTo(s * 0.62, s * 0.34); ctx.lineTo(-s * 0.62, s * 0.34); ctx.lineTo(-s * 0.95, s * 0.18);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#8a98ad";
    ctx.beginPath(); ctx.moveTo(-s * 0.95, s * 0.18); ctx.lineTo(s * 0.95, s * 0.18); ctx.lineTo(s * 0.62, s * 0.34); ctx.lineTo(-s * 0.62, s * 0.34); ctx.closePath(); ctx.fill();
    ctx.fillStyle = "#1c2636"; ctx.fillRect(-s * 0.2, -s * 0.12, s * 0.4, s * 0.14);
    var eg = ctx.createRadialGradient(0, s * 0.34, 0, 0, s * 0.34, s * 0.4);
    eg.addColorStop(0, "rgba(160,210,255,0.9)"); eg.addColorStop(1, "rgba(160,210,255,0)");
    ctx.fillStyle = eg; ctx.beginPath(); ctx.arc(-s * 0.3, s * 0.32, s * 0.28, 0, Math.PI * 2); ctx.arc(s * 0.3, s * 0.32, s * 0.28, 0, Math.PI * 2); ctx.fill();
    if (rcs && !reduceMotion) {   // roll thrusters at the wingtips, firing opposite ways
      var f = 0.6 + 0.4 * Math.random();
      ctx.fillStyle = "rgba(235,245,255," + (0.75 * f).toFixed(2) + ")";
      ctx.beginPath(); ctx.ellipse(-s * 1.02, s * 0.05 - s * 0.18 * rcs, s * 0.07, s * 0.2 * f, 0, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.ellipse(s * 1.02, s * 0.3 + s * 0.18 * rcs, s * 0.07, s * 0.2 * f, 0, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
  }

  function s45_bar(x, y, w, label0, val, max, txt, col) {
    text(label0, x, y, { size: 10, weight: 600, color: C.muted, font: "Barlow Condensed, sans-serif" });
    text(txt, x + w, y, { size: 12, color: col, align: "right", font: "IBM Plex Mono, monospace" });
    ctx.fillStyle = "rgba(38,50,74,0.9)"; ctx.fillRect(x, y + 4, w, 4);
    ctx.fillStyle = col; ctx.fillRect(x, y + 4, w * Math.max(0, Math.min(1, val / max)), 4);
  }

  function s45_banner(txt, col, blink) {
    if (blink && !reduceMotion && Math.floor(performance.now() / 420) % 2) return;
    ctx.save();
    ctx.font = "700 13px Barlow Condensed, Arial Narrow, sans-serif";
    var w = ctx.measureText(txt).width + 22, x = W / 2 - w / 2, y = 116;
    ctx.fillStyle = "rgba(13,18,27,0.82)";
    ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(x, y - 15, w, 22, 4); else ctx.rect(x, y - 15, w, 22); ctx.fill();
    ctx.strokeStyle = col; ctx.globalAlpha = 0.8; ctx.stroke();
    ctx.restore();
    text(txt, W / 2, y, { size: 13, weight: 700, color: col, align: "center", font: "Barlow Condensed, Arial Narrow, sans-serif" });
  }

  function s45_redPulse(k) {
    if (k <= 0) return;
    var a = reduceMotion ? 0.25 * k : (0.18 + 0.14 * Math.sin(performance.now() / 160)) * k;
    var g = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.max(W, H) * 0.75);
    g.addColorStop(0, "rgba(255,90,79,0)"); g.addColorStop(1, "rgba(255,90,79," + a.toFixed(3) + ")");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  }

  // ---------- the blast ----------
  function s45_blast(cam, since, origin) {
    if (since < 0 || since > 1400) return;
    var o = s45_scr(cam, origin);
    // debris and the three lost modules drift away from the blast point (inertial frame)
    for (var i = 0; i < 64; i++) {
      var th = i * 2.399, ph = (i * 0.618) % 1, sp = 0.35 + ((i * 0.37) % 1) * 1.1;
      var dir = [Math.cos(th) * Math.sqrt(1 - ph * ph), Math.sin(th) * Math.sqrt(1 - ph * ph), ph - 0.3];
      var dist = sp * 2.6 * (1 - Math.exp(-since / 260));
      var p = s45_scr(cam, [origin[0] + dir[0] * dist + 0.3 * dir[0], origin[1] + dir[1] * dist + 0.3 * dir[1], origin[2] + dir[2] * dist]);
      if (p.x < -20 || p.x > W + 20 || p.y < -20 || p.y > H + 20) continue;
      var sz = Math.max(1, (i % 5 === 0 ? 0.05 : 0.018) * p.k);
      ctx.save();
      ctx.translate(p.x, p.y); ctx.rotate(th + since * 0.01 * (i % 3 - 1));
      ctx.fillStyle = i % 7 === 0 ? C.alarm : (i % 3 ? "#aebbd0" : "#6f7f96");
      ctx.globalAlpha = Math.max(0.2, 1 - since / 1500);
      ctx.fillRect(-sz, -sz * 0.6, sz * 2, sz * 1.2);
      ctx.restore();
    }
    for (var m = 0; m < 3; m++) {   // the blown-off modules, tumbling
      var a = (m - 1) * 0.6 + Math.atan2(origin[1], origin[0]), d = 1.9 * (1 - Math.exp(-since / 320)) * (0.8 + m * 0.25);
      var q = s45_scr(cam, [origin[0] + Math.cos(a) * d, origin[1] + Math.sin(a) * d, origin[2] + (m - 1) * 0.3 * d]);
      ctx.save();
      ctx.translate(q.x, q.y); ctx.rotate(since * 0.02 * (m + 1));
      ctx.fillStyle = "#9fb0c6"; ctx.strokeStyle = "rgba(10,14,22,0.6)";
      ctx.fillRect(-0.17 * q.k, -0.1 * q.k, 0.34 * q.k, 0.2 * q.k); ctx.strokeRect(-0.17 * q.k, -0.1 * q.k, 0.34 * q.k, 0.2 * q.k);
      ctx.restore();
    }
    // fireball and shock ring
    if (since < 220) {
      var f = since / 220, r = (0.25 + 1.1 * Math.sqrt(f)) * o.k;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      var g = ctx.createRadialGradient(o.x, o.y, 0, o.x, o.y, r);
      g.addColorStop(0, "rgba(255,250,235," + (1 - f).toFixed(3) + ")");
      g.addColorStop(0.3, "rgba(255,196,110," + (0.9 * (1 - f)).toFixed(3) + ")");
      g.addColorStop(0.7, "rgba(255,90,60," + (0.5 * (1 - f)).toFixed(3) + ")");
      g.addColorStop(1, "rgba(255,90,60,0)");
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(o.x, o.y, r, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "rgba(255,220,180," + (0.6 * (1 - f)).toFixed(3) + ")"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(o.x, o.y, r * 1.6, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    }
  }

  // ---------- the scene ----------
  SCENES.mann = function (tau, dt) {
    var tr = T.mann, mk = tr.marks, esc = tr.escape;
    var tE = mk.explosion, tMatch = mk.match, tLatch = mk.latch, tDespin = mk.despin, tEsc = mk.escape;
    var tArr = EV["mann-arrive"].tau, tKipp = EV.kipp.tau, tWake = EV["mann-wake"].tau, tBetray = EV.betrayal.tau;
    var tMannDock = EV["mann-dock"] ? EV["mann-dock"].tau : tE - 300;
    var tApproach = tE - 3600, tChase = tE + 90, tClose = tDespin + 300;
    var tEnd = EV["slingshot-start"] ? EV["slingshot-start"].tau : tEsc + 86400;
    var m = Math.min(W, H);

    // rotation rates from the module (rpm), and the drawn angles (wall-clock, half speed)
    var sp = tau >= tE ? sampleTrack(tr.spin_tau, [["er", tr.endurance_rpm], ["rr", tr.ranger_rpm], ["e", tr.error_deg]], tau) : { er: 0.8, rr: 0, e: 0 };
    var latched = tau >= tLatch;
    if (s45_vis.lastTau !== null && Math.abs(tau - s45_vis.lastTau) > 600) s45_vis.roll = latched ? s45_vis.ring : 0;
    s45_vis.lastTau = tau;
    if (tau < tE) { s45_vis.expAng = null; s45_vis.roll = 0; }
    var adv = (state.playing && !reduceMotion) ? dt : 0;
    s45_vis.ring += sp.er * S45_RPM2RAD * S45_VIS * adv;
    s45_vis.roll += sp.rr * S45_RPM2RAD * S45_VIS * adv;
    var mismatch = sp.er - sp.rr;
    if (tau >= tE && Math.abs(mismatch) < 2) {           // bring the clamps into line as the spin is matched
      var tgt = Math.round((s45_vis.ring - s45_vis.roll) / (Math.PI / 2)) * (Math.PI / 2);
      var d0 = (s45_vis.ring - s45_vis.roll) - tgt;
      s45_vis.ring -= d0 * (latched ? 1 : Math.min(1, dt * 2.5));
    }
    if (tau >= tE && s45_vis.expAng === null) s45_vis.expAng = s45_vis.ring;

    var alt = tau >= tE ? sampleTrack(esc.tau, [["a", esc.alt_km], ["v", esc.v_radial_m_s]], Math.min(tau, esc.tau[esc.tau.length - 1])) : { a: 46, v: 0 };

    // ===== 1. orbit view: landing, Mann's camp, KIPP, Mann climbing to the Endurance =====
    if (tau < tApproach) {
      drawStars();
      var Rp = Math.max(W, H) * 1.3, pcy = H + Rp * 0.72;
      s45_drawPlanet(W * 0.5, pcy, Rp);
      var cam0 = { cx: W * 0.5, cy: H * 0.26, F: m * 0.1, D: 2.2, pitch: 1.05, yaw: 0.3, roll: 0 };
      s45_endurance(cam0, s45_vis.ring + tau * 0.0008, {});
      var ex = cam0.cx, ey = cam0.cy, er = m * 0.07;
      marker(ex + er + 10, ey, C.amber, "Endurance", { dx: 10, dy: -8 });
      var campX = W * 0.62, campY = pcy - Rp * Math.cos(Math.asin((campX - W * 0.5) / Rp)) + 3;
      ctx.save();
      ctx.strokeStyle = C.ice; ctx.globalAlpha = 0.45; ctx.setLineDash([3, 5]); ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.moveTo(ex, ey + er); ctx.quadraticCurveTo(W * 0.66, H * 0.38, campX, campY); ctx.stroke();
      ctx.restore();
      FX.glowDot(campX, campY, 3.2, tau >= tKipp ? C.alarm : C.amber);
      label("MANN'S CAMP", campX + 8, campY - 8, tau >= tKipp ? C.alarm : C.amber);
      if (tau < tArr + 3600) {
        var f = Math.max(0, Math.min(1, (tau - tArr) / 3600)), q = 1 - f;
        var rx = q * q * ex + 2 * q * f * W * 0.66 + f * f * campX, ry = q * q * (ey + er) + 2 * q * f * H * 0.38 + f * f * campY;
        FX.craft("ranger", rx, ry, Math.PI / 2, 0.8, { engine: f < 0.95, throttle: 0.6 });
      }
      if (tau >= tKipp) {
        var g2 = Math.max(0, Math.min(1, (tau - tKipp) / Math.max(1, tApproach - tKipp)));
        var mx = campX + (ex + er * 1.6 - campX) * g2, my = campY + (ey + er * 0.6 - campY) * g2;
        FX.craft("ranger", mx, my, Math.atan2(ey - campY, ex - campX), 0.8, { engine: true, throttle: 0.8 });
        marker(mx, my, C.alarm, "Mann", { dx: -12, dy: 16, align: "right" });
      }
      if (skyCrossed("s45kipp", tau, tKipp)) { FX.ping(campX, campY, C.alarm); FX.flash(C.alarm, 0.12); }
      var stage = tau < tWake ? "Landing at Mann's camp" : tau < tBetray ? "Mann revived" : tau < tKipp ? "Mann attacks Cooper" : "Mann flies to the Endurance";
      var cl = sampleClock(tau);
      readout([
        ["Status", stage, tau >= tBetray ? C.alarm : C.fg],
        ["Planet", "ice world, frozen clouds"],
        ["Clock dt/dτ", cl.dil ? cl.dil.toFixed(4) + "×" : "—", C.ice],
        ["Earth clock", cl.t != null ? fmtEarth(cl.t) : "—"]
      ]);
      note("Mann's planet (illustrative). Its orbit is far from Gargantua, so clocks run only ~4% slow here (ix_00, approx orbit).");
      return;
    }

    // ===== 4. the pull-out =====
    if (tau >= tClose) {
      var fr = Math.max(0, Math.min(1, (tau - tClose) / Math.max(1, tEnd - tClose)));
      var limb = H * (0.18 + 0.9 * Math.max(0, (alt.a - 15) / 31)) + fr * H * 1.2;
      s45_world(0, 0, limb);
      var camE = { cx: W * 0.5, cy: H * (0.44 - 0.22 * fr), F: m * (0.45 - 0.25 * fr), D: 3.2, pitch: 1.0, yaw: 0.35, roll: 0 };
      var burning = tau >= esc.burn_start_tau && tau < tEsc + 900;
      if (burning) {
        var hp = s45_P(camE, 0, 0, -0.3, 0);
        FX.exhaust(hp.x, hp.y, -Math.PI / 2, 0.95, { color: C.amber, scale: 1.4 });
      }
      s45_endurance(camE, s45_vis.ring, { broken: true });
      marker(camE.cx + m * 0.17, camE.cy - m * 0.05, C.amber, fr > 0.25 ? "Endurance, to Gargantua" : "Endurance + docked craft", { dx: 10, dy: -8 });
      var box = skyInset(14, H - 140, Math.min(230, W * 0.36), 126, "Pull-out altitude (ix_06)");
      var t0 = esc.tau[0], t1 = esc.tau[esc.tau.length - 1];
      var X = function (t) { return box.x + (t - t0) / (t1 - t0) * box.w; };
      var Y = function (a) { return box.y + box.h - a / 50 * box.h; };
      polyline(esc.tau, esc.alt_km, X, Y, 0, esc.tau.length - 1, C.amber, 1.6);
      FX.glowDot(X(Math.min(tau, t1)), Y(alt.a), 3, C.amber);
      text("min " + esc.min_alt_km.toFixed(1) + " km", X(esc.tau_min_alt), Y(esc.min_alt_km) + 14, { size: 10, color: C.muted, align: "center" });
      readout([
        ["Altitude", alt.a.toFixed(1) + " km"],
        ["Lowest point", esc.min_alt_km.toFixed(1) + " km (approx)"],
        ["Engines", burning ? "burning" : "off", burning ? C.amber : C.muted],
        ["Next", "slingshot around Gargantua", C.ice]
      ]);
      note("The docked craft pull the damaged Endurance out of its fall (illustrative model, ix_06), then it heads for Gargantua.");
      return;
    }

    // ===== 2-3. Mann's docking, the blast, Cooper's spin-match and latch =====
    // camera: external until shortly after the blast, then a chase camera behind Cooper that rolls with him
    var chase = Math.max(0, Math.min(1, (tau - tChase) / 70));
    var cE = chase * chase * (3 - 2 * chase);
    var appr = Math.max(0, Math.min(1, (tau - tChase) / Math.max(1, tLatch - tChase)));
    var Dchase = latched ? 2.0 + 1.0 * Math.min(1, (tau - tLatch) / 400) : 7.5 - 5.5 * (1 - Math.pow(1 - appr, 1.6));
    var wob = tau >= tE ? 0.16 * Math.min(1, sp.er / 68) : 0;
    var prec = s45_vis.ring * 0.11;
    var tgtCam = {
      pitch: (tau < tE ? 1.0 : 0.95) * (1 - cE) + (0.2 + wob * Math.sin(prec)) * cE,
      yaw: 0.35 * (1 - cE) + (0.05 + wob * Math.cos(prec)) * cE,
      D: (tau < tE ? 4.4 : 5.2) * (1 - cE) + Dchase * cE
    };
    var v = reduceMotion ? tgtCam : smooth(tgtCam, "mann-close", dt);
    var roll = s45_vis.roll * cE;
    var rollRate = sp.rr * S45_RPM2RAD * S45_VIS * cE;
    var cam = { cx: W * 0.5, cy: H * 0.5 - m * 0.02, F: m * 0.62, D: v.D, pitch: v.pitch, yaw: v.yaw, roll: roll };

    s45_world(roll, rollRate, H * (0.05 + 0.3 * Math.max(0, (alt.a - 15) / 31)));

    var since = tau - tE, broken = tau >= tE;
    var ringRate = (sp.er - sp.rr * cE) * S45_RPM2RAD * S45_VIS;        // apparent spin in this camera
    var ghosts = (reduceMotion || Math.abs(ringRate) < 0.5) ? 0 : Math.min(5, Math.round(Math.abs(ringRate) * 0.9));
    var heat = broken ? Math.max(0, (32 - alt.a) / 16) : 0;
    var clampCol = latched ? C.el : (Math.abs(mismatch) < 2 && broken ? C.amber : null);
    for (var gi = ghosts; gi >= 1; gi--) {
      s45_endurance(cam, s45_vis.ring - ringRate * gi / 24, { broken: broken, alpha: 0.16, heat: heat });
    }
    if (ghosts > 2) {   // the blur of a ring turning faster than the eye can follow
      ctx.save();
      ctx.strokeStyle = "rgba(200,214,232," + Math.min(0.35, ghosts * 0.06).toFixed(2) + ")";
      ctx.beginPath();
      for (var ai = 0; ai <= 64; ai++) { var pp = s45_P(cam, Math.cos(ai * Math.PI / 32), Math.sin(ai * Math.PI / 32), 0, 0); if (ai) ctx.lineTo(pp.x, pp.y); else ctx.moveTo(pp.x, pp.y); }
      ctx.lineWidth = Math.max(3, 0.28 * cam.F / cam.D); ctx.stroke();
      ctx.restore();
    }
    s45_endurance(cam, s45_vis.ring, { broken: broken, alpha: ghosts ? 0.85 : 1, heat: heat, clamp: clampCol, portMark: tau < tE ? (tau >= tMannDock ? C.alarm : C.amber) : null });

    // Mann's craft: approach, bad latch, then gone
    if (tau < tE) {
      var pa = S45_PORT * Math.PI / 6;
      var port = s45_rot(cam, Math.cos(pa), Math.sin(pa), 0.16, s45_vis.ring);
      var u = Math.max(0, Math.min(1, (tau - tApproach) / Math.max(1, tMannDock - tApproach)));
      var ue = 1 - Math.pow(1 - u, 2.2);
      var start = [2.6, 1.6, 3.2];
      var mp = [start[0] + (port[0] - start[0]) * ue, start[1] + (port[1] - start[1]) * ue, start[2] + (port[2] + 0.12 - start[2]) * ue];
      var ms = s45_scr(cam, mp), ps = s45_scr(cam, port);
      var mAng = u < 1 ? Math.atan2(ps.y - ms.y, ps.x - ms.x) : Math.atan2(ps.y - cam.cy, ps.x - cam.cx) + Math.PI;
      FX.craft("ranger", ms.x, ms.y, mAng, Math.max(0.5, Math.min(1.6, ms.k * 0.007)), { engine: u < 0.97, throttle: 0.5 });
      marker(ms.x, ms.y, C.alarm, "Mann", { dx: 14, dy: -14 });
      // Cooper and Brand racing back, far below
      var cu = Math.max(0, Math.min(1, (tau - tApproach) / (tE - tApproach)));
      var cp0 = s45_scr(cam, [-2.4 + 0.9 * cu, 3.2 - 1.4 * cu, 1.2]);
      FX.craft("ranger", cp0.x, cp0.y, -Math.PI / 3, 0.6, { engine: true, throttle: 0.9 });
      marker(cp0.x, cp0.y, C.ice, "Cooper & Brand", { dx: 12, dy: 14 });
    }
    if (skyCrossed("s45mdock", tau, tMannDock)) FX.ping(cam.cx, cam.cy, C.amber);

    // the blast
    if (broken) {
      var ea = S45_PORT * Math.PI / 6 + (s45_vis.expAng || 0);
      var origin = s45_rot(cam, Math.cos(ea), Math.sin(ea), 0.1, 0);
      s45_blast(cam, since, origin);
    }
    if (skyCrossed("s45exp", tau, tE)) { FX.flash("#fff1dc", 0.45); FX.shake(12); }
    if (skyCrossed("s45latch", tau, tLatch)) { FX.flash(C.el, 0.16); FX.ping(cam.cx, cam.cy, C.el); FX.shake(5); }
    if (skyCrossed("s45match", tau, tMatch)) FX.ping(cam.cx, cam.cy, C.amber);

    // Cooper's craft in the chase camera
    var pilotG = (tr.kinematics ? tr.kinematics.pilot_g : 8.27) * Math.pow(sp.rr / 68, 2);
    if (cE > 0.02) {
      var rcs = (!latched && sp.rr < sp.er - 0.5) ? 1 : (tau >= tLatch + 30 && sp.rr > 0.5 ? -1 : 0);
      ctx.save(); ctx.globalAlpha = Math.min(1, cE * 1.5);
      var rk = latched ? 1 : appr;
      s45_rangerRear(cam.cx, cam.cy + m * (0.055 + 0.16 * (1 - rk)), m * (0.11 - 0.035 * rk), rcs);
      ctx.restore();
      if (state.playing && !reduceMotion && !latched && broken) {
        s45_vis.shakeT -= dt;
        if (s45_vis.shakeT <= 0) { FX.shake(0.8 + pilotG * 0.35 + heat * 1.5); s45_vis.shakeT = 0.18; }
      }
    }

    // danger overlays
    var danger = broken && !latched ? 1 : (broken && tau < tDespin ? 0.35 : 0);
    s45_redPulse(danger);
    if (!broken) s45_banner(tau >= tMannDock ? (tE - tau < 70 ? "MANN OPENS THE HATCH" : "MANN DOCKED: LOCK NOT SEALED") : "MANN CLOSING ON THE ENDURANCE", tau >= tMannDock ? C.alarm : C.amber, tau >= tMannDock);
    else if (!latched && Math.abs(mismatch) >= 2) s45_banner("ENDURANCE SPINNING " + sp.er.toFixed(0) + " RPM · FALLING INTO THE ATMOSPHERE", C.alarm, false);
    else if (!latched && Math.abs((((sp.e % 360) + 540) % 360) - 180) > 3) s45_banner("SPIN MATCHED · ALIGNING THE CLAMPS", C.amber, false);
    else if (!latched) s45_banner("ALIGNED · CLOSING ON THE HUB", C.amber, true);
    else if (tau < tDespin) s45_banner("LATCHED · DESPINNING", C.el, false);
    else s45_banner("SPIN STOPPED · ENGINES PULLING OUT", C.el, false);

    // instrument panel (bottom left)
    if (broken) {
      var pw = Math.min(250, W * 0.4), px0 = 14, py0 = H - 128;
      skyInset(px0, py0, pw, 114, latched ? "Docked" : "Spin match");
      var bx = px0 + 10, bw = pw - 20;
      s45_bar(bx, py0 + 34, bw, "ENDURANCE SPIN", sp.er, 70, sp.er.toFixed(1) + " RPM", sp.er > 1 ? C.alarm : C.el);
      s45_bar(bx, py0 + 56, bw, "COOPER'S ROLL", sp.rr, 70, sp.rr.toFixed(1) + " RPM", C.ice);
      s45_bar(bx, py0 + 78, bw, "LOAD ON THE PILOT", pilotG, 9, pilotG.toFixed(1) + " g", pilotG > 4 ? C.alarm : C.amber);
      s45_bar(bx, py0 + 100, bw, "ALTITUDE", alt.a, 46, alt.a.toFixed(1) + " km " + (alt.v < -5 ? "▼" : alt.v > 5 ? "▲" : ""), alt.a < 25 ? C.alarm : C.fg);
    }
    var kin = tr.kinematics || {};
    readout(broken ? [
      [latched || Math.abs(mismatch) < 2 ? "Phase error" : "Spin mismatch", latched || Math.abs(mismatch) < 2 ? ((((sp.e % 360) + 540) % 360) - 180).toFixed(2) + "°" : mismatch.toFixed(1) + " RPM", latched ? C.el : C.amber],
      ["Ring rim at 68 RPM", (kin.centripetal_g || 165).toFixed(0) + " g (approx ring)", C.alarm],
      ["Cooper's seat", (kin.pilot_offset_m || 1.6).toFixed(1) + " m off axis (approx)"],
      ["Real time since blast", Math.floor(since / 60) + " min " + pad(Math.floor(since % 60), 2) + " s"]
    ] : [
      ["Mann's craft", tau >= tMannDock ? "docked, not sealed" : "closing", tau >= tMannDock ? C.alarm : C.amber],
      ["Endurance", "intact, ring turning slowly"],
      ["Cooper & Brand", "following, far behind", C.ice]
    ]);
    note(broken
      ? "Chase camera behind Cooper, rolling with him: as he matches the spin, the ring appears to stop and the sky turns instead. Spin drawn at half speed; PD spin-match from ix_06, times approx."
      : "Mann docks at a ring module (illustrative). The lock doesn't seal; opening the hatch blows the airlock, and the off-centre blast sets the ring spinning.");
  };

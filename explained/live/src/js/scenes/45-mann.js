  // ---------- Scene: mann (45-mann.js) ----------
  // Mann's planet: the landing, the betrayal and the KIPP blast; then the docking accident that sets
  // the Endurance spinning at about 68 RPM, Cooper matching the spin and latching (ix_06 PD model),
  // the despin, and the pull-out from the planet's upper atmosphere (ix_06 escape model).
  // The ring is drawn spinning slower than 68 RPM so it stays visible; the Ranger's angle relative to
  // the ring is the module's real phase error.

  var s45_vis = { ring: 0 };
  var s45_planet = null;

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
    for (var k = 0; k < 26; k++) { // frozen cloud bands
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
    var spr = s45_planetSprite();
    ctx.save();
    var atm = ctx.createRadialGradient(cx, cy, R * 0.98, cx, cy, R * 1.06);
    atm.addColorStop(0, "rgba(200,214,232,0.35)"); atm.addColorStop(1, "rgba(200,214,232,0)");
    ctx.fillStyle = atm;
    ctx.beginPath(); ctx.arc(cx, cy, R * 1.06, 0, Math.PI * 2); ctx.fill();
    ctx.drawImage(spr, cx - R, cy - R, 2 * R, 2 * R);
    ctx.restore();
  }

  // The Endurance seen along its spin axis: 12 modules on a ring, spokes to the hub.
  function s45_ring(x, y, R, ang, broken, alpha) {
    ctx.save();
    ctx.translate(x, y); ctx.rotate(ang);
    ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.strokeStyle = "rgba(200,214,232,0.55)"; ctx.lineWidth = Math.max(1, R * 0.03);
    ctx.beginPath(); ctx.arc(0, 0, R, 0, Math.PI * 2); ctx.stroke();
    for (var k = 0; k < 12; k++) {
      var a = k * Math.PI / 6;
      if (broken && (k === 2 || k === 3)) {
        if (k === 2) { // the torn section
          ctx.strokeStyle = C.alarm; ctx.globalAlpha *= 0.8;
          ctx.beginPath(); ctx.arc(0, 0, R, a - 0.15, a + Math.PI / 6 + 0.15); ctx.stroke();
          ctx.globalAlpha = alpha == null ? 1 : alpha;
        }
        continue;
      }
      ctx.save();
      ctx.rotate(a);
      ctx.fillStyle = k % 3 === 0 ? "#dbe3ef" : "#aebbd0";
      ctx.fillRect(R - R * 0.09, -R * 0.13, R * 0.18, R * 0.26);
      if (k % 3 === 0) {
        ctx.strokeStyle = "rgba(200,214,232,0.35)"; ctx.lineWidth = Math.max(1, R * 0.02);
        ctx.beginPath(); ctx.moveTo(R * 0.16, 0); ctx.lineTo(R * 0.9, 0); ctx.stroke();
      }
      ctx.restore();
    }
    ctx.fillStyle = "#c8d6e8";
    ctx.beginPath(); ctx.arc(0, 0, R * 0.15, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  function s45_gauge(x, y, r, errDeg, locked) {
    ctx.save();
    ctx.strokeStyle = C.line; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.arc(x, y, r, Math.PI, 2 * Math.PI); ctx.stroke();
    var e = Math.max(-180, Math.min(180, errDeg));
    ctx.strokeStyle = locked ? C.el : (Math.abs(e) < 10 ? C.amber : C.alarm);
    ctx.beginPath();
    var a0 = 1.5 * Math.PI, a1 = 1.5 * Math.PI + (e / 180) * (Math.PI / 2);
    ctx.arc(x, y, r, Math.min(a0, a1), Math.max(a0, a1) + 0.001); ctx.stroke();
    ctx.restore();
    text("PHASE ERROR", x, y + 14, { size: 10, weight: 600, align: "center", color: C.muted, font: "Barlow Condensed, sans-serif" });
    text((e >= 0 ? "+" : "−") + Math.abs(e).toFixed(Math.abs(e) < 1 ? 2 : 0) + "°", x, y - 4, { size: 13, align: "center", color: locked ? C.el : C.fg, font: "IBM Plex Mono, monospace" });
  }

  function s45_debris(cx, cy, R, ang, sinceS) {
    if (sinceS < 0 || sinceS > 2400) return;
    var k = Math.min(1, sinceS / 1500);
    ctx.save();
    for (var i = 0; i < 46; i++) {
      var a = ang + 2 * Math.PI * 2.5 / 12 + (i * 0.37 % 1 - 0.5) * 1.1;
      var sp = 0.4 + (i * 0.618 % 1) * 1.4;
      var d = R * (1 + sp * Math.sqrt(k) * 1.6);
      var px = cx + Math.cos(a) * d, py = cy + Math.sin(a) * d;
      ctx.globalAlpha = 0.85 * (1 - k * 0.7);
      ctx.fillStyle = i % 4 === 0 ? C.alarm : "#c8d6e8";
      ctx.fillRect(px, py, 2 + (i % 3), 1.5 + (i % 2));
    }
    ctx.restore();
  }

  SCENES.mann = function (tau, dt) {
    var tr = T.mann, mk = tr.marks;
    var tExp = mk.explosion, tLatch = mk.latch, tDespin = mk.despin, tEsc = mk.escape;
    var tArr = EV["mann-arrive"].tau, tKipp = EV.kipp.tau, tWake = EV["mann-wake"].tau, tBetray = EV.betrayal.tau;
    var tEnd = EV["slingshot-start"] ? EV["slingshot-start"].tau : tEsc + 86400;
    var close = tau >= tExp - 120 && tau < tDespin + 300;
    var escaping = tau >= tDespin + 300;

    drawStars();
    var v = smooth({ z: close ? 1 : 0 }, "mann", dt);
    var Rp = Math.max(W, H) * (escaping ? 1.15 : 1.3);
    var pcy = H + Rp * (close ? 0.86 : 0.72);
    s45_drawPlanet(W * 0.5, pcy, Rp);

    if (state.playing && !reduceMotion) {
      var rpmNow = tau < tExp ? 0.6 : sampleTrack(tr.spin_tau, [["e", tr.endurance_rpm]], tau).e;
      s45_vis.ring += (Math.max(0.6, rpmNow) / 68) * 3.2 * dt;   // shown slowed (~4.5 RPM at 68 RPM)
    }

    if (!close && !escaping) {
      // --- orbit view: landing, Mann's camp, the blast, Mann flying up to the Endurance ---
      var ex = W * 0.5, ey = H * 0.26, er = Math.min(W, H) * 0.09;
      s45_ring(ex, ey, er, s45_vis.ring, false);
      marker(ex + er + 6, ey, C.amber, "Endurance", { dx: 10, dy: -8 });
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
      if (tau >= tKipp && tau < tExp) { // Mann's Ranger climbing to the Endurance
        var g2 = Math.max(0, Math.min(1, (tau - tKipp) / Math.max(1, tExp - tKipp)));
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

    if (close) {
      // --- the accident and the spin docking, seen along the spin axis ---
      var sp = sampleTrack(tr.spin_tau, [["er", tr.endurance_rpm], ["rr", tr.ranger_rpm], ["e", tr.error_deg]], tau);
      var errW = ((sp.e % 360) + 540) % 360 - 180;
      var latched = tau >= tLatch, broken = tau >= tExp;
      var cx = W * 0.5, cy = H * 0.47, R = Math.min(W, H) * 0.28;
      if (skyCrossed("s45exp", tau, tExp)) { FX.flash("#ffd7a8", 0.4); FX.shake(9); FX.ping(cx + R, cy, C.alarm); }
      if (skyCrossed("s45latch", tau, tLatch)) { FX.ping(cx, cy, C.el); FX.flash(C.el, 0.1); }
      if (tau < tExp) s45_ring(cx, cy, R, s45_vis.ring, false);
      else {
        s45_debris(cx, cy, R, s45_vis.ring, tau - tExp);
        s45_ring(cx, cy, R, s45_vis.ring, true);
      }
      // Cooper's craft at the hub, rolling to match
      var rangAng = s45_vis.ring - errW * Math.PI / 180;
      if (tau >= tExp + 60) {
        FX.craft("ranger", cx, cy, rangAng, 1.25, { engine: !latched && tau > tExp + 120, throttle: 0.4 });
        marker(cx + R * 0.32, cy - R * 0.32, C.ice, latched ? "Docked" : "Cooper", { dx: 10, dy: -8 });
      }
      s45_gauge(70, H * 0.36, 40, errW, latched);
      text("ENDURANCE " + sp.er.toFixed(1) + " RPM", 22, H * 0.36 + 40, { size: 11, color: C.amber, font: "IBM Plex Mono, monospace" });
      text("RANGER    " + sp.rr.toFixed(1) + " RPM", 22, H * 0.36 + 56, { size: 11, color: C.ice, font: "IBM Plex Mono, monospace" });
      var kin = tr.spin_docking ? tr.spin_docking.kinematics : null;
      readout([
        ["Endurance spin", sp.er.toFixed(1) + " RPM", sp.er > 1 ? C.alarm : C.el],
        ["Cooper's craft", sp.rr.toFixed(1) + " RPM", C.ice],
        ["Rim load at 68 RPM", (kin ? kin.centripetal_g.toFixed(0) : "165") + " g (approx ring)"],
        ["State", tau < tExp ? "docking attempt" : !latched ? "matching spin" : tau < tDespin ? "latched, despinning" : "spin stopped", latched ? C.el : C.amber]
      ]);
      note("Seen along the spin axis. Ring spin drawn slowed; the craft's angle relative to the ring is the PD model's phase error (ix_06). Times retimed, approx.");
      return;
    }

    // --- the pull-out: altitude vs time, then away toward Gargantua ---
    var esc = tr.escape;
    var ex2 = W * 0.5, frac = Math.max(0, Math.min(1, (tau - (tDespin + 300)) / Math.max(1, tEnd - tDespin - 300)));
    var ey2 = H * (0.42 - 0.25 * frac);
    s45_ring(ex2, ey2, Math.min(W, H) * (0.1 - 0.05 * frac), s45_vis.ring * 0.2, true);
    var engines = tau >= esc.burn_start_tau && tau < tEsc + 600;
    if (engines) FX.exhaust(ex2, ey2 + Math.min(W, H) * 0.08, -Math.PI / 2, 0.9, { color: C.amber, scale: 1.3 });
    marker(ex2 + 30, ey2, C.amber, frac > 0.3 ? "Endurance, to Gargantua" : "Endurance", { dx: 10, dy: -8 });
    var box = skyInset(14, H - 140, Math.min(230, W * 0.36), 126, "Pull-out altitude (ix_06)");
    var t0 = esc.tau[0], t1 = esc.tau[esc.tau.length - 1], a1 = 50;
    var X = function (t) { return box.x + (t - t0) / (t1 - t0) * box.w; };
    var Y = function (a) { return box.y + box.h - a / a1 * box.h; };
    polyline(esc.tau, esc.alt_km, X, Y, 0, esc.tau.length - 1, C.amber, 1.6);
    var sa = sampleTrack(esc.tau, [["a", esc.alt_km]], Math.min(tau, t1));
    FX.glowDot(X(Math.min(tau, t1)), Y(sa.a), 3, C.amber);
    text("min " + esc.min_alt_km.toFixed(1) + " km", X(esc.tau_min_alt), Y(esc.min_alt_km) + 14, { size: 10, color: C.muted, align: "center" });
    readout([
      ["Altitude", sa.a.toFixed(1) + " km"],
      ["Lowest point", esc.min_alt_km.toFixed(1) + " km (approx)"],
      ["Engines", engines ? "burning" : "off", engines ? C.amber : C.muted],
      ["Next", "slingshot around Gargantua", C.ice]
    ]);
    note("Docked craft pull the damaged Endurance out of a decaying orbit (illustrative model, ix_06), then it heads for Gargantua.");
  };

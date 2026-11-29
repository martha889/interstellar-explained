  // ---------- Scene: launch (40-launch.js) ----------
  var s40_prevTau = null;

  function s40_crossed(t, tau, prevTau) {
    if (!state.playing || prevTau === null || t == null) return false;
    var maxStep = 600 * Math.max(0.25, state.speed || 1);
    return prevTau < t && tau >= t && (tau - prevTau) <= maxStep;
  }

  function s40_pillTag(txt, x, y, col, align, bgAlpha) {
    if (!isFinite(x) || !isFinite(y)) return;
    ctx.save();
    ctx.font = "600 11px Barlow Condensed, Arial Narrow, sans-serif";
    var up = txt.toUpperCase();
    var tw = ctx.measureText(up).width;
    var padX = 5, bh = 15, bw = tw + padX * 2;
    var al = align || "left";
    var bx = al === "right" ? x - tw - padX : al === "center" ? x - tw * 0.5 - padX : x - padX;
    var by = y - 11;
    ctx.fillStyle = "rgba(10, 15, 24, " + (bgAlpha == null ? 0.84 : bgAlpha) + ")";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(bx, by, bw, bh, 3);
    else ctx.rect(bx, by, bw, bh);
    ctx.fill();
    ctx.strokeStyle = col;
    ctx.globalAlpha = 0.36;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
    text(up, x, y, {
      size: 11,
      weight: 600,
      color: col,
      font: "Barlow Condensed, Arial Narrow, sans-serif",
      align: al
    });
  }

  function s40_pinTag(txt, x, y, dx, dy, col, align) {
    var lx = x + dx, ly = y + dy;
    var al = align || "left";
    ctx.save();
    ctx.strokeStyle = col;
    ctx.globalAlpha = 0.45;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(lx + (al === "right" ? 2 : al === "center" ? 0 : -2), ly - 3.5);
    ctx.stroke();
    ctx.restore();
    s40_pillTag(txt, lx, ly, col, al, 0.84);
  }

  // Precompute curved-Earth-limb projection for the powered ascent (0..540 s)
  function s40_ensureAscentCache(tr) {
    if (tr._s40Asc) return tr._s40Asc;
    var asc = tr.ascent || tr;
    var taus = asc.tau || [0, 540];
    var drs = asc.downrange_km || [0, 1928];
    var alts = asc.alt_km || [0, 400];
    var spds = asc.speed || [0, 7679];
    var accs = asc.accel_g || [1.5, 0];
    var pits = asc.pitch_deg || [90, 0];

    var R_eff = 3600;     // visual curved-limb radius (km)
    var altExag = 3.15;   // vertical altitude exaggeration so 400 km orbit stands clear above limb
    var drMid = 1040;     // downrange center at apex of curved limb
    var n = taus.length;
    var wx = new Array(n);
    var wy = new Array(n);

    for (var i = 0; i < n; i++) {
      var th = (drs[i] - drMid) / R_eff;
      var r = R_eff + alts[i] * altExag;
      wx[i] = r * Math.sin(th);
      wy[i] = r * Math.cos(th) - R_eff;
    }

    // Waiting Endurance position ahead on the 400 km circular LEO arc
    var drEndurance = 2160;
    var thEnd = (drEndurance - drMid) / R_eff;
    var rLeo = R_eff + (tr.target_alt_km || 400) * altExag;

    tr._s40Asc = {
      tau: taus,
      dr: drs,
      alt: alts,
      spd: spds,
      acc: accs,
      pit: pits,
      wx: wx,
      wy: wy,
      R_eff: R_eff,
      altExag: altExag,
      drMid: drMid,
      rLeo: rLeo,
      endWx: rLeo * Math.sin(thEnd),
      endWy: rLeo * Math.cos(thEnd) - R_eff,
      endTh: thEnd
    };
    return tr._s40Asc;
  }

  function s40_drawCurvedLimb(cx, cy, rPx, labelText) {
    ctx.save();
    // Outer atmosphere airglow halo
    var ag = ctx.createRadialGradient(cx, cy, Math.max(1, rPx * 0.96), cx, cy, rPx + 46);
    ag.addColorStop(0, "rgba(25, 75, 155, 0.55)");
    ag.addColorStop(0.36, "rgba(72, 162, 250, 0.38)");
    ag.addColorStop(0.58, "rgba(110, 198, 255, 0.16)");
    ag.addColorStop(0.82, "rgba(50, 120, 220, 0.04)");
    ag.addColorStop(1, "rgba(20, 60, 140, 0)");
    ctx.fillStyle = ag;
    ctx.beginPath();
    ctx.arc(cx, cy, rPx + 46, -Math.PI * 0.85, -Math.PI * 0.15);
    ctx.closePath();
    ctx.fill();

    // Earth body disc below limb
    var eg = ctx.createLinearGradient(0, cy - rPx, 0, Math.min(H + 40, cy - rPx + 180));
    eg.addColorStop(0, "#153b6e");
    eg.addColorStop(0.28, "#0f294d");
    eg.addColorStop(0.75, "#0a1b34");
    eg.addColorStop(1, "#071224");
    ctx.fillStyle = eg;
    ctx.beginPath();
    ctx.arc(cx, cy, rPx, 0, Math.PI * 2);
    ctx.fill();

    // Subtle sunlit continent / cloud patches clipped to Earth limb
    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, rPx - 1, 0, Math.PI * 2);
    ctx.clip();
    var topY = cy - rPx;
    ctx.fillStyle = "rgba(46, 112, 92, 0.34)";
    ctx.beginPath();
    ctx.ellipse(cx - rPx * 0.24, topY + 26, rPx * 0.14, 14, -0.14, 0, Math.PI * 2);
    ctx.ellipse(cx + rPx * 0.12, topY + 34, rPx * 0.18, 16, 0.08, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "rgba(175, 215, 255, 0.14)";
    ctx.beginPath();
    ctx.ellipse(cx - rPx * 0.05, topY + 14, rPx * 0.22, 6, -0.03, 0, Math.PI * 2);
    ctx.ellipse(cx + rPx * 0.26, topY + 22, rPx * 0.16, 5, 0.09, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Bright cyan/ice atmospheric horizon rim
    ctx.strokeStyle = "#88ceff";
    ctx.globalAlpha = 0.78;
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.arc(cx, cy, rPx, -Math.PI * 0.82, -Math.PI * 0.18);
    ctx.stroke();

    ctx.strokeStyle = "#e0f4ff";
    ctx.globalAlpha = 0.45;
    ctx.lineWidth = 1.0;
    ctx.beginPath();
    ctx.arc(cx, cy, rPx + 2.5, -Math.PI * 0.78, -Math.PI * 0.22);
    ctx.stroke();

    if (labelText) {
      label(labelText, cx, Math.min(H - 14, cy - rPx + 26), C.muted, "center");
    }
    ctx.restore();
  }

  // Detailed rotating 12-module Endurance ring around central docking hub
  function s40_drawEnduranceDetail(x, y, rotAng, radPx, highlightHub) {
    if (typeof FX !== "undefined" && FX._mark) FX._mark(x, y, C.amber);
    var s = radPx / 26;
    ctx.save();
    ctx.translate(x, y);

    // Soft ambient spacecraft halo
    var halo = ctx.createRadialGradient(0, 0, 2, 0, 0, radPx * 1.65);
    halo.addColorStop(0, "rgba(242, 177, 60, 0.24)");
    halo.addColorStop(0.55, "rgba(108, 195, 255, 0.08)");
    halo.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(0, 0, radPx * 1.65, 0, Math.PI * 2);
    ctx.fill();

    ctx.rotate(rotAng);
    ctx.scale(s, s);
    ctx.lineJoin = "round";
    ctx.lineCap = "round";

    var ringR = 23.0;
    // 4 radial pressurized spoke tunnels
    for (var sp = 0; sp < 4; sp++) {
      var sa = sp * Math.PI * 0.5;
      ctx.save();
      ctx.rotate(sa);
      ctx.fillStyle = "#7a8da6";
      ctx.strokeStyle = "#0d121b";
      ctx.lineWidth = 0.9;
      ctx.fillRect(4.5, -1.6, ringR - 7.5, 3.2);
      ctx.strokeRect(4.5, -1.6, ringR - 7.5, 3.2);
      // Tunnel structural bands
      ctx.fillStyle = "#aac0dc";
      ctx.fillRect(9.5, -1.3, 2.0, 2.6);
      ctx.fillRect(14.5, -1.3, 2.0, 2.6);
      ctx.restore();
    }

    // Structural ring backbone
    ctx.strokeStyle = "#5c708a";
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.arc(0, 0, ringR, 0, Math.PI * 2);
    ctx.stroke();

    // 12 perimeter modules around the 64 m ring
    for (var m = 0; m < 12; m++) {
      var ma = (m / 12) * Math.PI * 2;
      var isEngine = (m % 3 === 0);
      ctx.save();
      ctx.translate(Math.cos(ma) * ringR, Math.sin(ma) * ringR);
      ctx.rotate(ma);
      ctx.fillStyle = isEngine ? C.amber : "#e8f0fa";
      ctx.strokeStyle = "#0b1018";
      ctx.lineWidth = 1.0;
      ctx.fillRect(-3.6, -4.6, 7.2, 9.2);
      ctx.strokeRect(-3.6, -4.6, 7.2, 9.2);

      // Solar / radiator dark inner panel + viewport glints
      ctx.fillStyle = isEngine ? "#293242" : "#3a4d66";
      ctx.fillRect(-2.1, -3.1, 2.2, 6.2);
      ctx.fillStyle = isEngine ? "#fff2c6" : C.ice;
      ctx.fillRect(0.8, -2.2, 1.2, 4.4);
      ctx.restore();
    }

    // Central axial docking hub
    ctx.fillStyle = "#dce6f4";
    ctx.strokeStyle = "#0b1018";
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.arc(0, 0, 5.4, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = highlightHub ? "#fff6d6" : C.amber;
    ctx.beginPath();
    ctx.arc(0, 0, 2.4, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function s40_drawSpentStage(x, y, ang, alpha, stageNum) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(ang);
    ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
    var w = stageNum === 1 ? 11 : 7.5;
    var h = stageNum === 1 ? 4.4 : 3.4;
    ctx.fillStyle = "#5b677a";
    ctx.fillRect(-w * 0.65, -h * 0.42, 2.2, h * 0.84);
    ctx.fillStyle = "#d8e3f2";
    ctx.strokeStyle = "#0d121b";
    ctx.lineWidth = 0.9;
    ctx.fillRect(-w * 0.5, -h * 0.5, w, h);
    ctx.strokeRect(-w * 0.5, -h * 0.5, w, h);
    ctx.fillStyle = C.amber;
    ctx.fillRect(w * 0.15, -h * 0.45, 1.8, h * 0.9);
    ctx.restore();
  }

  SCENES.launch = function (tau, dt) {
    var tr = (T && T.launch) || {};
    var orbitTau = (EV.orbit && EV.orbit.tau) || 540;
    var dockTau = (EV["endurance-dock"] && EV["endurance-dock"].tau) || 10800;
    var departTau = (EV["depart-earth"] && EV["depart-earth"].tau) || 21600;

    // Reset prevTau on large seek jumps
    var maxStep = 600 * Math.max(0.25, state.speed || 1);
    if (s40_prevTau !== null && (tau < s40_prevTau || (tau - s40_prevTau) > maxStep)) {
      s40_prevTau = tau;
    }

    // =========================================================================
    // SUB-PHASE 1: Powered 3-Stage Ascent over Curved Earth Limb (tau <= 565 s)
    // =========================================================================
    if (tau <= orbitTau + 25) {
      var asc = s40_ensureAscentCache(tr);
      var tauClamped = Math.max(0, Math.min(orbitTau, tau));
      var sA = sampleTrack(asc.tau, [
        ["wx", asc.wx],
        ["wy", asc.wy],
        ["alt", asc.alt],
        ["dr", asc.dr],
        ["spd", asc.spd],
        ["acc", asc.acc],
        ["pit", asc.pit]
      ], tauClamped);

      // Sky-to-space transition driven by altitude (0 .. 100 km)
      var spaceFrac = sstep(8, 95, sA.alt);
      var skyAlpha = (1 - spaceFrac) * 0.65;

      ctx.save();
      ctx.globalAlpha = 0.25 + 0.75 * spaceFrac;
      drawStars();
      ctx.restore();

      if (skyAlpha > 0.01) {
        ctx.save();
        var skyG = ctx.createLinearGradient(0, 0, 0, H);
        skyG.addColorStop(0, "rgba(10, 22, 48, " + (skyAlpha * 0.7) + ")");
        skyG.addColorStop(0.55, "rgba(26, 68, 128, " + (skyAlpha * 0.75) + ")");
        skyG.addColorStop(1, "rgba(74, 138, 204, " + (skyAlpha * 0.85) + ")");
        ctx.fillStyle = skyG;
        ctx.fillRect(0, 0, W, H);
        ctx.restore();
      }

      // Frame the ascent arc in the left/center so right-side readout & HUD strips are untouched
      var spanAsc = W < 560 ? 3700 : 3250;
      var vAsc = smooth({ cx: 420, cy: 520, span: spanAsc }, "launch-ascent", dt);
      var M = mapXf(vAsc);

      var earthCx = M.X(0);
      var earthCy = M.Y(-asc.R_eff);
      var earthR = asc.R_eff * M.s;

      // 1. Curved Earth limb & multi-layer atmosphere glow
      s40_drawCurvedLimb(earthCx, earthCy, earthR, "EARTH · NASA LAUNCH FACILITY");

      // 2. Kármán line (100 km) & Target 400 km LEO parking orbit arc
      var rKarmanPx = (asc.R_eff + 100 * asc.altExag) * M.s;
      ctx.save();
      ctx.strokeStyle = C.ice;
      ctx.globalAlpha = 0.18;
      ctx.lineWidth = 1;
      ctx.setLineDash([2, 6]);
      ctx.beginPath();
      ctx.arc(earthCx, earthCy, rKarmanPx, -Math.PI * 0.68, -Math.PI * 0.32);
      ctx.stroke();

      var rLeoPx = asc.rLeo * M.s;
      ctx.strokeStyle = C.amber;
      ctx.globalAlpha = 0.42;
      ctx.lineWidth = 1.3;
      ctx.setLineDash([5, 5]);
      ctx.beginPath();
      ctx.arc(earthCx, earthCy, rLeoPx, -Math.PI * 0.70, -Math.PI * 0.30);
      ctx.stroke();
      ctx.restore();

      var leoLblAng = -Math.PI * 0.56;
      var leoLx = earthCx + (rLeoPx + 10) * Math.cos(leoLblAng);
      var leoLy = earthCy + (rLeoPx + 10) * Math.sin(leoLblAng);
      if (leoLy > 62) {
        label("400 KM LEO TARGET ORBIT", leoLx, leoLy, C.amber, "center");
      }

      // 3. Launch pad & tower at liftoff point (asc.wx[0], asc.wy[0])
      var padX = M.X(asc.wx[0]), padY = M.Y(asc.wy[0]);
      ctx.save();
      ctx.fillStyle = "#5c6b80";
      ctx.fillRect(padX - 8, padY - 2, 16, 3);
      ctx.strokeStyle = "#c86450";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(padX - 6, padY - 2);
      ctx.lineTo(padX - 6, padY - 18);
      ctx.lineTo(padX - 3, padY - 18);
      ctx.lineTo(padX - 3, padY - 2);
      ctx.stroke();
      if (tauClamped < 35) {
        var uPad = tauClamped / 35;
        var pRad = 12 + uPad * 34;
        var pg = ctx.createRadialGradient(padX, padY - 2, 1, padX, padY - 2, pRad);
        pg.addColorStop(0, "rgba(255, 232, 185, " + ((1 - uPad) * 0.72).toFixed(2) + ")");
        pg.addColorStop(0.5, "rgba(242, 177, 60, " + ((1 - uPad) * 0.38).toFixed(2) + ")");
        pg.addColorStop(1, "rgba(200, 215, 235, 0)");
        ctx.fillStyle = pg;
        ctx.beginPath();
        ctx.ellipse(padX, padY - 2, pRad, 5 + uPad * 8, -0.25, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();

      // 4. Lower-atmosphere contrail smoke along Stage 1 boost
      if (sA.i > 1) {
        ctx.save();
        var maxSmoke = Math.min(sA.i, 95);
        for (var sm = 0; sm <= maxSmoke; sm += 3) {
          var age = tauClamped - asc.tau[sm];
          if (age < 0 || age > 260) continue;
          var uSm = age / 260;
          var sxSm = M.X(asc.wx[sm]), sySm = M.Y(asc.wy[sm]);
          var radSm = 2.8 + uSm * 10.5;
          ctx.fillStyle = age < 25 ? "#ffd280" : "#b8cbe0";
          ctx.globalAlpha = (1 - uSm) * (1 - uSm) * 0.22;
          ctx.beginPath();
          ctx.arc(sxSm + Math.sin(sm * 1.9) * uSm * 5, sySm + uSm * 3, radSm, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }

      // 5. Planned ascent path (dashed) + glowing FX.trail comet tail
      polyline(asc.wx, asc.wy, M.X, M.Y, 0, asc.wx.length - 1, C.ice, 1.1, [4, 5], 0.30);
      FX.trail(asc.wx, asc.wy, M.X, M.Y, 0, sA.i, sA.f, C.ice, { width: 2.5, tail: 68, baseAlpha: 0.32 });

      // 6. Waiting Endurance on the 400 km orbit arc ahead of insertion
      var endX = M.X(asc.endWx), endY = M.Y(asc.endWy);
      var endRot = reduceMotion ? 0.3 : (tau * 0.08);
      s40_drawEnduranceDetail(endX, endY, endRot, 15, false);
      s40_pillTag("ENDURANCE (400 KM LEO)", endX - 10, endY - 18, C.amber, "right", 0.82);

      // 7. Staging milestones from tr.stages & tumbling separated booster stages
      var stages = tr.stages || [];
      var secoTau = 390;
      for (var si = 0; si < stages.length; si++) {
        var st = stages[si];
        if (st.id === "seco") secoTau = st.tau;
        var qSt = sampleTrack(asc.tau, [["wx", asc.wx], ["wy", asc.wy], ["alt", asc.alt]], st.tau);
        var stX = M.X(qSt.wx), stY = M.Y(qSt.wy);

        if (s40_crossed(st.tau, tau, s40_prevTau)) {
          FX.ping(stX, stY, C.amber);
          if (st.id === "meco" || st.id === "seco" || st.id === "orbit") {
            FX.flash(C.amber, 0.10);
            FX.shake(2.6);
          }
        }

        if (tau >= st.tau) {
          var isOrb = st.id === "orbit";
          var stCol = isOrb ? C.amber : C.ice;
          FX.glowDot(stX, stY, isOrb ? 3.8 : 3.0, stCol);

          if (st.id === "liftoff") {
            s40_pinTag("LIFTOFF (T+0s)", stX, stY, 14, 14, C.amber, "left");
          } else if (st.id === "meco") {
            s40_pinTag("STAGE 1 MECO · 90 KM", stX, stY, 14, 8, C.amber, "left");
            var dtMeco = tau - st.tau;
            if (dtMeco > 0 && dtMeco < 140) {
              var u1 = dtMeco / 140;
              s40_drawSpentStage(stX - 6 - u1 * 18, stY + 8 + u1 * u1 * 38, -0.6 + dtMeco * 0.04, 1 - u1, 1);
            }
          } else if (st.id === "seco") {
            s40_pinTag("STAGE 2 SECO · 315 KM", stX, stY, -12, -16, C.amber, "right");
            var dtSeco = tau - st.tau;
            if (dtSeco > 0 && dtSeco < 130) {
              var u2 = dtSeco / 130;
              s40_drawSpentStage(stX - 8 - u2 * 24, stY + 7 + u2 * u2 * 30, -0.2 + dtSeco * 0.05, 1 - u2, 2);
            }
          } else if (st.id === "orbit") {
            s40_pinTag("LEO INSERTION · 400 KM", stX, stY, -14, -22, C.amber, "right");
          }
        }
      }

      // 8. Active vehicle (Rocket booster before SECO, Ranger after SECO)
      var px = M.X(sA.wx), py = M.Y(sA.wy);
      var i0 = Math.max(0, Math.min(asc.wx.length - 2, sA.i));
      var tanAng = Math.atan2(M.Y(asc.wy[i0 + 1]) - M.Y(asc.wy[i0]), M.X(asc.wx[i0 + 1]) - M.X(asc.wx[i0]));
      var localUpAng = Math.atan2(py - earthCy, px - earthCx);
      var padBlend = sstep(0, 18, tauClamped);
      var craftAng = localUpAng + (tanAng - localUpAng) * padBlend;

      var engineOn = tau < orbitTau;
      var thr = tau < 150 ? 1.15 : tau < secoTau ? 0.95 : (tau < orbitTau ? 0.65 : 0);
      var craftKind = tau < secoTau ? "rocket" : "ranger";
      if (engineOn) {
        FX.exhaust(px, py, craftAng, thr, { color: C.amber, scale: tau < 150 ? 1.25 : 0.95, offset: tau < secoTau ? 13 : 9.5 });
      }
      FX.craft(craftKind, px, py, craftAng, 1.12, { engine: false });

      var cName = tau < 150 ? "Ranger + Stage 1" : tau < secoTau ? "Ranger + Stage 2" : "Ranger 1";
      var mDx = sA.dr > 1350 ? -14 : 14;
      var mDy = sA.dr > 1350 ? 22 : -14;
      var mAl = sA.dr > 1350 ? "right" : "left";
      marker(px, py, C.ice, cName, { dx: mDx, dy: mDy, align: mAl });

      // At #orbit (tau >= 540), draw range vector dashed line from Ranger to waiting Endurance
      if (tau >= orbitTau - 5) {
        ctx.save();
        ctx.strokeStyle = C.amber;
        ctx.globalAlpha = 0.65;
        ctx.lineWidth = 1.2;
        ctx.setLineDash([3, 4]);
        ctx.beginPath();
        ctx.moveTo(px, py);
        ctx.lineTo(endX, endY);
        ctx.stroke();
        ctx.restore();
        s40_pillTag("CW RENDEZVOUS RANGE 3.29 KM →", (px + endX) * 0.5, Math.max(py, endY) + 30, C.amber, "center", 0.85);
      }

      s40_prevTau = tau;
      scaleBar(1 / M.s, "km");

      var stageStatus = tau < 150 ? "Stage 1 boost" : tau < secoTau ? "Stage 2 climb" : tau < orbitTau ? "OMS circularization" : "400 km LEO achieved";
      readout([
        ["Phase", stageStatus, tau >= orbitTau ? C.amber : C.ice],
        ["Altitude", (tau >= orbitTau ? 400.0 : sA.alt).toFixed(1) + " km"],
        ["Inertial speed", Math.round(sA.spd).toLocaleString("en-US") + " m/s"],
        ["Downrange", Math.round(sA.dr).toLocaleString("en-US") + " km"],
        ["Acceleration", (tau >= orbitTau ? 0 : sA.acc).toFixed(2) + " g", sA.acc > 3.0 ? C.amber : C.fg]
      ]);
      note("Ranger 1 three-stage gravity-turn ascent to a 400 km circular parking orbit (ix_01, approx vehicle). Vertical altitude scale & craft sizes exaggerated; separated stages illustrative.");
      return;
    }

    // =========================================================================
    // SUB-PHASE 2: Clohessy-Wiltshire LVLH Rendezvous & Docking (565 < tau <= 12600 s)
    // =========================================================================
    if (tau <= dockTau + 1800) {
      drawStars();

      var rdz = tr.rendezvous || {
        tau: tr.cw_tau || [540, 10800],
        x_m: tr.x_m || [-3200, 0],
        y_m: tr.y_m || [-750, 0],
        range_m: tr.range_m || [3286.7, 0],
        range_rate: tr.range_rate || [0, 0],
        marks: tr.cw_marks || {}
      };
      var marks = rdz.marks || tr.cw_marks || {};
      var tauRdz = Math.max(orbitTau, Math.min(dockTau, tau));
      var sR = sampleTrack(rdz.tau, [
        ["x", rdz.x_m],
        ["y", rdz.y_m],
        ["rng", rdz.range_m],
        ["rr", rdz.range_rate]
      ], tauRdz);
      var docked = tau >= dockTau;

      // Keep the entire CW trajectory (-3419..0 m) framed cleanly left-of-center
      // so the Endurance at (0,0) sits clear of right-hand readout & HUD strips
      var spanRdz = W < 560 ? 5500 : 4650;
      var vRdz = smooth({ cx: -1220, cy: 50, span: spanRdz }, "launch-rdz", dt);
      var M2 = mapXf(vRdz);

      // 1. Curved Earth limb 400 km below in the background (illustrative horizon)
      var limbR = Math.max(920, W * 1.95);
      var limbCx = W * 0.44;
      var limbCy = H * 0.85 + limbR;
      s40_drawCurvedLimb(limbCx, limbCy, limbR, "EARTH · 400 KM BELOW (NADIR −R-BAR)");

      var ex = M2.X(0), ey = M2.Y(0);

      // 2. LVLH V-bar & R-bar reference axes & range rings centered on Endurance hub (0,0)
      ctx.save();
      ctx.strokeStyle = C.line;
      ctx.globalAlpha = 0.45;
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 6]);
      ctx.beginPath();
      ctx.moveTo(20, ey);
      ctx.lineTo(Math.min(W - 195, ex + 90), ey);
      ctx.moveTo(ex, 64);
      ctx.lineTo(ex, H - 64);
      ctx.stroke();

      // Concentric range rings at 1 km, 2 km, 3 km
      [1000, 2000, 3000].forEach(function (rm) {
        var rRingPx = rm * M2.s;
        ctx.strokeStyle = C.ice;
        ctx.globalAlpha = 0.12;
        ctx.beginPath();
        ctx.arc(ex, ey, rRingPx, Math.PI * 0.58, Math.PI * 1.42);
        ctx.stroke();
        var rLx = ex - rRingPx;
        if (rLx > 35 && ey + 14 < H - 55) {
          text((rm / 1000) + " km", rLx + 4, ey + 13, { size: 9.5, font: "IBM Plex Mono, monospace", color: C.faint });
        }
      });
      ctx.restore();

      text("V-BAR (ALONG-TRACK ORBITAL VELOCITY →)", Math.max(24, ex - 3300 * M2.s), ey + 15, {
        size: 10,
        weight: 600,
        font: "Barlow Condensed, Arial Narrow, sans-serif",
        color: C.faint
      });
      text("+R-BAR (ZENITH ↑)", ex - 6, Math.max(66, ey - 1020 * M2.s), {
        size: 10,
        weight: 600,
        font: "Barlow Condensed, Arial Narrow, sans-serif",
        color: C.faint,
        align: "right"
      });

      // 3. Clohessy-Wiltshire trajectory curve + FX.trail comet tail
      polyline(rdz.x_m, rdz.y_m, M2.X, M2.Y, 0, rdz.x_m.length - 1, C.ice, 1.2, [4, 5], 0.32);
      FX.trail(rdz.x_m, rdz.y_m, M2.X, M2.Y, 0, sR.i, sR.f, C.ice, { width: 2.5, tail: 75, baseAlpha: 0.34 });

      // 4. CW burn & approach gate milestones from rdz.marks
      var markDefs = [
        { key: "ti_burn", label: "TI BURN (−3.2 km, −0.75 km)", dx: 12, dy: 15, align: "left", col: C.amber },
        { key: "midcourse", label: "MIDCOURSE PHASING (+0.84 km R-BAR)", dx: -8, dy: -12, align: "right", col: C.ice },
        { key: "braking_gate", label: "V-BAR GATE (−180 m)", dx: -10, dy: 22, align: "right", col: C.amber },
        { key: "final_approach", label: "FINAL APPROACH", dx: -8, dy: -16, align: "right", col: C.ice }
      ];
      for (var mi = 0; mi < markDefs.length; mi++) {
        var md = markDefs[mi];
        var mTau = marks[md.key];
        if (mTau == null) continue;
        var qM = sampleTrack(rdz.tau, [["x", rdz.x_m], ["y", rdz.y_m]], mTau);
        var mx = M2.X(qM.x), my = M2.Y(qM.y);

        if (s40_crossed(mTau, tau, s40_prevTau)) {
          FX.ping(mx, my, md.col);
          if (md.key === "ti_burn" || md.key === "braking_gate") FX.flash(C.amber, 0.09);
        }

        if (tau >= mTau) {
          FX.glowDot(mx, my, 3.2, md.col);
          // Skip final_approach label once docked so hub badge has total clarity
          if (!(md.key === "final_approach" && docked)) {
            s40_pinTag(md.label, mx, my, md.dx, md.dy, md.col, md.align);
          }
        }
      }

      // One-shot docking trigger
      if (s40_crossed(dockTau, tau, s40_prevTau)) {
        FX.ping(ex, ey, C.amber);
        FX.flash(C.amber, 0.18);
        FX.shake(3.4);
      }

      // 5. Rotating 12-module Endurance ring at (0, 0)
      var rotEnd = reduceMotion ? 0.25 : (tau * 0.042);
      s40_drawEnduranceDetail(ex, ey, rotEnd, 27, docked);
      s40_pillTag("ENDURANCE (12-MODULE RING)", ex, ey - 36, C.amber, "center", 0.86);

      // 6. Ranger closing along CW trajectory or docked at central hub
      var rx = M2.X(sR.x), ry = M2.Y(sR.y);
      if (!docked) {
        var j0 = Math.max(0, Math.min(rdz.x_m.length - 2, sR.i));
        var pathAng = Math.atan2(M2.Y(rdz.y_m[j0 + 1]) - M2.Y(rdz.y_m[j0]), M2.X(rdz.x_m[j0 + 1]) - M2.X(rdz.x_m[j0]));
        var inGate = marks.braking_gate && tau >= marks.braking_gate;
        var rAng = inGate ? 0 : pathAng;

        // Thruster plumes at TI burn, midcourse, and braking gate
        var tiBurnOn = tau >= orbitTau && tau < orbitTau + 280;
        var mcBurnOn = marks.midcourse && Math.abs(tau - marks.midcourse) < 220;
        var brkBurnOn = inGate && (Math.floor(tau / 45) % 2 === 0);

        if (tiBurnOn || mcBurnOn) {
          FX.exhaust(rx, ry, rAng, 0.85, { color: C.amber, scale: 0.9, offset: 8 });
        } else if (brkBurnOn) {
          // Forward RCS braking puff opposing closure toward Endurance
          FX.exhaust(rx + 8, ry, Math.PI, 0.55, { nozzleAngle: true, color: C.amber, scale: 0.65, offset: 0 });
        }

        // Line-of-sight radar range line to Endurance hub
        ctx.save();
        ctx.strokeStyle = inGate ? C.amber : C.ice;
        ctx.globalAlpha = 0.35;
        ctx.lineWidth = 1.1;
        ctx.setLineDash([3, 4]);
        ctx.beginPath();
        ctx.moveTo(rx, ry);
        ctx.lineTo(ex, ey);
        ctx.stroke();
        ctx.restore();

        FX.craft("ranger", rx, ry, rAng, 1.05, { engine: false });
        var rLblDy = sR.y > 400 ? -16 : 22;
        var rLblAl = sR.x > -600 ? "right" : "left";
        var rLblDx = rLblAl === "right" ? -12 : 12;
        marker(rx, ry, C.ice, "Ranger 1 (" + (sR.rng >= 1000 ? (sR.rng / 1000).toFixed(2) + " km" : Math.round(sR.rng) + " m") + ")", {
          dx: rLblDx,
          dy: rLblDy,
          align: rLblAl
        });
      } else {
        // Docked at Endurance central hub: draw Ranger latched at center + docking flash rings
        FX.craft("ranger", ex - 3, ey, 0, 0.88, { engine: false });

        var dtDock = Math.max(0, tau - dockTau);
        var pulsePhase = reduceMotion ? 0.35 : ((performance.now() * 0.0014) % 1);
        ctx.save();
        // Glowing golden docking flash halo at hub
        var dg = ctx.createRadialGradient(ex, ey, 2, ex, ey, 46);
        dg.addColorStop(0, "rgba(255, 246, 210, 0.72)");
        dg.addColorStop(0.4, "rgba(242, 177, 60, 0.34)");
        dg.addColorStop(1, "rgba(242, 177, 60, 0)");
        ctx.fillStyle = dg;
        ctx.beginPath();
        ctx.arc(ex, ey, 46, 0, Math.PI * 2);
        ctx.fill();

        // Concentric expanding lock confirmation rings (always visible at #endurance-dock)
        ctx.strokeStyle = C.amber;
        ctx.lineWidth = 1.8;
        ctx.globalAlpha = 0.75 * (1 - pulsePhase * 0.5);
        ctx.beginPath();
        ctx.arc(ex, ey, 16 + pulsePhase * 22, 0, Math.PI * 2);
        ctx.stroke();

        ctx.strokeStyle = "#fff6d6";
        ctx.lineWidth = 1.3;
        ctx.globalAlpha = 0.65;
        ctx.beginPath();
        ctx.arc(ex, ey, 12, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();

        s40_pillTag("HARD DOCK · RANGER LATCHED AT HUB (0.0 m)", ex, ey + 44, C.amber, "center", 0.90);
      }

      s40_prevTau = tau;
      scaleBar(1 / M2.s, "m");

      var rngStr = docked ? "0.0 m (DOCKED)" : (sR.rng >= 1000 ? (sR.rng / 1000).toFixed(2) + " km" : sR.rng.toFixed(1) + " m");
      var rrStr = docked ? "0.00 m/s" : (sR.rr <= 0 ? (-sR.rr).toFixed(2) + " m/s closing" : "+" + sR.rr.toFixed(2) + " m/s");
      readout([
        ["Frame", "Endurance LVLH (400 km)"],
        ["Range to hub", rngStr, docked ? C.amber : C.ice],
        ["Range rate", rrStr],
        ["V-bar / R-bar", (docked ? "0 / 0 m" : Math.round(sR.x) + " / " + (sR.y >= 0 ? "+" : "") + Math.round(sR.y) + " m")],
        ["Orbital speed", "7.67 km/s"]
      ]);
      note("Clohessy–Wiltshire LVLH rendezvous in 400 km LEO (ix_01, approx): V-bar along orbital track, R-bar radial. Trajectory to scale in metres; Endurance 12-module ring & Earth limb illustrative.");
      return;
    }

    // =========================================================================
    // SUB-PHASE 3: Trans-Saturn Departure Burn from LEO (12600 < tau < 21600 s)
    // =========================================================================
    drawStars();
    var rE = tr.r_earth_km || 6371;
    var rLeo = rE + (tr.target_alt_km || 400);
    var uDep = Math.max(0, Math.min(1, (tau - (dockTau + 1800)) / Math.max(1, departTau - (dockTau + 1800))));
    var uSmooth = uDep * uDep * (3 - 2 * uDep);

    // Camera pulls back smoothly as the Endurance accelerates along its hyperbolic escape arc
    var vDep = smooth({
      cx: 1200 + uSmooth * 2200,
      cy: 600 + uSmooth * 1400,
      span: 19500 + uSmooth * 5500
    }, "launch-depart", dt);
    var M3 = mapXf(vDep);

    // 1. Earth & 400 km circular LEO parking orbit
    body(M3.X(0), M3.Y(0), rE * M3.s, C.earth, "Earth");

    ctx.save();
    ctx.strokeStyle = C.ice;
    ctx.globalAlpha = 0.28;
    ctx.lineWidth = 1.2;
    ctx.setLineDash([4, 5]);
    ctx.beginPath();
    ctx.arc(M3.X(0), M3.Y(0), rLeo * M3.s, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    // 2. Build hyperbolic escape arc tangent to 400 km LEO at perigee angle -35 deg
    if (!tr._s40DepArc) {
      var nPts = 90;
      var dxArr = new Array(nPts);
      var dyArr = new Array(nPts);
      var phi0 = -0.62;
      var eHyp = 1.48;
      var pHyp = rLeo * (1 + eHyp);
      for (var k = 0; k < nPts; k++) {
        var nu = (k / (nPts - 1)) * 1.18; // true anomaly from perigee
        var rH = pHyp / (1 + eHyp * Math.cos(nu));
        var angH = phi0 + nu;
        dxArr[k] = rH * Math.cos(angH);
        dyArr[k] = rH * Math.sin(angH);
      }
      tr._s40DepArc = { x: dxArr, y: dyArr, n: nPts };
    }
    var depArc = tr._s40DepArc;
    var fIdx = uSmooth * (depArc.n - 1);
    var iHead = Math.min(depArc.n - 2, Math.floor(fIdx));
    var fHead = fIdx - iHead;

    polyline(depArc.x, depArc.y, M3.X, M3.Y, 0, depArc.n - 1, C.amber, 1.2, [5, 5], 0.34);
    FX.trail(depArc.x, depArc.y, M3.X, M3.Y, 0, iHead, fHead, C.amber, { width: 2.6, tail: 45, baseAlpha: 0.32 });

    // Perigee ignition marker
    var igX = M3.X(depArc.x[0]), igY = M3.Y(depArc.y[0]);
    FX.glowDot(igX, igY, 3.4, C.amber);
    s40_pinTag("TSI PERIGEE IGNITION (400 KM LEO)", igX, igY, -10, 20, C.amber, "right");

    // Current position & heading along escape trajectory
    var wxNow = depArc.x[iHead] + (depArc.x[iHead + 1] - depArc.x[iHead]) * fHead;
    var wyNow = depArc.y[iHead] + (depArc.y[iHead + 1] - depArc.y[iHead]) * fHead;
    var px3 = M3.X(wxNow), py3 = M3.Y(wyNow);
    var ang3 = Math.atan2(M3.Y(depArc.y[iHead + 1]) - M3.Y(depArc.y[iHead]), M3.X(depArc.x[iHead + 1]) - M3.X(depArc.x[iHead]));

    // Main engine exhaust plume during departure burn
    FX.exhaust(px3, py3, ang3, 1.25, { color: C.amber, scale: 1.4, offset: 15 });
    s40_drawEnduranceDetail(px3, py3, reduceMotion ? 0.4 : (tau * 0.045), 18, true);
    marker(px3, py3, C.amber, "Endurance + Ranger (TSI Burn)", { dx: 16, dy: -16, align: "left" });

    var tipX = M3.X(depArc.x[depArc.n - 1]), tipY = M3.Y(depArc.y[depArc.n - 1]);
    if (tipY > 56 && tipX < W - 190) {
      s40_pillTag("TO SATURN HYPERBOLA (v_∞ = 14.38 km/s) →", tipX, tipY - 10, C.amber, "center", 0.85);
    }

    s40_prevTau = tau;
    scaleBar(1 / M3.s, "km");

    var rNowKm = Math.hypot(wxNow, wyNow);
    var altDepKm = Math.max(400, rNowKm - rE);
    var dvTotal = (T.solar && T.solar.dv_from_leo_kms) || 9.93;
    var dvNow = dvTotal * uSmooth;
    var spdNow = 7.67 + dvNow * 0.92;

    readout([
      ["Maneuver", "Trans-Saturn burn", C.amber],
      ["Altitude", Math.round(altDepKm).toLocaleString("en-US") + " km"],
      ["Inertial speed", spdNow.toFixed(2) + " km/s", C.amber],
      ["Burn Δv", dvNow.toFixed(2) + " / " + dvTotal.toFixed(2) + " km/s"],
      ["Escape C3", "206.7 km²/s²", C.ice]
    ]);
    note("Endurance fires its trans-Saturn injection burn from 400 km LEO (Δv ≈ 10.3 km/s, v_∞ = 14.38 km/s) onto the fast 2-year Saturn hyperbola (departure arc illustrative, craft not to scale).");
  };

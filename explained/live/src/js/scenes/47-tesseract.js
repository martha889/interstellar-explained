  // ---------- Scene: tesseract (47-tesseract.js) ----------
  var s47_prevTau = null;

  function s47_crossed(tEv, tau, prevTau) {
    if (!state.playing || prevTau === null || tEv == null) return false;
    var dp = tauToPlay(tau) - tauToPlay(prevTau);
    return prevTau < tEv && tau >= tEv && dp > 0 && dp < 0.85 * (state.speed || 1);
  }

  // Exact SO(4) rotation + 4-D -> 3-D -> 2-D perspective projection matching ix_08_tesseract.py
  function s47_projectVertices(verts, axw, ayw, azw, rp, collapseFactor) {
    var d4 = (rp && rp.d4) || 3.2;
    var d3 = (rp && rp.d3) || 4.0;
    var pitch = (rp && rp.pitch_rad) || 0.38;
    var yaw = (rp && rp.yaw_rad) || 0.52;

    var cx = Math.cos(axw), sx = Math.sin(axw);
    var cy = Math.cos(ayw), sy = Math.sin(ayw);
    var cz = Math.cos(azw), sz = Math.sin(azw);
    var cp = Math.cos(pitch), sp = Math.sin(pitch);
    var cy3 = Math.cos(yaw), sy3 = Math.sin(yaw);
    var cf = collapseFactor == null ? 1 : collapseFactor;

    var out = new Array(verts.length);
    for (var i = 0; i < verts.length; i++) {
      var v = verts[i];
      var x0 = v[0], y0 = v[1], z0 = v[2], w0 = v[3];

      // R_xw
      var x1 = cx * x0 - sx * w0;
      var w1 = sx * x0 + cx * w0;
      // R_yw
      var y2 = cy * y0 - sy * w1;
      var w2 = sy * y0 + cy * w1;
      // R_zw
      var z3 = cz * z0 - sz * w2;
      var w3 = sz * z0 + cz * w2;

      // Apply collapse contraction during tesseract-close
      var s4 = d4 / (d4 - w3 * cf);
      var X3 = x1 * s4 * cf;
      var Y3 = y2 * s4 * cf;
      var Z3 = z3 * s4 * cf;

      // 3-D viewing orientation (yaw then pitch)
      var rx = cy3 * X3 + sy3 * Z3;
      var rz1 = -sy3 * X3 + cy3 * Z3;
      var ry = cp * Y3 - sp * rz1;
      var rz2 = sp * Y3 + cp * rz1;

      var s3 = d3 / (d3 - rz2);
      out[i] = {
        x: rx * s3,
        y: ry * s3,
        w: w3,
        z3: rz2,
        s4: s4,
        s3: s3,
        origW: w0
      };
    }
    return out;
  }

  function s47_buildMorseMeta(tr) {
    if (tr._s47Meta) return tr._s47Meta;
    var ws = tr.watch_signal || {};
    var sched = tr.morse_stay || ws.morse || [];
    var totalUnits = ws.total_units || 35;
    var unitS = ws.unit_s || 0.45;

    // Group active pulses into the 4 letters of "STAY": S (...), T (-), A (.-), Y (- set)
    var letterGroups = [
      { ch: "S", code: "· · ·", u0: 0, u1: 5 },
      { ch: "T", code: "—", u0: 8, u1: 11 },
      { ch: "A", code: "· —", u0: 14, u1: 19 },
      { ch: "Y", code: "— · — —", u0: 22, u1: 35 }
    ];

    var segments = [];
    var curU = 0;
    var pulseIdx = 0;
    for (var i = 0; i < sched.length; i++) {
      var item = sched[i];
      var on = typeof item.on === "boolean" ? item.on : !!item[0];
      var units = item.units != null ? item.units : item[1];
      segments.push({
        on: on,
        units: units,
        u0: curU,
        u1: curU + units,
        t0: curU * unitS,
        t1: (curU + units) * unitS,
        pulseIndex: on ? pulseIdx : -1,
        kind: on ? (units > 1 ? "DASH" : "DOT") : "GAP"
      });
      if (on) pulseIdx++;
      curU += units;
    }

    tr._s47Meta = {
      totalUnits: curU || totalUnits,
      unitS: unitS,
      totalDurS: (curU || totalUnits) * unitS,
      segments: segments,
      letterGroups: letterGroups
    };
    return tr._s47Meta;
  }

  SCENES.tesseract = function (tau, dt) {
    var tr = (T && T.tesseract) || {};
    drawStars();

    var meta = s47_buildMorseMeta(tr);
    var verts = tr.vertices || (tr.tesseract_edges && tr.tesseract_edges.vertices) || [];
    var edges = tr.edges || (tr.tesseract_edges && tr.tesseract_edges.edges) || [];
    var rp = tr.rotation_params || {};
    var ws = tr.watch_signal || {};

    var tHoriz = (EV.horizon && EV.horizon.tau) || (tr.tau && tr.tau[0]) || 68973770.6;
    var tTess = (EV.tesseract && EV.tesseract.tau) || (tHoriz + 300);
    var tWatch = (EV.watch && EV.watch.tau) || (tHoriz + 2100);
    var tClose = (EV["tesseract-close"] && EV["tesseract-close"].tau) || (tHoriz + 3300);
    var tRescue = (EV.rescue && EV.rescue.tau) || (tr.tau && tr.tau[tr.tau.length - 1]) || (tClose + 86400);

    // 1. Interpolate SO(4) angles from precomputed tr.frames + smooth playback phase so each milestone has a rich pose
    var axw = 0.45, ayw = 0.28, azw = 0.18;
    if (tr.frames && tr.frames.length > 1 && tr.tau && tr.tau.length === tr.frames.length) {
      var bi = bsearch(tr.tau, tau);
      if (bi < 0) bi = 0;
      var bj = Math.min(bi + 1, tr.frames.length - 1);
      var bf = bj === bi ? 0 : Math.max(0, Math.min(1, (tau - tr.tau[bi]) / Math.max(1e-6, tr.tau[bj] - tr.tau[bi])));
      var f0 = tr.frames[bi], f1 = tr.frames[bj];
      axw = f0.a_xw + (f1.a_xw - f0.a_xw) * bf;
      ayw = f0.a_yw + (f1.a_yw - f0.a_yw) * bf;
      azw = f0.a_zw + (f1.a_zw - f0.a_zw) * bf;
    }
    // Add smooth rotation progression across the active tesseract events [horizon .. tesseract-close]
    var uActive = Math.max(0, Math.min(1, (tau - tHoriz) / Math.max(1, tClose - tHoriz)));
    axw += 0.38 + uActive * 1.65;
    ayw += 0.18 + uActive * 1.12;
    azw += 0.10 + uActive * 0.74;

    // Collapse factor when the tesseract folds closed after tesseract-close
    var collapseU = 0;
    if (tau >= tClose) {
      collapseU = Math.max(0, Math.min(0.68, (tau - tClose) / Math.max(1, (tRescue - tClose) * 0.15)));
    }
    var collapseFactor = 1 - collapseU * 0.52;

    var v = smooth({ cx: 0, cy: -0.22, span: W < 540 ? 6.6 : 5.8 }, "tesseract", dt);
    var M = mapXf(v);

    var cx0 = M.X(0), cy0 = M.Y(0.18);

    // 2. Determine live Morse watch signal state (from ws.pulse_start_tau / pulse_end_tau)
    var inWatchWindow = tau >= tWatch && tau <= tClose;
    var uMorse = 0;
    if (inWatchWindow) {
      uMorse = (tau - tWatch) / Math.max(1e-6, tClose - tWatch);
      // Right at #watch (tau === tWatch), place cursor slightly inside first dot pulse so static screenshot shows active twitch
      if (uMorse < 0.006) uMorse = 0.008;
    } else if (tau < tWatch) {
      // Before watch event: Cooper pushes "STAY" across the bookshelf timeline strands
      uMorse = ((tau - tHoriz) / Math.max(1, tWatch - tHoriz)) % 1;
      if (Math.abs(tau - tTess) < 5) uMorse = 0.26; // on 'T' dash at #tesseract
    } else {
      uMorse = 1.0;
    }
    uMorse = Math.max(0, Math.min(1, uMorse));
    var curUnit = uMorse * meta.totalUnits;
    var curTimeS = uMorse * meta.totalDurS;

    // Find current interval in Morse schedule
    var curSeg = meta.segments[0];
    for (var si = 0; si < meta.segments.length; si++) {
      var sg = meta.segments[si];
      if (curUnit >= sg.u0 && curUnit <= sg.u1) {
        curSeg = sg;
        break;
      }
    }
    var pulseOn = !!(curSeg && curSeg.on && uMorse < 0.999);

    // Trigger one-shot pings on event crossings and Morse pulse starts
    if (s47_crossed(tTess, tau, s47_prevTau)) {
      FX.ping(cx0, cy0, C.amber);
      FX.flash(C.amber, 0.10);
    }
    if (s47_crossed(tWatch, tau, s47_prevTau)) {
      FX.ping(cx0, cy0, C.amber);
      FX.flash(C.amber, 0.14);
    }
    if (s47_crossed(tClose, tau, s47_prevTau)) {
      FX.ping(cx0, cy0, C.ice);
      FX.flash(C.ice, 0.16);
      FX.shake(3.2);
    }
    if (ws.pulse_start_tau && state.playing) {
      for (var pi = 0; pi < ws.pulse_start_tau.length; pi++) {
        if (s47_crossed(ws.pulse_start_tau[pi], tau, s47_prevTau)) {
          FX.ping(cx0, cy0, C.amber);
          break;
        }
      }
    }
    s47_prevTau = tau;

    // 3. Ambient 5-D bulk background grid & receding horizon portal glow at #horizon
    var dpHoriz = tauToPlay(tau) - tauToPlay(tHoriz);
    if (dpHoriz >= -0.1 && dpHoriz < 4.5) {
      var hAlpha = Math.max(0, 1 - dpHoriz / 4.5) * 0.36;
      var hg = ctx.createRadialGradient(cx0, cy0, 8, cx0, cy0, Math.min(W, H) * 0.46);
      hg.addColorStop(0, "rgba(255, 92, 92, " + hAlpha.toFixed(3) + ")");
      hg.addColorStop(0.5, "rgba(242, 177, 60, " + (hAlpha * 0.5).toFixed(3) + ")");
      hg.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.save();
      ctx.fillStyle = hg;
      ctx.beginPath();
      ctx.arc(cx0, cy0, Math.min(W, H) * 0.46, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Soft golden-blue bulk core glow behind the hypercube
    var bgGlow = ctx.createRadialGradient(cx0, cy0, 4, cx0, cy0, Math.min(W, H) * 0.42);
    bgGlow.addColorStop(0, pulseOn ? "rgba(242, 177, 60, 0.18)" : "rgba(108, 195, 255, 0.11)");
    bgGlow.addColorStop(0.55, "rgba(242, 177, 60, 0.05)");
    bgGlow.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.save();
    ctx.fillStyle = bgGlow;
    ctx.beginPath();
    ctx.arc(cx0, cy0, Math.min(W, H) * 0.42, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // 4. Project the 16 4-D hypercube vertices to 2-D screen coordinates
    var pts = s47_projectVertices(verts, axw, ayw, azw, rp, collapseFactor);
    var scr = new Array(pts.length);
    for (var vi = 0; vi < pts.length; vi++) {
      scr[vi] = {
        x: M.X(pts[vi].x),
        y: M.Y(pts[vi].y + 0.18),
        w: pts[vi].w,
        z3: pts[vi].z3,
        s4: pts[vi].s4,
        origW: pts[vi].origW
      };
    }

    // 5. Render receding "bookshelf" timeline lattice strands across the 4-D hypercube planes
    // Connect parallel shelf pairs across the w (bulk timeline) and y (shelf row) axes
    ctx.save();
    for (var a = 0; a < 8; a++) {
      var b = a | 8; // corresponding vertex across the 4th dimension w (-1 -> +1)
      var pA = scr[a], pB = scr[b];
      // Extended perspective timeline ray receding outward into the bulk
      var dxW = pB.x - pA.x, dyW = pB.y - pA.y;
      ctx.strokeStyle = C.amber;
      ctx.globalAlpha = 0.11;
      ctx.lineWidth = 0.9;
      ctx.beginPath();
      ctx.moveTo(pA.x - dxW * 0.55, pA.y - dyW * 0.55);
      ctx.lineTo(pB.x + dxW * 0.55, pB.y + dyW * 0.55);
      ctx.stroke();
    }

    // Draw "bookshelf" horizontal timeline planks & vertical "book-spine" worldline ribs between w=-1 and w=+1
    var shelfSteps = 5;
    for (var zBit = 0; zBit < 2; zBit++) {
      for (var yBit = 0; yBit < 2; yBit++) {
        var i00 = (zBit << 2) | (yBit << 1) | 0; // x=-1, w=-1
        var i10 = (zBit << 2) | (yBit << 1) | 1; // x=+1, w=-1
        var i01 = i00 | 8;                       // x=-1, w=+1
        var i11 = i10 | 8;                       // x=+1, w=+1

        for (var sk = 1; sk < shelfSteps; sk++) {
          var us = sk / shelfSteps;
          var lx0 = scr[i00].x + (scr[i01].x - scr[i00].x) * us;
          var ly0 = scr[i00].y + (scr[i01].y - scr[i00].y) * us;
          var lx1 = scr[i10].x + (scr[i11].x - scr[i10].x) * us;
          var ly1 = scr[i10].y + (scr[i11].y - scr[i10].y) * us;

          ctx.strokeStyle = us > 0.5 ? C.amber : C.ice;
          ctx.globalAlpha = 0.14 + 0.10 * us;
          ctx.lineWidth = 0.9;
          ctx.beginPath();
          ctx.moveTo(lx0, ly0);
          ctx.lineTo(lx1, ly1);
          ctx.stroke();

          // Vertical book-spine worldline striations along each shelf
          var nSpines = 8;
          ctx.beginPath();
          for (var spk = 1; spk < nSpines; spk++) {
            var vsp = spk / nSpines;
            var sx0 = lx0 + (lx1 - lx0) * vsp;
            var sy0 = ly0 + (ly1 - ly0) * vsp;
            var spineH = (4 + 5 * us) * ((spk * 3) % 2 === 0 ? 1 : 0.72);
            ctx.moveTo(sx0, sy0 - spineH);
            ctx.lineTo(sx0, sy0 + spineH);
          }
          ctx.globalAlpha = (0.12 + 0.10 * us) * (pulseOn ? 1.35 : 1.0);
          ctx.stroke();
        }
      }
    }
    ctx.restore();

    // 6. Draw the 32 primary 4-D hypercube edges from tr.edges, sorted back-to-front by 4-D depth w
    var edgeList = [];
    for (var ei = 0; ei < edges.length; ei++) {
      var ePair = edges[ei];
      var ia = ePair[0], ib = ePair[1];
      var xor = ia ^ ib;
      var bit = xor === 8 ? 3 : xor === 4 ? 2 : xor === 2 ? 1 : 0;
      edgeList.push({
        ia: ia,
        ib: ib,
        bit: bit,
        wMean: 0.5 * (scr[ia].w + scr[ib].w),
        s4Mean: 0.5 * (scr[ia].s4 + scr[ib].s4)
      });
    }
    edgeList.sort(function (a, b) { return a.wMean - b.wMean; });

    ctx.save();
    for (var k = 0; k < edgeList.length; k++) {
      var ed = edgeList[k];
      var pa = scr[ed.ia], pb = scr[ed.ib];
      var isWEdge = ed.bit === 3; // 4th-dimension bulk connector edge
      var isFrontW = ed.wMean >= 0;
      var col = isWEdge ? C.amber : (isFrontW ? C.amber : C.ice);
      var baseW = isWEdge ? 2.1 : (isFrontW ? 1.65 : 1.15);
      var alpha = isWEdge ? 0.82 : (isFrontW ? 0.70 : 0.42);

      // Soft outer glow on foreground and w-axis bulk edges
      if (isWEdge || isFrontW) {
        ctx.strokeStyle = col;
        ctx.lineWidth = baseW * 3.0;
        ctx.globalAlpha = alpha * (pulseOn && isWEdge ? 0.28 : 0.16);
        ctx.beginPath();
        ctx.moveTo(pa.x, pa.y);
        ctx.lineTo(pb.x, pb.y);
        ctx.stroke();
      }

      ctx.strokeStyle = col;
      ctx.lineWidth = baseW;
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      ctx.moveTo(pa.x, pa.y);
      ctx.lineTo(pb.x, pb.y);
      ctx.stroke();
    }
    ctx.restore();

    // 7. Draw the 16 projected 4-D hypercube vertices
    for (var vj = 0; vj < scr.length; vj++) {
      var pv = scr[vj];
      var vCol = pv.w >= 0 ? C.amber : C.ice;
      var vRad = Math.max(2.0, Math.min(4.8, 2.5 * pv.s4));
      FX.glowDot(pv.x, pv.y, vRad, vCol);
    }

    // 8. Central Bookshelf / Watch Worldline Focal Node & Cooper's Marker
    var nodeX = cx0, nodeY = cy0;
    FX.glowDot(nodeX, nodeY, pulseOn ? 5.2 : 3.8, C.amber);
    ctx.save();
    ctx.strokeStyle = C.amber;
    ctx.globalAlpha = pulseOn ? 0.85 : 0.45;
    ctx.lineWidth = pulseOn ? 1.6 : 1.1;
    ctx.beginPath();
    ctx.arc(nodeX, nodeY, pulseOn ? 13 : 9, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
    label("MURPH'S BOOKSHELF WORLDLINE (t_Earth AXIS)", nodeX, nodeY + 23, C.amber, "center");

    // Cooper's position inside the tesseract from track (scaled to stay inside the hypercube viewport)
    var coopX, coopY;
    if (tr.tau && tr.x && tr.y && tr.tau.length > 1) {
      var sPos = sampleTrack(tr.tau, [["x", tr.x], ["y", tr.y]], tau);
      coopX = M.X(sPos.x * 0.42 * collapseFactor);
      coopY = M.Y(sPos.y * 0.42 * collapseFactor + 0.35);
    } else {
      coopX = M.X(0.95);
      coopY = M.Y(0.65);
    }
    // Keep Cooper's marker well clear of the central label and top/bottom HUD blocks
    if (Math.hypot(coopX - nodeX, coopY - nodeY) < 42) {
      coopX = nodeX - 58;
      coopY = nodeY - 38;
    }
    coopY = Math.max(82, Math.min(H - 155, coopY));

    // Gravitational impulse wave beam from Cooper to the bookshelf/watch worldline node
    ctx.save();
    ctx.strokeStyle = pulseOn ? C.amber : C.ice;
    ctx.lineWidth = pulseOn ? 2.0 : 1.2;
    ctx.globalAlpha = pulseOn ? 0.88 : 0.45;
    ctx.setLineDash(pulseOn ? [] : [4, 4]);
    ctx.beginPath();
    ctx.moveTo(coopX, coopY);
    ctx.lineTo(nodeX, nodeY);
    ctx.stroke();
    ctx.setLineDash([]);

    // Travelling gravitational pulse wave packets along the beam when transmitting
    var packetU = reduceMotion ? 0.5 : ((state.playing ? performance.now() * 0.0025 : uMorse * 12) % 1);
    var pkX = coopX + (nodeX - coopX) * packetU;
    var pkY = coopY + (nodeY - coopY) * packetU;
    FX.glowDot(pkX, pkY, pulseOn ? 3.8 : 2.4, pulseOn ? C.amber : C.ice);
    ctx.restore();

    var coopAlign = coopX > cx0 ? "left" : "right";
    var coopDx = coopAlign === "left" ? 12 : -12;
    var coopLabel = tau >= tClose
      ? "Cooper (tesseract folding closed)"
      : inWatchWindow
      ? "Cooper + TARS (TX quantum data -> watch)"
      : "Cooper + TARS (Morse: STAY)";
    marker(coopX, coopY, C.amber, coopLabel, { dx: coopDx, dy: -12, align: coopAlign });

    // 9. Prominent "EARTH TIME UNDEFINED" banner pill at top-center of scope
    var ubX = W * 0.5, ubY = 104;
    if (W >= 520) {
      ctx.save();
      var ubTxt = "EARTH TIME UNDEFINED HERE (HORIZON → RESCUE)";
      ctx.font = "600 11px Barlow Condensed, Arial Narrow, sans-serif";
      var ubW = ctx.measureText(ubTxt).width + 18;
      ctx.fillStyle = "rgba(14, 19, 30, 0.84)";
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(ubX - ubW * 0.5, ubY - 12, ubW, 18, 4);
      else ctx.rect(ubX - ubW * 0.5, ubY - 12, ubW, 18);
      ctx.fill();
      ctx.strokeStyle = C.amber;
      ctx.globalAlpha = 0.45;
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.restore();
      text(ubTxt, ubX, ubY + 1, {
        size: 11,
        weight: 600,
        color: C.amber,
        font: "Barlow Condensed, Arial Narrow, sans-serif",
        align: "center"
      });
    }

    // 10. Bottom-left Watch Second-Hand Twitch Dial + ITU-R M.1677 Morse "STAY" Dot/Dash Tape
    var hudRightReserve = W < 560 ? 176 : 196;
    var panelW = Math.max(250, Math.min(430, W - hudRightReserve - 20));
    var panelH = 104;
    var panelX = 14;
    var panelY = H - panelH - 14;

    ctx.save();
    ctx.fillStyle = "rgba(9, 13, 21, 0.90)";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(panelX, panelY, panelW, panelH, 5);
    else ctx.rect(panelX, panelY, panelW, panelH);
    ctx.fill();
    ctx.strokeStyle = pulseOn ? C.amber : C.line;
    ctx.globalAlpha = pulseOn ? 0.82 : 0.78;
    ctx.lineWidth = 1.2;
    ctx.stroke();
    ctx.restore();

    // (a) Left side of panel: Murph's Watch Dial with twitching second hand
    var dialR = 35;
    var dialCx = panelX + 46;
    var dialCy = panelY + 56;

    ctx.save();
    // Watch bezel & face
    ctx.fillStyle = "#060911";
    ctx.beginPath();
    ctx.arc(dialCx, dialCy, dialR, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = pulseOn ? C.amber : "#596a82";
    ctx.lineWidth = pulseOn ? 2.0 : 1.4;
    ctx.stroke();

    // 12 hour ticks & 60 second ticks
    for (var tk = 0; tk < 12; tk++) {
      var ta = (tk / 12) * Math.PI * 2 - Math.PI * 0.5;
      var rIn = tk % 3 === 0 ? dialR - 6.5 : dialR - 4.2;
      ctx.strokeStyle = tk % 3 === 0 ? C.fg : C.muted;
      ctx.globalAlpha = tk % 3 === 0 ? 0.85 : 0.45;
      ctx.lineWidth = tk % 3 === 0 ? 1.4 : 0.9;
      ctx.beginPath();
      ctx.moveTo(dialCx + Math.cos(ta) * rIn, dialCy + Math.sin(ta) * rIn);
      ctx.lineTo(dialCx + Math.cos(ta) * (dialR - 1.5), dialCy + Math.sin(ta) * (dialR - 1.5));
      ctx.stroke();
    }

    // Hour and minute hands
    ctx.strokeStyle = "#9fb2cc";
    ctx.globalAlpha = 0.75;
    ctx.lineWidth = 2.0;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(dialCx, dialCy);
    ctx.lineTo(dialCx + Math.cos(-2.1) * (dialR * 0.48), dialCy + Math.sin(-2.1) * (dialR * 0.48));
    ctx.stroke();
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(dialCx, dialCy);
    ctx.lineTo(dialCx + Math.cos(0.65) * (dialR * 0.68), dialCy + Math.sin(0.65) * (dialR * 0.68));
    ctx.stroke();

    // Second hand: base rest angle vs twitch deflection angle when watch_signal is ON
    var baseSecAng = -Math.PI * 0.32;
    var twitchDelta = pulseOn ? (curSeg.units > 1 ? 0.44 : 0.26) : 0;
    if (pulseOn && !reduceMotion) {
      var vib = Math.sin((state.playing ? performance.now() * 0.045 : tau * 19.0)) * 0.045;
      twitchDelta += vib;
    }
    var secAng = baseSecAng + twitchDelta;

    // Ghost rest position of second hand when deflected
    ctx.strokeStyle = C.ice;
    ctx.globalAlpha = 0.35;
    ctx.lineWidth = 1.1;
    ctx.setLineDash([2, 2]);
    ctx.beginPath();
    ctx.moveTo(dialCx, dialCy);
    ctx.lineTo(dialCx + Math.cos(baseSecAng) * (dialR * 0.82), dialCy + Math.sin(baseSecAng) * (dialR * 0.82));
    ctx.stroke();
    ctx.setLineDash([]);

    // Deflection arc between rest and twitch angle
    if (pulseOn) {
      ctx.strokeStyle = C.amber;
      ctx.globalAlpha = 0.85;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.arc(dialCx, dialCy, dialR * 0.68, baseSecAng, secAng);
      ctx.stroke();
    }

    // Active second hand
    var tipX = dialCx + Math.cos(secAng) * (dialR * 0.84);
    var tipY = dialCy + Math.sin(secAng) * (dialR * 0.84);
    ctx.strokeStyle = pulseOn ? C.amber : C.ice;
    ctx.globalAlpha = 1;
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(dialCx - Math.cos(secAng) * 6, dialCy - Math.sin(secAng) * 6);
    ctx.lineTo(tipX, tipY);
    ctx.stroke();

    if (pulseOn) {
      FX.glowDot(tipX, tipY, 2.8, C.amber);
    }
    ctx.fillStyle = C.fg;
    ctx.beginPath();
    ctx.arc(dialCx, dialCy, 2.4, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    text("MURPH'S WATCH", dialCx, panelY + 14, {
      size: 10,
      weight: 600,
      color: pulseOn ? C.amber : C.muted,
      font: "Barlow Condensed, Arial Narrow, sans-serif",
      align: "center"
    });
    text(
      pulseOn ? ("TWITCH: " + curSeg.kind) : "2ND HAND REST",
      dialCx,
      panelY + panelH - 5,
      {
        size: 9.5,
        weight: 600,
        color: pulseOn ? C.amber : C.ice,
        font: "IBM Plex Mono, monospace",
        align: "center"
      }
    );

    // (b) Right side of panel: ITU Morse "STAY" dot/dash tape & waveform
    var tapeX0 = panelX + 94;
    var tapeW = panelW - 104;
    var totU = meta.totalUnits;

    text("ITU-R M.1677 MORSE TAPE · \"STAY\" (" + totU + " UNITS = " + meta.totalDurS.toFixed(2) + " s)", tapeX0, panelY + 15, {
      size: 10,
      weight: 600,
      color: C.muted,
      font: "Barlow Condensed, Arial Narrow, sans-serif"
    });

    // Letter headers S, T, A, Y aligned above their respective Morse pulse groups
    var lY = panelY + 33;
    for (var li = 0; li < meta.letterGroups.length; li++) {
      var lg = meta.letterGroups[li];
      var lx0 = tapeX0 + (lg.u0 / totU) * tapeW;
      var lx1 = tapeX0 + (lg.u1 / totU) * tapeW;
      var lxc = 0.5 * (lx0 + lx1);
      var isCurLetter = curUnit >= lg.u0 - 0.5 && curUnit <= lg.u1 + 0.5;

      ctx.save();
      ctx.fillStyle = isCurLetter ? "rgba(242, 177, 60, 0.22)" : "rgba(255, 255, 255, 0.04)";
      ctx.fillRect(lx0, lY - 12, Math.max(14, lx1 - lx0), 15);
      ctx.restore();

      text(lg.ch + " " + lg.code, lxc, lY - 1, {
        size: 10.5,
        weight: 700,
        color: isCurLetter ? C.amber : C.fg,
        font: "IBM Plex Mono, monospace",
        align: "center"
      });
    }

    // Dot/dash blocks along the 35-unit tape
    var barY = panelY + 46, barH = 14;
    ctx.save();
    ctx.fillStyle = "rgba(255, 255, 255, 0.05)";
    ctx.fillRect(tapeX0, barY, tapeW, barH);

    for (var mi = 0; mi < meta.segments.length; mi++) {
      var seg = meta.segments[mi];
      if (!seg.on) continue;
      var sx0 = tapeX0 + (seg.u0 / totU) * tapeW;
      var sw0 = Math.max(3, ((seg.u1 - seg.u0) / totU) * tapeW - 1);
      var isActiveSeg = curUnit >= seg.u0 && curUnit <= seg.u1;
      var isPastSeg = curUnit > seg.u1;

      ctx.fillStyle = isActiveSeg ? C.amber : (isPastSeg ? "rgba(242, 177, 60, 0.65)" : "rgba(108, 195, 255, 0.35)");
      ctx.fillRect(sx0, barY + 2, sw0, barH - 4);
      if (isActiveSeg) {
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 1.2;
        ctx.strokeRect(sx0 - 0.5, barY + 1.5, sw0 + 1, barH - 3);
      }
    }

    // Step-function waveform trace below the tape from tr.watch_signal
    var waveY0 = panelY + 80;
    var waveH = 11;
    if (ws.t_s && ws.signal && ws.t_s.length > 1) {
      ctx.beginPath();
      for (var wi = 0; wi < ws.t_s.length; wi++) {
        var wx = tapeX0 + (ws.t_s[wi] / Math.max(1e-6, meta.totalDurS)) * tapeW;
        var wy = waveY0 - ws.signal[wi] * waveH;
        if (wi === 0) ctx.moveTo(wx, wy);
        else ctx.lineTo(wx, wy);
      }
      ctx.strokeStyle = C.ice;
      ctx.globalAlpha = 0.45;
      ctx.lineWidth = 1.1;
      ctx.stroke();
    }

    // Playhead cursor line across the tape & waveform
    var curPx = tapeX0 + uMorse * tapeW;
    ctx.strokeStyle = pulseOn ? C.amber : C.fg;
    ctx.globalAlpha = 0.95;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(curPx, barY - 3);
    ctx.lineTo(curPx, waveY0 + 3);
    ctx.stroke();
    ctx.restore();

    text(
      "t_sig = " + curTimeS.toFixed(2) + " / " + meta.totalDurS.toFixed(2) + " s (1 dot = " + meta.unitS.toFixed(2) + " s)",
      tapeX0,
      panelY + panelH - 6,
      {
        size: 9.5,
        weight: 400,
        color: C.muted,
        font: "IBM Plex Mono, monospace"
      }
    );

    // 11. Top-right live telemetry readout & top-left note
    var pulseLabel = pulseOn
      ? (curSeg.kind + " (" + (curSeg.units * meta.unitS).toFixed(2) + " s)")
      : (tau >= tClose ? "TX COMPLETE" : "GAP (0)");
    var rows = [
      ["Earth time t", "— (undefined / outside time)", C.amber],
      ["Watch Morse", "STAY · " + pulseLabel, pulseOn ? C.amber : C.ice],
      ["4-D pose (xw,yw)", axw.toFixed(2) + ", " + ayw.toFixed(2) + " rad"],
      ["Proper time τ", fmtTau(tau)]
    ];
    readout(rows);

    note(
      "SO(4)-rotated 4-D hypercube (16 vertices, 32 edges) projected to 2-D with ITU Morse 'STAY' watch-hand twitches (ix_08); Earth time is undefined here (bookshelf lattice strands illustrative)."
    );
  };

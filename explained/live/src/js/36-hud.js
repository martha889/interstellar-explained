  // ---------- live telemetry strip charts (HUD), keyed by scene name, reading tau ----------
  var HUD = (function () {
    var cache = {};

    var SCENE_CONFIG = {
      launch: {
        color: "ice",
        series: [
          { key: "speed", label: "SPEED", unit: "m/s", dec: 0 },
          { key: "alt", label: "ALTITUDE", unit: "km", dec: 1 },
          { key: "accel_g", label: "ACCEL", unit: "g", dec: 2, alarmAbove: 4.5 }
        ]
      },
      solar: {
        color: "amber",
        series: [
          { key: "r_au", label: "SUN DIST", unit: "AU", dec: 2 },
          { key: "speed_kms", label: "HELIO V", unit: "km/s", dec: 1 }
        ]
      },
      wormhole: {
        color: "ice",
        series: [
          { key: "l_km", label: "THROAT l", unit: "km", dec: 1 },
          { key: "r_km", label: "RADIUS r", unit: "km", dec: 1 }
        ]
      },
      gargantua: {
        color: "amber",
        series: [
          { key: "r_rg", label: "RADIUS", unit: "r_g", dec: 1 },
          { key: "dil", label: "dt/dτ", unit: "×", dec: 3 }
        ]
      },
      miller: {
        color: "ice",
        series: [
          { key: "dil", label: "DILATION", unit: "×", dec: 0 },
          { key: "t_earth_y", label: "EARTH Δt", unit: "y", dec: 1 }
        ]
      },
      mann: {
        color: "amber",
        series: [
          { key: "ranger_rpm", label: "RANGER", unit: "RPM", dec: 1 },
          { key: "error_deg", label: "ALIGN ERR", unit: "°", dec: 1, alarmAbove: 25.0 }
        ]
      },
      slingshot: {
        color: "amber",
        series: [
          { key: "logx", label: "HEIGHT LOG(r−1)", unit: "", dec: 2 },
          { key: "logdil", label: "LOG dt/dτ", unit: "", dec: 2 }
        ]
      },
      tesseract: {
        color: "amber",
        series: [
          { key: "signal", label: "MORSE TX", unit: "", dec: 0 }
        ]
      },
      station: {
        color: "ice",
        series: [
          { key: "g_cent", label: "COOPER FEELS", unit: "g", dec: 2 }
        ]
      }
    };

    function findRawSeries(tr, key) {
      if (!tr || !tr.telemetry) return null;
      for (var i = 0; i < tr.telemetry.length; i++) {
        var sr = tr.telemetry[i];
        if (sr.key === key) return sr;
      }
      if (key === "altitude") return findRawSeries(tr, "alt");
      return null;
    }

    function ensureSceneCache(sceneName) {
      if (cache[sceneName]) return cache[sceneName];
      var cfg = SCENE_CONFIG[sceneName] || { color: "ice", series: [] };
      var tr = T && T[sceneName];
      if (!tr || !tr.telemetry || !tr.telemetry.length) return null;

      var wanted = cfg.series.slice();
      // Fallback: if configured keys don't match tr.telemetry keys, use up to 3 series from tr.telemetry directly
      var matchedAny = wanted.some(function (sc) { return !!findRawSeries(tr, sc.key); });
      if (!matchedAny) {
        wanted = tr.telemetry.slice(0, 3).map(function (sr) {
          return { key: sr.key, label: (sr.label || sr.key).toUpperCase(), unit: sr.unit || "", dec: 1 };
        });
      }

      var items = [];
      for (var i = 0; i < wanted.length; i++) {
        var sc = wanted[i];
        var raw = findRawSeries(tr, sc.key);
        if (!raw) continue;
        var tArr = raw.tau || raw.get;
        var vArr = raw.v;
        if (!tArr || !vArr || tArr.length < 2) continue;

        var n = tArr.length;
        var vMin = Infinity, vMax = -Infinity;
        for (var j = 0; j < n; j++) {
          var vj = vArr[j];
          if (vj < vMin) vMin = vj;
          if (vj > vMax) vMax = vj;
        }
        if (!isFinite(vMin) || !isFinite(vMax)) continue;

        var maxPts = 96;
        var decIdx = [];
        if (n <= maxPts) {
          for (var k = 0; k < n; k++) decIdx.push(k);
        } else {
          var step = (n - 1) / (maxPts - 1);
          var prevIdx = -1;
          for (var m = 0; m < maxPts; m++) {
            var idx = Math.min(n - 1, Math.round(m * step));
            if (idx !== prevIdx) {
              decIdx.push(idx);
              prevIdx = idx;
            }
          }
          var iMin = 0, iMax = 0;
          for (var q = 0; q < n; q++) {
            if (vArr[q] === vMin) iMin = q;
            if (vArr[q] === vMax) iMax = q;
          }
          if (decIdx.indexOf(iMin) < 0) decIdx.push(iMin);
          if (decIdx.indexOf(iMax) < 0) decIdx.push(iMax);
          decIdx.sort(function (a, b) { return a - b; });
        }

        var dTau = new Array(decIdx.length);
        var dU = new Array(decIdx.length);
        var dN = new Array(decIdx.length);
        var dV = new Array(decIdx.length);
        var t0 = tArr[0], t1 = tArr[n - 1];
        var tSpan = Math.max(1e-6, t1 - t0);
        var vSpan = Math.max(1e-6, vMax - vMin);

        for (var p = 0; p < decIdx.length; p++) {
          var di = decIdx[p];
          dTau[p] = tArr[di];
          dV[p] = vArr[di];
          dU[p] = (tArr[di] - t0) / tSpan;
          dN[p] = (vArr[di] - vMin) / vSpan;
        }

        items.push({
          key: sc.key,
          label: sc.label,
          unit: sc.unit || raw.unit || "",
          dec: sc.dec != null ? sc.dec : 1,
          alarmAbove: sc.alarmAbove || null,
          tau: tArr,
          v: vArr,
          t0: t0,
          t1: t1,
          tSpan: tSpan,
          vMin: vMin,
          vMax: vMax,
          vSpan: vSpan,
          dTau: dTau,
          dV: dV,
          dU: dU,
          dN: dN
        });
      }

      var entry = {
        color: cfg.color,
        windowOnly: !!cfg.windowOnly,
        items: items
      };
      cache[sceneName] = entry;
      return entry;
    }

    function fmtVal(v, dec) {
      if (!isFinite(v)) return "0";
      if (Math.abs(v) < 1e-4) v = 0;
      if (dec <= 0) return Math.round(v).toLocaleString("en-US");
      return v.toFixed(dec);
    }

    function fmtBound(v, dec) {
      if (!isFinite(v)) return "0";
      if (Math.abs(v) < 1e-4) v = 0;
      if (Math.abs(v) >= 100 || dec <= 0) return String(Math.round(v));
      return v.toFixed(1);
    }

    function computePlacement(sceneName, count, sw, sh, gap) {
      var totalH = count * sh + (count - 1) * gap;
      var x = W - sw - 20;
      var y = H - 52 - totalH;
      var minTop = (x + sw > W * 0.55) ? 116 : 52;
      if (y < minTop) y = minTop;
      return { x: Math.round(x), y: Math.round(y), totalH: totalH };
    }

    function drawStripCard(item, x, y, sw, sh, tau, baseColor) {
      var s = sampleTrack(item.tau, [["v", item.v]], tau);
      var val = isFinite(s.v) ? s.v : 0;
      var uNow = item.tSpan > 0 ? Math.max(0, Math.min(1, (tau - item.t0) / item.tSpan)) : 0;
      var nNow = item.vSpan > 0 ? Math.max(0, Math.min(1, (val - item.vMin) / item.vSpan)) : 0;

      var isAlarm = item.alarmAbove !== null && val > item.alarmAbove;
      var strokeCol = isAlarm ? C.alarm : baseColor;

      ctx.save();
      ctx.fillStyle = "rgba(9, 13, 21, 0.80)";
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(x, y, sw, sh, 4);
      else ctx.rect(x, y, sw, sh);
      ctx.fill();
      ctx.strokeStyle = isAlarm ? C.alarm : C.line;
      ctx.globalAlpha = isAlarm ? 0.65 : 0.75;
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.restore();

      text(item.label, x + 6, y + 10.5, {
        size: 9.5,
        weight: 600,
        color: isAlarm ? C.alarm : C.muted,
        font: "Barlow Condensed, Arial Narrow, sans-serif",
        align: "left"
      });
      var valStr = fmtVal(val, item.dec) + (item.unit ? " " + item.unit : "");
      text(valStr, x + sw - 6, y + 10.5, {
        size: 10.5,
        weight: 500,
        color: isAlarm ? C.alarm : C.fg,
        font: "IBM Plex Mono, monospace",
        align: "right"
      });

      var px0 = x + 6, px1 = x + sw - 30;
      var py0 = y + 14.5, py1 = y + sh - 4.5;
      var pw = Math.max(10, px1 - px0), ph = Math.max(6, py1 - py0);

      text(fmtBound(item.vMax, item.dec), x + sw - 5, py0 + 5, {
        size: 8,
        weight: 400,
        color: C.faint,
        font: "IBM Plex Mono, monospace",
        align: "right"
      });
      text(fmtBound(item.vMin, item.dec), x + sw - 5, py1, {
        size: 8,
        weight: 400,
        color: C.faint,
        font: "IBM Plex Mono, monospace",
        align: "right"
      });

      var dU = item.dU, dN = item.dN, dTau = item.dTau, dLen = dU.length;

      ctx.save();
      ctx.beginPath();
      for (var i = 0; i < dLen; i++) {
        var sx = px0 + dU[i] * pw;
        var sy = py1 - dN[i] * ph;
        if (i === 0) ctx.moveTo(sx, sy);
        else ctx.lineTo(sx, sy);
      }
      ctx.strokeStyle = baseColor;
      ctx.globalAlpha = 0.24;
      ctx.lineWidth = 1.1;
      ctx.lineJoin = "round";
      ctx.lineCap = "round";
      ctx.stroke();
      ctx.restore();

      var cx = px0 + uNow * pw;
      var cy = py1 - nNow * ph;

      if (tau > item.t0) {
        ctx.save();
        ctx.beginPath();
        ctx.moveTo(px0 + dU[0] * pw, py1 - dN[0] * ph);
        for (var j = 1; j < dLen; j++) {
          if (dTau[j] >= tau) break;
          ctx.lineTo(px0 + dU[j] * pw, py1 - dN[j] * ph);
        }
        ctx.lineTo(cx, cy);
        ctx.strokeStyle = strokeCol;
        ctx.lineJoin = "round";
        ctx.lineCap = "round";
        ctx.lineWidth = 3.8;
        ctx.globalAlpha = 0.22;
        ctx.stroke();
        ctx.lineWidth = 1.65;
        ctx.globalAlpha = 0.95;
        ctx.stroke();
        ctx.restore();
      }

      ctx.save();
      ctx.fillStyle = strokeCol;
      ctx.globalAlpha = 0.28;
      ctx.beginPath();
      ctx.arc(cx, cy, 4.8, 0, Math.PI * 2);
      ctx.fill();
      ctx.globalAlpha = 1;
      ctx.beginPath();
      ctx.arc(cx, cy, 2.3, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(cx, cy, 1.0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    var api = {
      enabled: true,
      strips: function (sceneName, tau) {
        if (!api.enabled) return;
        if (W < 380 || H < 280) return;

        var entry = ensureSceneCache(sceneName);
        if (!entry || !entry.items.length) return;

        if (entry.windowOnly) {
          var w0 = entry.items[0].t0, w1 = entry.items[0].t1;
          if (tau < w0 || tau > w1) return;
        }

        var maxCount = (W < 560 || H < 420) ? 2 : entry.items.length;
        var count = Math.min(maxCount, entry.items.length);
        if (count <= 0) return;

        var sw = W < 560 ? 152 : 168;
        var sh = 34;
        var gap = 4;
        var pos = computePlacement(sceneName, count, sw, sh, gap);
        var baseColor = entry.color === "amber" ? C.amber : C.ice;

        ctx.save();
        for (var i = 0; i < count; i++) {
          var sy = pos.y + i * (sh + gap);
          drawStripCard(entry.items[i], pos.x, sy, sw, sh, tau, baseColor);
        }
        ctx.restore();
      }
    };

    return api;
  })();

(function () {
  "use strict";
  window.addEventListener("error", function (e) {
    document.documentElement.setAttribute("data-js-error", (e && e.message) || "error");
  });
  var D = JSON.parse(document.getElementById("mission-data").textContent);
  var $ = function (id) { return document.getElementById(id); };
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var css = getComputedStyle(document.documentElement);
  var C = {};
  ["bg", "panel", "panel-2", "line", "fg", "muted", "faint", "amber", "alarm", "el", "ice", "csm", "lm", "earth", "saturn", "gargantua", "miller", "mann"].forEach(function (k) {
    C[k] = css.getPropertyValue("--" + k).trim();
  });

  // ---------- time constants ----------
  var YEAR_S = 365.25 * 86400;
  var MONTH_S = YEAR_S / 12;
  var DAY_S = 86400;
  var HOUR_S = 3600;

  // ---------- time map ----------
  var TM = D.timemap;
  var TOTAL = TM[TM.length - 1][1];
  var TAU_END = TM[TM.length - 1][0];
  function interp(arr, x, ix, iy) {
    if (x <= arr[0][ix]) return arr[0][iy];
    var lo = 0, hi = arr.length - 1;
    if (x >= arr[hi][ix]) return arr[hi][iy];
    while (hi - lo > 1) { var m = (lo + hi) >> 1; if (arr[m][ix] <= x) lo = m; else hi = m; }
    var a = arr[lo], b = arr[hi];
    return a[iy] + (b[iy] - a[iy]) * (x - a[ix]) / (b[ix] - a[ix]);
  }
  function playToTau(p) { return interp(TM, p, 1, 0); }
  function tauToPlay(tau) { return interp(TM, tau, 0, 1); }

  // ---------- helpers ----------
  function pad(n, w) { n = String(n); while (n.length < w) n = "0" + n; return n; }

  // Cooper's proper time clock: 'Y d HH:MM:SS'
  function fmtTau(tau) {
    tau = Math.max(0, Math.floor(tau));
    var d = Math.floor(tau / DAY_S);
    var rem = tau - d * DAY_S;
    var h = Math.floor(rem / 3600);
    var m = Math.floor(rem / 60) % 60;
    var s = rem % 60;
    return d + " d " + pad(h, 2) + ":" + pad(m, 2) + ":" + pad(s, 2);
  }

  // Earth coordinate time: 'Y y M mo D d'
  function fmtEarth(t) {
    if (t === null || t === undefined || !isFinite(t)) return "—";
    t = Math.max(0, t);
    var y = Math.floor(t / YEAR_S);
    var rem = t - y * YEAR_S;
    var mo = Math.floor(rem / MONTH_S);
    var d = Math.floor((rem - mo * MONTH_S) / DAY_S);
    return y + " y " + mo + " mo " + d + " d";
  }

  function fmtPlay(p) { p = Math.max(0, Math.floor(p)); return Math.floor(p / 60) + ":" + pad(p % 60, 2); }
  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  function bsearch(arr, x) { // last index with arr[i] <= x, or -1
    var lo = 0, hi = arr.length - 1, r = -1;
    while (lo <= hi) { var m = (lo + hi) >> 1; if (arr[m] <= x) { r = m; lo = m + 1; } else hi = m - 1; }
    return r;
  }

  function isUndefinedTau(tau) {
    var wins = (D.clock && D.clock.undefined) || [];
    for (var i = 0; i < wins.length; i++) {
      if (tau >= wins[i].tau0 && tau < wins[i].tau1) return true;
    }
    return false;
  }

  function sampleClock(tau) {
    var clk = D.clock;
    var undef = isUndefinedTau(tau);
    if (!clk || !clk.tau || !clk.tau.length) {
      return { tau: tau, t: undef ? null : tau, dil: undef ? null : 1, undefined: undef };
    }
    var taus = clk.tau, ts = clk.t, dils = clk.dil;
    var i = bsearch(taus, tau);
    if (i < 0) i = 0;
    var j = Math.min(i + 1, taus.length - 1);
    var f = j === i ? 0 : Math.max(0, Math.min(1, (tau - taus[i]) / (taus[j] - taus[i])));
    var dil = dils[i] !== null && dils[j] !== null ? dils[i] + (dils[j] - dils[i]) * f : (dils[i] || 1);
    if (undef) {
      return { tau: tau, t: null, dil: null, undefined: true };
    }
    var ti = ts[i], tj = ts[j];
    var tEarth = null;
    if (ti !== null && tj !== null) {
      tEarth = ti + (tj - ti) * f;
    } else if (ti !== null) {
      tEarth = ti + (tau - taus[i]) * dil;
    } else if (tj !== null) {
      tEarth = tj;
    }
    return { tau: tau, t: tEarth, dil: dil, undefined: tEarth === null };
  }

  function sampleTrack(tauArr, keys, tau) { // linear interpolation of several arrays by tau
    var i = bsearch(tauArr, tau), out = {};
    if (i < 0) i = 0;
    var j = Math.min(i + 1, tauArr.length - 1);
    var f = j === i ? 0 : Math.max(0, Math.min(1, (tau - tauArr[i]) / (tauArr[j] - tauArr[i])));
    keys.forEach(function (k) { out[k[0]] = k[1][i] + (k[1][j] - k[1][i]) * f; });
    out.i = i; out.f = f;
    return out;
  }

  function phaseAt(tau) {
    var P = D.phases;
    for (var i = 0; i < P.length; i++) if (tau < P[i].tau_end) return i;
    return P.length - 1;
  }

  var EVENTS = D.events;
  var EV = {}; EVENTS.forEach(function (e) { EV[e.id] = e; });
  function lastEvent(tau) {
    var r = null;
    for (var i = 0; i < EVENTS.length; i++) if (EVENTS[i].tau <= tau + 0.01) r = EVENTS[i];
    return r;
  }

  var animTimers = new WeakMap();
  function restartAnim(el, cls, dur) {
    if (!el || reduceMotion) return;
    el.classList.remove(cls);
    void el.offsetWidth;
    el.classList.add(cls);
    var prev = animTimers.get(el);
    if (prev) clearTimeout(prev);
    animTimers.set(el, setTimeout(function () { el.classList.remove(cls); }, dur || 560));
  }

  // ---------- state ----------
  var state = { play: 0, playing: false, speed: 1, dirty: true, lastEvent: null };

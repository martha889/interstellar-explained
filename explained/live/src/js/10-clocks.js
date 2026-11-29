  // ---------- Clocks panel ----------
  var PEOPLE_MAP = {};
  if (D.people) {
    D.people.forEach(function (p) { PEOPLE_MAP[p.id] = p; });
  }
  var COOPER_AGE0 = (D.meta && D.meta.cooper_age0_y) || (PEOPLE_MAP.cooper && PEOPLE_MAP.cooper.age0_y) || 35.0;
  var MURPH_AGE0 = (D.meta && D.meta.murph_age0_y) || (PEOPLE_MAP.murph && PEOPLE_MAP.murph.age0_y) || 10.0;
  var TOM_AGE0 = (D.meta && D.meta.tom_age0_y) || (PEOPLE_MAP.tom && PEOPLE_MAP.tom.age0_y) || 15.0;

  function fmtHourEquiv(dil) {
    var earthSec = 3600 * dil;
    if (earthSec >= YEAR_S) {
      var yrs = earthSec / YEAR_S;
      return (yrs >= 10 ? yrs.toFixed(1) : yrs.toFixed(2)) + " years";
    }
    if (earthSec >= DAY_S) {
      var days = earthSec / DAY_S;
      return (days >= 10 ? days.toFixed(1) : days.toFixed(2)) + " days";
    }
    if (earthSec >= 3600) {
      var h = Math.floor(earthSec / 3600);
      var rem = earthSec - h * 3600;
      var m = Math.floor(rem / 60);
      var s = Math.round(rem - m * 60);
      if (h === 1 && m === 0 && s > 0) return "1 h 0 min " + s + " s";
      return h + " h " + m + " min";
    }
    return (earthSec / 60).toFixed(1) + " min";
  }

  var clockSig = "";
  function updateClocks(tau) {
    var c = sampleClock(tau);
    var tauStr = fmtTau(tau);
    var earthStr = c.undefined ? "—" : fmtEarth(c.t);
    var dilQ = c.undefined ? "U" : Math.round((c.dil || 1) * 10000);
    var sig = tauStr + "|" + earthStr + "|" + dilQ + "|" + Math.floor(tau / 60);
    if (sig === clockSig) return;
    clockSig = sig;

    // Header clocks
    $("tau").textContent = tauStr;
    var earthEl = $("earth");
    var earthLine = earthEl.parentNode;
    if (c.undefined) {
      earthEl.textContent = "— (outside time)";
      earthLine.classList.add("outside");
    } else {
      earthEl.textContent = earthStr;
      earthLine.classList.remove("outside");
    }

    // Clocks panel: Cooper
    $("clock-cooper").textContent = tauStr;
    $("clock-cooper-sub").textContent = (tau / YEAR_S).toFixed(2) + " y shipboard proper time";

    // Clocks panel: Earth
    var earthCard = $("earth-card");
    if (c.undefined) {
      earthCard.classList.add("outside");
      $("clock-earth-tag").textContent = "outside time";
      $("clock-earth").textContent = "—";
      $("clock-earth-sub").textContent = "outside time";
    } else {
      earthCard.classList.remove("outside");
      $("clock-earth-tag").textContent = "Reference";
      $("clock-earth").textContent = earthStr;
      var diff = Math.max(0, c.t - tau);
      $("clock-earth-sub").textContent = diff < 60
        ? "Synchronized with Cooper"
        : "+" + fmtEarth(diff) + " ahead of Cooper";
    }

    // Dilation meter and 1-hour equivalence line
    var badge = $("clock-badge");
    if (c.undefined) {
      badge.textContent = "outside time";
      badge.className = "badge outside";
      $("clock-dil").textContent = "— · outside time";
      $("clock-meter-fill").style.transform = "scaleX(0)";
      $("clock-meter-head").style.left = "0%";
      $("clock-hour-line").textContent = "1 hour for Cooper = — (outside time)";
    } else {
      var dil = Math.max(1, c.dil || 1);
      var dilText = dil >= 100
        ? Math.round(dil).toLocaleString("en-US") + "×"
        : dil >= 10
        ? dil.toFixed(2) + "×"
        : dil.toFixed(4) + "×";
      badge.textContent = "dt/dτ = " + (dil >= 100 ? Math.round(dil).toLocaleString("en-US") + "×" : dil.toFixed(2) + "×");
      badge.className = dil > 10 ? "badge high-dil" : "badge";
      $("clock-dil").textContent = dilText;
      var logFrac = Math.max(0, Math.min(1, Math.log10(dil) / 5));
      $("clock-meter-fill").style.transform = "scaleX(" + logFrac.toFixed(4) + ")";
      $("clock-meter-head").style.left = (logFrac * 100).toFixed(2) + "%";
      $("clock-hour-line").textContent = "1 hour for Cooper = " + fmtHourEquiv(dil) + " on Earth";
    }

    // Ages
    var cooperBio = COOPER_AGE0 + tau / YEAR_S;
    $("age-cooper-bio").textContent = cooperBio.toFixed(1) + " y";

    var elMurph = $("age-murph");
    var elTom = $("age-tom");
    var elCooperCal = $("age-cooper-cal");
    if (c.undefined) {
      elMurph.textContent = "— · outside time";
      elTom.textContent = "— · outside time";
      elCooperCal.textContent = "— · outside time";
      elMurph.classList.add("outside");
      elTom.classList.add("outside");
      elCooperCal.classList.add("outside");
    } else {
      var earthYears = c.t / YEAR_S;
      elMurph.textContent = (MURPH_AGE0 + earthYears).toFixed(1) + " y";
      elTom.textContent = (TOM_AGE0 + earthYears).toFixed(1) + " y";
      elCooperCal.textContent = (COOPER_AGE0 + earthYears).toFixed(1) + " y";
      elMurph.classList.remove("outside");
      elTom.classList.remove("outside");
      elCooperCal.classList.remove("outside");
    }
  }

  // ---------- Paraphrased captions strip (no audio) ----------
  var CAPS = D.captions || [];
  var CAP_TAUS = CAPS.map(function (c) { return c.tau; });
  var capKey = null;

  function speakerRole(who) {
    if (who === "Narration") return "narration";
    if (who === "TARS" || who === "CASE") return "robot";
    if (who === "Murph") return "earth";
    if (who === "Mann") return "danger";
    return "crew";
  }

  function updateCaptions(tau, p) {
    var i = bsearch(CAP_TAUS, tau), shown = [];
    for (var j = i; j >= 0 && shown.length < 3; j--) {
      if (shown.length === 0 || p - tauToPlay(CAP_TAUS[j]) <= 36) {
        shown.unshift(CAPS[j]);
      } else {
        break;
      }
    }
    var key = shown.map(function (c) { return c.tau; }).join(",");
    if (key === capKey) return;
    capKey = key;
    var V = $("captions");
    if (!shown.length) {
      V.innerHTML = '<div class="empty">Mission captions: paraphrased moments and relativistic facts appear here along Cooper\'s timeline.</div>';
      return;
    }
    V.innerHTML = shown.map(function (c, k) {
      var cls = k === shown.length - 1 ? "now" : (k === 0 && shown.length === 3 ? "old" : "");
      var role = speakerRole(c.who);
      var appTag = c.approx ? '<span class="ob">approx</span>' : "";
      return '<div class="cl ' + cls + '"><span class="ct">' + fmtTau(c.tau) + '</span><span class="cw ' + role + '">' + esc(c.who) + '</span><span class="cx">' + esc(c.text) + appTag + "</span></div>";
    }).join("");
  }

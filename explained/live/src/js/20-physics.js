  // ---------- Physics panel ----------
  var codeState = { idx: -1, tab: "py", cur: -1, lines: [], exec: [], hl: null, lh: 18, prog: -1 };

  function highlightPy(line) {
    var t = esc(line);
    var hashAt = line.indexOf("#");
    if (/^\s*(\"\"\"|''')/.test(line) || /^\s*#/.test(line)) return '<span class="cm">' + t + "</span>";
    t = t.replace(/\b(def|return|for|in|if|elif|else|while|import|from|with|as|and|or|not|None|True|False|lambda|raise)\b/g, '<span class="kw">$1</span>');
    if (hashAt > 0) {
      var e = esc(line.slice(hashAt));
      var ix = t.lastIndexOf(e);
      if (ix >= 0) t = t.slice(0, ix) + '<span class="cm">' + e + "</span>";
    }
    return t;
  }

  function renderListing() {
    var list = D.code || [];
    var step = list[codeState.idx];
    var L = $("listing");
    var EQ = $("equation-view");
    if (!step) {
      L.hidden = false;
      EQ.hidden = true;
      L.innerHTML = '<span class="ln"><span class="no"></span><span class="cm">No physics excerpt configured for this segment.</span></span>';
      $("code-file").textContent = "";
      codeState.lines = []; codeState.exec = []; codeState.hl = null; codeState.cur = -1;
      return;
    }

    var line0 = step.line0 || 1;
    $("code-file").textContent = (step.file || "explained/common.py") + ":" + line0;

    if (codeState.tab === "eq") {
      L.hidden = true;
      EQ.hidden = false;
      EQ.innerHTML = step.equation_html || '<div class="eq-main">dt / dτ = (r³ᐟ² + a) / [r³ᐟ⁴ √(r³ᐟ² − 3r¹ᐟ² + 2a)]</div>';
      codeState.lines = []; codeState.exec = []; codeState.hl = null; codeState.cur = -1;
      restartAnim(EQ, "swap-fade");
      return;
    }

    L.hidden = false;
    EQ.hidden = true;
    var lines = step.lines || [];
    var h = "", exec = [];
    lines.forEach(function (ln, i) {
      var isCode = ln.trim() !== "" && !/^\s*(#|\"\"\"|''')/.test(ln);
      if (isCode) exec.push(i);
      h += '<span class="ln' + (i === 0 ? " entry" : "") + '" data-i="' + i + '"><span class="no">' + (line0 + i) + "</span>" + highlightPy(ln) + "\n</span>";
    });
    if (step.steps && step.steps.length) {
      var custom = [];
      step.steps.forEach(function (s) {
        var idx = s >= line0 && s - line0 < lines.length ? s - line0 : s;
        if (idx >= 0 && idx < lines.length) custom.push(idx);
      });
      if (custom.length) exec = custom;
    }
    L.innerHTML = h + '<div class="hl snap" aria-hidden="true"></div>';
    L.style.scrollBehavior = "auto";
    L.scrollTop = 0; L.scrollLeft = 0;
    L.style.scrollBehavior = "";
    codeState.hl = L.lastChild;
    codeState.lines = L.querySelectorAll(".ln");
    codeState.lh = codeState.lines.length ? codeState.lines[0].offsetHeight || 18 : 18;
    codeState.hl.style.height = codeState.lh + "px";
    codeState.hl.style.width = Math.max(L.scrollWidth, L.clientWidth) + "px";
    codeState.exec = exec;
    codeState.cur = -1;
    restartAnim(L, "swap-fade");
  }

  function updateCode(tau, p) {
    var list = D.code || [];
    if (!list.length) return;
    var idx = 0;
    for (var i = 0; i < list.length; i++) if (tau >= list[i].tau_start) idx = i;
    var step = list[idx];
    if (idx !== codeState.idx) {
      var firstStep = codeState.idx < 0;
      codeState.idx = idx;
      $("code-title").textContent = step.title || "";
      $("code-mod").textContent = (step.module || "explained") + (step.func ? " · " + step.func + "()" : "");
      $("code-explain").textContent = step.explain || "";
      renderListing();
      if (!firstStep) {
        restartAnim($("code-title"), "swap-fade");
        restartAnim($("code-explain"), "swap-fade");
        restartAnim($("code-mod"), "swap-fade");
        restartAnim($("code-file"), "swap-fade");
      }
    }
    var p0 = tauToPlay(step.tau_start), p1 = tauToPlay(step.tau_end);
    var f = p1 > p0 ? Math.max(0, Math.min(0.999, (p - p0) / (p1 - p0))) : 0;
    var fq = Math.round(f * 1000);
    if (fq !== codeState.prog) { codeState.prog = fq; $("code-prog").style.transform = "scaleX(" + (fq / 1000) + ")"; }
    if (codeState.tab !== "py" || !codeState.exec || !codeState.exec.length) return;
    var n = codeState.exec.length;
    var loops = Math.max(1, Math.round((p1 - p0) / 14));
    var k = codeState.exec[Math.floor(((f * loops) % 1) * n)];
    if (k !== codeState.cur) {
      if (codeState.cur >= 0 && codeState.lines[codeState.cur]) codeState.lines[codeState.cur].classList.remove("cur");
      codeState.cur = k;
      var el = codeState.lines[k];
      if (el) {
        el.classList.add("cur");
        var L = $("listing");
        var top = el.offsetTop, h = L.clientHeight;
        var hl = codeState.hl;
        if (hl) {
          hl.style.transform = "translateY(" + top + "px)";
          if (hl.classList.contains("snap")) { hl.classList.add("on"); void hl.offsetWidth; hl.classList.remove("snap"); }
        }
        if (top < L.scrollTop + 8 || top > L.scrollTop + h - 40) L.scrollTop = Math.max(0, top - h / 3);
      }
    }
  }

  function setTab(t) {
    codeState.tab = t;
    $("tab-py").setAttribute("aria-selected", t === "py");
    $("tab-eq").setAttribute("aria-selected", t === "eq");
    if (codeState.idx >= 0) renderListing();
    state.dirty = true;
  }
  $("tab-py").addEventListener("click", function () { setTab("py"); });
  $("tab-eq").addEventListener("click", function () { setTab("eq"); });

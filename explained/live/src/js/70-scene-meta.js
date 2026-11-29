  var SCENE_TITLE = {
    launch: "Launch & Endurance rendezvous",
    solar: "Two-year transfer to Saturn",
    wormhole: "Through the Ellis wormhole",
    gargantua: "Gargantua orbit & planet system",
    miller: "Miller's planet excursion",
    mann: "Mann's planet & 68 RPM spin docking",
    slingshot: "Gargantua slingshot & horizon plunge",
    tesseract: "Inside the 4-D tesseract",
    station: "Cooper Station (O'Neill cylinder)"
  };
  var SCENE_FRAME = {};
  for (var sk in T) SCENE_FRAME[sk] = T[sk].frame || "";

  (function () {
    function wrapScene(name, orig) {
      return function (tau, dt) {
        var r = orig(tau, dt);
        if (typeof HUD !== "undefined" && HUD && HUD.strips) {
          try {
            HUD.strips(name, tau);
          } catch (err) {
            document.documentElement.setAttribute("data-hud-error", (err && err.message) ? err.message : String(err));
          }
        }
        return r;
      };
    }
    for (var sName in SCENES) {
      if (Object.prototype.hasOwnProperty.call(SCENES, sName) && typeof SCENES[sName] === "function") {
        SCENES[sName] = wrapScene(sName, SCENES[sName]);
      }
    }
  })();

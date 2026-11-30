/* 船坞主题应用（单一真相源）
   内置主题走 CSS 类（html[data-theme="X"]，见 module.css / reference.html）；
   自定义主题走 JS 注入 --dock-* 变量（来自 data/custom-themes.json）。
   壳、模块、向导共用本文件，保证取色逻辑一致。 */
(function () {
  var BUILTIN = ["light","biz","ocean","mint","paper","nordic","coral","morandi","tech","classicblue","mono","jade","violet","rose","midnight","warm","night","ink","contrast"];
  var VARS = ["bg","card","text","sub","accent","accent2","border","hover","shadow"];

  function clearCustom() {
    VARS.forEach(function (v) { document.documentElement.style.removeProperty("--dock-" + v); });
  }

  window.DOCK_BUILTIN_THEMES = BUILTIN;

  window.applyDockTheme = function (themeKey, customThemes) {
    customThemes = customThemes || {};
    if (BUILTIN.indexOf(themeKey) >= 0) {
      clearCustom();
      document.documentElement.setAttribute("data-theme", themeKey);
      return;
    }
    var t = customThemes[themeKey];
    if (t) {
      clearCustom();
      document.documentElement.setAttribute("data-theme", "");
      VARS.forEach(function (v) {
        var val = v === "shadow" ? (t[v] || "0 8px 24px rgba(0,0,0,.25)") : t[v];
        if (val) document.documentElement.style.setProperty("--dock-" + v, val);
      });
    } else {
      clearCustom();
      document.documentElement.setAttribute("data-theme", "light");
    }
  };
})();

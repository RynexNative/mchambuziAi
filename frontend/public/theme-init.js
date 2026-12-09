// Applies the saved dark theme before the app paints, so signed-in pages do not flash white.
// Kept in step with src/lib/theme.ts. The landing page always stays light.
(function () {
  try {
    if (!location.pathname.startsWith("/app")) return;
    var choice = localStorage.getItem("ui-theme");
    var dark =
      choice === "dark" ||
      (choice !== "light" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    if (dark) document.documentElement.dataset.theme = "dark";
  } catch {
    // Storage blocked: stay light.
  }
})();

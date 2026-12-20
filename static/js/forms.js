/* Dyehouse — shared form behaviour: password reveal and one-submit-only forms.
   Delivered as an external file so the page needs no inline script (CSP 'self'). */
(function () {
  "use strict";

  // Show / hide a password field.
  document.querySelectorAll("[data-toggle-password]").forEach(function (button) {
    var input = document.getElementById(button.getAttribute("data-toggle-password"));
    if (!input) return;
    button.addEventListener("click", function () {
      var revealed = input.type === "password";
      input.type = revealed ? "text" : "password";
      button.textContent = revealed ? "Hide" : "Show";
      button.setAttribute("aria-pressed", revealed ? "true" : "false");
    });
  });

  // Disable the submit control and ignore a second click while the post is in flight,
  // so a double-click can never create two records.
  document.querySelectorAll("form[data-busy]").forEach(function (form) {
    var pending = false;
    var label = form.getAttribute("data-busy") || "Working…";

    form.addEventListener("submit", function (event) {
      if (pending) {
        event.preventDefault();
        return;
      }
      pending = true;

      var button = form.querySelector('button[type="submit"]');
      if (!button) return;
      var text = button.querySelector("span") || button;
      text.textContent = label;
      button.classList.add("is-busy");
      button.setAttribute("aria-busy", "true");
      button.disabled = true;

      // If the navigation never happens (a download, a blocked request), let the
      // form be used again rather than leaving it dead.
      window.setTimeout(function () {
        pending = false;
        button.disabled = false;
        button.classList.remove("is-busy");
        button.removeAttribute("aria-busy");
        text.textContent = button.getAttribute("data-idle-label") || button.textContent;
      }, 12000);
    });
  });
})();

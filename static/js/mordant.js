/* Dyehouse — the mordant calculator.

   Reads the recipe's mordant ratio and stored fibre weight from data attributes on
   the calculator card, then recomputes locally as the weight is typed: no reload,
   no request, works with the network switched off. */
(function () {
  "use strict";

  var calc = document.querySelector("[data-mordant-ratio]");
  if (!calc) return;

  var ratio = parseFloat(calc.getAttribute("data-mordant-ratio"));
  var input = calc.querySelector('[data-role="fibre-weight"]');
  var output = calc.querySelector('[data-role="mordant-output"]');
  var message = calc.querySelector('[data-role="calc-message"]');
  var chips = calc.querySelectorAll(".chip");

  if (!input || !output || !isFinite(ratio)) return;

  function setMessage(text) {
    if (!message) return;
    message.textContent = text || "";
    message.hidden = !text;
  }

  function markChips(weight) {
    chips.forEach(function (chip) {
      var value = parseFloat(chip.getAttribute("data-weight"));
      var active = weight !== null && isFinite(value) && value === weight;
      chip.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  function render() {
    var raw = input.value.trim();
    var weight = Number(raw);

    if (raw === "" || !isFinite(weight) || weight <= 0) {
      output.textContent = "\u2014";
      setMessage(
        raw === ""
          ? "Enter a fibre weight in grams to see how much mordant to use."
          : "That is not a fibre weight in grams \u2014 enter a number above 0."
      );
      markChips(null);
      return;
    }

    var grams = (weight * ratio) / 100;
    output.textContent = grams.toFixed(1) + " g";
    setMessage(
      ratio === 0
        ? "This recipe uses no mordant \u2014 it is a vat dye, so the dips and the vat matter more than any powder."
        : ""
    );
    markChips(weight);
  }

  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      input.value = chip.getAttribute("data-weight");
      render();
      input.focus();
    });
  });

  input.addEventListener("input", render);
  render();
})();

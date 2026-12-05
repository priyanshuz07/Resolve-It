// Step-by-step complaint form. Without JavaScript all three steps are shown at once.
(function () {
  var form = document.getElementById("complaint-form");
  if (!form) return;
  form.classList.add("js");
  var steps = Array.prototype.slice.call(form.querySelectorAll(".step"));
  var dots = Array.prototype.slice.call(document.querySelectorAll(".stepper li"));
  var current = 0;

  function show(n) {
    current = n;
    steps.forEach(function (s, i) { s.hidden = i !== n; });
    dots.forEach(function (d, i) {
      d.classList.toggle("current", i === n);
      d.classList.toggle("done", i < n);
      if (i === n) d.setAttribute("aria-current", "step"); else d.removeAttribute("aria-current");
    });
    if (n === 2) fillReview();
    window.scrollTo({ top: 0 });
  }

  function valid(n) {
    var fields = steps[n].querySelectorAll("input, textarea");
    for (var i = 0; i < fields.length; i++) {
      if (!fields[i].checkValidity()) { fields[i].reportValidity(); return false; }
    }
    return true;
  }

  function fillReview() {
    var picked = form.querySelector("input[name=category]:checked");
    form.querySelector("[data-review=category]").textContent =
      picked ? picked.parentNode.querySelector("[data-label]").textContent : "";
    form.querySelector("[data-review=title]").textContent = form.elements.title.value;
    form.querySelector("[data-review=description]").textContent = form.elements.description.value;
  }

  form.addEventListener("click", function (e) {
    if (e.target.hasAttribute("data-next") && valid(current)) show(current + 1);
    if (e.target.hasAttribute("data-back")) show(current - 1);
  });
  form.addEventListener("submit", function (e) {
    for (var i = 0; i < 2; i++) { if (!valid(i)) { e.preventDefault(); show(i); return; } }
  });

  // After a server-side error, open the step that contains it.
  var first = 0;
  for (var i = steps.length - 1; i >= 0; i--) { if (steps[i].querySelector(".errorlist")) first = i; }
  show(first);
})();

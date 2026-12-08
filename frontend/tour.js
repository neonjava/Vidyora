"use strict";
/* "Show me around": a guided demo. Each step has the words to say and, where useful, one thing to do. */

const tour = { at: -1 };

const click = (sel) => $(sel)?.dispatchEvent(new MouseEvent("click", { bubbles: true }));

const STEPS = [
  {
    go: ".pick", title: "Start with one request",
    say: () => `Most library projects show each unit on its own tab. Vidyora follows one request instead: ${theStudent().name} wants ${theBook().title}. All six units answer about that request, from live data.`,
  },
  {
    go: "#s1", title: "Logic decides",
    say: () => `Four propositions give sixteen cases, shown as a Karnaugh map. Only P and Q true with R and S false allows an issue. Here the answer is: ${VERDICT[walk.data.logic.verdict][0].toLowerCase()}.`,
    label: "Flip Q", run: () => $("#s1 [data-prop=Q]").click(),
  },
  {
    go: "#s2", title: "Counting the choices",
    say: () => `${theStudent().name.split(" ")[0]} can still take ${walk.data.counting.slots_left}, so there are ${num(walk.data.counting.arrangements_and_selections.combinations.result)} possible bags. Sum rule, product rule, Binomial Theorem, induction and well ordering are all worked out from the same shelf.`,
  },
  {
    go: "#s3", title: "Relations and functions",
    say: () => "Student to card is a bijection, so it has an inverse. Same department is an equivalence relation and splits the students into drawers. Categories form a partial order, drawn as a Hasse diagram.",
    label: "Switch to a partial order",
    run: () => { const el = $("[data-relation]"); el.value = el.value === "senior_or_equal" ? "same_department" : "senior_or_equal"; el.dispatchEvent(new Event("change", { bubbles: true })); },
  },
  {
    go: "#s4", title: "Looking ahead",
    say: () => `A first order recurrence predicts copies on the shelf; it settles near ${num(walk.data.recurrence.settles_at)}. Interest in the book is second order, solved with the characteristic equation for distinct and repeated roots. Our return rate is an assumption.`,
  },
  {
    go: "#floor", title: "The building is a graph",
    say: () => "The reader walks the shortest path from the desk. C and D are cut-points and C to D is a bridge. Close that corridor and three rooms become unreachable. The ISBN below is stored with a Huffman prefix code.",
    label: "Close corridor C to D", run: () => { walk.closed.has("C-D") ? walk.closed.delete("C-D") : walk.closed.add("C-D"); floorPlan(); },
  },
  {
    go: "#descent", title: "Optimisation",
    say: () => "The ball is gradient descent rolling down our loss. The Hessian is positive definite, so there is one lowest point. Too large a learning rate makes it overshoot. Lagrange multipliers then spend a fixed budget; prices and budget are assumptions.",
    label: "Try the unstable rate", run: () => click(`#s6 [data-rate="${walk.rate === 3 ? 1 : 3}"]`),
  },
  {
    go: "#recap", title: "What the maths is doing",
    say: () => "Six librarian questions, one unit each. Every station also has a panel with the numbers worked step by step and the line of Python behind it.",
  },
  {
    go: "#slip", title: "Hand it over",
    say: () => "The slip sums up all six answers. Scan its QR code to open this same walk on your phone. Now choose any other student and book: every number changes.",
  },
];

function showStep(i) {
  tour.at = i;
  const el = $("#tour"), step = STEPS[i];
  document.body.classList.toggle("touring", Boolean(step));
  el.hidden = !step;
  if (!step) return;
  put(el, html`
    <div class="steps">${STEPS.map((_, n) => html`<i class="${n <= i ? "done" : ""}"></i>`)}</div>
    <h2>${step.title}</h2>
    <p>${step.say()}</p>
    <div class="row">
      ${step.run && html`<button class="primary" data-tour="run">${step.label}</button>`}
      <button data-tour="back" ${i === 0 ? "disabled" : ""}>Back</button>
      <button data-tour="next">${i === STEPS.length - 1 ? "Finish" : "Next"}</button>
      <button data-tour="end">Close</button>
    </div>`);
  $(step.go).scrollIntoView({ behavior: still ? "auto" : "smooth", block: "start" });
}

document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-tour]");
  if (!t || !walk.data) return;
  const what = t.dataset.tour;
  if (what === "start") { walk.from = null; $("#scanned").hidden = true; floorPlan(); showStep(0); }
  else if (what === "next") showStep(tour.at + 1);
  else if (what === "back") showStep(tour.at - 1);
  else if (what === "end") showStep(-1);
  else STEPS[tour.at].run();
});

document.addEventListener("keydown", (e) => {
  if (tour.at < 0 || e.target.matches("input, select, textarea")) return;
  if (e.key === "ArrowRight") showStep(tour.at + 1);
  if (e.key === "ArrowLeft" && tour.at > 0) showStep(tour.at - 1);
  if (e.key === "Escape") showStep(-1);
});

window.addEventListener("hashchange", () => showStep(-1));

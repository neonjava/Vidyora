"use strict";
/* "Show me around": the maths one step at a time, in one card. Each Next adds one line and lights up the part
   of the page that line is about. The words of the lessons live in explain.js. */

const tour = { at: -1 };

const click = (sel) => $(sel)?.dispatchEvent(new MouseEvent("click", { bubbles: true }));

/* One entry per station: what to light up (idea, each worked step, code), what to say, and one thing to try. */
const STOPS = [
  {
    light: ["#s1 .switches", "#s1 .switches", "#s1 .kmap", "#s1 .k.here", "#s1 .kmap"],
    say: () => `Four true or false facts decide it. Here the answer is: ${VERDICT[walk.data.logic.verdict][0].toLowerCase()}.`,
    label: "Flip Q and watch", run: () => $("#s1 [data-prop=Q]").click(),
  },
  {
    light: ["#s2 .say", "#s2 .say", "#s2 .bags", "#s2 .bags", "#s2 .dominoes"],
    say: () => `We count the possible bags without listing them all: ${num(walk.data.counting.arrangements_and_selections.combinations.result)} for this student.`,
  },
  {
    light: ["#s3 .chain", "#s3 .chain", "#s3 table", "#s3 .matrix", "#s3 .ticks"],
    say: () => "Functions look things up, and relations group and order the data.",
    label: "Change the relation",
    run: () => { const el = $("[data-relation]"); el.value = el.value === "senior_or_equal" ? "same_department" : "senior_or_equal"; el.dispatchEvent(new Event("change", { bubbles: true })); },
  },
  {
    light: ["#s4 .weeks", "#s4 .weeks", "#s4 .weeks > div:nth-child(2)", "#s4 .weeks > div:nth-child(3)", "#s4 .weeks"],
    say: () => `Each week is calculated from the week before, and it settles near ${num(walk.data.recurrence.settles_at)} copies.`,
  },
  {
    light: ["#floor svg", "#floor .room.desk", "#floor svg", "#floor .room.goal", "#floor svg"],
    say: () => "The building is a graph, so finding the way and finding weak points are graph problems.",
    label: "Close corridor C to D",
    run: () => { walk.closed.has("C-D") ? walk.closed.delete("C-D") : walk.closed.add("C-D"); floorPlan(); },
  },
  {
    light: ["#bowl", "#descent .contour", "#bowl", "#s6 .budget", "#bowl"],
    say: () => "The ball rolls downhill to the best order, and the budget line picks the best split of the money.",
    label: "Try too big a step", run: () => click(`#s6 [data-rate="${walk.rate === 3 ? 1 : 3}"]`),
  },
];

/* Every press of Next, in order. Rebuilt each time because the numbers follow the chosen student and book. */
function beats() {
  const list = [{
    stop: -1, title: "One request, six questions", light: "#students",
    body: () => html`<p>${theStudent().name} wants <em>${theBook().title}</em>. Each unit of the course answers one question about that request. Press Next to go through them.</p>`,
  }];
  STOPS.forEach((stop, i) => {
    const lesson = LESSONS[i], steps = lesson.steps();
    const parts = steps.length + 2;
    for (let part = 0; part < parts; part++) {
      const last = part === parts - 1;
      list.push({
        stop: i, part, parts,
        title: lesson.ask,
        light: last ? stop.light.at(-1) : stop.light[part],
        run: last ? stop.run : null,
        label: stop.label,
        body: () => html`
          <p class="idea"><b>${lesson.maths}.</b> ${lesson.idea}</p>
          ${part > 0 && html`<ol>${steps.slice(0, Math.min(part, steps.length)).map((s, n) => html`<li class="${!last && n === part - 1 ? "now" : ""}">${s}</li>`)}</ol>`}
          ${last && html`<pre><code>${lesson.code}</code></pre><p><b>So:</b> ${stop.say()}</p>`}`,
      });
    }
  });
  list.push({
    stop: 6, title: "All six together", light: "#recap table",
    body: () => html`<p>Logic decides, counting lists the choices, relations connect the data, recurrence predicts, graphs find the way, and optimisation decides what to buy.</p>`,
  });
  list.push({
    stop: 7, title: "Try it yourself", light: "#slip .qr",
    body: () => html`<p>The slip holds all six answers. Scan its code to open this walk on a phone, then pick another student and book: the numbers change.</p>`,
  });
  return list;
}

function light(selector) {
  $$(".lit-up").forEach((el) => el.classList.remove("lit-up"));
  const el = selector && $(selector);
  if (!el) return;
  el.classList.add("lit-up");
  const wide = window.innerWidth >= 1100;
  el.scrollIntoView({ behavior: still ? "auto" : "smooth", block: wide ? "center" : "start" });
}

/* put the page back the way it was after "try it" */
function restore(stop) {
  if (stop === 0) renderGate();
  if (stop === 4 && walk.closed.size) { walk.closed.clear(); floorPlan(); }
  if (stop === 5 && walk.rate !== 1) { walk.rate = 1; contour(); }
}

function showStep(i) {
  const list = beats(), beat = list[i], before = list[tour.at];
  if (before && before.stop !== beat?.stop) restore(before.stop);
  tour.at = beat ? i : -1;
  const el = $("#tour");
  document.body.classList.toggle("touring", Boolean(beat));
  el.hidden = !beat;
  if (!beat) { light(null); return; }
  const station = beat.stop >= 0 && beat.stop < 6;
  put(el, html`
    <div class="steps">${STOPS.map((_, n) => html`<i class="${n <= beat.stop ? "done" : ""}"></i>`)}</div>
    ${station && html`<p class="where">Station ${beat.stop + 1} of 6, step ${beat.part + 1} of ${beat.parts}</p>`}
    <h2>${beat.title}</h2>
    ${beat.body()}
    <div class="row">
      <button class="primary" data-tour="next">${i === list.length - 1 ? "Finish" : "Next"}</button>
      <button data-tour="back" ${i === 0 ? "disabled" : ""}>Back</button>
      ${beat.run && html`<button data-tour="run">${beat.label}</button>`}
      <button data-tour="end">Close</button>
    </div>`);
  el.scrollTop = el.scrollHeight;   // the newest line is at the bottom
  light(beat.light);
}

document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-tour]");
  if (!t || !walk.data) return;
  const what = t.dataset.tour;
  if (what === "start") { walk.from = null; walk.rate = 1; $("#scanned").hidden = true; floorPlan(); contour(); showStep(0); }
  else if (what === "next") showStep(tour.at + 1);
  else if (what === "back") showStep(tour.at - 1);
  else if (what === "end") showStep(-1);
  else {
    const beat = beats()[tour.at];
    beat.run();
    setTimeout(() => { if (tour.at >= 0) light(beat.light); }, 700);   // the picture was redrawn
  }
});

document.addEventListener("keydown", (e) => {
  if (tour.at < 0 || e.target.matches("input, select, textarea")) return;
  if (e.key === "ArrowRight") { e.preventDefault(); showStep(tour.at + 1); }
  if (e.key === "ArrowLeft" && tour.at > 0) { e.preventDefault(); showStep(tour.at - 1); }
  if (e.key === "Escape") showStep(-1);
});

window.addEventListener("hashchange", () => { if (tour.at >= 0) showStep(-1); });

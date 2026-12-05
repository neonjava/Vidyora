/* Intelligent Library Management System — Frontend with Login Page */

const state = {
  token: localStorage.getItem("lib_token") || null,
  user: null,
  overview: null,
};

function esc(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function pill(ok, t = "True", f = "False") {
  return `<span class="pill ${ok ? "pill-ok" : "pill-err"}">${ok ? t : f}</span>`;
}

async function api(method, url, body = null) {
  const opts = { method, headers: {} };
  if (state.token) {
    opts.headers["Authorization"] = `Bearer ${state.token}`;
  }
  if (body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(url, opts);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
  return data;
}

// =========================================================================
// AUTHENTICATION (LOGIN / LOGOUT)
// =========================================================================
function showLogin() {
  document.getElementById("login-screen").classList.remove("hidden");
  document.getElementById("app-shell").classList.add("hidden");
}

function showApp(user) {
  state.user = user;
  document.getElementById("user-badge").textContent = `${user.name} (${user.role})`;
  document.getElementById("login-screen").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");
}

async function restoreSession() {
  if (!state.token) {
    showLogin();
    return false;
  }
  try {
    const res = await api("GET", "/api/auth/me");
    showApp(res.user);
    await loadOverview();
    return true;
  } catch {
    state.token = null;
    localStorage.removeItem("lib_token");
    showLogin();
    return false;
  }
}

async function handleLoginSubmit(e) {
  e.preventDefault();
  const errEl = document.getElementById("login-error");
  errEl.classList.add("hidden");
  const username = document.getElementById("login-username").value.trim();
  const password = document.getElementById("login-password").value.trim();
  try {
    const res = await api("POST", "/api/auth/login", { username, password });
    state.token = res.token;
    localStorage.setItem("lib_token", res.token);
    showApp(res.user);
    await loadOverview();
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove("hidden");
  }
}

async function handleLogout() {
  try {
    await api("POST", "/api/auth/logout", {});
  } catch {}
  state.token = null;
  state.user = null;
  localStorage.removeItem("lib_token");
  showLogin();
}

// =========================================================================
// LIBRARY DESK
// =========================================================================
async function loadOverview() {
  const data = await api("GET", "/api/library/overview");
  state.overview = data;
  renderOverview(data);
}

function renderOverview(data) {
  const k = data.kpis;
  document.getElementById("overview-kpis").innerHTML = `
    <div class="stat-card"><div class="stat-label">Students</div><div class="stat-value">${k.total_students}</div></div>
    <div class="stat-card"><div class="stat-label">Book Titles</div><div class="stat-value">${k.total_titles}</div></div>
    <div class="stat-card"><div class="stat-label">Available Copies</div><div class="stat-value">${k.available_copies} / ${k.total_copies}</div></div>
    <div class="stat-card"><div class="stat-label">Active Loans</div><div class="stat-value">${k.active_borrowings}</div></div>
    <div class="stat-card"><div class="stat-label">Overdue</div><div class="stat-value" style="color:${k.overdue_borrowings ? "#b91c1c" : "#15803d"}">${k.overdue_borrowings}</div></div>
    <div class="stat-card"><div class="stat-label">Waitlist</div><div class="stat-value">${k.waiting_reservations}</div></div>
  `;

  const stuHtml = data.students
    .map((s) => `<option value="${s.id}">${esc(s.name)} (${esc(s.usn)}) — ${s.has_overdue ? "OVERDUE" : "Eligible"}</option>`)
    .join("");
  document.getElementById("circ-student").innerHTML = stuHtml;
  document.getElementById("u3-student").innerHTML = stuHtml;

  document.getElementById("circ-book").innerHTML = data.books
    .map((b) => `<option value="${b.id}">${esc(b.title)} (${b.available_copies} avail)</option>`)
    .join("");

  document.getElementById("borrowings-table").innerHTML = `
    <table>
      <thead><tr><th>Student</th><th>Book</th><th>Status</th><th>Action</th></tr></thead>
      <tbody>
        ${data.borrowings.map((br) => `
          <tr>
            <td>${esc(br.student_name)}</td>
            <td>${esc(br.book_title)}</td>
            <td><span class="pill ${br.status === "RETURNED" ? "pill-ok" : br.status === "OVERDUE" ? "pill-err" : "pill-warn"}">${esc(br.status)}</span></td>
            <td>${br.status !== "RETURNED" ? `<button class="btn btn-sm btn-outline" onclick="returnBook(${br.id})">Return</button>` : "—"}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;

  document.getElementById("reservations-table").innerHTML = `
    <table>
      <thead><tr><th>Rank</th><th>Student</th><th>Book</th><th>Status</th></tr></thead>
      <tbody>
        ${data.reservations.map((rs) => `
          <tr>
            <td>#${rs.priority_rank}</td>
            <td>${esc(rs.student_name)}</td>
            <td>${esc(rs.book_title)}</td>
            <td><span class="pill ${rs.status === "WAITING" ? "pill-warn" : "pill-ok"}">${esc(rs.status)}</span></td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;

  document.getElementById("students-table").innerHTML = `
    <table>
      <thead><tr><th>USN</th><th>Name</th><th>Dept</th><th>Status</th><th>Loans</th></tr></thead>
      <tbody>
        ${data.students.map((s) => `
          <tr>
            <td><code>${esc(s.usn)}</code></td>
            <td>${esc(s.name)}</td>
            <td>${esc(s.department)}</td>
            <td>${s.has_overdue ? `<span class="pill pill-err">${s.overdue_days}d overdue</span>` : s.is_eligible ? `<span class="pill pill-ok">Eligible</span>` : `<span class="pill pill-err">Blocked</span>`}</td>
            <td>${s.active_borrowed}/${s.borrow_limit}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;

  document.getElementById("books-table").innerHTML = `
    <table>
      <thead><tr><th>Title</th><th>Category</th><th>Available</th></tr></thead>
      <tbody>
        ${data.books.map((b) => `
          <tr>
            <td><strong>${esc(b.title)}</strong><div class="muted small">${esc(b.author)}</div></td>
            <td><span class="pill pill-info">${esc(b.category_code)}</span></td>
            <td>${b.available_copies > 0 ? `<span class="pill pill-ok">${b.available_copies}/${b.total_copies}</span>` : `<span class="pill pill-err">0/${b.total_copies}</span>`}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
}

async function runCirculation(endpoint) {
  const student_id = Number(document.getElementById("circ-student").value);
  const book_id = Number(document.getElementById("circ-book").value);
  const res = await api("POST", endpoint, { student_id, book_id });

  const fb = document.getElementById("circ-feedback");
  fb.className = `alert ${res.success ? "alert-ok" : "alert-err"}`;
  fb.textContent = res.message;

  state.overview = res.overview;
  renderOverview(res.overview);
}

window.returnBook = async function (borrowing_id) {
  const res = await api("POST", "/api/library/return", { borrowing_id });
  const fb = document.getElementById("circ-feedback");
  fb.className = "alert alert-ok";
  fb.textContent = res.message;
  state.overview = res.overview;
  renderOverview(res.overview);
};

// =========================================================================
// UNIT 1: LOGIC
// =========================================================================
async function runUnit1() {
  const payload = {
    P: document.getElementById("u1-p").checked,
    Q: document.getElementById("u1-q").checked,
    R: document.getElementById("u1-r").checked,
    S: document.getElementById("u1-s").checked,
    action: document.getElementById("u1-action").value,
  };
  const d = await api("POST", "/api/units/1-logic", payload);

  const infList = d.inference_steps
    .map((s) => `<li><strong>${esc(s.rule)}:</strong> ${esc(s.value)}</li>`)
    .join("");

  const ttRows = d.truth_table.map((row) => `
    <tr class="${row.is_current ? "active-row" : ""}">
      <td>${pill(row.P, "T", "F")}</td>
      <td>${pill(row.Q, "T", "F")}</td>
      <td>${pill(row.R, "T", "F")}</td>
      <td>${pill(row.S, "T", "F")}</td>
      <td>${pill(row.simplified_expr, "T", "F")}</td>
      <td><span class="pill ${row.decision === "ISSUE" ? "pill-ok" : row.decision === "RESERVE" ? "pill-warn" : "pill-err"}">${row.decision}</span></td>
    </tr>
  `).join("");

  document.getElementById("u1-output").innerHTML = `
    <div class="alert ${d.decisions.can_issue || d.decisions.can_reserve ? "alert-ok" : "alert-err"}">
      <strong>Decision:</strong> ${esc(d.decisions.final_decision)}
    </div>
    <div class="two-col">
      <div class="subcard">
        <h4>Simplified Rule (De Morgan's Law)</h4>
        <div class="formula">¬(¬P ∨ R) ∧ ¬(¬Q ∨ S) ≡ <strong>P ∧ Q ∧ ¬R ∧ ¬S</strong></div>
        <h4>Inference Steps</h4>
        <ul class="small" style="padding-left:1.1rem; margin:0.3rem 0;">${infList}</ul>
      </div>
      <div class="subcard">
        <h4>Truth Table (16 Cases)</h4>
        <div class="table-box" style="max-height:250px;">
          <table><thead><tr><th>P</th><th>Q</th><th>R</th><th>S</th><th>Issue?</th><th>Decision</th></tr></thead><tbody>${ttRows}</tbody></table>
        </div>
      </div>
    </div>
  `;
}

// =========================================================================
// UNIT 2: COMBINATORICS
// =========================================================================
async function runUnit2() {
  const payload = {
    n_books: Number(document.getElementById("u2-n").value),
    r_select: Number(document.getElementById("u2-r").value),
    n_bins: Number(document.getElementById("u2-bins").value),
    r_copies: Number(document.getElementById("u2-copies").value),
    dept_counts: [3, 2, 3],
    binomial_n: 5,
    binomial_a: 0.7,
    binomial_b: 0.3,
    induction_n: Number(document.getElementById("u2-ind-n").value),
    induction_formula: document.getElementById("u2-ind-formula").value,
    overdue_days_sample: [12, 5, 8, 5, 19],
  };
  const d = await api("POST", "/api/units/2-combinatorics", payload);

  document.getElementById("u2-output").innerHTML = `
    <div class="three-col">
      <div class="subcard">
        <h4>Permutations &amp; Combinations</h4>
        <div class="formula">Arrangements P(${payload.n_books},${payload.r_select}) = <strong>${d.arrangements_and_selections.permutations.result.toLocaleString()}</strong></div>
        <div class="formula">Selections C(${payload.n_books},${payload.r_select}) = <strong>${d.arrangements_and_selections.combinations.result.toLocaleString()}</strong></div>
        <p class="muted small">Sum Rule: ${d.fundamental_counting.sum_rule.result} · Product Rule: ${d.fundamental_counting.product_rule.result}</p>
      </div>
      <div class="subcard">
        <h4>Copy Allocation &amp; Binomial</h4>
        <div class="formula">Stars &amp; Bars (${payload.r_copies} copies, ${payload.n_bins} branches):<br/><strong>${d.combinations_with_repetition.result.toLocaleString()} ways</strong></div>
        <div class="formula">Binomial (0.7 + 0.3)⁵ = <strong>${d.binomial_theorem.direct_power}</strong></div>
      </div>
      <div class="subcard">
        <h4>Induction &amp; Well Ordering</h4>
        <div class="formula">${esc(d.mathematical_induction.statement)}<br/>Verified (n=1..${payload.induction_n}): ${pill(d.mathematical_induction.all_verified, "PASS", "FAIL")}</div>
        <div class="formula">WOP Minimum Overdue: <strong>${d.well_ordering_principle.least_element} days</strong></div>
      </div>
    </div>
    <details>
      <summary>View Step-by-Step Induction Table &amp; Binomial Terms</summary>
      <div class="two-col" style="margin-top:0.6rem;">
        <div class="table-box"><table><thead><tr><th>n</th><th>LHS</th><th>RHS</th><th>Match</th></tr></thead>
          <tbody>${d.mathematical_induction.verification_table.map((r) => `<tr><td>${r.n}</td><td>${r.lhs}</td><td>${r.rhs}</td><td>${pill(r.verified, "Yes", "No")}</td></tr>`).join("")}</tbody></table></div>
        <div class="table-box"><table><thead><tr><th>k</th><th>Coeff</th><th>Term</th><th>Value</th></tr></thead>
          <tbody>${d.binomial_theorem.terms.map((t) => `<tr><td>${t.k}</td><td>${t.coefficient}</td><td><code>${esc(t.symbolic)}</code></td><td>${t.value}</td></tr>`).join("")}</tbody></table></div>
      </div>
    </details>
  `;
}

// =========================================================================
// UNIT 3: RELATIONS & HASSE
// =========================================================================
async function runUnit3() {
  const payload = {
    relation_mode: document.getElementById("u3-mode").value,
    pigeon_students: Number(document.getElementById("u3-pigeons").value),
    pigeon_resources: Number(document.getElementById("u3-holes").value),
    custom_student_id: Number(document.getElementById("u3-student").value) || 1,
  };
  const d = await api("POST", "/api/units/3-relations", payload);
  const rm = d.relation_matrix_analysis;
  const p = rm.properties;
  const comp = d.functions_analysis.composition_and_inverse;

  const matHtml = (() => {
    const cols = rm.labels.length + 1;
    let h = `<div class="matrix-grid" style="grid-template-columns:repeat(${cols}, auto);">`;
    h += `<div class="matrix-cell hdr"></div>` + rm.labels.map((l) => `<div class="matrix-cell hdr">${esc(l.slice(-3))}</div>`).join("");
    rm.matrix.forEach((row, i) => {
      h += `<div class="matrix-cell hdr">${esc(rm.labels[i].slice(-3))}</div>`;
      row.forEach((v) => { h += `<div class="matrix-cell ${v ? "one" : ""}">${v}</div>`; });
    });
    return h + `</div>`;
  })();

  document.getElementById("u3-output").innerHTML = `
    <div class="three-col">
      <div class="subcard">
        <h4>Pigeon-hole Principle</h4>
        <div class="formula">⌈${d.pigeonhole_principle.pigeons_N} / ${d.pigeonhole_principle.holes_M}⌉ = <strong>${d.pigeonhole_principle.min_guaranteed_in_one_hole}</strong> students/slot</div>
      </div>
      <div class="subcard">
        <h4>Function Composition &amp; Inverse</h4>
        ${comp ? `<div class="formula">f(${esc(comp.input_usn)}) = ${esc(comp.f_usn)}<br/>(g∘f)(${esc(comp.input_usn)}) = ${esc(comp.g_of_f_usn)}<br/>f⁻¹(${esc(comp.f_usn)}) = ${esc(comp.f_inverse_card)} ✓</div>` : ""}
      </div>
      <div class="subcard">
        <h4>Properties &amp; Partitions</h4>
        <div style="display:flex; gap:0.35rem; flex-wrap:wrap; margin-bottom:0.4rem;">
          <span>Refl ${pill(p.reflexive, "✓", "✗")}</span>
          <span>Sym ${pill(p.symmetric, "✓", "✗")}</span>
          <span>Anti ${pill(p.antisymmetric, "✓", "✗")}</span>
          <span>Trans ${pill(p.transitive, "✓", "✗")}</span>
        </div>
        <div class="small muted">${rm.partitions.length ? rm.partitions.map((pt) => `<div><strong>${esc(pt.partition_key)}:</strong> ${pt.members.map((m) => esc(m.name)).join(", ")}</div>`).join("") : "Partial order mode."}</div>
      </div>
    </div>

    <div class="two-col">
      <div class="subcard">
        <h4>Category Hasse Diagram</h4>
        <div class="svg-wrap" id="u3-hasse-svg"></div>
      </div>
      <div class="subcard">
        <h4>Zero-One Relation Matrix</h4>
        ${matHtml}
      </div>
    </div>
  `;

  drawHasse(d.hasse_diagram);
}

function drawHasse(hasse) {
  const nodes = hasse.nodes;
  const tiers = {};
  nodes.forEach((n) => { (tiers[n.tier] = tiers[n.tier] || []).push(n); });
  const maxT = Math.max(...nodes.map((n) => n.tier));
  const w = 520, h = 280, pos = {};
  Object.keys(tiers).forEach((tStr) => {
    const t = Number(tStr), grp = tiers[t];
    const y = h - 35 - ((t - 1) / Math.max(1, maxT - 1)) * (h - 70);
    grp.forEach((n, i) => { pos[n.code] = { x: ((i + 1) / (grp.length + 1)) * w, y, ...n }; });
  });
  const edges = hasse.covering_edges.map((e) => {
    const a = pos[e.from], b = pos[e.to];
    return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="#60a5fa" stroke-width="2" />`;
  }).join("");
  const boxes = nodes.map((n) => {
    const p = pos[n.code];
    return `<rect x="${p.x - 60}" y="${p.y - 15}" width="120" height="30" rx="7" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5" />
            <text x="${p.x}" y="${p.y + 4}" text-anchor="middle" fill="#1e3a8a" font-size="11" font-weight="700">${esc(n.code)} (T${n.tier})</text>`;
  }).join("");
  document.getElementById("u3-hasse-svg").innerHTML = `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${edges}${boxes}</svg>`;
}

// =========================================================================
// UNIT 4: RECURRENCE FORECASTS
// =========================================================================
async function runUnit4() {
  const payload = {
    first_a0: Number(document.getElementById("u4-a0").value),
    first_c: Number(document.getElementById("u4-c").value),
    first_d: Number(document.getElementById("u4-d").value),
    second_c1: Number(document.getElementById("u4-c1").value),
    second_c2: Number(document.getElementById("u4-c2").value),
    second_a0: 10,
    second_a1: 16,
    periods: Number(document.getElementById("u4-periods").value),
    catalog_size: Number(document.getElementById("u4-cat").value),
  };
  const d = await api("POST", "/api/units/4-recurrence", payload);
  const f1 = d.first_order_inventory;
  const f2 = d.second_order_demand;
  const sr = d.catalog_search_recurrence;

  document.getElementById("u4-output").innerHTML = `
    <div class="two-col">
      <div class="subcard">
        <h4>1st-Order Inventory Forecast</h4>
        <div class="formula">${esc(f1.closed_form_solution)}</div>
        <div class="svg-wrap" id="u4-svg-1"></div>
      </div>
      <div class="subcard">
        <h4>2nd-Order Demand (${esc(f2.root_type.replaceAll("_", " "))})</h4>
        <div class="formula">${esc(f2.closed_form_solution)}</div>
        <div class="svg-wrap" id="u4-svg-2"></div>
      </div>
    </div>
    <div class="subcard">
      <h4>Catalog Binary Search Complexity</h4>
      <div class="formula">${esc(sr.recurrence)} ⇒ For ${sr.catalog_size} books, search needs <strong>${sr.exact_comparisons} steps</strong>.</div>
    </div>
  `;

  drawLine("u4-svg-1", f1.table.map((r) => ({ x: r.period, y: r.iterative })), "#2563eb");
  drawLine("u4-svg-2", f2.table.map((r) => ({ x: r.period, y: r.iterative })), "#0d9488");
}

function drawLine(id, pts, color) {
  const w = 480, h = 185, pad = 34;
  const maxX = Math.max(...pts.map((p) => p.x), 1);
  const minY = Math.min(...pts.map((p) => p.y), 0);
  const maxY = Math.max(...pts.map((p) => p.y), 1);
  const sx = (x) => pad + (x / maxX) * (w - pad * 1.4);
  const sy = (y) => h - pad - ((y - minY) / Math.max(1e-9, maxY - minY)) * (h - pad * 1.4);
  const pathD = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.x).toFixed(1)} ${sy(p.y).toFixed(1)}`).join(" ");
  const dots = pts.map((p) => `<circle cx="${sx(p.x)}" cy="${sy(p.y)}" r="3.5" fill="${color}" />`).join("");
  document.getElementById(id).innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">
      <line x1="${pad}" y1="${h - pad}" x2="${w - 15}" y2="${h - pad}" stroke="#cbd5e1" />
      <line x1="${pad}" y1="15" x2="${pad}" y2="${h - pad}" stroke="#cbd5e1" />
      <text x="${pad + 5}" y="20" fill="#64748b" font-size="11">Peak: ${maxY.toFixed(1)}</text>
      <path d="${pathD}" fill="none" stroke="${color}" stroke-width="2.5" />
      ${dots}
    </svg>
  `;
}

// =========================================================================
// UNIT 5: GRAPHS & HUFFMAN
// =========================================================================
async function runUnit5() {
  const payload = {
    source: document.getElementById("u5-src").value,
    target: document.getElementById("u5-dst").value,
    subgraph_cluster: "ALL",
    huffman_message: document.getElementById("u5-msg").value,
  };
  const d = await api("POST", "/api/units/5-graphs", payload);
  const net = d.undirected_network;
  const bc = d.biconnectivity;
  const huf = d.huffman_prefix_codes;

  document.getElementById("u5-output").innerHTML = `
    <div class="two-col">
      <div class="subcard">
        <h4>Library Map (Green = Shortest Path · Amber = Cut-Point · Red = Bridge)</h4>
        <div class="svg-wrap" id="u5-map-svg"></div>
        <div class="formula">Path: <strong>${esc(d.path_and_distances.shortest_path.join(" → "))}</strong> (${d.path_and_distances.shortest_distance} steps) · Cut-Points: [${bc.cut_points.join(", ")}] · Bridges: [${bc.bridges.map((b) => b.join("-")).join(", ")}]</div>
      </div>
      <div class="subcard">
        <h4>Huffman Prefix Codes</h4>
        <div class="formula">Compressed: <strong>${huf.huffman_total_bits} bits</strong> vs ${huf.ascii_8bit_total_bits} ASCII bits (Saved <strong>${huf.compression_vs_ascii_pct}%</strong>)</div>
        <div class="table-box" style="max-height:220px;">
          <table><thead><tr><th>Char</th><th>Freq</th><th>Code</th></tr></thead>
            <tbody>${huf.code_table.map((r) => `<tr><td><code>${esc(r.symbol)}</code></td><td>${r.frequency}</td><td><code>${esc(r.code)}</code></td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
    </div>
    <details>
      <summary>View Block Graph, Cut-Point Graph &amp; Graph Properties</summary>
      <div class="formula" style="margin-top:0.5rem;">
        Handshaking Lemma: ∑deg = ${net.handshaking_lemma.sum_of_degrees} = 2|E| (${net.handshaking_lemma.two_times_edges}) ✓<br/>
        Blocks (${bc.blocks.length}): ${bc.blocks.map((b) => `${b.id}:{${b.vertices.join(",")}}`).join(" | ")}<br/>
        Block Graph Edges: ${bc.block_graph.edges.map((e) => `${e.from}-${e.to}`).join(", ")} · Cut-Point Graph Edges: ${bc.cut_point_graph.edges.map((e) => `${e.from}-${e.to}`).join(", ")}<br/>
        P₄ Self-Complementary (G ≅ Ḡ): ${d.self_complementary_analysis.is_self_complementary}
      </div>
    </details>
  `;

  drawGraphMap(net, bc, d.path_and_distances.shortest_path);
}

function drawGraphMap(net, bc, path) {
  const pos = {};
  net.nodes.forEach((n) => { pos[n.id] = n; });
  const bridges = new Set(bc.bridges.map((b) => [...b].sort().join("-")));
  const cuts = new Set(bc.cut_points);
  const pathSet = new Set();
  for (let i = 0; i < path.length - 1; i++) pathSet.add([path[i], path[i + 1]].sort().join("-"));

  const edges = net.edges.map(([u, v]) => {
    const k = [u, v].sort().join("-");
    const a = pos[u], b = pos[v];
    const col = pathSet.has(k) ? "#16a34a" : bridges.has(k) ? "#dc2626" : "#94a3b8";
    const dash = bridges.has(k) ? "5 4" : "";
    return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${col}" stroke-width="${pathSet.has(k) ? 3.5 : 2}" stroke-dasharray="${dash}" />`;
  }).join("");

  const nodes = net.nodes.map((n) => {
    const fill = cuts.has(n.id) ? "#f59e0b" : "#2563eb";
    return `<circle cx="${n.x}" cy="${n.y}" r="17" fill="${fill}" stroke="#fff" stroke-width="2" />
            <text x="${n.x}" y="${n.y + 4}" text-anchor="middle" fill="#fff" font-size="12" font-weight="700">${esc(n.id)}</text>
            <text x="${n.x}" y="${n.y + 30}" text-anchor="middle" fill="#475569" font-size="10">${esc(n.label.split(":")[0])}</text>`;
  }).join("");

  document.getElementById("u5-map-svg").innerHTML = `<svg viewBox="0 0 700 300" width="700" height="300">${edges}${nodes}</svg>`;
}

// =========================================================================
// UNIT 6: AI OPTIMIZATION
// =========================================================================
async function runUnit6() {
  const lrs = document.getElementById("u6-lrs").value
    .split(",").map((x) => parseFloat(x.trim())).filter((x) => !Number.isNaN(x) && x > 0);
  const payload = {
    a: 2.0, b: 1.5, c: 0.8, x0: 6.0, y0: 4.0, eval_x: 2.0, eval_y: 1.0,
    learning_rates: lrs.length ? lrs : [0.04, 0.15, 0.35, 0.52],
    iterations: 35,
    budget: Number(document.getElementById("u6-budget").value),
    price_x: 5.0, price_y: 4.0,
    alpha: Number(document.getElementById("u6-alpha").value),
    beta: Number(document.getElementById("u6-beta").value),
  };
  const d = await api("POST", "/api/units/6-optimization", payload);
  const lg = d.lagrange_multipliers;
  const hs = d.hessian_and_convexity;

  document.getElementById("u6-output").innerHTML = `
    <div class="three-col">
      <div class="subcard">
        <h4>Optimal Budget Split (Lagrange)</h4>
        <div class="formula">STEM Copies x* = <strong>${lg.optimal_x}</strong><br/>Theory Copies y* = <strong>${lg.optimal_y}</strong><br/>Utility U* = ${lg.optimal_utility}</div>
      </div>
      <div class="subcard">
        <h4>Hessian Convexity</h4>
        <div class="formula">Eigenvalues: [${hs.eigenvalues.join(", ")}]<br/><strong>${esc(hs.classification)}</strong></div>
      </div>
      <div class="subcard">
        <h4>Gradient at Start</h4>
        <div class="formula">∇L(2,1) = [${d.loss_function.gradient_at_eval.join(", ")}]<br/>Max Stable LR &lt; ${hs.max_stable_learning_rate}</div>
      </div>
    </div>
    <div class="two-col">
      <div class="subcard">
        <h4>Gradient Descent Convergence</h4>
        <div class="svg-wrap" id="u6-gd-svg"></div>
      </div>
      <div class="subcard">
        <h4>Learning Rate Comparison</h4>
        <div class="table-box">
          <table><thead><tr><th>Learning Rate</th><th>Status</th><th>Final Loss</th></tr></thead>
            <tbody>${d.gradient_descent_experiments.map((e) => `<tr><td>η = ${e.learning_rate}</td><td><span class="pill ${e.status === "CONVERGED" ? "pill-ok" : e.status.includes("DIVERG") ? "pill-err" : "pill-warn"}">${esc(e.status)}</span></td><td>${e.final_loss}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
    </div>
  `;

  drawGdChart(d.gradient_descent_experiments);
}

function drawGdChart(exps) {
  const cols = ["#16a34a", "#2563eb", "#d97706", "#dc2626"];
  const w = 480, h = 210, pad = 36;
  let maxIt = 1, maxL = 15;
  exps.forEach((e) => e.trajectory.forEach((pt) => {
    maxIt = Math.max(maxIt, pt.iter);
    if (pt.loss < 400) maxL = Math.max(maxL, pt.loss);
  }));
  const sx = (i) => pad + (i / maxIt) * (w - pad * 1.4);
  const sy = (l) => h - pad - (Math.min(l, maxL) / maxL) * (h - pad * 1.4);

  const lines = exps.map((e, idx) => {
    const pts = e.trajectory.filter((p) => p.loss <= maxL * 1.4);
    const dAttr = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.iter).toFixed(1)} ${sy(p.loss).toFixed(1)}`).join(" ");
    return `<path d="${dAttr}" fill="none" stroke="${cols[idx % cols.length]}" stroke-width="2.2" />`;
  }).join("");

  const legend = exps.map((e, idx) => `
    <rect x="${w - 115}" y="${15 + idx * 17}" width="10" height="10" fill="${cols[idx % cols.length]}" />
    <text x="${w - 100}" y="${24 + idx * 17}" fill="#334155" font-size="11">η=${e.learning_rate}</text>
  `).join("");

  document.getElementById("u6-gd-svg").innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">
      <line x1="${pad}" y1="${h - pad}" x2="${w - 15}" y2="${h - pad}" stroke="#cbd5e1" />
      <line x1="${pad}" y1="15" x2="${pad}" y2="${h - pad}" stroke="#cbd5e1" />
      <text x="${pad + 5}" y="20" fill="#64748b" font-size="11">Loss L(x,y)</text>
      ${lines}${legend}
    </svg>
  `;
}

// =========================================================================
// NAVIGATION & INIT
// =========================================================================
function switchTab(tabName) {
  document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
  if (tabName === "unit1" && !document.getElementById("u1-output").innerHTML) runUnit1();
  if (tabName === "unit2" && !document.getElementById("u2-output").innerHTML) runUnit2();
  if (tabName === "unit3" && !document.getElementById("u3-output").innerHTML) runUnit3();
  if (tabName === "unit4" && !document.getElementById("u4-output").innerHTML) runUnit4();
  if (tabName === "unit5" && !document.getElementById("u5-output").innerHTML) runUnit5();
  if (tabName === "unit6" && !document.getElementById("u6-output").innerHTML) runUnit6();
}

window.addEventListener("DOMContentLoaded", async () => {
  document.getElementById("login-form").addEventListener("submit", handleLoginSubmit);
  document.getElementById("fill-librarian").addEventListener("click", () => {
    document.getElementById("login-username").value = "librarian";
    document.getElementById("login-password").value = "lib123";
  });
  document.getElementById("fill-student").addEventListener("click", () => {
    document.getElementById("login-username").value = "4GM24CS001";
    document.getElementById("login-password").value = "student123";
  });
  document.getElementById("btn-logout").addEventListener("click", handleLogout);

  document.querySelectorAll(".nav-btn").forEach((b) => {
    b.addEventListener("click", () => switchTab(b.dataset.tab));
  });

  document.getElementById("btn-reset-db").addEventListener("click", async () => {
    const res = await api("POST", "/api/library/reset", {});
    state.overview = res.overview;
    renderOverview(res.overview);
    const fb = document.getElementById("circ-feedback");
    fb.className = "alert alert-ok";
    fb.textContent = res.message;
  });

  document.getElementById("btn-issue-book").addEventListener("click", () => runCirculation("/api/library/issue"));
  document.getElementById("btn-reserve-book").addEventListener("click", () => runCirculation("/api/library/reserve"));

  document.getElementById("preset-ok").addEventListener("click", () => {
    document.getElementById("circ-student").value = "1";
    document.getElementById("circ-book").value = "4";
    runCirculation("/api/library/issue");
  });
  document.getElementById("preset-overdue").addEventListener("click", () => {
    document.getElementById("circ-student").value = "3";
    document.getElementById("circ-book").value = "4";
    runCirculation("/api/library/issue");
  });
  document.getElementById("preset-reserve").addEventListener("click", () => {
    document.getElementById("circ-student").value = "4";
    document.getElementById("circ-book").value = "3";
    runCirculation("/api/library/reserve");
  });

  document.getElementById("btn-run-u1").addEventListener("click", runUnit1);
  document.getElementById("btn-run-u2").addEventListener("click", runUnit2);
  document.getElementById("btn-run-u3").addEventListener("click", runUnit3);
  document.getElementById("btn-run-u4").addEventListener("click", runUnit4);
  document.getElementById("btn-run-u5").addEventListener("click", runUnit5);
  document.getElementById("btn-run-u6").addEventListener("click", runUnit6);

  document.getElementById("btn-u4-distinct").addEventListener("click", () => {
    document.getElementById("u4-c1").value = "1.0";
    document.getElementById("u4-c2").value = "0.5";
    runUnit4();
  });
  document.getElementById("btn-u4-repeated").addEventListener("click", () => {
    document.getElementById("u4-c1").value = "4.0";
    document.getElementById("u4-c2").value = "-4.0";
    runUnit4();
  });

  await restoreSession();
});

/* Intelligent Library Management System — Glassmorphism Frontend */

const state = {
  token: localStorage.getItem("lib_token") || null,
  user: null,
  overview: null,
  studentDash: null,
  bookQuery: "",
  stuBookQuery: "",
  fetchedBookMeta: null,
  selectedCopyBookId: null,
  circFilter: "ALL",
  chartRange: "7D",
};

const PALETTE = {
  aubergine: "#e0f7fa",
  aubergineDeep: "#155e75",
  silver: "#0f2d3a",
  silverMuted: "#6d8f9c",
  marigold: "#06b6d4",
  marigoldBright: "#0e7490",
  emerald: "#0d9488",
  coral: "#e11d48",
  sky: "#0284c7",
  gridLine: "#cbeaf2",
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

function updateLiveTraceBadge(trace) {
  if (!trace) return;
  const el = document.getElementById("live-trace-pill");
  if (!el) return;
  el.textContent = `${trace.method} ${trace.path} · ${trace.latency_ms}ms`;
  el.classList.remove("hidden");
}

async function api(method, url, body = null, _retried = false) {
  const opts = { method, headers: {}, credentials: "same-origin" };
  if (state.token) {
    opts.headers["Authorization"] = `Bearer ${state.token}`;
  }
  if (body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(url, opts);
  if (res.status === 401 && !_retried && !url.includes("/api/auth/login") && !url.includes("/api/auth/refresh")) {
    const refRes = await fetch("/api/auth/refresh", { method: "POST", credentials: "same-origin" });
    if (refRes.ok) {
      const refData = await refRes.json();
      state.token = refData.token;
      localStorage.setItem("lib_token", refData.token);
      return api(method, url, body, true);
    }
  }
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
  if (data._backend_trace) updateLiveTraceBadge(data._backend_trace);
  return data;
}

async function runSafely(outputId, fn) {
  try {
    await fn();
  } catch (err) {
    const el = document.getElementById(outputId);
    if (el) {
      el.innerHTML = `<div class="alert alert-err"><strong>Input / Computation Error:</strong> ${esc(err.message)}</div>`;
    }
  }
}

// =========================================================================
// AUTHENTICATION (LOGIN / LOGOUT)
// =========================================================================
function setLoginRole(role) {
  const sw = document.getElementById("role-switch");
  const normalized = ["admin", "librarian", "student"].includes(role) ? role : "librarian";
  if (sw) sw.setAttribute("data-role", normalized);
  document.getElementById("role-tab-admin")?.classList.toggle("active", normalized === "admin");
  document.getElementById("role-tab-librarian")?.classList.toggle("active", normalized === "librarian");
  document.getElementById("role-tab-student")?.classList.toggle("active", normalized === "student");

  const lbl = document.getElementById("login-id-label");
  const inp = document.getElementById("login-username");
  const hint = document.getElementById("login-role-hint");
  if (lbl) {
    lbl.textContent =
      normalized === "student" ? "Student USN" : normalized === "admin" ? "Admin Username" : "Librarian Username";
  }
  if (inp) {
    inp.placeholder =
      normalized === "student" ? "e.g. 4GM24CS001" : normalized === "admin" ? "e.g. admin" : "e.g. librarian";
  }
  if (hint) {
    hint.textContent =
      normalized === "student"
        ? "Sign in with your USN to view loans, renew books & search"
        : normalized === "admin"
        ? "Sign in as Admin to manage users, roles, reminders & audit logs"
        : "Sign in to manage circulation, QR scans, analytics & Insights Lab";
  }
}

function applyTheme(themeName) {
  const isDark = themeName === "dark";
  document.body.classList.toggle("theme-dark", isDark);
  localStorage.setItem("lib_theme_v3", isDark ? "dark" : "light");
  const btn = document.getElementById("btn-theme-toggle");
  if (btn) {
    btn.textContent = isDark ? "Light Mode" : "Dark Mode";
    btn.setAttribute("aria-pressed", String(isDark));
  }
}

function startIslandClock() {
  const update = () => {
    const now = new Date();
    const dEl = document.getElementById("clock-date");
    const tEl = document.getElementById("clock-time");
    const cEl = document.getElementById("island-clock");
    if (dEl) dEl.textContent = now.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });
    if (tEl) tEl.textContent = now.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
    if (cEl) {
      const pct = Math.max(0, Math.min(100, ((now.getHours() * 60 + now.getMinutes() - 540) * 100) / 420));
      cEl.style.setProperty("--p", pct.toFixed(1));
    }
  };
  update();
  setInterval(update, 30000);
}

function startFallingLeaves() {
  const canvas = document.getElementById("leaves");
  if (!canvas || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const tints = ["rgba(6,182,212,.34)", "rgba(14,116,144,.22)", "rgba(34,211,238,.36)", "rgba(56,189,248,.30)"];
  const resize = () => {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  };
  resize();
  window.addEventListener("resize", resize);

  const count = Math.min(24, Math.max(10, Math.round(window.innerWidth / 80)));
  const leaves = Array.from({ length: count }, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    r: 7 + Math.random() * 8,
    vy: 0.35 + Math.random() * 0.65,
    vx: (Math.random() - 0.3) * 0.4,
    rot: Math.random() * Math.PI * 2,
    vrot: (Math.random() - 0.5) * 0.018,
    color: tints[Math.floor(Math.random() * tints.length)],
  }));

  const tick = () => {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (const lf of leaves) {
      lf.y += lf.vy;
      lf.x += lf.vx + Math.sin(lf.y * 0.012) * 0.25;
      lf.rot += lf.vrot;
      if (lf.y > canvas.height + 24) {
        lf.y = -20;
        lf.x = Math.random() * canvas.width;
      }
      if (lf.x > canvas.width + 24) lf.x = -20;
      if (lf.x < -24) lf.x = canvas.width + 20;

      ctx.save();
      ctx.translate(lf.x, lf.y);
      ctx.rotate(lf.rot);
      ctx.fillStyle = lf.color;
      ctx.beginPath();
      ctx.moveTo(0, -lf.r);
      ctx.quadraticCurveTo(lf.r * 0.85, 0, 0, lf.r);
      ctx.quadraticCurveTo(-lf.r * 0.85, 0, 0, -lf.r);
      ctx.fill();
      ctx.restore();
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

function showLogin() {
  const screen = document.getElementById("login-screen");
  screen.classList.remove("hidden", "leaving");
  document.getElementById("app-shell").classList.add("hidden");
}

function showApp(user) {
  state.user = user;
  const role = user.role;
  const isStudent = role === "STUDENT";
  const isAdmin = role === "ADMIN";
  const isStaff = role === "ADMIN" || role === "LIBRARIAN";

  document.getElementById("user-badge").textContent = `${user.name}`;
  const subRole = document.getElementById("user-role-sub");
  if (subRole) subRole.textContent = role === "ADMIN" ? "Admin · System" : role === "LIBRARIAN" ? "Librarian · Desk" : "Student · Portal";
  const greet = document.getElementById("topbar-greeting");
  if (greet) greet.textContent = user.name || role;
  const av = document.getElementById("user-avatar");
  if (av) {
    av.textContent = (user.name || user.username || "U").charAt(0).toUpperCase();
    av.title = `${user.name} (${role})`;
  }
  document.getElementById("portal-title").textContent = "INTELLIGENT LMS";
  document.getElementById("portal-subtitle").textContent = isStudent
    ? "Student Library Portal"
    : "Main Campus Library";

  document.querySelectorAll(".admin-only").forEach((el) => el.classList.toggle("hidden", !isAdmin));
  document.querySelectorAll(".staff-only").forEach((el) => el.classList.toggle("hidden", !isStaff));
  document.querySelectorAll(".student-only").forEach((el) => el.classList.toggle("hidden", !isStudent));

  document.getElementById("login-screen").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");
  [
    "stu-payment-feedback",
    "stu-seat-feedback",
    "stu-acq-feedback",
    "stu-action-feedback",
    "stu-browse-feedback",
    "admin-feedback",
    "scheduler-feedback",
    "acq-feedback",
    "notif-feedback",
    "dash-circ-feedback",
  ].forEach((id) => document.getElementById(id)?.classList.add("hidden"));
  switchTab(isStudent ? "student-home" : "overview");
}

async function loadRoleHome(user) {
  if (user.role === "STUDENT") {
    await loadStudentDashboard();
  } else if (user.role === "ADMIN") {
    await Promise.all([loadAdminConsole(), loadOverview()]);
  } else {
    await loadOverview();
  }
}

async function restoreSession() {
  if (!state.token) {
    showLogin();
    return false;
  }
  try {
    const res = await api("GET", "/api/auth/me");
    showApp(res.user);
    await loadRoleHome(res.user);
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
  const btn = document.getElementById("login-submit-btn");
  const card = document.getElementById("login-card");
  const screen = document.getElementById("login-screen");
  errEl.classList.add("hidden");

  const username = document.getElementById("login-username").value.trim();
  const password = document.getElementById("login-password").value.trim();
  if (btn) {
    btn.classList.add("loading");
    btn.textContent = "Signing In...";
  }
  try {
    const res = await api("POST", "/api/auth/login", { username, password });
    state.token = res.token;
    localStorage.setItem("lib_token", res.token);
    screen.classList.add("leaving");
    await new Promise((r) => setTimeout(r, 170));
    showApp(res.user);
    await loadRoleHome(res.user);
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove("hidden");
    if (card) {
      card.classList.remove("shake");
      void card.offsetWidth;
      card.classList.add("shake");
    }
  } finally {
    if (btn) {
      btn.classList.remove("loading");
      btn.textContent = "Sign In";
    }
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
// STUDENT PORTAL
// =========================================================================
async function loadPublicOpac(q = "") {
  const box = document.getElementById("opac-results");
  if (!box) return;
  try {
    const res = await fetch(`/api/opac/catalog?q=${encodeURIComponent(q)}`).then((r) => r.json());
    const books = res.books || [];
    box.innerHTML = books.length
      ? `<table><thead><tr><th>Title</th><th>Stock</th><th>Wing</th></tr></thead><tbody>${books
          .map(
            (b) => `<tr>
              <td><strong>${esc(b.title)}</strong><div class="small muted">${esc(b.author)}${b.eresource_url ? ` · <a href="${esc(b.eresource_url)}" target="_blank" rel="noopener">${esc(b.eresource_format || "Digital")}</a>` : ""}</div></td>
              <td>${b.available_copies > 0 ? `<span class="pill pill-ok">${b.available_copies}/${b.total_copies}</span>` : `<span class="pill pill-err">0/${b.total_copies}</span>`}</td>
              <td class="small">${esc(b.section)}</td>
            </tr>`
          )
          .join("")}</tbody></table>`
      : `<div class="alert muted">No matching titles found in Public OPAC.</div>`;
  } catch (err) {
    box.innerHTML = `<div class="alert alert-err">${esc(err.message)}</div>`;
  }
}

async function loadStudentDashboard() {
  if (!state.user || !state.user.student_id) return;
  const data = await api("GET", `/api/library/student-dashboard/${state.user.student_id}`);
  state.studentDash = data;
  renderStudentDashboard(data);
  await loadStudentEnterpriseModules();
}

async function loadStudentEnterpriseModules() {
  if (!state.user || !state.user.student_id) return;
  const dateInput = document.getElementById("stu-seat-date");
  if (dateInput && !dateInput.value) {
    dateInput.value = new Date().toISOString().slice(0, 10);
  }
  const targetDate = dateInput?.value || new Date().toISOString().slice(0, 10);
  try {
    const [payRes, spaceRes, acqRes] = await Promise.all([
      api("GET", "/api/payments/history"),
      api("GET", `/api/spaces/seats?booking_date=${encodeURIComponent(targetDate)}`),
      api("GET", "/api/acquisitions"),
    ]);

    const txs = payRes.transactions || [];
    const stuFine = Number(state.studentDash?.kpis?.pending_fine_inr || 0);
    const payActs = document.getElementById("stu-payment-actions");
    if (payActs) {
      payActs.innerHTML =
        stuFine > 0
          ? `<button class="btn btn-primary btn-sm" type="button" onclick="payFineOnline('RAZORPAY_TEST')">Pay ₹${stuFine} (Razorpay Test)</button>
             <button class="btn btn-outline btn-sm" type="button" onclick="payFineOnline('STRIPE_TEST')">Pay ₹${stuFine} (Stripe Test)</button>`
          : `<span class="pill pill-ok">No pending fines due</span>`;
    }
    const payTbl = document.getElementById("stu-payments-table");
    if (payTbl) {
      payTbl.innerHTML = txs.length
        ? `<table><thead><tr><th>Receipt</th><th>Type</th><th>Amount</th><th>Status</th><th>PDF</th></tr></thead><tbody>${txs
            .map(
              (tx) => `<tr>
                <td><code>${esc(tx.receipt_number)}</code></td>
                <td class="small">${esc(tx.payment_type)} · ${esc(tx.provider)}</td>
                <td>₹${tx.amount_inr}</td>
                <td><span class="pill ${tx.status === "CAPTURED" ? "pill-ok" : "pill-warn"}">${esc(tx.status)}</span></td>
                <td><a class="btn btn-sm btn-light" href="${esc(tx.receipt_pdf_url)}" target="_blank" rel="noopener">Receipt PDF</a></td>
              </tr>`
            )
            .join("")}</tbody></table>`
        : `<div class="alert muted">No fine/replacement receipts recorded yet.</div>`;
    }

    const seatSel = document.getElementById("stu-seat-select");
    if (seatSel) {
      seatSel.innerHTML = (spaceRes.seats || [])
        .map((st) => `<option value="${st.id}">${esc(st.code)} — ${esc(st.zone)} (${st.seat_type === "DISCUSSION_ROOM" ? "Pod · 6 seats" : "Quiet Desk"})</option>`)
        .join("");
    }
    const bookTbl = document.getElementById("stu-seat-bookings-table");
    if (bookTbl) {
      const bks = spaceRes.bookings || [];
      bookTbl.innerHTML = bks.length
        ? `<table><thead><tr><th>Seat</th><th>Date &amp; Slot</th><th>Status</th><th>Action</th></tr></thead><tbody>${bks
            .map(
              (b) => `<tr>
                <td><strong>${esc(b.seat_code)}</strong><div class="small muted">${esc(b.zone)}</div></td>
                <td class="small">${esc(b.booking_date)} · ${esc(b.slot)}</td>
                <td><span class="pill ${b.status === "CONFIRMED" ? "pill-ok" : "pill-err"}">${esc(b.status)}</span></td>
                <td>${b.status === "CONFIRMED" ? `<button class="btn btn-sm btn-light" type="button" onclick="cancelSeatBooking(${b.id})">Cancel</button>` : "—"}</td>
              </tr>`
            )
            .join("")}</tbody></table>`
        : `<div class="alert muted">No room/seat bookings yet.</div>`;
    }

    const acqTbl = document.getElementById("stu-acq-table");
    if (acqTbl) {
      const reqs = acqRes.requests || [];
      acqTbl.innerHTML = reqs.length
        ? `<table><thead><tr><th>Title</th><th>Dept</th><th>Est.</th><th>PO #</th><th>Status</th></tr></thead><tbody>${reqs
            .slice(0, 8)
            .map(
              (r) => `<tr><td><strong>${esc(r.title)}</strong><div class="small muted">${esc(r.author)}</div></td><td>${esc(r.department)}</td><td>₹${r.estimated_cost_inr}</td><td>${r.po_number ? `<code>${esc(r.po_number)}</code>` : "—"}</td><td><span class="pill pill-info">${esc(r.status)}</span></td></tr>`
            )
            .join("")}</tbody></table>`
        : `<div class="alert muted">No purchase requests submitted yet.</div>`;
    }
  } catch (err) {
    console.warn("Student enterprise load error:", err);
  }
}

function renderStudentBooks(books) {
  const q = state.stuBookQuery.trim().toLowerCase();
  const filtered = q
    ? books.filter(
        (b) =>
          b.title.toLowerCase().includes(q) ||
          b.author.toLowerCase().includes(q) ||
          b.isbn.toLowerCase().includes(q) ||
          b.category_code.toLowerCase().includes(q)
      )
    : books;

  document.getElementById("stu-books-table").innerHTML = `
    <table>
      <thead><tr><th>Book &amp; Author</th><th>Category</th><th>Available</th><th>Action</th></tr></thead>
      <tbody>
        ${filtered
          .map((b) => {
            let actBtn = "";
            if (b.already_borrowed) {
              actBtn = `<span class="pill pill-ok">Borrowed ✓</span>`;
            } else if (b.already_reserved) {
              actBtn = `<span class="pill pill-warn">Waitlisted ✓</span>`;
            } else if (b.available_copies > 0) {
              actBtn = `<button class="btn btn-sm btn-primary" onclick="studentBorrowOrReserve(${b.id}, true)">Borrow</button>`;
            } else {
              actBtn = `<button class="btn btn-sm btn-outline" onclick="studentBorrowOrReserve(${b.id}, false)">Reserve</button>`;
            }
            const eBtn = b.eresource_url
              ? ` <a class="btn btn-sm btn-light" href="${esc(b.eresource_url)}" target="_blank" rel="noopener">${esc(b.eresource_format || "PDF")}</a>`
              : "";
            return `
              <tr>
                <td><strong>${esc(b.title)}</strong>${b.match_reason ? ` <span class="pill pill-info">${esc(b.match_reason)}</span>` : ""}<div class="muted small">${esc(b.author)} · <code>${esc(b.isbn)}</code>${b.publisher ? ` · ${esc(b.publisher)}` : ""}</div></td>
                <td><span class="pill pill-info">${esc(b.category_code)}</span></td>
                <td>${b.available_copies > 0 ? `<span class="pill pill-ok">${b.available_copies}/${b.total_copies}</span>` : `<span class="pill pill-err">Out of stock</span>`}</td>
                <td style="white-space:nowrap;">${actBtn}${eBtn}</td>
              </tr>
            `;
          })
          .join("")}
      </tbody>
    </table>
  `;
}

function renderStudentDashboard(data) {
  const stu = data.student;
  const k = data.kpis;
  const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString() : "—");

  document.getElementById("stu-welcome").textContent = `Welcome, ${stu.name}`;
  document.getElementById("stu-profile-line").textContent = `USN: ${stu.usn} · Card: ${stu.card_id} · Dept: ${stu.department} (Sem ${stu.semester})`;

  document.getElementById("stu-kpis").innerHTML = `
    ${renderKpiCard("Issued Books", `${k.active_loans} / ${k.borrow_limit}`, `Borrow limit ${k.borrow_limit}`, "book", PALETTE.marigoldBright, "4,14 14,10 24,12 34,6 44,9 54,4")}
    ${renderKpiCard("My Reservations", `${k.waiting_reservations}`, "Active queue holds", "clock", PALETTE.marigold, "4,16 14,15 24,11 34,13 44,8 54,7")}
    ${renderKpiCard("Pending Fines", `₹${k.pending_fine_inr}`, k.pending_fine_inr > 0 ? "Pay online anytime" : "All cleared", "wallet", k.pending_fine_inr ? PALETTE.coral : PALETTE.emerald, "4,8 14,10 24,12 34,14 44,16 54,16")}
    ${renderKpiCard("Account Status", k.is_eligible ? "Eligible" : "Restricted", `Sem ${stu.semester} · ${stu.department}`, "check", k.is_eligible ? PALETTE.emerald : PALETTE.coral, "4,12 14,11 24,8 34,9 44,5 54,4")}
  `;

  const noticeEl = document.getElementById("stu-notice-banner");
  if (stu.has_overdue) {
    noticeEl.innerHTML = `<div class="alert alert-err" style="margin-bottom:1rem;"><strong>Overdue Notice:</strong> You have ${stu.overdue_days} overdue day(s) (Pending Fine: ₹${k.pending_fine_inr}). Please return overdue books at the desk to restore borrowing eligibility.</div>`;
  } else if (!stu.is_eligible) {
    noticeEl.innerHTML = `<div class="alert alert-err" style="margin-bottom:1rem;"><strong>Account Blocked:</strong> Please contact the librarian to reactivate borrowing privileges.</div>`;
  } else {
    noticeEl.innerHTML = "";
  }

  document.getElementById("stu-borrowings-table").innerHTML = data.my_borrowings.length
    ? `<table>
        <thead><tr><th>Book</th><th>Due Date</th><th>Renewals</th><th>Status</th><th>Action</th></tr></thead>
        <tbody>
          ${data.my_borrowings
            .map(
              (br) => `
            <tr>
              <td><strong>${esc(br.book_title)}</strong>${br.copy_accession ? ` <span class="pill pill-info">${esc(br.copy_accession)}</span>` : ""}</td>
              <td>${fmtDate(br.due_at)}</td>
              <td>${br.renewals_count ?? 0}/${br.max_renewals ?? 2}</td>
              <td><span class="pill ${br.status === "RETURNED" ? "pill-ok" : br.status === "OVERDUE" || br.status === "LOST" ? "pill-err" : "pill-warn"}">${esc(br.status)}</span></td>
              <td style="white-space:nowrap;">${br.status === "ACTIVE" ? `<button class="btn btn-sm btn-outline" onclick="renewBook(${br.id}, true)">Renew</button>` : ""}${br.copy_id && (br.status === "ACTIVE" || br.status === "OVERDUE") ? ` <button class="btn btn-sm btn-light" onclick="reportLostCopy(${br.copy_id}, ${br.id}, true)">Lost</button>` : br.status !== "ACTIVE" ? "—" : ""}</td>
            </tr>
          `
            )
            .join("")}
        </tbody>
      </table>`
    : `<div class="alert muted">You have no borrowing records yet.</div>`;

  document.getElementById("stu-reservations-table").innerHTML = data.my_reservations.length
    ? `<table>
        <thead><tr><th>Rank</th><th>Book</th><th>Status</th><th>Action</th></tr></thead>
        <tbody>
          ${data.my_reservations
            .map(
              (rs) => `
            <tr>
              <td><strong>#${rs.priority_rank}</strong></td>
              <td>${esc(rs.book_title)}</td>
              <td><span class="pill ${rs.status === "WAITING" ? "pill-warn" : rs.status === "CANCELLED" ? "pill-err" : "pill-ok"}">${esc(rs.status)}</span></td>
              <td>${rs.status === "WAITING" ? `<button class="btn btn-sm btn-light" onclick="cancelReservation(${rs.id})">Cancel</button>` : "—"}</td>
            </tr>
          `
            )
            .join("")}
        </tbody>
      </table>`
    : `<div class="alert muted">No active reservations.</div>`;

  const notifs = data.my_notifications || [];
  const notifEl = document.getElementById("stu-notifs-table");
  if (notifEl) {
    notifEl.innerHTML = notifs.length
      ? `<table><thead><tr><th>Type</th><th>Subject</th><th>Date</th></tr></thead><tbody>${notifs
          .map((n) => `<tr><td><span class="pill pill-info">${esc(n.notification_type)}</span></td><td>${esc(n.subject)}</td><td>${fmtDate(n.created_at)}</td></tr>`)
          .join("")}</tbody></table>`
      : `<div class="alert muted">No reminders or notices yet.</div>`;
  }

  const bookMap = Object.fromEntries(data.books.map((b) => [b.id, b]));
  renderAiBookCards(
    "stu-rec-cards",
    (data.recommended_books || []).map((rec, idx) => ({
      ...(bookMap[rec.book_id] || rec),
      id: rec.book_id,
      match_pct: Math.max(82, 97 - idx * 3),
    })),
    true
  );
  document.getElementById("stu-recommendations-table").innerHTML = `
    <table>
      <thead><tr><th>#</th><th>Title</th><th>Why Recommended</th><th>Available</th><th>Action</th></tr></thead>
      <tbody>
        ${data.recommended_books
          .map((rec, idx) => {
            const bk = bookMap[rec.book_id] || rec;
            const act = bk.already_borrowed
              ? `<span class="pill pill-ok">Borrowed</span>`
              : bk.already_reserved
              ? `<span class="pill pill-warn">Waitlisted</span>`
              : bk.available_copies > 0
              ? `<button class="btn btn-sm btn-primary" onclick="studentBorrowOrReserve(${rec.book_id}, true)">Borrow</button>`
              : `<button class="btn btn-sm btn-outline" onclick="studentBorrowOrReserve(${rec.book_id}, false)">Reserve</button>`;
            return `<tr><td><strong>#${idx + 1}</strong></td><td><strong>${esc(rec.title)}</strong><div class="small muted">${esc(rec.category_code)}</div></td><td class="small">${esc(rec.reason || "Hybrid AI match")}</td><td>${rec.available_copies}/${rec.total_copies}</td><td>${act}</td></tr>`;
          })
          .join("")}
      </tbody>
    </table>
  `;

  renderStudentBooks(data.books);

  const el = data.eligibility_summary;
  document.getElementById("stu-eligibility-card").innerHTML = `
    <div class="alert ${el.can_borrow_available ? "alert-ok" : "alert-err"}" style="margin-bottom:0.85rem;">
      <strong>Overall Status:</strong> ${el.can_borrow_available ? "Eligible to Borrow & Reserve Books" : "Borrowing Currently Restricted"}
    </div>
    <div class="three-col">
      <div class="subcard">
        <h4>Proposition P (Eligible &amp; Under Limit)</h4>
        <div class="formula">P = ${pill(el.P_eligible_under_limit)} · Loans: ${k.active_loans}/${k.borrow_limit}</div>
      </div>
      <div class="subcard">
        <h4>Proposition R (Overdue Penalty)</h4>
        <div class="formula">R = ${pill(!el.R_has_overdue, "Clear (False)", `Overdue (${stu.overdue_days}d)`)} · Fine: ₹${k.pending_fine_inr}</div>
      </div>
      <div class="subcard">
        <h4>Rule Applied: (P ∧ ¬R) ∧ Q ∧ ¬S</h4>
        <div class="formula">Borrow Available: ${pill(el.can_borrow_available, "Allowed", "Blocked")}</div>
      </div>
    </div>
  `;
}

window.studentBorrowOrReserve = async function (book_id, isAvailable) {
  if (!state.user || !state.user.student_id) return;
  const endpoint = isAvailable ? "/api/library/issue" : "/api/library/reserve";
  const res = await api("POST", endpoint, { student_id: state.user.student_id, book_id });
  ["stu-action-feedback", "stu-browse-feedback"].forEach((id) => {
    const fb = document.getElementById(id);
    if (fb) {
      fb.className = `alert ${res.success ? "alert-ok" : "alert-err"}`;
      fb.textContent = res.message;
      fb.classList.remove("hidden");
    }
  });
  await loadStudentDashboard();
};

window.cancelReservation = async function (reservation_id) {
  const res = await api("POST", `/api/library/reservations/${reservation_id}/cancel`, {});
  const fb = document.getElementById("stu-action-feedback");
  if (fb) {
    fb.className = "alert alert-warn";
    fb.textContent = res.message;
    fb.classList.remove("hidden");
  }
  await loadStudentDashboard();
};

window.payFineOnline = async function (provider = "RAZORPAY_TEST") {
  if (!state.user || !state.user.student_id) return;
  const fb = document.getElementById("stu-payment-feedback");
  try {
    const order = await api("POST", "/api/payments/create-order", {
      student_id: state.user.student_id,
      payment_type: "FINE",
      provider,
    });
    const wh = order.test_webhook_payload;
    const capRes = await fetch("/api/payments/webhook", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Webhook-Signature": wh.signature,
      },
      body: JSON.stringify({
        gateway_order_id: wh.gateway_order_id,
        gateway_payment_id: wh.gateway_payment_id,
        status: wh.status,
      }),
    }).then((r) => r.json());
    if (fb) {
      fb.className = "alert alert-ok";
      fb.innerHTML = `${esc(capRes.message)} <a href="${esc(capRes.receipt_pdf_url)}" target="_blank" rel="noopener"><strong>Download PDF Receipt</strong></a>`;
      fb.classList.remove("hidden");
    }
    await loadStudentDashboard();
  } catch (err) {
    if (fb) {
      fb.className = "alert alert-err";
      fb.textContent = err.message;
      fb.classList.remove("hidden");
    }
  }
};

window.cancelSeatBooking = async function (bookingId) {
  const fb = document.getElementById("stu-seat-feedback");
  try {
    const res = await api("POST", `/api/spaces/bookings/${bookingId}/cancel`, {});
    if (fb) {
      fb.className = "alert alert-warn";
      fb.textContent = res.message;
      fb.classList.remove("hidden");
    }
    await loadStudentEnterpriseModules();
  } catch (err) {
    if (fb) {
      fb.className = "alert alert-err";
      fb.textContent = err.message;
      fb.classList.remove("hidden");
    }
  }
};

window.reportLostCopy = async function (copyId, borrowingId, fromStudent = false) {
  const res = await api("POST", `/api/library/copies/${copyId}/report-lost`, { borrowing_id: borrowingId, notes: "Reported via portal" });
  const fbId = fromStudent ? "stu-action-feedback" : "circ-feedback";
  const fb = document.getElementById(fbId);
  if (fb) {
    fb.className = "alert alert-warn";
    fb.textContent = res.message;
    fb.classList.remove("hidden");
  }
  if (fromStudent) {
    await loadStudentDashboard();
  } else {
    state.overview = res.overview;
    renderOverview(res.overview);
  }
};

// =========================================================================
// LIBRARY DESK (LIBRARIAN)
// =========================================================================
async function loadOverview() {
  const data = await api("GET", "/api/library/overview");
  state.overview = data;
  renderOverview(data);
}

function renderBooksTable(books) {
  const q = state.bookQuery.trim().toLowerCase();
  const filtered = q
    ? books.filter(
        (b) =>
          b.title.toLowerCase().includes(q) ||
          b.author.toLowerCase().includes(q) ||
          b.isbn.toLowerCase().includes(q) ||
          b.category_code.toLowerCase().includes(q)
      )
    : books;

  document.getElementById("books-table").innerHTML = `
    <table>
      <thead><tr><th>Title &amp; Author</th><th>Category</th><th>Priority</th><th>Available</th><th>Copies / QR</th></tr></thead>
      <tbody>
        ${filtered
          .map(
            (b) => `
          <tr>
            <td><strong>${esc(b.title)}</strong><div class="muted small">${esc(b.author)} · <code>${esc(b.isbn)}</code>${b.eresource_url ? ` · <a href="${esc(b.eresource_url)}" target="_blank" rel="noopener">${esc(b.eresource_format || "Digital")}</a>` : ""}</div></td>
            <td><span class="pill pill-info">${esc(b.category_code)}</span></td>
            <td><span class="pill pill-warn">${esc(b.priority_level)}</span></td>
            <td>${
              b.available_copies > 0
                ? `<span class="pill pill-ok">${b.available_copies}/${b.total_copies}</span>`
                : `<span class="pill pill-err">0/${b.total_copies}</span>`
            }</td>
            <td><button class="btn btn-sm btn-outline" type="button" onclick="inspectBookCopies(${b.id})">Copies</button></td>
          </tr>
        `
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function updateCirculationCopiesDropdown() {
  const sel = document.getElementById("circ-copy");
  const bookId = Number(document.getElementById("circ-book")?.value);
  if (!sel || !state.overview) return;
  const availCopies = (state.overview.copies || []).filter((c) => c.book_id === bookId && c.status === "Available");
  sel.innerHTML =
    `<option value="">Auto-select first available copy (${availCopies.length} free)</option>` +
    availCopies
      .map((c) => `<option value="${c.id}">${esc(c.accession_number)} (${esc(c.barcode_id)}) · ${esc(c.shelf_location)}</option>`)
      .join("");
}

window.inspectBookCopies = function (bookId) {
  state.selectedCopyBookId = bookId;
  const panel = document.getElementById("copy-inventory-panel");
  if (!panel || !state.overview) return;
  const bk = (state.overview.books || []).find((b) => b.id === bookId);
  const copies = (state.overview.copies || []).filter((c) => c.book_id === bookId);
  panel.classList.remove("hidden");
  panel.innerHTML = `
    <div class="subcard">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:0.6rem;flex-wrap:wrap;margin-bottom:0.55rem;">
        <h4 style="margin:0;">Physical Copy Inventory — ${esc(bk ? bk.title : "Book #" + bookId)} (${copies.length})</h4>
        <div>
          <button class="btn btn-sm btn-primary" type="button" onclick="addPhysicalCopy(${bookId})">+ Add Copy</button>
          <button class="btn btn-sm btn-light" type="button" onclick="document.getElementById('copy-inventory-panel').classList.add('hidden')">Close</button>
        </div>
      </div>
      <div class="table-box">
        <table>
          <thead><tr><th>Accession #</th><th>Barcode</th><th>Shelf</th><th>Status</th><th>Update / QR</th></tr></thead>
          <tbody>
            ${copies
              .map(
                (cp) => `<tr>
                  <td><code>${esc(cp.accession_number)}</code></td>
                  <td class="small"><code>${esc(cp.barcode_id)}</code></td>
                  <td class="small">${esc(cp.shelf_location)}</td>
                  <td>
                    <select class="compact-select" onchange="updateCopyStatus(${cp.id}, this.value)">
                      ${["Available", "Issued", "Reserved", "In Repair", "Lost"]
                        .map((st) => `<option value="${st}" ${cp.status === st ? "selected" : ""}>${st}</option>`)
                        .join("")}
                    </select>
                  </td>
                  <td style="white-space:nowrap;">
                    <button class="btn btn-sm btn-outline" type="button" onclick="previewCopyQr(${cp.id}, '${esc(cp.accession_number)}')">Copy QR</button>
                  </td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
};

window.addPhysicalCopy = async function (bookId) {
  const res = await api("POST", `/api/library/books/${bookId}/copies`, {});
  state.overview = res.overview;
  renderOverview(res.overview);
  inspectBookCopies(bookId);
};

window.updateCopyStatus = async function (copyId, statusVal) {
  const res = await api("PATCH", `/api/library/copies/${copyId}`, { status: statusVal });
  state.overview = res.overview;
  renderOverview(res.overview);
  if (state.selectedCopyBookId) inspectBookCopies(state.selectedCopyBookId);
};

window.previewCopyQr = async function (copyId, accNo) {
  const r = await fetch(`/api/library/copies/${copyId}/qr`);
  const svg = await r.text();
  const scanIn = document.getElementById("scan-book-code");
  if (scanIn) scanIn.value = `LIB-COPY:${copyId}:${accNo}`;
  switchTab("circulation");
  const area = document.getElementById("qr-preview-area");
  if (!area) return;
  area.innerHTML = `
    <div class="qr-preview-box">
      ${svg}
      <div class="small"><strong>Copy ${esc(accNo)}</strong></div>
      <code>LIB-COPY:${copyId}:${esc(accNo)}</code>
    </div>
  `;
  area.scrollIntoView({ behavior: "smooth", block: "nearest" });
};

function renderKpiCard(title, value, sub, iconKind, colorHex, sparkPoints) {
  const icons = {
    book: `<svg viewBox="0 0 24 24"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`,
    swap: `<svg viewBox="0 0 24 24"><path d="M17 2l4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/></svg>`,
    clock: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>`,
    wallet: `<svg viewBox="0 0 24 24"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20"/></svg>`,
    check: `<svg viewBox="0 0 24 24"><path d="M9 12l2 2 4-4"/><circle cx="12" cy="12" r="9"/></svg>`,
  };
  return `
    <div class="kpi-card">
      <div class="kpi-top">
        <span class="kpi-title">${esc(title)}</span>
        <span class="kpi-icon-box" style="color:${colorHex}">${icons[iconKind] || icons.book}</span>
      </div>
      <div class="kpi-val" style="${colorHex === PALETTE.coral ? `color:${PALETTE.coral}` : ""}">${esc(value)}</div>
      <div class="kpi-bot">
        <span class="kpi-sub">${esc(sub)}</span>
        <svg class="kpi-spark" viewBox="0 0 58 22" preserveAspectRatio="none">
          <polyline fill="none" stroke="${colorHex}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" points="${sparkPoints}" />
        </svg>
      </div>
    </div>
  `;
}

function renderAiBookCards(containerId, books, isStudentView = false) {
  const box = document.getElementById(containerId);
  if (!box) return;
  const coverPalettes = {
    "CAT-DM": "linear-gradient(135deg,#0e7490 0%,#06b6d4 100%)",
    "CAT-ALG": "linear-gradient(135deg,#0284c7 0%,#38bdf8 100%)",
    "CAT-AI": "linear-gradient(135deg,#0f766e 0%,#14b8a6 100%)",
    "CAT-OPT": "linear-gradient(135deg,#155e75 0%,#0891b2 100%)",
    "CAT-NET": "linear-gradient(135deg,#0369a1 0%,#06b6d4 100%)",
    "CAT-ARC": "linear-gradient(135deg,#1e3a5f 0%,#0e7490 100%)",
    "CAT-GEN": "linear-gradient(135deg,#0e7490 0%,#22d3ee 100%)",
  };
  const top4 = (books || []).slice(0, 4);
  box.innerHTML = top4
    .map((b, idx) => {
      const grad = coverPalettes[b.category_code] || coverPalettes["CAT-DM"];
      const matchScore = b.match_pct || Math.min(98, Math.max(82, Number(b.demand_score || 85)));
      const availBadge =
        b.available_copies > 0
          ? `<span class="pill pill-ok">Available (${b.available_copies})</span>`
          : `<span class="pill pill-warn">Waitlist</span>`;
      const actionBtn = isStudentView
        ? b.available_copies > 0
          ? `<button class="btn btn-sm btn-primary" style="width:100%;" onclick="studentBorrowOrReserve(${b.id}, true)">Borrow</button>`
          : `<button class="btn btn-sm btn-outline" style="width:100%;" onclick="studentBorrowOrReserve(${b.id}, false)">Reserve</button>`
        : `<button class="btn btn-sm btn-light" style="width:100%;" onclick="switchTab('catalog'); inspectBookCopies(${b.id});">Copies (${b.total_copies})</button>`;
      return `
        <div class="book-mini-card">
          <div class="book-cover-art" style="background:${grad};">
            <span class="book-match-badge">${matchScore}% Match</span>
            <span class="book-cover-title">${esc(b.title)}</span>
          </div>
          <div>
            <div class="book-mini-title" title="${esc(b.title)}">${esc(b.title)}</div>
            <div class="book-mini-author" title="${esc(b.author)}">${esc(b.author || "")}</div>
          </div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:0.25rem;flex-wrap:wrap;">${availBadge}</div>
          ${actionBtn}
        </div>
      `;
    })
    .join("");
}

function renderDashboardAnalyticsChart(data) {
  const el = document.getElementById("dash-analytics-chart");
  const bar = document.getElementById("dash-forecast-bar");
  if (!el) return;

  const range = state.chartRange || "7D";
  const baseActive = Math.max(4, (data.kpis?.active_borrowings || 5) * 10);
  const seriesByRange = {
    "7D": {
      labels: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
      issued: [baseActive * 0.68, baseActive * 0.55, baseActive * 0.92, baseActive * 0.72, baseActive * 0.96, baseActive * 1.24, baseActive * 0.98],
      returns: [baseActive * 0.48, baseActive * 0.74, baseActive * 0.62, baseActive * 0.88, baseActive * 0.70, baseActive * 0.80, baseActive * 1.15],
      note: "AI Forecast: Peak weekend demand (+15%)",
    },
    "30D": {
      labels: ["Wk 1", "Wk 2", "Wk 3", "Wk 4"],
      issued: [baseActive * 2.4, baseActive * 2.8, baseActive * 2.6, baseActive * 3.2],
      returns: [baseActive * 2.1, baseActive * 2.4, baseActive * 2.7, baseActive * 2.9],
      note: "AI Forecast: Steady upward midterm trend",
    },
    "12M": {
      labels: ["Jan", "Mar", "May", "Jul", "Sep", "Nov"],
      issued: [baseActive * 6.5, baseActive * 8.2, baseActive * 7.4, baseActive * 5.8, baseActive * 9.1, baseActive * 9.6],
      returns: [baseActive * 6.1, baseActive * 7.6, baseActive * 7.8, baseActive * 5.6, baseActive * 8.4, baseActive * 8.9],
      note: "AI Forecast: Semester peak in Sep–Nov",
    },
  };
  const cfg = seriesByRange[range] || seriesByRange["7D"];
  const w = 520, h = 195, padL = 36, padR = 16, padT = 18, padB = 28;
  const maxVal = Math.max(...cfg.issued, ...cfg.returns, 10) * 1.15;
  const pts = (arr) =>
    arr
      .map((val, idx) => {
        const x = padL + (idx / Math.max(1, arr.length - 1)) * (w - padL - padR);
        const y = padT + (1 - val / maxVal) * (h - padT - padB);
        return [x, y];
      });
  const issuedPts = pts(cfg.issued);
  const retPts = pts(cfg.returns);
  const toPath = (p) => p.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");

  const gridLines = [0.25, 0.5, 0.75, 1]
    .map((f) => {
      const y = padT + (1 - f) * (h - padT - padB);
      const lbl = Math.round(maxVal * f);
      return `<line x1="${padL}" y1="${y.toFixed(1)}" x2="${w - padR}" y2="${y.toFixed(1)}" stroke="${PALETTE.gridLine}" stroke-dasharray="3 3" />
              <text x="4" y="${(y + 4).toFixed(1)}" fill="${PALETTE.silverMuted}" font-size="10">${lbl}</text>`;
    })
    .join("");
  const xLabels = cfg.labels
    .map((lbl, idx) => {
      const x = padL + (idx / Math.max(1, cfg.labels.length - 1)) * (w - padL - padR);
      return `<text x="${x.toFixed(1)}" y="${h - 6}" text-anchor="middle" fill="${PALETTE.silverMuted}" font-size="10">${esc(lbl)}</text>`;
    })
    .join("");

  el.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}">
      ${gridLines}
      ${xLabels}
      <path d="${toPath(retPts)}" fill="none" stroke="${PALETTE.marigoldBright}" stroke-width="2.6" stroke-linecap="round" />
      <path d="${toPath(issuedPts)}" fill="none" stroke="${PALETTE.marigold}" stroke-width="3" stroke-linecap="round" />
      ${retPts.map(([x, y]) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4" fill="#fff" stroke="${PALETTE.marigoldBright}" stroke-width="2.2" />`).join("")}
      ${issuedPts.map(([x, y]) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.3" fill="#fff" stroke="${PALETTE.marigold}" stroke-width="2.4" />`).join("")}
    </svg>
  `;
  if (bar) {
    bar.innerHTML = `
      <span class="forecast-pill">${esc(cfg.note)}</span>
      <span class="small muted">
        <strong style="color:${PALETTE.marigold};">●</strong> Issued Velocity &nbsp;
        <strong style="color:${PALETTE.marigoldBright};">●</strong> Returns &amp; Restocks
      </span>
    `;
  }
}

function renderFilteredBorrowingsTable(data) {
  const filter = state.circFilter || "ALL";
  const now = Date.now();
  const rows = (data.borrowings || []).filter((br) => {
    if (filter === "ALL") return true;
    if (filter === "DUE_SOON") {
      if (br.status !== "ACTIVE") return false;
      const diffDays = (new Date(br.due_at).getTime() - now) / 86400000;
      return diffDays <= 7;
    }
    return br.status === filter;
  });

  document.getElementById("borrowings-table").innerHTML = rows.length
    ? `<table>
        <thead><tr><th>Patron / ID</th><th>Book &amp; Copy</th><th>Issue Date</th><th>Due Date</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>
          ${rows
            .map(
              (br) => `
            <tr>
              <td><strong>${esc(br.student_name)}</strong><div class="small muted"><code>${esc(br.student_usn)}</code></div></td>
              <td>${esc(br.book_title)}${br.copy_accession ? ` <span class="pill pill-info">${esc(br.copy_accession)}</span>` : ""}</td>
              <td class="small">${new Date(br.issued_at).toLocaleDateString()}</td>
              <td class="small">${new Date(br.due_at).toLocaleDateString()}</td>
              <td><span class="pill ${br.status === "RETURNED" ? "pill-ok" : br.status === "OVERDUE" || br.status === "LOST" ? "pill-err" : "pill-warn"}">${esc(br.status)}</span></td>
              <td style="white-space:nowrap;">
                ${br.copy_id ? `<button class="btn btn-sm btn-light" onclick="previewCopyQr(${br.copy_id}, '${esc(br.copy_accession || "COPY")}')">Scan QR</button>` : ""}
                ${br.status !== "RETURNED" && br.status !== "LOST" ? ` <button class="btn btn-sm btn-outline" onclick="returnBook(${br.id})">Return</button>` : ""}
                ${br.status === "ACTIVE" ? ` <button class="btn btn-sm btn-light" onclick="renewBook(${br.id}, false)">Renew</button>` : ""}
                ${br.copy_id && (br.status === "ACTIVE" || br.status === "OVERDUE") ? ` <button class="btn btn-sm btn-light" onclick="reportLostCopy(${br.copy_id}, ${br.id}, false)">Lost</button>` : ""}
              </td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>`
    : `<div class="alert muted">No circulation records match filter "${esc(filter)}".</div>`;
}

function renderOverview(data) {
  const k = data.kpis;
  const totalFines = (data.students || []).reduce((acc, s) => acc + Number(s.fine_balance || 0), 0);
  const totalLimit = (data.students || []).reduce((acc, s) => acc + Number(s.borrow_limit || 4), 0) || 1;
  const capPct = Math.round((k.active_borrowings / totalLimit) * 100);

  document.getElementById("overview-kpis").innerHTML = `
    ${renderKpiCard("Total Books", `${k.total_copies}`, `${k.available_copies} available · ${k.total_titles} titles`, "book", PALETTE.marigold, "4,16 14,13 24,14 34,9 44,7 54,4")}
    ${renderKpiCard("Active Loans", `${k.active_borrowings}`, `${capPct}% capacity · ${k.waiting_reservations} holds`, "swap", PALETTE.marigoldBright, "4,14 14,16 24,11 34,12 44,6 54,5")}
    ${renderKpiCard("Overdue Items", `${k.overdue_borrowings}`, k.overdue_borrowings ? "Alerts queued" : "All on schedule", "clock", k.overdue_borrowings ? PALETTE.coral : PALETTE.emerald, "4,6 14,9 24,8 34,12 44,14 54,16")}
    ${renderKpiCard("Pending Fines", `₹${Math.round(totalFines)}`, "Online gateway ready", "wallet", PALETTE.emerald, "4,15 14,13 24,10 34,11 44,6 54,3")}
  `;

  renderDashboardAnalyticsChart(data);
  const topBooks = [...(data.books || [])].sort((a, b) => Number(b.demand_score || 0) - Number(a.demand_score || 0));
  renderAiBookCards("dash-ai-cards", topBooks, false);

  const stuHtml = data.students
    .map((s) => `<option value="${s.id}">${esc(s.name)} (${esc(s.usn)}) — ${s.has_overdue ? "OVERDUE" : s.is_eligible ? "Eligible" : "Blocked"}</option>`)
    .join("");
  document.getElementById("circ-student").innerHTML = stuHtml;
  document.getElementById("u3-student").innerHTML = stuHtml;

  document.getElementById("circ-book").innerHTML = data.books
    .map((b) => `<option value="${b.id}">${esc(b.title)} (${b.available_copies} avail)</option>`)
    .join("");
  updateCirculationCopiesDropdown();

  renderFilteredBorrowingsTable(data);

  document.getElementById("reservations-table").innerHTML = `
    <table>
      <thead><tr><th>Rank</th><th>Student</th><th>Book</th><th>Status</th></tr></thead>
      <tbody>
        ${data.reservations
          .map(
            (rs) => `
          <tr>
            <td><strong>#${rs.priority_rank}</strong></td>
            <td>${esc(rs.student_name)}</td>
            <td>${esc(rs.book_title)}</td>
            <td><span class="pill ${rs.status === "WAITING" ? "pill-warn" : "pill-ok"}">${esc(rs.status)}</span></td>
          </tr>
        `
          )
          .join("")}
      </tbody>
    </table>
  `;

  document.getElementById("students-table").innerHTML = `
    <table>
      <thead><tr><th>USN</th><th>Name</th><th>Status</th><th>Loans</th><th>Fine</th><th>Control</th></tr></thead>
      <tbody>
        ${data.students
          .map(
            (s) => `
          <tr>
            <td><code>${esc(s.usn)}</code></td>
            <td>${esc(s.name)}<div class="muted small">${esc(s.department)} (S${s.semester})</div></td>
            <td>${
              s.has_overdue
                ? `<span class="pill pill-err">${s.overdue_days}d overdue</span>`
                : s.is_eligible
                ? `<span class="pill pill-ok">Eligible</span>`
                : `<span class="pill pill-err">Blocked</span>`
            }</td>
            <td>${s.active_borrowed}/${s.borrow_limit}</td>
            <td>${s.fine_balance > 0 ? `<span class="pill pill-err">₹${s.fine_balance}</span>` : "₹0"}</td>
            <td><button class="btn btn-sm btn-light" onclick="toggleStudentEligibility(${s.id})">${s.is_eligible ? "Block" : "Unblock"}</button></td>
          </tr>
        `
          )
          .join("")}
      </tbody>
    </table>
  `;

  renderBooksTable(data.books);
}

function renderCirculationLogicProof(logicEval) {
  if (!logicEval) return;
  const inp = logicEval.inputs;
  const steps = logicEval.inference_steps
    .map((s) => `<li><strong>${esc(s.rule)}:</strong> ${esc(s.value)}</li>`)
    .join("");
  document.getElementById("circ-logic-proof").innerHTML = `
    <details>
      <summary>View Unit 1 Logic Proof (P=${inp.P}, Q=${inp.Q}, R=${inp.R}, S=${inp.S})</summary>
      <ul class="small" style="padding-left:1.1rem;margin:0.45rem 0 0;">${steps}</ul>
    </details>
  `;
}

async function runCirculation(endpoint) {
  const student_id = Number(document.getElementById("circ-student").value);
  const book_id = Number(document.getElementById("circ-book").value);
  const copyVal = document.getElementById("circ-copy")?.value;
  const payload = { student_id, book_id };
  if (endpoint.includes("issue") && copyVal) {
    payload.copy_id = Number(copyVal);
  }
  const res = await api("POST", endpoint, payload);

  const fb = document.getElementById("circ-feedback");
  fb.className = `alert ${res.success ? "alert-ok" : "alert-err"}`;
  fb.textContent = res.message;
  renderCirculationLogicProof(res.logic_evaluation);

  state.overview = res.overview;
  renderOverview(res.overview);
}

window.returnBook = async function (borrowing_id) {
  const res = await api("POST", "/api/library/return", { borrowing_id });
  const fb = document.getElementById("circ-feedback");
  fb.className = "alert alert-ok";
  fb.textContent = res.message;
  renderCirculationLogicProof(res.logic_evaluation);
  state.overview = res.overview;
  renderOverview(res.overview);
};

window.renewBook = async function (borrowing_id, fromStudentPortal = false) {
  const res = await api("POST", "/api/library/renew", { borrowing_id });
  if (fromStudentPortal) {
    const fb = document.getElementById("stu-action-feedback");
    if (fb) {
      fb.className = `alert ${res.success ? "alert-ok" : "alert-err"}`;
      fb.textContent = res.message;
      fb.classList.remove("hidden");
    }
    await loadStudentDashboard();
  } else {
    const fb = document.getElementById("circ-feedback");
    fb.className = `alert ${res.success ? "alert-ok" : "alert-err"}`;
    fb.textContent = res.message;
    state.overview = res.overview;
    renderOverview(res.overview);
  }
};

// =========================================================================
// ADMIN CONSOLE & ANALYTICS DASHBOARD
// =========================================================================
async function loadAdminConsole() {
  const [usersRes, auditRes, notifRes, schedRes, acqRes] = await Promise.all([
    api("GET", "/api/admin/users"),
    api("GET", "/api/audit-logs?limit=25"),
    api("GET", "/api/notifications"),
    api("GET", "/api/scheduler/status"),
    api("GET", "/api/acquisitions"),
  ]);
  const users = usersRes.users || [];
  const audits = auditRes.audit_logs || [];
  const notifs = notifRes.notifications || [];

  document.getElementById("admin-kpis").innerHTML = `
    <div class="stat-card"><div class="stat-label">Total Users</div><div class="stat-value">${users.length}</div></div>
    <div class="stat-card"><div class="stat-label">Admins</div><div class="stat-value stat-accent">${users.filter((u) => u.role === "ADMIN").length}</div></div>
    <div class="stat-card"><div class="stat-label">Librarians</div><div class="stat-value">${users.filter((u) => u.role === "LIBRARIAN").length}</div></div>
    <div class="stat-card"><div class="stat-label">Students</div><div class="stat-value">${users.filter((u) => u.role === "STUDENT").length}</div></div>
    <div class="stat-card"><div class="stat-label">Audit Events</div><div class="stat-value">${audits.length}</div></div>
    <div class="stat-card"><div class="stat-label">Reminders Sent</div><div class="stat-value">${notifs.length}</div></div>
  `;

  document.getElementById("admin-users-table").innerHTML = `
    <table>
      <thead><tr><th>Username</th><th>Name</th><th>Role</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody>
        ${users
          .map(
            (u) => `
          <tr>
            <td><code>${esc(u.username)}</code></td>
            <td>${esc(u.name)}<div class="small muted">${esc(u.email)}</div></td>
            <td>
              <select class="compact-select" onchange="adminChangeRole(${u.id}, this.value)" aria-label="Change role for ${esc(u.username)}">
                <option value="ADMIN" ${u.role === "ADMIN" ? "selected" : ""}>ADMIN</option>
                <option value="LIBRARIAN" ${u.role === "LIBRARIAN" ? "selected" : ""}>LIBRARIAN</option>
                <option value="STUDENT" ${u.role === "STUDENT" ? "selected" : ""}>STUDENT</option>
              </select>
            </td>
            <td>${pill(u.is_active, "Active", "Disabled")}</td>
            <td><button class="btn btn-sm btn-light" onclick="adminToggleUser(${u.id})">${u.is_active ? "Disable" : "Enable"}</button></td>
          </tr>
        `
          )
          .join("")}
      </tbody>
    </table>
  `;

  document.getElementById("admin-notifications-table").innerHTML = notifs.length
    ? `<table><thead><tr><th>Recipient</th><th>Type</th><th>Status</th></tr></thead><tbody>${notifs
        .slice(0, 12)
        .map((n) => `<tr><td>${esc(n.recipient_name)}<div class="small muted">${esc(n.recipient_email)}</div></td><td><span class="pill pill-info">${esc(n.notification_type)}</span></td><td><span class="pill pill-ok">${esc(n.status)}</span></td></tr>`)
        .join("")}</tbody></table>`
    : `<div class="alert muted">No reminders dispatched yet.</div>`;

  document.getElementById("admin-audit-table").innerHTML = `
    <table>
      <thead><tr><th>Actor</th><th>Action</th><th>Entity</th><th>Details</th><th>Time</th></tr></thead>
      <tbody>${audits
        .map((a) => `<tr><td><code>${esc(a.actor_username)}</code> <span class="pill pill-info">${esc(a.actor_role)}</span></td><td><strong>${esc(a.action)}</strong></td><td>${esc(a.entity_type)} #${esc(a.entity_id)}</td><td class="small">${esc(a.details)}</td><td class="small">${new Date(a.created_at).toLocaleString()}</td></tr>`)
        .join("")}</tbody>
    </table>
  `;

  const schedBox = document.getElementById("admin-scheduler-status");
  if (schedBox && schedRes) {
    const runs = schedRes.recent_runs || [];
    schedBox.innerHTML = `
      <div class="alert alert-warn" style="margin-bottom:0.65rem;">
        <strong>Cron:</strong> ${esc(schedRes.cron_schedule)} · <strong>Hold Expiry:</strong> ${schedRes.hold_expiry_hours}h ·
        <strong>Worker:</strong> ${schedRes.scheduler_running ? "Active" : "Paused"}
      </div>
      ${
        runs.length
          ? `<div class="table-box"><table><thead><tr><th>Trigger</th><th>Summary</th><th>Time</th></tr></thead><tbody>${runs
              .map((r) => `<tr><td><span class="pill pill-info">${esc(r.trigger_type)}</span></td><td class="small">${esc(r.summary)}</td><td class="small">${new Date(r.ran_at).toLocaleString()}</td></tr>`)
              .join("")}</tbody></table></div>`
          : `<div class="alert muted">No scheduled maintenance runs recorded yet.</div>`
      }
    `;
  }

  const budgetsTbl = document.getElementById("admin-budgets-table");
  if (budgetsTbl && acqRes) {
    const budgets = acqRes.budgets || [];
    budgetsTbl.innerHTML = `
      <table><thead><tr><th>Department</th><th>Allocated</th><th>Spent</th><th>Remaining</th></tr></thead>
      <tbody>${budgets
        .map((b) => `<tr><td><strong>${esc(b.department)}</strong></td><td>₹${b.allocated_inr}</td><td>₹${b.spent_inr}</td><td><span class="pill pill-ok">₹${b.remaining_inr}</span></td></tr>`)
        .join("")}</tbody></table>
    `;
  }
  const acqAdminTbl = document.getElementById("admin-acquisitions-table");
  if (acqAdminTbl && acqRes) {
    const reqs = acqRes.requests || [];
    acqAdminTbl.innerHTML = reqs.length
      ? `<table><thead><tr><th>Title / Dept</th><th>Cost</th><th>PO</th><th>Status</th><th>Update</th></tr></thead>
        <tbody>${reqs
          .map(
            (r) => `<tr>
              <td><strong>${esc(r.title)}</strong><div class="small muted">${esc(r.department)} · ${esc(r.requester)}</div></td>
              <td>₹${r.estimated_cost_inr}</td>
              <td>${r.po_number ? `<code>${esc(r.po_number)}</code>` : "—"}</td>
              <td><span class="pill pill-info">${esc(r.status)}</span></td>
              <td style="white-space:nowrap;">
                ${r.status === "REQUESTED" ? `<button class="btn btn-sm btn-outline" type="button" onclick="adminUpdateAcq(${r.id}, 'APPROVED')">Approve</button>` : ""}
                ${r.status === "APPROVED" ? `<button class="btn btn-sm btn-primary" type="button" onclick="adminUpdateAcq(${r.id}, 'ORDERED')">Place PO</button>` : ""}
                ${r.status === "ORDERED" ? `<button class="btn btn-sm btn-light" type="button" onclick="adminUpdateAcq(${r.id}, 'RECEIVED')">Receive</button>` : ""}
              </td>
            </tr>`
          )
          .join("")}</tbody></table>`
      : `<div class="alert muted">No acquisition requests yet.</div>`;
  }
}

window.adminUpdateAcq = async function (reqId, nextStatus) {
  const fb = document.getElementById("acq-feedback");
  try {
    const body = { status: nextStatus };
    if (nextStatus === "ORDERED") {
      body.vendor_name = "Academic Press India";
      body.po_number = `PO-2026-${reqId}`;
    }
    const res = await api("PATCH", `/api/acquisitions/${reqId}`, body);
    if (fb) {
      fb.className = "alert alert-ok";
      fb.textContent = res.message;
      fb.classList.remove("hidden");
    }
    await loadAdminConsole();
  } catch (err) {
    if (fb) {
      fb.className = "alert alert-err";
      fb.textContent = err.message;
      fb.classList.remove("hidden");
    }
  }
};

window.adminChangeRole = async function (userId, role) {
  const fb = document.getElementById("admin-feedback");
  try {
    await api("PATCH", `/api/admin/users/${userId}/role`, { role });
    fb.className = "alert alert-ok";
    fb.textContent = `Updated user #${userId} role to ${role}.`;
    fb.classList.remove("hidden");
    await loadAdminConsole();
  } catch (err) {
    fb.className = "alert alert-err";
    fb.textContent = err.message;
    fb.classList.remove("hidden");
  }
};

window.adminToggleUser = async function (userId) {
  const fb = document.getElementById("admin-feedback");
  try {
    const res = await api("PATCH", `/api/admin/users/${userId}/toggle-active`, {});
    fb.className = "alert alert-warn";
    fb.textContent = `${res.user.username} is now ${res.user.is_active ? "Active" : "Disabled"}.`;
    fb.classList.remove("hidden");
    await loadAdminConsole();
  } catch (err) {
    fb.className = "alert alert-err";
    fb.textContent = err.message;
    fb.classList.remove("hidden");
  }
};

async function loadAnalyticsDashboard() {
  const d = await api("GET", "/api/analytics/overview?periods=8");
  const s = d.summary;
  const ot = d.overdue_trends;

  document.getElementById("analytics-output").innerHTML = `
    <div class="stats-row">
      <div class="stat-card"><div class="stat-label">Active Loans</div><div class="stat-value">${s.active_loans}</div></div>
      <div class="stat-card"><div class="stat-label">Overdue Rate</div><div class="stat-value" style="color:${s.overdue_rate_pct > 20 ? PALETTE.coral : PALETTE.emerald}">${s.overdue_rate_pct}%</div></div>
      <div class="stat-card"><div class="stat-label">Outstanding Fines</div><div class="stat-value stat-accent">₹${s.total_outstanding_fines_inr}</div></div>
      <div class="stat-card"><div class="stat-label">Inventory Alerts</div><div class="stat-value" style="color:${s.critical_alerts ? PALETTE.coral : PALETTE.marigold}">${s.total_alerts}</div></div>
    </div>

    <div class="two-col">
      <div class="subcard">
        <h4>Demand Forecast (Next 8 Periods)</h4>
        <div class="svg-wrap" id="analytics-forecast-svg"></div>
        <div class="formula">${esc(d.demand_forecast.demand_closed_form)}</div>
      </div>
      <div class="subcard">
        <h4>Inventory Alerts &amp; Restock Recommendations</h4>
        <div class="table-box" style="max-height:245px;">
          ${
            d.inventory_alerts.length
              ? `<table><thead><tr><th>Title</th><th>Severity</th><th>Avail</th><th>Action</th></tr></thead><tbody>${d.inventory_alerts
                  .map((a) => `<tr><td>${esc(a.title)}</td><td><span class="pill ${a.severity === "CRITICAL" ? "pill-err" : "pill-warn"}">${esc(a.severity)}</span></td><td>${a.available_copies}/${a.total_copies}</td><td class="small">+${a.recommended_restock} copies</td></tr>`)
                  .join("")}</tbody></table>`
              : `<div class="alert alert-ok">All titles adequately stocked.</div>`
          }
        </div>
      </div>
    </div>

    <div class="two-col">
      <div class="subcard">
        <h4>Popular Titles</h4>
        <div class="table-box" style="max-height:240px;">
          <table><thead><tr><th>Title</th><th>Borrows</th><th>Waitlist</th><th>Util %</th></tr></thead>
            <tbody>${d.popular_titles.map((p) => `<tr><td><strong>${esc(p.title)}</strong></td><td>${p.total_borrowings}</td><td>${p.waiting_reservations}</td><td>${p.utilization_pct}%</td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
      <div class="subcard">
        <h4>Overdue Trends by Department</h4>
        <div class="table-box" style="max-height:240px;">
          <table><thead><tr><th>Dept</th><th>Students</th><th>Overdue</th><th>Fines</th></tr></thead>
            <tbody>${ot.department_breakdown.map((dp) => `<tr><td><strong>${esc(dp.department)}</strong></td><td>${dp.students}</td><td>${dp.overdue_students}</td><td>₹${dp.total_fine_inr}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
    </div>
  `;

  drawLine(
    "analytics-forecast-svg",
    d.demand_forecast.demand_projection.map((r) => ({ x: r.period, y: r.iterative })),
    PALETTE.marigold
  );
}

window.toggleStudentEligibility = async function (student_id) {
  const res = await api("POST", `/api/library/students/${student_id}/toggle-eligibility`, {});
  const fb = document.getElementById("circ-feedback");
  fb.className = "alert alert-warn";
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

  const simpRows = d.simplification_chain
    .map(
      (s) =>
        `<tr><td>${s.step}</td><td><code>${esc(s.expression)}</code></td><td class="small">${esc(s.law)}</td><td>${pill(s.result, "T", "F")}</td></tr>`
    )
    .join("");

  const infList = d.inference_steps
    .map((s) => `<li><strong>${esc(s.step)} [${esc(s.rule)}]:</strong> <code>${esc(s.formula)}</code> ⇒ ${esc(s.value)}</li>`)
    .join("");

  const roiRows = (d.rules_of_inference_summary || [])
    .map(
      (r) => `<tr><td><strong>${esc(r.rule)}</strong></td><td><code>${esc(r.schema)}</code></td><td>${pill(r.applies, "Active", "Idle")}</td><td class="small">${esc(r.outcome)}</td></tr>`
    )
    .join("");

  const ttRows = d.truth_table
    .map(
      (row) => `
    <tr class="${row.is_current ? "active-row" : ""}">
      <td>${pill(row.P, "T", "F")}</td>
      <td>${pill(row.Q, "T", "F")}</td>
      <td>${pill(row.R, "T", "F")}</td>
      <td>${pill(row.S, "T", "F")}</td>
      <td>${pill(row.raw_expr, "T", "F")}</td>
      <td>${pill(row.simplified_expr, "T", "F")}</td>
      <td>${pill(row.equivalent, "≡", "≠")}</td>
      <td>${pill(row.reserve_expr, "T", "F")}</td>
      <td><span class="pill ${row.decision === "ISSUE" ? "pill-ok" : row.decision === "RESERVE" ? "pill-warn" : "pill-err"}">${row.decision}</span></td>
    </tr>
  `
    )
    .join("");

  document.getElementById("u1-output").innerHTML = `
    <div class="alert ${d.decisions.can_issue || d.decisions.can_reserve ? "alert-ok" : "alert-err"}">
      <strong>Decision:</strong> ${esc(d.decisions.final_decision)} &nbsp;·&nbsp;
      Equivalence Verified: ${pill(d.equivalence_tautology_verified, "16/16", "FAIL")}
    </div>
    <div class="two-col">
      <div class="subcard">
        <h4>Rule &amp; Inference Trace</h4>
        <div class="formula">¬(¬P ∨ R) ∧ ¬(¬Q ∨ S) ≡ <strong>P ∧ Q ∧ ¬R ∧ ¬S</strong></div>
        <ul class="small" style="padding-left:1.1rem; margin:0.4rem 0;">${infList}</ul>
      </div>
      <div class="subcard">
        <h4>Truth Table (16 Cases)</h4>
        <div class="table-box" style="max-height:280px;">
          <table><thead><tr><th>P</th><th>Q</th><th>R</th><th>S</th><th>Simp</th><th>Decision</th></tr></thead><tbody>${d.truth_table.map((row) => `<tr class="${row.is_current ? "active-row" : ""}"><td>${pill(row.P, "T", "F")}</td><td>${pill(row.Q, "T", "F")}</td><td>${pill(row.R, "T", "F")}</td><td>${pill(row.S, "T", "F")}</td><td>${pill(row.simplified_expr, "T", "F")}</td><td><span class="pill ${row.decision === "ISSUE" ? "pill-ok" : row.decision === "RESERVE" ? "pill-warn" : "pill-err"}">${row.decision}</span></td></tr>`).join("")}</tbody></table>
        </div>
      </div>
    </div>
    <details>
      <summary>View De Morgan Simplification Steps, Raw Truth Columns &amp; Rules of Inference Matrix</summary>
      <div class="two-col" style="margin-top:0.6rem;">
        <div class="table-box">
          <table><thead><tr><th>#</th><th>Expression</th><th>Law</th></tr></thead><tbody>${simpRows}</tbody></table>
        </div>
        <div class="table-box">
          <table><thead><tr><th>Rule</th><th>Status</th><th>Outcome</th></tr></thead><tbody>${(d.rules_of_inference_summary || []).map((r) => `<tr><td><strong>${esc(r.rule)}</strong></td><td>${pill(r.applies, "Active", "Idle")}</td><td class="small">${esc(r.outcome)}</td></tr>`).join("")}</tbody></table>
        </div>
      </div>
    </details>
  `;
}

// =========================================================================
// UNIT 2: COMBINATORICS
// =========================================================================
async function runUnit2() {
  const deptCounts = document
    .getElementById("u2-depts")
    .value.split(",")
    .map((x) => parseInt(x.trim(), 10))
    .filter((x) => !Number.isNaN(x) && x > 0);
  const wopSample = document
    .getElementById("u2-wop")
    .value.split(",")
    .map((x) => parseInt(x.trim(), 10))
    .filter((x) => !Number.isNaN(x) && x > 0);

  const payload = {
    n_books: Number(document.getElementById("u2-n").value),
    r_select: Number(document.getElementById("u2-r").value),
    dept_counts: deptCounts.length ? deptCounts : [3, 2, 3],
    n_bins: Number(document.getElementById("u2-bins").value),
    r_copies: Number(document.getElementById("u2-copies").value),
    binomial_n: Number(document.getElementById("u2-bin-n").value),
    binomial_a: Number(document.getElementById("u2-bin-a").value),
    binomial_b: Number(document.getElementById("u2-bin-b").value),
    induction_n: Number(document.getElementById("u2-ind-n").value),
    induction_formula: document.getElementById("u2-ind-formula").value,
    overdue_days_sample: wopSample.length ? wopSample : [12, 5, 8, 5, 19],
  };
  const d = await api("POST", "/api/units/2-combinatorics", payload);
  const fc = d.fundamental_counting;
  const arr = d.arrangements_and_selections;
  const rep = d.combinations_with_repetition;
  const bin = d.binomial_theorem;
  const ind = d.mathematical_induction;
  const wop = d.well_ordering_principle;

  document.getElementById("u2-output").innerHTML = `
    <div class="three-col">
      <div class="subcard">
        <h4>Permutations &amp; Combinations</h4>
        <div class="formula">P(${payload.n_books}, ${payload.r_select}) = <strong>${arr.permutations.result.toLocaleString()}</strong></div>
        <div class="formula">C(${payload.n_books}, ${payload.r_select}) = <strong>${arr.combinations.result.toLocaleString()}</strong></div>
        <p class="small muted" style="margin:0.35rem 0 0;">Sum Rule: ${fc.sum_rule.result} · Product Rule: ${fc.product_rule.result}</p>
      </div>
      <div class="subcard">
        <h4>Copy Allocation &amp; Binomial</h4>
        <div class="formula">Stars &amp; Bars: <strong>${rep.result.toLocaleString()} ways</strong></div>
        <div class="formula">(${bin.a} + ${bin.b})^${bin.n} = <strong>${bin.direct_power}</strong></div>
        <p class="small muted" style="margin:0.35rem 0 0;">≥1 per branch: ${rep.positive_allocation_result.toLocaleString()} ways</p>
      </div>
      <div class="subcard">
        <h4>Induction &amp; Well Ordering</h4>
        <div class="formula">${esc(ind.statement)}<br/>Verified (1..${payload.induction_n}): ${pill(ind.all_verified, "PASS", "FAIL")}</div>
        <div class="formula">WOP Min Overdue: <strong>${wop.least_element} days</strong></div>
      </div>
    </div>
    <details>
      <summary>View Step-by-Step Induction Proof, Table &amp; Binomial Terms</summary>
      <div class="formula" style="margin-top:0.6rem;">${esc(ind.inductive_step_proof)}</div>
      <div class="two-col" style="margin-top:0.6rem;">
        <div class="table-box"><table><thead><tr><th>n</th><th>LHS</th><th>RHS</th><th>Match</th></tr></thead>
          <tbody>${ind.verification_table.map((r) => `<tr><td>${r.n}</td><td>${r.lhs}</td><td>${r.rhs}</td><td>${pill(r.verified, "Yes", "No")}</td></tr>`).join("")}</tbody></table></div>
        <div class="table-box"><table><thead><tr><th>k</th><th>Coeff</th><th>Term</th><th>Value</th></tr></thead>
          <tbody>${bin.terms.map((t) => `<tr><td>${t.k}</td><td>${t.coefficient}</td><td><code>${esc(t.symbolic)}</code></td><td>${t.value}</td></tr>`).join("")}</tbody></table></div>
      </div>
    </details>
  `;
}

// =========================================================================
// UNIT 3: RELATIONS & HASSE
// =========================================================================
function renderZeroOneMatrix(labels, mat) {
  const cols = labels.length + 1;
  let h = `<div class="matrix-grid" style="grid-template-columns:repeat(${cols}, auto);">`;
  h += `<div class="matrix-cell hdr"></div>` + labels.map((l) => `<div class="matrix-cell hdr">${esc(l.slice(-3))}</div>`).join("");
  mat.forEach((row, i) => {
    h += `<div class="matrix-cell hdr">${esc(labels[i].slice(-3))}</div>`;
    row.forEach((v) => {
      h += `<div class="matrix-cell ${v ? "one" : ""}">${v}</div>`;
    });
  });
  return h + `</div>`;
}

function drawRelationDigraph(containerId, labels, edges) {
  const n = labels.length;
  const w = 360, h = 250, cx = w / 2, cy = h / 2, rad = 86;
  const pos = {};
  labels.forEach((lbl, idx) => {
    const ang = (2 * Math.PI * idx) / Math.max(1, n) - Math.PI / 2;
    pos[lbl] = { x: cx + rad * Math.cos(ang), y: cy + rad * Math.sin(ang) };
  });

  const edgeSvg = edges
    .map((e) => {
      const a = pos[e.from], b = pos[e.to];
      if (!a || !b) return "";
      if (e.from === e.to) {
        return `<circle cx="${a.x}" cy="${a.y - 18}" r="9" fill="none" stroke="${PALETTE.silverMuted}" stroke-width="1.3" />`;
      }
      const dx = b.x - a.x, dy = b.y - a.y;
      const dist = Math.hypot(dx, dy) || 1;
      const x1 = a.x + (dx / dist) * 16, y1 = a.y + (dy / dist) * 16;
      const x2 = b.x - (dx / dist) * 18, y2 = b.y - (dy / dist) * 18;
      return `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${PALETTE.marigold}" stroke-width="1.6" marker-end="url(#arrow-gold)" opacity="0.85" />`;
    })
    .join("");

  const nodeSvg = labels
    .map((lbl) => {
      const p = pos[lbl];
      return `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="15" fill="${PALETTE.aubergine}" stroke="${PALETTE.silver}" stroke-width="2" />
              <text x="${p.x.toFixed(1)}" y="${(p.y + 4).toFixed(1)}" text-anchor="middle" fill="${PALETTE.marigoldBright}" font-size="10" font-weight="700">${esc(lbl.slice(-3))}</text>`;
    })
    .join("");

  document.getElementById(containerId).innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">
      <defs>
        <marker id="arrow-gold" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
          <polygon points="0 0, 7 3.5, 0 7" fill="${PALETTE.marigold}" />
        </marker>
      </defs>
      ${edgeSvg}${nodeSvg}
    </svg>
  `;
}

function drawHasse(containerId, hasse) {
  const nodes = hasse.nodes;
  const tiers = {};
  nodes.forEach((n) => {
    (tiers[n.tier] = tiers[n.tier] || []).push(n);
  });
  const maxT = Math.max(...nodes.map((n) => n.tier));
  const w = 520, h = 290, pos = {};
  Object.keys(tiers).forEach((tStr) => {
    const t = Number(tStr), grp = tiers[t];
    const y = h - 36 - ((t - 1) / Math.max(1, maxT - 1)) * (h - 72);
    grp.forEach((n, i) => {
      pos[n.code] = { x: ((i + 1) / (grp.length + 1)) * w, y, ...n };
    });
  });
  const edges = hasse.covering_edges
    .map((e) => {
      const a = pos[e.from], b = pos[e.to];
      return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${PALETTE.marigold}" stroke-width="2.2" />`;
    })
    .join("");
  const boxes = nodes
    .map((n) => {
      const p = pos[n.code];
      return `<rect x="${p.x - 62}" y="${p.y - 16}" width="124" height="32" rx="9" fill="${PALETTE.aubergine}" stroke="${PALETTE.silver}" stroke-width="1.6" />
              <text x="${p.x}" y="${p.y + 4}" text-anchor="middle" fill="${PALETTE.marigoldBright}" font-size="11" font-weight="700">${esc(n.code)} (T${n.tier})</text>`;
    })
    .join("");
  document.getElementById(containerId).innerHTML = `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${edges}${boxes}</svg>`;
}

async function runUnit3() {
  const payload = {
    relation_mode: document.getElementById("u3-mode").value,
    pigeon_students: Number(document.getElementById("u3-pigeons").value),
    pigeon_resources: Number(document.getElementById("u3-holes").value),
    custom_student_id: Number(document.getElementById("u3-student").value) || 1,
  };
  const d = await api("POST", "/api/units/3-relations", payload);
  const cp = d.cartesian_products;
  const fn = d.functions_analysis;
  const rm = d.relation_matrix_analysis;
  const p = rm.properties;
  const comp = fn.composition_and_inverse;

  const fnList = [fn.f_student_to_card, fn.g_card_to_dept, fn.h_book_to_category].filter(Boolean);

  document.getElementById("u3-output").innerHTML = `
    <div class="three-col">
      <div class="subcard">
        <h4>Pigeon-hole Principle</h4>
        <div class="formula">⌈${d.pigeonhole_principle.pigeons_N} / ${d.pigeonhole_principle.holes_M}⌉ = <strong>${d.pigeonhole_principle.min_guaranteed_in_one_hole}</strong> students/slot</div>
        <div class="small muted">Collision: ${pill(d.pigeonhole_principle.collision_guaranteed, "Guaranteed", "Not Forced")}</div>
      </div>
      <div class="subcard">
        <h4>Composition &amp; Inverse</h4>
        ${
          comp
            ? `<div class="formula">f(${esc(comp.input_usn)}) = ${esc(comp.f_usn)}<br/>(g∘f)(${esc(comp.input_usn)}) = ${esc(comp.g_of_f_usn)}<br/>f⁻¹(${esc(comp.f_usn)}) = ${esc(comp.f_inverse_card)} ✓</div>`
            : ""
        }
      </div>
      <div class="subcard">
        <h4>Properties &amp; Partitions</h4>
        <div style="display:flex; gap:0.35rem; flex-wrap:wrap; margin-bottom:0.45rem;">
          <span>Refl ${pill(p.reflexive, "✓", "✗")}</span>
          <span>Sym ${pill(p.symmetric, "✓", "✗")}</span>
          <span>Anti ${pill(p.antisymmetric, "✓", "✗")}</span>
          <span>Trans ${pill(p.transitive, "✓", "✗")}</span>
        </div>
        <div class="small">${
          rm.partitions.length
            ? rm.partitions.map((pt) => `<div><strong>${esc(pt.partition_key)}:</strong> ${pt.members.map((m) => esc(m.name)).join(", ")}</div>`).join("")
            : `<span class="muted">Partial order mode (see Hasse diagrams).</span>`
        }</div>
      </div>
    </div>

    <div class="two-col">
      <div class="subcard">
        <h4>Category Hasse Diagram</h4>
        <div class="svg-wrap" id="u3-hasse-svg"></div>
      </div>
      <div class="subcard">
        <h4>Zero-One Relation Matrix M<sub>R</sub></h4>
        ${renderZeroOneMatrix(rm.labels, rm.matrix)}
      </div>
    </div>

    <details>
      <summary>View Relation Digraph, M<sub>R</sub>², Priority Hasse, Function Classification &amp; Cartesian Pairs</summary>
      <div class="two-col" style="margin-top:0.65rem;">
        <div class="subcard">
          <h4>Directed Graph of Relation R</h4>
          <div class="svg-wrap" id="u3-digraph-svg"></div>
        </div>
        <div class="subcard">
          <h4>Book Priority-Level Hasse Diagram</h4>
          <div class="svg-wrap" id="u3-prio-hasse-svg"></div>
        </div>
      </div>
      <div class="two-col">
        <div class="subcard">
          <h4>Cartesian Products (|S×B|=${cp.S_cross_B_size}, |B×A|=${cp.B_cross_A_size}) &amp; M<sub>R</sub>²</h4>
          ${renderZeroOneMatrix(rm.labels, rm.boolean_squared_matrix)}
        </div>
        <div class="subcard">
          <h4>Function Classification (1-1, Onto, Bijective)</h4>
          <div class="table-box">
            <table>
              <thead><tr><th>Mapping</th><th>1-1</th><th>Onto</th><th>Bijective</th></tr></thead>
              <tbody>${fnList.map((f) => `<tr><td><code>${esc(f.definition)}</code></td><td>${pill(f.injective, "Yes", "No")}</td><td>${pill(f.surjective, "Yes", "No")}</td><td>${pill(f.bijective, "Yes", "No")}</td></tr>`).join("")}</tbody>
            </table>
          </div>
        </div>
      </div>
    </details>
  `;

  drawRelationDigraph("u3-digraph-svg", rm.labels, rm.edges);
  drawHasse("u3-hasse-svg", d.hasse_diagram);
  if (d.priority_hasse_diagram) drawHasse("u3-prio-hasse-svg", d.priority_hasse_diagram);
}

// =========================================================================
// UNIT 4: RECURRENCE FORECASTS
// =========================================================================
function drawLine(id, pts, color) {
  const w = 480, h = 190, pad = 36;
  const maxX = Math.max(...pts.map((p) => p.x), 1);
  const minY = Math.min(...pts.map((p) => p.y), 0);
  const maxY = Math.max(...pts.map((p) => p.y), 1);
  const sx = (x) => pad + (x / maxX) * (w - pad * 1.45);
  const sy = (y) => h - pad - ((y - minY) / Math.max(1e-9, maxY - minY)) * (h - pad * 1.45);
  const pathD = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.x).toFixed(1)} ${sy(p.y).toFixed(1)}`).join(" ");
  const dots = pts.map((p) => `<circle cx="${sx(p.x).toFixed(1)}" cy="${sy(p.y).toFixed(1)}" r="3.8" fill="${color}" stroke="${PALETTE.aubergineDeep}" stroke-width="1.2" />`).join("");
  document.getElementById(id).innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">
      <line x1="${pad}" y1="${h - pad}" x2="${w - 15}" y2="${h - pad}" stroke="${PALETTE.gridLine}" />
      <line x1="${pad}" y1="15" x2="${pad}" y2="${h - pad}" stroke="${PALETTE.gridLine}" />
      <text x="${pad + 6}" y="20" fill="${PALETTE.silver}" font-size="11">Peak: ${maxY.toFixed(2)} · Min: ${minY.toFixed(2)}</text>
      <path d="${pathD}" fill="none" stroke="${color}" stroke-width="2.6" />
      ${dots}
    </svg>
  `;
}

async function runUnit4() {
  const payload = {
    first_a0: Number(document.getElementById("u4-a0").value),
    first_c: Number(document.getElementById("u4-c").value),
    first_d: Number(document.getElementById("u4-d").value),
    second_c1: Number(document.getElementById("u4-c1").value),
    second_c2: Number(document.getElementById("u4-c2").value),
    second_a0: Number(document.getElementById("u4-s-a0").value),
    second_a1: Number(document.getElementById("u4-s-a1").value),
    periods: Number(document.getElementById("u4-periods").value),
    catalog_size: Number(document.getElementById("u4-cat").value),
  };
  const d = await api("POST", "/api/units/4-recurrence", payload);
  const f1 = d.first_order_inventory;
  const f2 = d.second_order_demand;
  const sr = d.catalog_search_recurrence;
  const r1 = d.first_order_reservations;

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
      <div class="formula">${esc(sr.recurrence)} ⇒ For ${sr.catalog_size} books, search needs <strong>${sr.exact_comparisons} comparisons</strong>.</div>
    </div>
    <details>
      <summary>View Period-by-Period Tables &amp; Benchmarks</summary>
      <div class="two-col" style="margin-top:0.65rem;">
        <div class="table-box">
          <table><thead><tr><th>n</th><th>1st-Order Iter</th><th>Closed Form</th><th>Diff</th></tr></thead>
            <tbody>${f1.table.map((r) => `<tr><td>${r.period}</td><td>${r.iterative}</td><td>${r.closed_form}</td><td>${r.difference}</td></tr>`).join("")}</tbody>
          </table>
        </div>
        <div class="table-box">
          <table><thead><tr><th>n</th><th>2nd-Order Iter</th><th>Closed Form</th><th>Diff</th></tr></thead>
            <tbody>${f2.table.map((r) => `<tr><td>${r.period}</td><td>${r.iterative}</td><td>${r.closed_form}</td><td>${r.difference}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
      <div class="formula" style="margin-top:0.6rem;">
        ${r1 ? `Reservation Queue: ${esc(r1.closed_form_solution)}<br/>` : ""}
        Repeated Root Benchmark: ${esc(d.repeated_root_benchmark.closed_form_solution)}
      </div>
    </details>
  `;

  drawLine("u4-svg-1", f1.table.map((r) => ({ x: r.period, y: r.iterative })), PALETTE.marigold);
  drawLine("u4-svg-2", f2.table.map((r) => ({ x: r.period, y: r.iterative })), PALETTE.emerald);
}

// =========================================================================
// UNIT 5: GRAPHS & HUFFMAN
// =========================================================================
function drawGraphMap(net, bc, path, subVertices) {
  const pos = {};
  net.nodes.forEach((n) => { pos[n.id] = n; });
  const subSet = new Set(subVertices || net.nodes.map((n) => n.id));
  const bridges = new Set(bc.bridges.map((b) => [...b].sort().join("-")));
  const cuts = new Set(bc.cut_points);
  const pathSet = new Set();
  for (let i = 0; i < path.length - 1; i++) pathSet.add([path[i], path[i + 1]].sort().join("-"));

  const edges = net.edges
    .map(([u, v]) => {
      const k = [u, v].sort().join("-");
      const a = pos[u], b = pos[v];
      const inSub = subSet.has(u) && subSet.has(v);
      const col = pathSet.has(k) ? PALETTE.emerald : bridges.has(k) ? PALETTE.coral : PALETTE.silverMuted;
      const dash = bridges.has(k) ? "5 4" : "";
      return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${col}" stroke-width="${pathSet.has(k) ? 3.8 : 2}" stroke-dasharray="${dash}" opacity="${inSub ? 1 : 0.25}" />`;
    })
    .join("");

  const nodes = net.nodes
    .map((n) => {
      const fill = cuts.has(n.id) ? PALETTE.marigold : PALETTE.aubergine;
      const txtCol = cuts.has(n.id) ? PALETTE.aubergineDeep : PALETTE.silver;
      const op = subSet.has(n.id) ? 1 : 0.3;
      return `<g opacity="${op}">
                <circle cx="${n.x}" cy="${n.y}" r="18" fill="${fill}" stroke="${PALETTE.silver}" stroke-width="2" />
                <text x="${n.x}" y="${n.y + 4}" text-anchor="middle" fill="${txtCol}" font-size="12" font-weight="800">${esc(n.id)}</text>
                <text x="${n.x}" y="${n.y + 32}" text-anchor="middle" fill="${PALETTE.silver}" font-size="10">${esc(n.label.split(":")[0])}</text>
              </g>`;
    })
    .join("");

  document.getElementById("u5-map-svg").innerHTML = `<svg viewBox="0 0 700 300" width="700" height="300">${edges}${nodes}</svg>`;
}

function drawSmallNetwork(containerId, nodeItems, edgeItems, getLabel) {
  const n = nodeItems.length;
  const w = 340, h = 190, cx = w / 2, cy = h / 2, r = 64;
  const pos = {};
  nodeItems.forEach((nd, i) => {
    const id = typeof nd === "string" ? nd : nd.id;
    const ang = (2 * Math.PI * i) / Math.max(1, n) - Math.PI / 2;
    pos[id] = { x: cx + r * Math.cos(ang), y: cy + r * Math.sin(ang), label: getLabel(nd) };
  });
  const edges = edgeItems
    .map((e) => {
      const a = pos[e.from], b = pos[e.to];
      if (!a || !b) return "";
      return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${PALETTE.marigold}" stroke-width="2" />`;
    })
    .join("");
  const nodes = Object.keys(pos)
    .map((id) => {
      const p = pos[id];
      return `<circle cx="${p.x}" cy="${p.y}" r="17" fill="${PALETTE.aubergine}" stroke="${PALETTE.silver}" stroke-width="1.8" />
              <text x="${p.x}" y="${p.y + 4}" text-anchor="middle" fill="${PALETTE.marigoldBright}" font-size="10" font-weight="700">${esc(p.label)}</text>`;
    })
    .join("");
  document.getElementById(containerId).innerHTML = `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${edges}${nodes}</svg>`;
}

function drawDirectedCategoryGraph(containerId, dir) {
  const coords = {
    "CAT-GEN": { x: 65, y: 105 },
    "CAT-DM": { x: 165, y: 105 },
    "CAT-ALG": { x: 270, y: 52 },
    "CAT-AI": { x: 270, y: 158 },
    "CAT-NET": { x: 385, y: 52 },
    "CAT-OPT": { x: 385, y: 158 },
    "CAT-ARC": { x: 485, y: 105 },
  };
  const edges = dir.edges
    .map((e) => {
      const a = coords[e.from], b = coords[e.to];
      const dx = b.x - a.x, dy = b.y - a.y, dist = Math.hypot(dx, dy) || 1;
      const x1 = a.x + (dx / dist) * 28, y1 = a.y + (dy / dist) * 16;
      const x2 = b.x - (dx / dist) * 30, y2 = b.y - (dy / dist) * 18;
      return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${PALETTE.marigold}" stroke-width="1.8" marker-end="url(#dir-arrow)" />`;
    })
    .join("");
  const nodes = dir.nodes
    .map((id) => {
      const p = coords[id];
      return `<rect x="${p.x - 32}" y="${p.y - 14}" width="64" height="28" rx="8" fill="${PALETTE.aubergine}" stroke="${PALETTE.silver}" stroke-width="1.5" />
              <text x="${p.x}" y="${p.y + 4}" text-anchor="middle" fill="${PALETTE.silver}" font-size="10" font-weight="700">${esc(id)}</text>`;
    })
    .join("");
  document.getElementById(containerId).innerHTML = `
    <svg viewBox="0 0 550 210" width="550" height="210">
      <defs>
        <marker id="dir-arrow" markerWidth="7" markerHeight="7" refX="5" refY="3.5" orient="auto">
          <polygon points="0 0, 7 3.5, 0 7" fill="${PALETTE.marigold}" />
        </marker>
      </defs>
      ${edges}${nodes}
    </svg>
  `;
}

function drawHuffmanTree(containerId, tree) {
  if (!tree) return;
  let leafIdx = 0;
  function countLeaves(node) {
    if (!node.left && !node.right) return 1;
    return (node.left ? countLeaves(node.left) : 0) + (node.right ? countLeaves(node.right) : 0);
  }
  function maxDepth(node) {
    if (!node.left && !node.right) return 1;
    return 1 + Math.max(node.left ? maxDepth(node.left) : 0, node.right ? maxDepth(node.right) : 0);
  }
  const totalLeaves = Math.max(2, countLeaves(tree));
  const depth = Math.max(2, maxDepth(tree));
  const w = Math.max(480, totalLeaves * 44), h = Math.max(200, depth * 48 + 30);
  const dx = (w - 48) / Math.max(1, totalLeaves - 1);
  const dy = (h - 56) / Math.max(1, depth - 1);

  const edges = [];
  const nodes = [];
  function layout(node, level) {
    if (!node.left && !node.right) {
      const x = 24 + leafIdx * dx;
      const y = 24 + level * dy;
      leafIdx += 1;
      const lbl = node.symbol === " " ? "␣" : node.symbol;
      nodes.push(
        `<rect x="${(x - 15).toFixed(1)}" y="${(y - 12).toFixed(1)}" width="30" height="24" rx="6" fill="${PALETTE.marigold}" stroke="${PALETTE.silver}" stroke-width="1.3" />` +
          `<text x="${x.toFixed(1)}" y="${(y + 4).toFixed(1)}" text-anchor="middle" fill="${PALETTE.aubergineDeep}" font-size="11" font-weight="800">${esc(lbl)}</text>`
      );
      return { x, y };
    }
    const lPos = node.left ? layout(node.left, level + 1) : null;
    const rPos = node.right ? layout(node.right, level + 1) : null;
    const x = lPos && rPos ? (lPos.x + rPos.x) / 2 : (lPos || rPos).x;
    const y = 24 + level * dy;
    if (lPos) {
      edges.push(`<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${lPos.x.toFixed(1)}" y2="${lPos.y.toFixed(1)}" stroke="${PALETTE.silverMuted}" stroke-width="1.6" />`);
      edges.push(`<text x="${((x + lPos.x) / 2 - 7).toFixed(1)}" y="${((y + lPos.y) / 2).toFixed(1)}" fill="${PALETTE.emerald}" font-size="10" font-weight="700">0</text>`);
    }
    if (rPos) {
      edges.push(`<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${rPos.x.toFixed(1)}" y2="${rPos.y.toFixed(1)}" stroke="${PALETTE.silverMuted}" stroke-width="1.6" />`);
      edges.push(`<text x="${((x + rPos.x) / 2 + 5).toFixed(1)}" y="${((y + rPos.y) / 2).toFixed(1)}" fill="${PALETTE.coral}" font-size="10" font-weight="700">1</text>`);
    }
    nodes.push(
      `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="11" fill="${PALETTE.aubergine}" stroke="${PALETTE.silver}" stroke-width="1.4" />` +
        `<text x="${x.toFixed(1)}" y="${(y + 3.5).toFixed(1)}" text-anchor="middle" fill="${PALETTE.silver}" font-size="9" font-weight="700">${node.freq}</text>`
    );
    return { x, y };
  }
  layout(tree, 0);
  document.getElementById(containerId).innerHTML = `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${edges.join("")}${nodes.join("")}</svg>`;
}

async function runUnit5() {
  const payload = {
    source: document.getElementById("u5-src").value,
    target: document.getElementById("u5-dst").value,
    subgraph_cluster: document.getElementById("u5-cluster").value,
    huffman_message: document.getElementById("u5-msg").value,
  };
  const d = await api("POST", "/api/units/5-graphs", payload);
  const net = d.undirected_network;
  const bc = d.biconnectivity;
  const huf = d.huffman_prefix_codes;
  const dir = d.directed_recommendation_graph;
  const bip = d.live_bipartite_borrowing_graph;
  const sc = d.self_complementary_analysis;

  document.getElementById("u5-output").innerHTML = `
    <div class="two-col">
      <div class="subcard">
        <h4>Library Map (Emerald = Path · Marigold = Cut-Point · Coral = Bridge)</h4>
        <div class="svg-wrap" id="u5-map-svg"></div>
        <div class="formula">
          Shortest Path: <strong>${esc(d.path_and_distances.shortest_path.join(" → "))}</strong> (${d.path_and_distances.shortest_distance} steps) · Cut-Points: [${bc.cut_points.join(", ")}] · Bridges: [${bc.bridges.map((b) => b.join("-")).join(", ")}]
        </div>
      </div>
      <div class="subcard">
        <h4>Huffman Prefix Codes</h4>
        <div class="formula">
          Compressed: <strong>${huf.huffman_total_bits} bits</strong> vs ${huf.ascii_8bit_total_bits} ASCII bits (Saved <strong>${huf.compression_vs_ascii_pct}%</strong>) · Prefix-Free ${pill(huf.is_prefix_free, "✓", "✗")}
        </div>
        <div class="table-box" style="max-height:220px;">
          <table><thead><tr><th>Char</th><th>Freq</th><th>Code</th></tr></thead>
            <tbody>${huf.code_table.map((r) => `<tr><td><code>${esc(r.symbol)}</code></td><td>${r.frequency}</td><td><code>${esc(r.code)}</code></td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
    </div>

    <details>
      <summary>View Block Graph, Cut-Point Graph, Directed Graph, Huffman Tree &amp; Distance Matrix</summary>
      <div class="two-col" style="margin-top:0.65rem;">
        <div class="subcard">
          <h4>Block Graph (${bc.blocks.length} Blocks)</h4>
          <div class="svg-wrap" id="u5-block-svg"></div>
        </div>
        <div class="subcard">
          <h4>Cut-Point Graph</h4>
          <div class="svg-wrap" id="u5-cut-svg"></div>
        </div>
      </div>
      <div class="two-col">
        <div class="subcard">
          <h4>Directed Category Recommendation Graph</h4>
          <div class="svg-wrap" id="u5-dir-svg"></div>
        </div>
        <div class="subcard">
          <h4>Huffman Binary Prefix Tree</h4>
          <div class="svg-wrap" id="u5-huffman-tree-svg"></div>
        </div>
      </div>
      <div class="formula" style="margin-top:0.6rem;">
        Handshaking Lemma: ∑deg = ${net.handshaking_lemma.sum_of_degrees} = 2|E| (${net.handshaking_lemma.two_times_edges}) ✓ ·
        P₄ Self-Complementary (G ≅ Ḡ): ${sc.is_self_complementary} ·
        Bipartite Loan Edges: ${bip.edge_count}
      </div>
      <div class="table-box" style="max-height:190px;margin-top:0.6rem;">
        <table>
          <thead><tr><th></th>${d.path_and_distances.distance_matrix_labels.map((l) => `<th>${esc(l)}</th>`).join("")}</tr></thead>
          <tbody>${d.path_and_distances.distance_matrix.map((row, i) => `<tr><th>${esc(d.path_and_distances.distance_matrix_labels[i])}</th>${row.map((v) => `<td>${v}</td>`).join("")}</tr>`).join("")}</tbody>
        </table>
      </div>
    </details>
  `;

  drawGraphMap(net, bc, d.path_and_distances.shortest_path, d.induced_subgraph.vertices);
  drawSmallNetwork("u5-block-svg", bc.block_graph.nodes, bc.block_graph.edges, (n) => n.id);
  drawSmallNetwork("u5-cut-svg", bc.cut_point_graph.nodes, bc.cut_point_graph.edges, (n) => n.id);
  drawDirectedCategoryGraph("u5-dir-svg", dir);
  drawHuffmanTree("u5-huffman-tree-svg", huf.tree);
}

// =========================================================================
// UNIT 6: AI OPTIMIZATION
// =========================================================================
function drawGdChart(exps) {
  const cols = [PALETTE.emerald, PALETTE.marigold, PALETTE.sky, PALETTE.coral];
  const w = 480, h = 215, pad = 36;
  let maxIt = 1, maxL = 15;
  exps.forEach((e) =>
    e.trajectory.forEach((pt) => {
      maxIt = Math.max(maxIt, pt.iter);
      if (Math.abs(pt.loss) < 500) maxL = Math.max(maxL, Math.abs(pt.loss));
    })
  );
  const sx = (i) => pad + (i / maxIt) * (w - pad * 1.45);
  const sy = (l) => h - pad - (Math.min(Math.max(l, 0), maxL) / maxL) * (h - pad * 1.45);

  const lines = exps
    .map((e, idx) => {
      const pts = e.trajectory.filter((p) => p.loss <= maxL * 1.4 && p.loss >= -maxL);
      const dAttr = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.iter).toFixed(1)} ${sy(p.loss).toFixed(1)}`).join(" ");
      return `<path d="${dAttr}" fill="none" stroke="${cols[idx % cols.length]}" stroke-width="2.4" />`;
    })
    .join("");

  const legend = exps
    .map(
      (e, idx) => `
    <rect x="${w - 118}" y="${15 + idx * 18}" width="10" height="10" rx="2" fill="${cols[idx % cols.length]}" />
    <text x="${w - 102}" y="${24 + idx * 18}" fill="${PALETTE.silver}" font-size="11">η = ${e.learning_rate}</text>
  `
    )
    .join("");

  document.getElementById("u6-gd-svg").innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">
      <line x1="${pad}" y1="${h - pad}" x2="${w - 15}" y2="${h - pad}" stroke="${PALETTE.gridLine}" />
      <line x1="${pad}" y1="15" x2="${pad}" y2="${h - pad}" stroke="${PALETTE.gridLine}" />
      <text x="${pad + 6}" y="20" fill="${PALETTE.silver}" font-size="11">Loss L(x,y)</text>
      ${lines}${legend}
    </svg>
  `;
}

function drawLagrangeFrontier(containerId, lg) {
  const pts = lg.feasible_frontier || [];
  if (!pts.length) return;
  const w = 480, h = 215, pad = 38;
  const maxX = Math.max(...pts.map((p) => p.x), lg.optimal_x * 1.25, 1);
  const maxU = Math.max(...pts.map((p) => p.utility), lg.optimal_utility * 1.15, 1);
  const sx = (x) => pad + (x / maxX) * (w - pad * 1.45);
  const sy = (u) => h - pad - (u / maxU) * (h - pad * 1.45);
  const pathD = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.x).toFixed(1)} ${sy(p.utility).toFixed(1)}`).join(" ");
  const optX = sx(lg.optimal_x), optY = sy(lg.optimal_utility);

  document.getElementById(containerId).innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">
      <line x1="${pad}" y1="${h - pad}" x2="${w - 15}" y2="${h - pad}" stroke="${PALETTE.gridLine}" />
      <line x1="${pad}" y1="15" x2="${pad}" y2="${h - pad}" stroke="${PALETTE.gridLine}" />
      <text x="${pad + 6}" y="20" fill="${PALETTE.silver}" font-size="11">Utility U(x,y) along Budget Frontier</text>
      <path d="${pathD}" fill="none" stroke="${PALETTE.sky}" stroke-width="2.4" />
      <circle cx="${optX.toFixed(1)}" cy="${optY.toFixed(1)}" r="6" fill="${PALETTE.marigold}" stroke="${PALETTE.silver}" stroke-width="1.8" />
      <text x="${Math.min(optX + 10, w - 135).toFixed(1)}" y="${Math.max(optY - 8, 28).toFixed(1)}" fill="${PALETTE.marigoldBright}" font-size="11" font-weight="700">Opt (x*=${lg.optimal_x}, U*=${lg.optimal_utility})</text>
    </svg>
  `;
}

async function runUnit6() {
  const lrs = document
    .getElementById("u6-lrs")
    .value.split(",")
    .map((x) => parseFloat(x.trim()))
    .filter((x) => !Number.isNaN(x) && x > 0);
  const payload = {
    a: Number(document.getElementById("u6-a").value),
    b: Number(document.getElementById("u6-b").value),
    c: Number(document.getElementById("u6-c").value),
    x0: Number(document.getElementById("u6-x0").value),
    y0: Number(document.getElementById("u6-y0").value),
    eval_x: Number(document.getElementById("u6-ex").value),
    eval_y: Number(document.getElementById("u6-ey").value),
    learning_rates: lrs.length ? lrs : [0.04, 0.15, 0.35, 0.52],
    iterations: Number(document.getElementById("u6-iters").value),
    budget: Number(document.getElementById("u6-budget").value),
    price_x: Number(document.getElementById("u6-px").value),
    price_y: Number(document.getElementById("u6-py").value),
    alpha: Number(document.getElementById("u6-alpha").value),
    beta: Number(document.getElementById("u6-beta").value),
  };
  const d = await api("POST", "/api/units/6-optimization", payload);
  const lf = d.loss_function;
  const lg = d.lagrange_multipliers;
  const hs = d.hessian_and_convexity;

  document.getElementById("u6-output").innerHTML = `
    <div class="three-col">
      <div class="subcard">
        <h4>Optimal Budget Split (Lagrange)</h4>
        <div class="formula">STEM Copies x* = <strong>${lg.optimal_x}</strong><br/>Theory Copies y* = <strong>${lg.optimal_y}</strong><br/>Utility U* = ${lg.optimal_utility} · λ* = ${lg.lambda_shadow_price}</div>
      </div>
      <div class="subcard">
        <h4>Hessian Convexity</h4>
        <div class="formula">Eigenvalues: [${hs.eigenvalues.join(", ")}]<br/><strong>${esc(hs.classification)}</strong></div>
      </div>
      <div class="subcard">
        <h4>Gradient at Start</h4>
        <div class="formula">∇L(${lf.eval_point.x}, ${lf.eval_point.y}) = [${lf.gradient_at_eval.join(", ")}]<br/>Max Stable LR &lt; ${hs.max_stable_learning_rate}</div>
      </div>
    </div>

    <div class="two-col">
      <div class="subcard">
        <h4>Gradient Descent Convergence</h4>
        <div class="svg-wrap" id="u6-gd-svg"></div>
      </div>
      <div class="subcard">
        <h4>Top AI Book Recommendations</h4>
        <div class="table-box" style="max-height:225px;">
          <table><thead><tr><th>#</th><th>Title</th><th>Demand</th><th>Score</th></tr></thead>
            <tbody>${(d.book_recommendations || []).slice(0, 5).map((b, idx) => `<tr><td><strong>#${idx + 1}</strong></td><td>${esc(b.title)}</td><td>${b.demand_score}</td><td><span class="pill pill-ok">${b.recommendation_score}</span></td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
    </div>

    <details>
      <summary>View Lagrange Utility Frontier, Learning Rate Table &amp; Partial Derivatives</summary>
      <div class="formula" style="margin-top:0.6rem;">${esc(lf.formula)} · ${esc(lf.partial_dx)} · ${esc(lf.partial_dy)}</div>
      <div class="two-col" style="margin-top:0.6rem;">
        <div class="subcard">
          <h4>Lagrange Constrained Utility Frontier</h4>
          <div class="svg-wrap" id="u6-lagrange-svg"></div>
        </div>
        <div class="subcard">
          <h4>Learning Rate Comparison</h4>
          <div class="table-box">
            <table><thead><tr><th>η</th><th>Status</th><th>Final (x, y)</th><th>Final Loss</th></tr></thead>
              <tbody>${d.gradient_descent_experiments.map((e) => `<tr><td>${e.learning_rate}</td><td><span class="pill ${e.status === "CONVERGED" ? "pill-ok" : e.status.includes("DIVERG") ? "pill-err" : "pill-warn"}">${esc(e.status)}</span></td><td>(${e.final_x}, ${e.final_y})</td><td>${e.final_loss}</td></tr>`).join("")}</tbody>
            </table>
          </div>
        </div>
      </div>
    </details>
  `;

  drawGdChart(d.gradient_descent_experiments);
  drawLagrangeFrontier("u6-lagrange-svg", lg);
}

// =========================================================================
// BACKEND & LIVE TRACE INSPECTOR
// =========================================================================
async function loadBackendInspector() {
  const [arch, logs] = await Promise.all([api("GET", "/api/backend/architecture"), api("GET", "/api/backend/logs")]);

  document.getElementById("backend-output").innerHTML = `
    <div class="alert alert-warn" style="margin-bottom:1rem;">
      <strong>Stack:</strong> ${esc(arch.framework)}
    </div>
    <div class="two-col">
      <div class="subcard">
        <h4>6-Layer Request Lifecycle</h4>
        <div class="table-box">
          <table><thead><tr><th>#</th><th>Layer</th><th>Role</th></tr></thead>
            <tbody>${arch.request_lifecycle.map((l) => `<tr><td>${l.step}</td><td><strong>${esc(l.layer)}</strong></td><td class="small">${esc(l.role)}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
      <div class="subcard">
        <h4>SQLite Tables &amp; Live Row Counts</h4>
        <div class="table-box">
          <table><thead><tr><th>Table</th><th>Rows</th><th>Columns</th></tr></thead>
            <tbody>${arch.database_tables.map((t) => `<tr><td><code>${esc(t.table)}</code></td><td><strong>${t.row_count}</strong></td><td class="small">${t.columns.map((c) => esc(c.name)).join(", ")}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
    </div>
    <div class="subcard">
      <h4>Live Request Execution Traces</h4>
      <div class="table-box">
        <table><thead><tr><th>Method</th><th>Path</th><th>Module</th><th>Latency</th><th>Pipeline</th></tr></thead>
          <tbody>${logs.persisted_logs.slice(0, 15).map((r) => `<tr><td><span class="pill pill-info">${esc(r.method)}</span></td><td><code>${esc(r.path)}</code></td><td>${esc(r.module)}</td><td>${r.latency_ms}ms</td><td class="small">${esc(r.pipeline_summary)}</td></tr>`).join("")}</tbody>
        </table>
      </div>
    </div>
  `;
}

// =========================================================================
// NAVIGATION & INIT
// =========================================================================
function switchLabUnit(unitId) {
  document.querySelectorAll(".lab-pill").forEach((b) => b.classList.toggle("active", b.dataset.lab === unitId));
  document.querySelectorAll(".lab-section").forEach((sec) => sec.classList.toggle("hidden", sec.id !== `lab-${unitId}`));
  if (unitId === "u1" && !document.getElementById("u1-output").innerHTML) runSafely("u1-output", runUnit1);
  if (unitId === "u2" && !document.getElementById("u2-output").innerHTML) runSafely("u2-output", runUnit2);
  if (unitId === "u3" && !document.getElementById("u3-output").innerHTML) runSafely("u3-output", runUnit3);
  if (unitId === "u4" && !document.getElementById("u4-output").innerHTML) runSafely("u4-output", runUnit4);
  if (unitId === "u5" && !document.getElementById("u5-output").innerHTML) runSafely("u5-output", runUnit5);
  if (unitId === "u6" && !document.getElementById("u6-output").innerHTML) runSafely("u6-output", runUnit6);
}

function switchTab(tabName) {
  document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
  if (tabName === "admin-console") runSafely("admin-users-table", loadAdminConsole);
  if (tabName === "analytics") runSafely("analytics-output", loadAnalyticsDashboard);
  if (tabName === "insights-lab") switchLabUnit(document.querySelector(".lab-pill.active")?.dataset.lab || "u1");
  if (tabName === "backend") runSafely("backend-output", loadBackendInspector);
}

window.addEventListener("DOMContentLoaded", async () => {
  applyTheme(localStorage.getItem("lib_theme_v3") || "light");
  startIslandClock();
  startFallingLeaves();
  document.getElementById("btn-theme-toggle")?.addEventListener("click", () => {
    const next = document.body.classList.contains("theme-dark") ? "light" : "dark";
    applyTheme(next);
  });

  document.getElementById("login-form").addEventListener("submit", handleLoginSubmit);
  document.getElementById("role-tab-admin")?.addEventListener("click", () => setLoginRole("admin"));
  document.getElementById("role-tab-librarian")?.addEventListener("click", () => setLoginRole("librarian"));
  document.getElementById("role-tab-student")?.addEventListener("click", () => setLoginRole("student"));

  document.getElementById("register-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = document.getElementById("reg-error");
    errEl.classList.add("hidden");
    try {
      const res = await api("POST", "/api/auth/register", {
        username: document.getElementById("reg-usn").value.trim(),
        full_name: document.getElementById("reg-name").value.trim(),
        email: document.getElementById("reg-email").value.trim(),
        department: document.getElementById("reg-dept").value.trim(),
        password: document.getElementById("reg-pwd").value,
      });
      state.token = res.token;
      localStorage.setItem("lib_token", res.token);
      showApp(res.user);
      await loadRoleHome(res.user);
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  });

  const pwdInput = document.getElementById("login-password");
  const pwdBtn = document.getElementById("toggle-pwd");
  pwdBtn?.addEventListener("click", () => {
    const show = pwdInput.type === "password";
    pwdInput.type = show ? "text" : "password";
    pwdBtn.textContent = show ? "Hide" : "Show";
  });

  const loginCard = document.getElementById("login-card");
  if (loginCard && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    loginCard.addEventListener("mousemove", (e) => {
      const rect = loginCard.getBoundingClientRect();
      const xPct = ((e.clientX - rect.left) / rect.width) * 100;
      const yPct = ((e.clientY - rect.top) / rect.height) * 100;
      loginCard.style.setProperty("--mx", `${xPct.toFixed(1)}%`);
      loginCard.style.setProperty("--my", `${yPct.toFixed(1)}%`);
      const rx = ((yPct - 50) / 50) * -2.2;
      const ry = ((xPct - 50) / 50) * 2.2;
      loginCard.style.transform = `perspective(900px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg)`;
    });
    loginCard.addEventListener("mouseleave", () => {
      loginCard.style.transform = "perspective(900px) rotateX(0deg) rotateY(0deg)";
    });
  }

  document.getElementById("fill-admin")?.addEventListener("click", () => {
    setLoginRole("admin");
    document.getElementById("login-username").value = "admin";
    document.getElementById("login-password").value = "admin123";
  });
  document.getElementById("fill-librarian").addEventListener("click", () => {
    setLoginRole("librarian");
    document.getElementById("login-username").value = "librarian";
    document.getElementById("login-password").value = "lib123";
  });
  document.getElementById("fill-student").addEventListener("click", () => {
    setLoginRole("student");
    document.getElementById("login-username").value = "4GM24CS001";
    document.getElementById("login-password").value = "student123";
  });
  document.getElementById("fill-overdue-student").addEventListener("click", () => {
    setLoginRole("student");
    document.getElementById("login-username").value = "4GM24AI008";
    document.getElementById("login-password").value = "student123";
  });
  document.getElementById("btn-stu-go-browse").addEventListener("click", () => switchTab("student-browse"));
  document.getElementById("btn-stu-go-elig").addEventListener("click", () => switchTab("student-eligibility"));

  const runStuNlSearch = async () => {
    const q = document.getElementById("stu-nl-search").value.trim();
    if (!q) {
      if (state.studentDash) renderStudentBooks(state.studentDash.books);
      return;
    }
    const res = await api("GET", `/api/ai/search?q=${encodeURIComponent(q)}`);
    const bookMap = Object.fromEntries((state.studentDash?.books || []).map((b) => [b.id, b]));
    const merged = res.results.map((r) => ({ ...(bookMap[r.id] || r), match_reason: r.match_reason }));
    const fb = document.getElementById("stu-browse-feedback");
    fb.className = "alert alert-ok";
    fb.textContent = `AI Search found ${merged.length} result(s) for "${q}".`;
    fb.classList.remove("hidden");
    state.stuBookQuery = "";
    renderStudentBooks(merged);
  };
  document.getElementById("btn-stu-ai-search")?.addEventListener("click", runStuNlSearch);
  document.getElementById("stu-nl-search")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      runStuNlSearch();
    }
  });
  document.getElementById("btn-stu-clear-search")?.addEventListener("click", () => {
    document.getElementById("stu-nl-search").value = "";
    document.getElementById("stu-browse-feedback")?.classList.add("hidden");
    if (state.studentDash) renderStudentBooks(state.studentDash.books);
  });

  document.getElementById("btn-logout").addEventListener("click", handleLogout);

  document.querySelectorAll(".nav-btn").forEach((b) => {
    b.addEventListener("click", () => switchTab(b.dataset.tab));
  });
  document.querySelectorAll(".lab-pill").forEach((b) => {
    b.addEventListener("click", () => switchLabUnit(b.dataset.lab));
  });

  document.getElementById("btn-refresh-analytics")?.addEventListener("click", () => runSafely("analytics-output", loadAnalyticsDashboard));

  document.getElementById("admin-create-user-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = document.getElementById("admin-feedback");
    try {
      const res = await api("POST", "/api/admin/users", {
        username: document.getElementById("adm-u-name").value.trim(),
        email: document.getElementById("adm-u-email").value.trim(),
        full_name: document.getElementById("adm-u-full").value.trim(),
        password: document.getElementById("adm-u-pwd").value,
        role: document.getElementById("adm-u-role").value,
      });
      fb.className = "alert alert-ok";
      fb.textContent = `Created user ${res.user.username} (${res.user.role}).`;
      fb.classList.remove("hidden");
      e.target.reset();
      await loadAdminConsole();
    } catch (err) {
      fb.className = "alert alert-err";
      fb.textContent = err.message;
      fb.classList.remove("hidden");
    }
  });

  document.getElementById("btn-send-reminders")?.addEventListener("click", async () => {
    const fb = document.getElementById("notif-feedback");
    const res = await api("POST", "/api/notifications/send-reminders", {});
    fb.className = "alert alert-ok";
    fb.textContent = `Dispatched ${res.sent_count} overdue / due-soon email reminder(s).`;
    fb.classList.remove("hidden");
    await loadAdminConsole();
  });

  document.getElementById("btn-admin-sweep")?.addEventListener("click", async () => {
    const fb = document.getElementById("notif-feedback");
    const res = await api("POST", "/api/library/overdue/sweep", {});
    fb.className = "alert alert-warn";
    fb.textContent = `Overdue sweep complete: ${res.total_overdue} overdue (${res.newly_flagged} newly flagged).`;
    fb.classList.remove("hidden");
    await loadAdminConsole();
  });

  document.getElementById("btn-pay-fine")?.addEventListener("click", async () => {
    const sid = Number(document.getElementById("circ-student").value);
    const res = await api("POST", "/api/library/fines/pay", { student_id: sid });
    const fb = document.getElementById("circ-feedback");
    fb.className = "alert alert-ok";
    fb.textContent = res.message;
    state.overview = res.overview;
    renderOverview(res.overview);
  });

  document.getElementById("btn-sweep-overdues")?.addEventListener("click", async () => {
    const res = await api("POST", "/api/library/overdue/sweep", {});
    const fb = document.getElementById("circ-feedback");
    fb.className = "alert alert-warn";
    fb.textContent = `Overdue sweep: ${res.total_overdue} overdue loan(s), ${res.newly_flagged} newly flagged.`;
    state.overview = res.overview;
    renderOverview(res.overview);
  });

  document.getElementById("btn-qr-scan")?.addEventListener("click", async () => {
    const fb = document.getElementById("circ-feedback");
    try {
      const res = await api("POST", "/api/library/scan", {
        code: document.getElementById("scan-book-code").value.trim(),
        student_code: document.getElementById("scan-student-code").value.trim() || null,
      });
      fb.className = `alert ${res.success ? "alert-ok" : "alert-err"}`;
      fb.textContent = `[${res.operation}] ${res.message}`;
      state.overview = res.overview;
      renderOverview(res.overview);
    } catch (err) {
      fb.className = "alert alert-err";
      fb.textContent = err.message;
    }
  });

  document.getElementById("btn-qr-preview")?.addEventListener("click", async () => {
    const bookId = Number(document.getElementById("circ-book").value);
    const r = await fetch(`/api/library/books/${bookId}/qr`);
    const svg = await r.text();
    const bk = state.overview?.books?.find((b) => b.id === bookId);
    document.getElementById("qr-preview-area").innerHTML = `
      <div class="qr-preview-box">
        ${svg}
        <div class="small"><strong>${esc(bk ? bk.title : "Book #" + bookId)}</strong></div>
        <code>LIB-BOOK:${bookId}:${esc(bk ? bk.isbn : "")}</code>
      </div>
    `;
  });

  document.getElementById("btn-csv-sample")?.addEventListener("click", () => {
    document.getElementById("csv-import-text").value =
      "isbn,title,author,category_code,total_copies,demand_score,priority_level\n" +
      "978-0262035613,Deep Learning,Ian Goodfellow,CAT-AI,4,95,High-Demand\n" +
      "978-0131103627,The C Programming Language,Kernighan & Ritchie,CAT-GEN,3,80,Core";
  });

  document.getElementById("btn-csv-import")?.addEventListener("click", async () => {
    const fb = document.getElementById("circ-feedback");
    try {
      const res = await api("POST", "/api/library/books/import-csv", {
        csv_text: document.getElementById("csv-import-text").value,
      });
      fb.className = "alert alert-ok";
      fb.textContent = `CSV Import: ${res.imported_count} added, ${res.skipped_count} skipped, ${res.error_count} error(s).`;
      state.overview = res.overview;
      renderOverview(res.overview);
    } catch (err) {
      fb.className = "alert alert-err";
      fb.textContent = err.message;
    }
  });

  document.getElementById("btn-reset-db").addEventListener("click", async () => {
    const res = await api("POST", "/api/library/reset", {});
    state.overview = res.overview;
    renderOverview(res.overview);
    const fb = document.getElementById("circ-feedback");
    fb.className = "alert alert-ok";
    fb.textContent = res.message;
  });

  document.getElementById("book-search").addEventListener("input", (e) => {
    state.bookQuery = e.target.value;
    if (state.overview) renderBooksTable(state.overview.books);
  });

  document.getElementById("add-student-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = document.getElementById("circ-feedback");
    try {
      const res = await api("POST", "/api/library/students", {
        usn: document.getElementById("new-stu-usn").value,
        card_id: document.getElementById("new-stu-card").value,
        name: document.getElementById("new-stu-name").value,
        department: document.getElementById("new-stu-dept").value,
        semester: Number(document.getElementById("new-stu-sem").value),
        borrow_limit: Number(document.getElementById("new-stu-limit").value),
      });
      state.overview = res.overview;
      renderOverview(res.overview);
      fb.className = "alert alert-ok";
      fb.textContent = res.message;
      e.target.reset();
    } catch (err) {
      fb.className = "alert alert-err";
      fb.textContent = err.message;
    }
  });

  document.getElementById("btn-opac-search")?.addEventListener("click", () => {
    loadPublicOpac(document.getElementById("opac-query")?.value || "");
  });
  document.getElementById("opac-query")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      loadPublicOpac(e.target.value);
    }
  });
  loadPublicOpac("");

  document.getElementById("circ-book")?.addEventListener("change", updateCirculationCopiesDropdown);

  document.getElementById("btn-dash-view-all")?.addEventListener("click", () => switchTab("catalog"));

  document.querySelectorAll("#dash-chart-range .seg-pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#dash-chart-range .seg-pill").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.chartRange = btn.dataset.range || "7D";
      if (state.overview) renderDashboardAnalyticsChart(state.overview);
    });
  });

  document.querySelectorAll("#dash-circ-filters .seg-pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#dash-circ-filters .seg-pill").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.circFilter = btn.dataset.filter || "ALL";
      if (state.overview) renderFilteredBorrowingsTable(state.overview);
    });
  });

  const handleGlobalSearch = async () => {
    const q = (document.getElementById("global-search-input")?.value || "").trim();
    if (!state.user) return;
    if (state.user.role === "STUDENT") {
      switchTab("student-browse");
      const inp = document.getElementById("stu-nl-search");
      if (inp) inp.value = q;
      if (q) document.getElementById("btn-stu-ai-search")?.click();
    } else {
      switchTab("catalog");
      const inp = document.getElementById("book-search");
      if (inp) {
        inp.value = q;
        state.bookQuery = q;
        if (state.overview) renderBooksTable(state.overview.books);
      }
    }
  };
  document.getElementById("btn-global-ask-ai")?.addEventListener("click", handleGlobalSearch);
  document.getElementById("global-search-input")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleGlobalSearch();
    }
  });
  document.getElementById("btn-global-qr")?.addEventListener("click", () => switchTab("circulation"));

  document.getElementById("btn-run-scheduler")?.addEventListener("click", async () => {
    const fb = document.getElementById("scheduler-feedback");
    const res = await api("POST", "/api/scheduler/run-now", {});
    if (fb) {
      fb.className = "alert alert-ok";
      fb.textContent = res.summary;
      fb.classList.remove("hidden");
    }
    await loadAdminConsole();
  });

  document.getElementById("btn-isbn-fetch")?.addEventListener("click", async () => {
    const isbn = document.getElementById("new-bk-isbn")?.value.trim();
    const st = document.getElementById("isbn-fetch-status");
    if (!isbn) {
      if (st) st.textContent = "Enter an ISBN first.";
      return;
    }
    if (st) st.textContent = "Fetching metadata...";
    try {
      const meta = await api("GET", `/api/library/books/isbn-lookup/${encodeURIComponent(isbn)}`);
      if (meta.found) {
        document.getElementById("new-bk-title").value = meta.title || "";
        document.getElementById("new-bk-author").value = meta.author || "";
        if (document.getElementById("new-bk-publisher")) document.getElementById("new-bk-publisher").value = meta.publisher || "";
        state.fetchedBookMeta = meta;
        if (st) st.textContent = `Loaded from ${meta.source}!`;
      } else {
        if (st) st.textContent = meta.message || "No external match found.";
      }
    } catch (err) {
      if (st) st.textContent = err.message;
    }
  });

  document.getElementById("btn-book-seat")?.addEventListener("click", async () => {
    const fb = document.getElementById("stu-seat-feedback");
    try {
      const res = await api("POST", "/api/spaces/book", {
        seat_id: Number(document.getElementById("stu-seat-select").value),
        booking_date: document.getElementById("stu-seat-date").value || new Date().toISOString().slice(0, 10),
        slot: document.getElementById("stu-seat-slot").value,
      });
      if (fb) {
        fb.className = "alert alert-ok";
        fb.textContent = res.message;
        fb.classList.remove("hidden");
      }
      await loadStudentEnterpriseModules();
    } catch (err) {
      if (fb) {
        fb.className = "alert alert-err";
        fb.textContent = err.message;
        fb.classList.remove("hidden");
      }
    }
  });

  document.getElementById("stu-acq-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = document.getElementById("stu-acq-feedback");
    try {
      const res = await api("POST", "/api/acquisitions/request", {
        title: document.getElementById("stu-acq-title").value.trim(),
        author: document.getElementById("stu-acq-author").value.trim(),
        isbn: document.getElementById("stu-acq-isbn").value.trim() || null,
        department: document.getElementById("stu-acq-dept").value.trim(),
        estimated_cost_inr: Number(document.getElementById("stu-acq-cost").value || 750),
      });
      if (fb) {
        fb.className = "alert alert-ok";
        fb.textContent = res.message;
        fb.classList.remove("hidden");
      }
      e.target.reset();
      await loadStudentEnterpriseModules();
    } catch (err) {
      if (fb) {
        fb.className = "alert alert-err";
        fb.textContent = err.message;
        fb.classList.remove("hidden");
      }
    }
  });

  document.getElementById("add-book-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = document.getElementById("circ-feedback");
    try {
      const eres = document.getElementById("new-bk-eresource")?.value.trim() || null;
      const res = await api("POST", "/api/library/books", {
        isbn: document.getElementById("new-bk-isbn").value,
        title: document.getElementById("new-bk-title").value,
        author: document.getElementById("new-bk-author").value,
        publisher: document.getElementById("new-bk-publisher")?.value.trim() || null,
        category_code: document.getElementById("new-bk-cat").value,
        total_copies: Number(document.getElementById("new-bk-copies").value),
        demand_score: Number(document.getElementById("new-bk-demand").value),
        priority_level: document.getElementById("new-bk-prio").value,
        replacement_cost: Number(document.getElementById("new-bk-cost")?.value || 550),
        eresource_url: eres,
        eresource_format: eres ? "PDF" : null,
        cover_url: state.fetchedBookMeta?.cover_url || null,
        summary: state.fetchedBookMeta?.summary || null,
      });
      state.fetchedBookMeta = null;
      state.overview = res.overview;
      renderOverview(res.overview);
      fb.className = "alert alert-ok";
      fb.textContent = res.message;
      e.target.reset();
    } catch (err) {
      fb.className = "alert alert-err";
      fb.textContent = err.message;
    }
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

  document.getElementById("btn-run-u1").addEventListener("click", () => runSafely("u1-output", runUnit1));
  document.getElementById("btn-run-u2").addEventListener("click", () => runSafely("u2-output", runUnit2));
  document.getElementById("btn-run-u3").addEventListener("click", () => runSafely("u3-output", runUnit3));
  document.getElementById("btn-run-u4").addEventListener("click", () => runSafely("u4-output", runUnit4));
  document.getElementById("btn-run-u5").addEventListener("click", () => runSafely("u5-output", runUnit5));
  document.getElementById("btn-run-u6").addEventListener("click", () => runSafely("u6-output", runUnit6));
  document.getElementById("btn-refresh-backend").addEventListener("click", () => runSafely("backend-output", loadBackendInspector));

  const setU1 = (p, q, r, s, act) => {
    document.getElementById("u1-p").checked = p;
    document.getElementById("u1-q").checked = q;
    document.getElementById("u1-r").checked = r;
    document.getElementById("u1-s").checked = s;
    document.getElementById("u1-action").value = act;
    runSafely("u1-output", runUnit1);
  };
  document.getElementById("u1-pre-issue").addEventListener("click", () => setU1(true, true, false, false, "ISSUE"));
  document.getElementById("u1-pre-reserve").addEventListener("click", () => setU1(true, false, false, false, "RESERVE"));
  document.getElementById("u1-pre-overdue").addEventListener("click", () => setU1(true, true, true, false, "ISSUE"));
  document.getElementById("u1-pre-waitlist").addEventListener("click", () => setU1(true, true, false, true, "ISSUE"));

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
  document.getElementById("btn-u4-complex").addEventListener("click", () => {
    document.getElementById("u4-c1").value = "1.0";
    document.getElementById("u4-c2").value = "-1.0";
    runUnit4();
  });

  document.getElementById("btn-u6-convex").addEventListener("click", () => {
    document.getElementById("u6-a").value = "2.0";
    document.getElementById("u6-b").value = "1.5";
    document.getElementById("u6-c").value = "0.8";
    runUnit6();
  });
  document.getElementById("btn-u6-saddle").addEventListener("click", () => {
    document.getElementById("u6-a").value = "1.0";
    document.getElementById("u6-b").value = "-1.0";
    document.getElementById("u6-c").value = "2.0";
    runUnit6();
  });
  document.getElementById("btn-u6-concave").addEventListener("click", () => {
    document.getElementById("u6-a").value = "-2.0";
    document.getElementById("u6-b").value = "-1.5";
    document.getElementById("u6-c").value = "0.4";
    runUnit6();
  });

  await restoreSession();
});

import { SHIFTS, LABELS, decide, freshDemo, openPlaces, queueMetrics, resumeDemo, scheduleConflict, shiftDate, submitRequest } from "./demo.mjs";

import { mountCalendar } from "./calendar.mjs";

const KEY = "harbor-helpers-demo-v1";
const app = document.querySelector("#app");
const notice = document.querySelector("#notice");
const roleLabel = document.querySelector("#role-label");
const switchRole = document.querySelector("#switch-role");
const resetButton = document.querySelector("#reset-demo");
let demo;
let screen = "home";
let currentReceipt = null;
let filter = "pending";
let sort = "newest";

function escapeHTML(value) {
  return String(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
}

function save() {
  sessionStorage.setItem(KEY, JSON.stringify(demo));
}

function load() {
  let stored = null;
  try { stored = JSON.parse(sessionStorage.getItem(KEY)); } catch { /* Invalid browser data starts a fresh demo. */ }
  demo = resumeDemo(stored, Date.now());
  save();
}

function checkExpiry() {
  const resumed = resumeDemo(demo, Date.now());
  if (resumed.requests !== demo.requests) {
    demo = resumed;
    screen = "home";
    currentReceipt = null;
    message("Your demo expired after 30 minutes of inactivity. A fresh demo is ready.");
  } else {
    demo = resumed;
  }
  save();
}

function message(text, error = false) {
  notice.textContent = text;
  notice.className = text ? `notice ${error ? "error" : ""}` : "";
  notice.setAttribute("role", error ? "alert" : "status");
}

function shiftName(id) {
  return SHIFTS.find((shift) => shift.id === id)?.label || "Unknown shift";
}

function displayDate(iso) {
  return new Date(iso + "T12:00:00Z").toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" });
}

function shiftDetails(shift) {
  const date = displayDate(shiftDate(demo, shift.id));
  return `${date} · ${shift.start}–${shift.end} · ${shift.location} · ${shift.requirements}`;
}

function statusBadge(status) {
  return `<span class="status ${status}">${LABELS[status]}</span>`;
}

function home() {
  return `<section class="hero"><div class="eyebrow">INTERACTIVE PROJECT DEMO</div>
    <h1>One request. Two perspectives.</h1>
    <p>Harbor Helpers helps fictional volunteers request a shift and lets a coordinator confirm places without exceeding capacity.</p>
    <div class="callout">Choose a view to begin. These are simulated roles, not secure accounts. Your changes stay in this browser tab.</div>
    <div class="role-grid">
      <article class="panel"><span class="step">01 / CUSTOMER</span><h2>Request a shift</h2>
        <p>Choose a shift, submit a fictional volunteer label, and check your request status.</p>
        <button data-action="role" data-role="customer">Enter customer view <span aria-hidden="true">→</span></button></article>
      <article class="panel"><span class="step">02 / ADMIN</span><h2>Review requests</h2>
        <p>See pending requests, confirm or decline them, and watch capacity update.</p>
        <button data-action="role" data-role="admin">Enter admin view <span aria-hidden="true">→</span></button></article>
    </div><p class="tip">Suggested walkthrough: submit as customer → switch to admin → decide → switch back to customer.</p></section>`;
}

function capacityCards() {
  return `<div class="cards">${SHIFTS.map((shift) => {
    const available = openPlaces(demo, shift.id);
    const pending = demo.requests.filter((item) => item.shiftId === shift.id && item.status === "pending").length;
    const demand = pending > available;
    return `<article class="capacity-card ${demand ? "high-demand" : ""}"><h3>${shift.label}</h3>
      <p class="shift-meta">${escapeHTML(shiftDetails(shift))}</p>
      <p class="places"><strong>${available}</strong> / ${shift.capacity} places open</p>
      <progress value="${shift.capacity - available}" max="${shift.capacity}" aria-label="Places confirmed for ${shift.label}"></progress>
      <small>${shift.capacity - available} confirmed · ${pending} pending${demand ? ` · ${pending - available} over open capacity` : ""}</small></article>`;
  }).join("")}</div>`;
}

function customer() {
  const dates = [...new Set(SHIFTS.map((shift) => shiftDate(demo, shift.id)))].sort();
  const own = demo.requests.filter((item) => item.owner === "customer").reverse();
  return `<section class="page-heading"><div class="eyebrow">CUSTOMER VIEW</div><h1>Request a shift</h1>
    <p>Choose where you’d like to help. A coordinator will review your request.</p></section>
    <div class="two-column"><section class="panel" aria-labelledby="request-title">
      <h2 id="request-title">New request</h2><form id="request-form">
      <label class="field-label" for="shift-date">Volunteer date</label>
      <select id="shift-date" name="date">${dates.map((date) => `<option value="${date}">${displayDate(date)}</option>`).join("")}</select>
      <fieldset><legend>Choose a time slot</legend><p class="hint">Eastern time. A pending request reserves no place. Full shifts can still receive requests.</p>
      <div class="shift-options">${SHIFTS.map((shift) => `<label class="shift-option" data-date="${shiftDate(demo, shift.id)}"><input type="radio" name="shift" value="${shift.id}" required>
        <span><strong>${shift.label}</strong><small>${escapeHTML(shiftDetails(shift))}</small><small>${openPlaces(demo, shift.id)} of ${shift.capacity} places open</small></span></label>`).join("")}</div></fieldset>
      <label class="field-label" for="volunteer">Fictional volunteer label</label>
      <input id="volunteer" name="label" maxlength="40" required autocomplete="off" placeholder="e.g. Sparrow">
      <p class="hint">Use an invented label with 1–40 characters.</p><p id="conflict-hint" class="warning-badge" hidden></p><button type="submit">Submit request</button>
      </form></section><section class="panel" aria-labelledby="mine-title"><h2 id="mine-title">Your requests</h2>
      ${own.length ? `<ul class="mine">${own.map((item) => `<li><div><strong>Request #${item.id}</strong><span>${escapeHTML(shiftName(item.shiftId))} · ${escapeHTML(item.label)}</span></div>
        ${statusBadge(item.status)}<button class="secondary small" data-action="receipt" data-id="${item.id}">View status</button></li>`).join("")}</ul>` : `<p class="empty">No requests yet. Submit one to see its receipt and status history here.</p>`}
      <div class="callout">After submitting, use <strong>Switch role</strong> to make a coordinator decision. Your request will stay here.</div>
      </section></div>`;
}

function admin() {
  const matches = demo.requests.filter((item) => filter === "all" || item.status === filter);
  const byShiftDate = (a, b) => shiftDate(demo, a.shiftId).localeCompare(shiftDate(demo, b.shiftId)) || a.shiftId - b.shiftId || a.id - b.id;
  matches.sort(sort === "shift" ? byShiftDate : sort === "demand" ? (a, b) => {
    const pressure = (item) => demo.requests.filter((request) => request.shiftId === item.shiftId && request.status === "pending").length - openPlaces(demo, item.shiftId);
    return pressure(b) - pressure(a) || byShiftDate(a, b);
  } : (a, b) => b.id - a.id);
  const metrics = queueMetrics(demo);
  return `<section class="page-heading"><div class="eyebrow">ADMIN VIEW</div><h1>Coordinator dashboard</h1>
    <p>Review requests and confirm places. Only confirmed requests count toward capacity.</p></section>
    <section class="metric-strip" aria-label="Coordinator metrics">
      <article><span>Total open spots</span><strong>${metrics.open}</strong></article><article><span>Pending queue</span><strong>${metrics.pending}</strong></article>
      <article><span>Fill rate</span><strong>${metrics.fillRate}%</strong></article><article><span>Shifts needing help</span><strong>${metrics.needsHelp}</strong></article>
      <article><span>Approval rate</span><strong>${metrics.approvalRate === null ? "—" : `${metrics.approvalRate}%`}</strong><small>${metrics.approvalRate === null ? "Waiting for decisions" : "Of decided requests"}</small></article>
      <article><span>Avg. decision time</span><strong>${metrics.avgTurnaround === null ? "—" : `${metrics.avgTurnaround} min`}</strong><small>From request to decision</small></article>
    </section>
    <section aria-labelledby="capacity-title"><h2 id="capacity-title">Shift capacity</h2>${capacityCards()}</section>
    <section id="weekly-calendar" class="week-calendar"></section>
    <section class="queue panel" aria-labelledby="queue-title"><div class="section-head"><h2 id="queue-title">Request queue</h2>
      <p>${demo.requests.length} total requests</p></div><nav class="filters" aria-label="Filter requests by status">
      ${["pending", "approved", "rejected", "all"].map((key) => `<button class="filter" data-action="filter" data-filter="${key}" ${filter === key ? 'aria-current="true"' : ""}>${LABELS[key] || "All"}</button>`).join("")}</nav>
      <label class="sort-control">Sort by <select id="queue-sort"><option value="newest" ${sort === "newest" ? "selected" : ""}>Newest</option><option value="shift" ${sort === "shift" ? "selected" : ""}>Shift date</option><option value="demand" ${sort === "demand" ? "selected" : ""}>High-demand shifts</option></select></label>
      ${matches.length ? `<ul class="queue-list">${matches.map((item) => {
        const shift = SHIFTS.find((candidate) => candidate.id === item.shiftId);
        const conflict = scheduleConflict(demo, item.label, item.shiftId);
        const available = openPlaces(demo, item.shiftId);
        const actions = item.status !== "pending"
          ? `<span class="hint">Decision final</span>`
          : `${available > 0 ? `<button class="small" data-action="decide" data-id="${item.id}" data-target="approved">Confirm</button>` : `<span class="capacity-warning">Full · confirm unavailable</span>`}<button class="secondary small" data-action="decide" data-id="${item.id}" data-target="rejected">Decline</button>`;
        return `<li><div class="queue-identity"><span class="rid">REQUEST #${item.id}</span><strong>${escapeHTML(item.label)}</strong><small>${escapeHTML(shift.label)} · ${escapeHTML(shift.start)}–${escapeHTML(shift.end)} · ${available} open</small>
          ${conflict ? `<span class="warning-badge">Schedule conflict with ${escapeHTML(conflict.label)}</span>` : ""}</div>
        ${statusBadge(item.status)}<div class="row-actions">${actions}</div></li>`;
      }).join("")}</ul>` : `<p class="empty">No ${filter === "all" ? "" : (LABELS[filter] + " ")}requests in this view.</p>`}
      <div class="callout">Try confirming Finch and Puffin, then Tern. The third confirmation will be refused when Pantry packing is full.</div>
      <p class="illustrative">Illustrative demo estimate: a structured queue might save 12 minutes of manual follow-up per 4 requests. This is sample data, not a measured result.</p>
    </section>`;
}

function receipt(id) {
  const item = demo.requests.find((row) => row.id === id && row.owner === "customer");
  if (!item) return `<section class="panel"><h1>Request not found</h1><button data-action="back">Back to requests</button></section>`;
  const explanation = {
    pending: "Your request is awaiting a coordinator decision. No place is reserved.",
    approved: "The coordinator confirmed your request. You have a place on this shift.",
    rejected: "The coordinator declined your request. No place was reserved; this request is closed.",
  }[item.status];
  return `<section class="page-heading"><div class="eyebrow">CUSTOMER RECEIPT</div><h1>Request #${item.id}</h1>
    <p>Follow the stored status of your fictional request.</p></section>
    <div class="two-column"><section class="panel"><h2>Current status</h2>${statusBadge(item.status)}<p>${explanation}</p>
      <dl class="details"><div><dt>Volunteer label</dt><dd>${escapeHTML(item.label)}</dd></div>
      <div><dt>Selected shift</dt><dd>${escapeHTML(shiftName(item.shiftId))}</dd></div>
      <div><dt>Date and time</dt><dd>${escapeHTML(shiftDetails(SHIFTS.find((shift) => shift.id === item.shiftId)))} · Eastern time</dd></div></dl>
      <button class="secondary" data-action="back">Back to requests</button></section>
      <section class="panel"><h2>Status history</h2><ol class="events">${item.history.map((event) => `<li><strong>${event.from ? `${LABELS[event.from]} → ${LABELS[event.to]}` : `Request submitted · ${LABELS[event.to]}`}</strong>
        <time datetime="${new Date(event.at).toISOString()}">${new Date(event.at).toLocaleString()}</time></li>`).join("")}</ol></section></div>`;
}

function render() {
  roleLabel.textContent = demo.role === "customer" ? "Customer view" : demo.role === "admin" ? "Admin view" : "Choose a view";
  switchRole.hidden = !demo.role;
  if (!demo.role || screen === "home") app.innerHTML = home();
  else if (demo.role === "admin") {
    app.innerHTML = admin();
    const entries = demo.requests.map((item) => {
      const shift = SHIFTS.find((slot) => slot.id === item.shiftId);
      return { id: item.id, name: item.label, shift: shift.label, status: item.status, label: LABELS[item.status],
        date: shiftDate(demo, shift.id), start: shift.start, end: shift.end };
    });
    mountCalendar(document.querySelector("#weekly-calendar"), entries, shiftDate(demo, SHIFTS[0].id));
  }
  else if (screen === "receipt") app.innerHTML = receipt(currentReceipt);
  else {
    app.innerHTML = customer();
    showDateSlots();
  }
}

load();
render();

app.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  checkExpiry();
  const action = button.dataset.action;
  try {
    if (action === "role") {
      if (!["customer", "admin"].includes(button.dataset.role)) return;
      demo.role = button.dataset.role;
      screen = "dashboard";
      message(`Entered ${demo.role} view. Your demo data is preserved when you switch roles.`);
    } else if (action === "filter" && demo.role === "admin") {
      filter = button.dataset.filter;
      message("");
    } else if (action === "decide") {
      demo = decide(demo, Number(button.dataset.id), button.dataset.target, Date.now());
      message(`Request #${button.dataset.id} ${LABELS[button.dataset.target].toLowerCase()}.`);
    } else if (action === "receipt" && demo.role === "customer") {
      currentReceipt = Number(button.dataset.id);
      screen = "receipt";
      message("");
    } else if (action === "back" && demo.role === "customer") {
      screen = "dashboard";
      message("");
    }
  } catch (error) { message(error.message, true); }
  save();
  render();
});

app.addEventListener("change", (event) => {
  if (event.target.id === "queue-sort" && demo.role === "admin") {
    sort = event.target.value;
    render();
  }
  if (event.target.id === "shift-date") {
    showDateSlots();
    updateConflictHint();
  }
  if (event.target.name === "shift" || event.target.id === "volunteer") updateConflictHint();
});

function showDateSlots() {
  const date = document.querySelector("#shift-date").value;
  for (const option of app.querySelectorAll(".shift-option[data-date]")) {
    option.hidden = option.dataset.date !== date;
    const radio = option.querySelector("input");
    radio.disabled = option.hidden;
    if (option.hidden) radio.checked = false;
  }
}

function updateConflictHint() {
  const hint = document.querySelector("#conflict-hint");
  const label = document.querySelector("#volunteer")?.value || "";
  const shiftId = document.querySelector('input[name="shift"]:checked')?.value;
  if (!hint) return;
  const conflict = scheduleConflict(demo, label, shiftId);
  hint.hidden = !conflict;
  hint.textContent = conflict ? `Schedule overlap: ${conflict.label} is also ${conflict.start}–${conflict.end}. You can still submit, but review availability.` : "";
}

app.addEventListener("input", (event) => {
  if (event.target.id === "volunteer") updateConflictHint();
});

app.addEventListener("submit", (event) => {
  if (event.target.id !== "request-form") return;
  event.preventDefault();
  checkExpiry();
  try {
    const form = new FormData(event.target);
    demo = submitRequest(demo, form.get("label") || "", form.get("shift"), Date.now(), form.get("date"));
    currentReceipt = demo.nextId - 1;
    screen = "receipt";
    message(`Request #${currentReceipt} submitted. It is pending review.`);
  } catch (error) {
    message(error.message, true);
    return;
  }
  save();
  render();
});

switchRole.addEventListener("click", () => {
  checkExpiry();
  demo.role = null;
  screen = "home";
  currentReceipt = null;
  message("Choose another view. Your request and decisions are still here.");
  save();
  render();
});

resetButton.addEventListener("click", () => {
  demo = freshDemo(Date.now());
  screen = "home";
  currentReceipt = null;
  filter = "pending";
  message("Fresh demo started. Your previous demo changes were cleared.");
  save();
  render();
});

function refreshExpiredDemo() {
  const requests = demo.requests;
  checkExpiry();
  if (demo.requests !== requests) render();
}

window.addEventListener("focus", refreshExpiredDemo);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) refreshExpiredDemo();
});

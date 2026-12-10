import { SHIFTS, LABELS, decide, freshDemo, openPlaces, queueMetrics, resumeDemo, scheduleConflict, shiftDate, submitRequest } from "./demo.mjs";

import { addVolunteer, authenticate, demoAccount, DEMO_ACCOUNTS, ownRequests, volunteerRegistration } from "./accounts.mjs";
import { decideWithProposal, requestChange, staffingSettings, submitBatch } from "./negotiation.mjs";
import { getStaffing, proposalForm, readPreferences, requestControls, staffingUI, volunteerPlanner } from "./planning-ui.mjs";
import { mountCalendar } from "./calendar.mjs";
import { matchesRequest, requestStatus, summarizeRequests } from "./request-view.mjs";

const KEY = "harbor-helpers-demo-v3";
const LEGACY_KEY = "harbor-helpers-demo-v1";
const ACCOUNT_KEY = "harbor-helpers-account";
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
let calendarView;
let requestStatusFilter = "all";
let requestSearch = "";

function escapeHTML(value) {
  return String(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
}

function save() {
  const { role, accountEmail, ...shared } = demo;
  localStorage.setItem(KEY, JSON.stringify(shared));
}

function load() {
  let stored = null;
  try {
    stored = JSON.parse(localStorage.getItem(KEY) ?? sessionStorage.getItem(LEGACY_KEY));
  } catch { /* Invalid browser data starts a fresh demo. */ }
  demo = resumeDemo(stored, Date.now());
  const account = demoAccount(demo, sessionStorage.getItem(ACCOUNT_KEY));
  demo = { ...demo, role: account?.role ?? null, accountEmail: account?.email ?? null };
}

function changeDemo(update) {
  const commit = () => {
    load();
    const previous = demo;
    demo = update(demo);
    try { save(); } catch (error) {
      demo = previous;
      throw error;
    }
  };
  return navigator.locks ? navigator.locks.request(KEY, commit) : Promise.resolve().then(commit);
}

function signIn(account) {
  sessionStorage.setItem(ACCOUNT_KEY, account.email);
  load();
  screen = "dashboard";
  currentReceipt = null;
  requestStatusFilter = "all";
  requestSearch = "";
  filter = "pending";
  calendarView = undefined;
  message("Signed in as " + account.name + ".");
  render();
  app.querySelector("h1")?.focus();
}

function message(text, error = false) {
  notice.textContent = text;
  notice.className = text ? `notice ${error ? "error" : ""}` : "";
  notice.setAttribute("role", error ? "alert" : "status");
}

function shiftName(id) {
  return SHIFTS.find((shift) => shift.id === id)?.label || "Unknown shift";
}

function displayDate(iso, year) {
  return new Date(iso + "T12:00:00Z").toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric", year, timeZone: "UTC" });
}

function shiftDetails(shift) {
  const date = displayDate(shiftDate(demo, shift.id));
  return `${date} · ${shift.start}–${shift.end} · ${shift.location} · ${shift.requirements}`;
}

function statusBadge(status) {
  return `<span class="status ${status}">${LABELS[status]}</span>`;
}

function home() {
  return `<section class="page-heading"><h1>Volunteer scheduling</h1>
    <p>Request a time slot or review the weekly coordinator calendar.</p>
    <p class="callout">Simulated sign-in. Use fictional information and passwords. Demo accounts and requests are stored in this browser.</p></section>
    <div class="two-column"><section class="panel">
      <h2>Sign in</h2>
      <form id="login-form" class="account-form">
        <label for="login-email">Email</label><input id="login-email" name="email" type="email" required autocomplete="username" maxlength="100">
        <label for="login-password">Password</label><input id="login-password" name="password" type="password" required autocomplete="current-password" maxlength="64">
        <button type="submit">Sign in</button>
      </form>
      <details class="registration"><summary>Create a volunteer account</summary>
        <form id="registration-form" class="account-form">
          <label for="register-name">Fictional name</label><input id="register-name" name="name" required maxlength="40" autocomplete="off">
          <label for="register-email">Fictional email</label><input id="register-email" name="email" type="email" required maxlength="100" placeholder="sparrow@harbor.example" aria-describedby="register-email-hint">
          <small id="register-email-hint">Use an address ending in .example.</small>
          <label for="register-password">Fictional password</label><input id="register-password" name="password" type="password" required minlength="8" maxlength="64" autocomplete="new-password" aria-describedby="register-password-hint">
          <small id="register-password-hint">Use 8 to 64 characters.</small>
          <button type="submit">Create volunteer account</button>
        </form>
      </details>
    </section><section class="panel">
      <h2>Public demo accounts</h2>
      ${DEMO_ACCOUNTS.map((account, index) => `<div class="demo-credentials">
        <h3>${account.name}</h3>
        <div><code>${account.email}</code><button type="button" class="secondary small" data-action="copy" data-account="${index}" data-field="email" aria-label="Copy ${account.name} email">Copy email</button></div>
        <div><code>${account.password}</code><button type="button" class="secondary small" data-action="copy" data-account="${index}" data-field="password" aria-label="Copy ${account.name} password">Copy password</button></div>
        <button type="button" class="secondary small" data-action="autofill" data-account="${index}">Autofill ${account.name}</button>
      </div>`).join("")}
    </section></div>`;
}

function volunteerNav(active) {
  return `<nav class="volunteer-nav" aria-label="Volunteer navigation">
    <button type="button" class="secondary small" data-action="schedule" ${active === "schedule" ? 'aria-current="page"' : ""}>Request a shift</button>
    <button type="button" class="secondary small" data-action="mine" ${active === "mine" ? 'aria-current="page"' : ""}>My Requests</button>
  </nav>`;
}

function timeMarkup(at) {
  const date = new Date(at);
  return `<time datetime="${date.toISOString()}">${date.toLocaleString()}</time>`;
}

function requestDateTime(shift) {
  if (!shift) return "Schedule details unavailable";
  const date = displayDate(shiftDate(demo, shift.id), "numeric");
  if (shift.start && shift.end) return `${date} · ${shift.start}–${shift.end} Eastern time`;
  if (shift.start) return `${date} · Starts at ${shift.start} Eastern time`;
  if (shift.end) return `${date} · Ends at ${shift.end} Eastern time`;
  return date;
}

function requestDetails(item) {
  const shift = SHIFTS.find((slot) => slot.id === item.shiftId);
  const submitted = item.history[0];
  const lastEvent = item.history.at(-1);
  return `<dl class="details">
    <div><dt>Volunteer name</dt><dd>${escapeHTML(item.label)}</dd></div>
    <div><dt>Activity</dt><dd>${escapeHTML(shiftName(item.shiftId))}</dd></div>
    <div><dt>Date and time</dt><dd>${requestDateTime(shift)}</dd></div>
    ${shift?.location ? `<div><dt>Location</dt><dd>${escapeHTML(shift.location)}</dd></div>` : ""}
    <div><dt>Submitted</dt><dd>${submitted ? timeMarkup(submitted.at) : "Unavailable"}</dd></div>
    <div><dt>${item.withdrawn ? "Closed" : "Decision date"}</dt><dd>${item.status === "pending" ? "Awaiting decision" : lastEvent ? timeMarkup(lastEvent.at) : "Unavailable"}</dd></div>
  </dl>`;
}

function requestHistory(item) {
  if (!item.history.length) return "<p>No status events are recorded for this request yet.</p>";
  return `<ol class="events" role="list">${item.history.map((event) => `<li>
    <strong>${escapeHTML(event.label ?? (event.from ? `${LABELS[event.from]} → ${LABELS[event.to]}` : `Request submitted · ${LABELS[event.to]}`))}${event.shiftId ? ` · ${escapeHTML(shiftName(event.shiftId))}` : ""}</strong>
    ${timeMarkup(event.at)}</li>`).join("")}</ol>`;
}

function myRequests() {
  const own = ownRequests(demo, demo.accountEmail).reverse();
  const counts = summarizeRequests(own);
  const options = Object.entries({ all: "Total", ...LABELS, withdrawn: "Withdrawn" });
  return `${volunteerNav("mine")}<section class="page-heading"><h1>My Requests</h1></section>
    <dl class="request-totals" aria-label="Request summary">
      ${options.map(([status, label]) => `<div><dt>${label}</dt><dd>${counts[status]}</dd></div>`).join("")}
    </dl>
    ${own.length ? `<div class="request-filters">
      <label>Search by request ID or activity <input id="request-search" type="search" value="${escapeHTML(requestSearch)}"></label>
      <div><label for="request-status">Request status</label>
        <select id="request-status">${options.map(([status, label]) => `<option value="${status}" ${status === requestStatusFilter ? "selected" : ""}>${status === "all" ? "All statuses" : label}</option>`).join("")}</select></div>
    </div>
    <p id="request-result-count" class="hint" aria-live="polite"></p>
    <div class="empty" id="request-no-results" hidden><p>No requests match your search or status filter.</p>
      <button type="button" class="secondary small" data-action="clear-requests">Clear filters</button></div>
    <div class="request-records">${own.map((item) => `<article class="panel" data-request-id="${item.id}">
      <header class="request-card-heading"><h2>Request #${item.id}</h2>
      ${requestStatus(item) === "withdrawn" ? '<span class="status rejected">Withdrawn</span>' : statusBadge(item.status)}</header>
      ${requestDetails(item)}
      <button type="button" class="secondary small" data-action="receipt" data-id="${item.id}">View receipt for request #${item.id}</button>
      <div class="request-card-actions">${requestControls(demo, item)}
      <details><summary>Status history</summary>${requestHistory(item)}</details></div>
    </article>`).join("")}</div>` : `<div class="empty"><p>You have no requests yet.</p>
      <button type="button" class="secondary small" data-action="schedule">Request a shift</button></div>`}`;
}

function applyRequestFilters() {
  const results = app.querySelector("#request-result-count");
  if (!results) return;
  const matches = new Set(ownRequests(demo, demo.accountEmail)
    .filter((item) => matchesRequest(item, shiftName(item.shiftId), requestStatusFilter, requestSearch))
    .map((item) => item.id));
  for (const card of app.querySelectorAll("[data-request-id]")) {
    card.hidden = !matches.has(Number(card.dataset.requestId));
  }
  results.textContent = matches.size === 1 ? "1 request shown" : `${matches.size} requests shown`;
  app.querySelector("#request-no-results").hidden = matches.size !== 0;
}

function capacityCards() {
  return `<div class="cards">${SHIFTS.map((shift) => {
    const capacity = demo.staffing?.[shift.id]?.capacity ?? shift.capacity;
    const available = openPlaces(demo, shift.id);
    const pending = demo.requests.filter((item) => item.shiftId === shift.id && item.status === "pending").length;
    const demand = pending > available;
    return `<article class="capacity-card ${demand ? "high-demand" : ""}"><h3>${shift.label}</h3>
      <p class="shift-meta">${escapeHTML(shiftDetails(shift))}</p>
      <p class="places"><strong>${available}</strong> / ${capacity} places open</p>
      <progress value="${capacity - available}" max="${capacity || 1}" aria-label="Places confirmed for ${shift.label}"></progress>
      <small>${capacity - available} confirmed · ${pending} pending${demand ? ` · ${pending - available} over open capacity` : ""}</small></article>`;
  }).join("")}</div>`;
}

function customer() {
  const dates = [...new Set(SHIFTS.map((shift) => shiftDate(demo, shift.id)))].sort();
  const account = demoAccount(demo, demo.accountEmail);
  return `${volunteerNav("schedule")}<section class="page-heading"><div class="eyebrow">VOLUNTEER VIEW</div><h1>Request a shift</h1>
    <p>Choose where you’d like to help. A coordinator will review your request.</p></section>
    ${volunteerPlanner(demo, escapeHTML)}
    <section class="panel volunteer-intake-panel" aria-labelledby="request-title">
      <h2 id="request-title">New request</h2><form id="request-form">
      <label class="field-label" for="shift-date">Volunteer date</label>
      <select id="shift-date" name="date">${dates.map((date) => `<option value="${date}">${displayDate(date)}</option>`).join("")}</select>
      <fieldset><legend>Choose a time slot</legend><p class="hint">Eastern time. A pending request reserves no place. Full shifts can still receive requests.</p>
      <div class="shift-options">${SHIFTS.map((shift) => `<label class="shift-option" data-date="${shiftDate(demo, shift.id)}"><input type="radio" name="shift" value="${shift.id}" required>
        <span><strong>${shift.label}</strong><small>${escapeHTML(shiftDetails(shift))}</small><small>${openPlaces(demo, shift.id)} of ${demo.staffing?.[shift.id]?.capacity ?? shift.capacity} places open</small></span></label>`).join("")}</div></fieldset>
      <label class="field-label" for="volunteer">Fictional volunteer label</label>
      <input id="volunteer" name="label" maxlength="40" required autocomplete="off" placeholder="e.g. Sparrow" value="${account.salt ? escapeHTML(account.name) : ""}">
      <p class="hint">Use an invented label with 1–40 characters.</p><p id="conflict-hint" class="warning-badge" hidden></p><button type="submit">Submit request</button>
      </form></section>`;
}

function admin() {
  const [slots, plans] = getStaffing(demo);
  const matches = demo.requests.filter((item) => filter === "all" || item.status === filter);
  const byShiftDate = (a, b) => shiftDate(demo, a.shiftId).localeCompare(shiftDate(demo, b.shiftId)) || a.shiftId - b.shiftId || a.id - b.id;
  matches.sort(sort === "shift" ? byShiftDate : sort === "demand" ? (a, b) => {
    const pressure = (item) => demo.requests.filter((request) => request.shiftId === item.shiftId && request.status === "pending").length - openPlaces(demo, item.shiftId);
    return pressure(b) - pressure(a) || byShiftDate(a, b);
  } : (a, b) => b.id - a.id);
  const metrics = queueMetrics(demo);
  return `<section class="page-heading"><div class="eyebrow">COORDINATOR VIEW</div><h1>Coordinator dashboard</h1>
    <p>Review requests and confirm places. Only confirmed requests count toward capacity.</p></section>
    <section id="weekly-calendar" class="week-calendar"></section>
    ${staffingUI(slots, plans)}
    <section class="metric-strip" aria-label="Coordinator metrics">
      <article><span>Total open spots</span><strong>${metrics.open}</strong></article><article><span>Pending queue</span><strong>${metrics.pending}</strong></article>
      <article><span>Fill rate</span><strong>${metrics.fillRate}%</strong></article><article><span>Shifts needing help</span><strong>${metrics.needsHelp}</strong></article>
      <article><span>Approval rate</span><strong>${metrics.approvalRate === null ? "—" : `${metrics.approvalRate}%`}</strong><small>${metrics.approvalRate === null ? "Waiting for decisions" : "Of decided requests"}</small></article>
      <article><span>Avg. decision time</span><strong>${metrics.avgTurnaround === null ? "—" : `${metrics.avgTurnaround} min`}</strong><small>From request to decision</small></article>
    </section>
    <section aria-labelledby="capacity-title"><h2 id="capacity-title">Shift capacity</h2>${capacityCards()}</section>
    <section class="queue panel" aria-labelledby="queue-title"><div class="section-head"><h2 id="queue-title" tabindex="-1">Request queue</h2>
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
          ${conflict ? `<span class="warning-badge">Schedule conflict with ${escapeHTML(conflict.label)}</span>` : ""}
          ${plans[shift.id].shortlist.includes(item.id) ? '<span class="warning-badge">Recommended for coverage</span>' : ""}
          ${plans[shift.id].overlaps.includes(item.id) ? '<span class="warning-badge">Overlaps another active request</span>' : ""}</div>
        ${item.withdrawn ? '<span class="status rejected">Withdrawn</span>' : statusBadge(item.status)}<div class="row-actions">${actions}${item.status === "pending" ? proposalForm(demo, item) : ""}</div></li>`;
      }).join("")}</ul>` : `<p class="empty">No ${filter === "all" ? "" : (LABELS[filter] + " ")}requests in this view.</p>`}
      <div class="callout">Try confirming Finch and Puffin, then Tern. The third confirmation will be refused when Pantry packing is full.</div>
      <p class="illustrative">Illustrative demo estimate: a structured queue might save 12 minutes of manual follow-up per 4 requests. This is sample data, not a measured result.</p>
    </section>`;
}

function receipt(id) {
  const item = ownRequests(demo, demo.accountEmail).find((row) => row.id === id);
  if (!item) return `<section class="panel"><h1>Request not found</h1><button data-action="back">Back to requests</button></section>`;
  const pending = item.status === "pending" && !item.withdrawn;
  const proposal = pending && item.proposal;
  const proposedShift = SHIFTS.find((shift) => shift.id === proposal);
  const outcome = item.withdrawn ? "Withdrawn" : LABELS[item.status];
  const explanation = {
    pending: "Your request is awaiting a coordinator decision. No place is reserved.",
    approved: "The coordinator confirmed your request. A place is reserved for you on this shift.",
    rejected: "The coordinator declined your request. No place is currently reserved.",
  }[item.status];
  return `${volunteerNav("mine")}<div class="receipt receipt-printable"><section class="page-heading"><div class="eyebrow">VOLUNTEER RECEIPT</div><h1>Request #${item.id}</h1></section>
    <div class="panel receipt-overview"><section aria-labelledby="receipt-status"><h2 id="receipt-status">Current status</h2>
      ${item.withdrawn ? '<span class="status rejected">Withdrawn</span><p>This request is closed. No place is currently reserved.</p>' : `${statusBadge(item.status)}<p>${explanation}</p>`}
      ${requestDetails(item)}
      </section>
      <section aria-labelledby="receipt-progress"><h2 id="receipt-progress">Status progression</h2>
        <ol class="receipt-steps" role="list">
          <li${pending ? ' aria-current="step"' : ""}>Pending review · ${pending ? "Current" : "Complete"}</li>
          <li${pending ? "" : ' aria-current="step"'}>${pending ? "Decision · Next" : `${outcome} · Current`}</li>
        </ol>${pending ? '<p class="hint">The coordinator can confirm or decline your request.</p>' : ""}
      </section>
    </div>
    ${proposal ? `<section class="panel receipt-proposal" aria-labelledby="receipt-proposal">
      <h2 id="receipt-proposal">Proposed alternate shift</h2>
      <p><strong>${escapeHTML(shiftName(proposal))}</strong> · ${requestDateTime(proposedShift)}${proposedShift?.location ? ` · ${escapeHTML(proposedShift.location)}` : ""}</p>
      <p>Awaiting your response. <span class="receipt-screen-only">Review it in My Requests. </span>An accepted proposal creates a new pending request.</p></section>` : ""}
    <section class="panel receipt-history" aria-labelledby="receipt-history"><h2 id="receipt-history">Status history</h2>${requestHistory(item)}</section>
    ${item.follows ? `<p class="receipt-print-only">Replacement request #${item.follows}</p>` : ""}
    <div class="receipt-actions">
      ${item.follows ? `<button type="button" data-action="receipt" data-id="${item.follows}" class="secondary">View replacement request #${item.follows}</button>` : ""}
      <button type="button" class="secondary" data-action="back">Back to requests</button>
      <button type="button" class="secondary" data-action="print-receipt">Print / Save as PDF</button>
    </div></div>`;
}

function render() {
  roleLabel.textContent = demoAccount(demo, demo.accountEmail)?.name ?? "Signed out";
  switchRole.hidden = !demo.role;
  if (!demo.role) app.innerHTML = home();
  else if (demo.role === "admin") {
    const previousCalendar = calendarView?.();
    app.innerHTML = admin();
    const [, plans] = getStaffing(demo);
    const entries = demo.requests.map((item) => {
      const shift = SHIFTS.find((slot) => slot.id === item.shiftId);
      return { id: item.id, name: item.label, shift: shift.label, status: item.status, label: LABELS[item.status] + (plans[item.shiftId].shortlist.includes(item.id) ? " · Recommended" : ""),
        date: shiftDate(demo, shift.id), start: shift.start, end: shift.end };
    });
    calendarView = mountCalendar(document.querySelector("#weekly-calendar"), entries, shiftDate(demo, SHIFTS[0].id), previousCalendar);
  }
  else if (screen === "receipt") app.innerHTML = receipt(currentReceipt);
  else if (screen === "mine") {
    app.innerHTML = myRequests();
    applyRequestFilters();
  }
  else {
    app.innerHTML = customer();
    showDateSlots();
  }
  app.querySelector("h1")?.setAttribute("tabindex", "-1");
}

load();
if (!localStorage.getItem(KEY)) save();
sessionStorage.removeItem(LEGACY_KEY);
render();

app.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  const action = button.dataset.action;
  try {
    if (action === "autofill" || action === "copy") {
      const account = DEMO_ACCOUNTS[Number(button.dataset.account)];
      if (action === "copy") {
        await navigator.clipboard.writeText(account[button.dataset.field]);
        message("Copied the demo " + button.dataset.field + ".");
      } else {
        document.querySelector("#login-email").value = account.email;
        document.querySelector("#login-password").value = account.password;
        document.querySelector("#login-form button").focus();
        message("Demo credentials filled. Choose Sign in.");
      }
      return;
    } else if (action === "clear-requests" && screen === "mine") {
      const search = app.querySelector("#request-search");
      requestSearch = search.value = "";
      requestStatusFilter = app.querySelector("#request-status").value = "all";
      search.focus();
      applyRequestFilters();
      return;
    } else if (action === "filter" && demo.role === "admin") {
      filter = button.dataset.filter;
      message("");
    } else if (action === "request-change") {
      await changeDemo((latest) => requestChange(latest, Number(button.dataset.id), button.dataset.target, Number(button.dataset.shift) || null, Date.now()));
      message("Request history updated.");
    } else if (action === "decide") {
      await changeDemo((latest) => decideWithProposal(latest, Number(button.dataset.id), button.dataset.target, Date.now()));
      message(`Request #${button.dataset.id} ${LABELS[button.dataset.target].toLowerCase()}.`);
    } else if (action === "print-receipt" && screen === "receipt") {
      window.print();
      return;
    } else if (action === "receipt" && demo.role === "customer") {
      currentReceipt = Number(button.dataset.id);
      screen = "receipt";
      message("");
    } else if (["back", "mine", "schedule"].includes(action) && demo.role === "customer") {
      screen = action === "schedule" ? "dashboard" : "mine";
      message("");
    }
  } catch (error) {
    message(error.message, true);
    if (action !== "decide" && action !== "request-change") return;
  }
  render();
  if (action === "back" && screen === "mine") {
    const receiptButton = app.querySelector(`button[data-action="receipt"][data-id="${currentReceipt}"]`);
    (receiptButton && !receiptButton.closest("[hidden]") ? receiptButton : app.querySelector("h1"))?.focus();
  } else if (["mine", "schedule", "receipt"].includes(action)) app.querySelector("h1")?.focus();
  if (action === "filter") app.querySelector('.filters [aria-current="true"]')?.focus();
  if (action === "decide") app.querySelector("#queue-title")?.focus({ preventScroll: true });
});

app.addEventListener("change", (event) => {
  if (event.target.id === "request-status") {
    requestStatusFilter = event.target.value;
    applyRequestFilters();
  }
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
  if (event.target.id === "request-search") {
    requestSearch = event.target.value;
    applyRequestFilters();
  }
  if (event.target.id === "volunteer") updateConflictHint();
});

app.addEventListener("submit", async (event) => {
  const formId = event.target.id;
  const planAction = event.target.dataset.plan;
  if (!planAction && !["login-form", "registration-form", "request-form", "preferences-form", "batch-form"].includes(formId)) return;
  event.preventDefault();
  const form = new FormData(event.target);
  const submit = event.submitter;
  if (submit) submit.disabled = true;
  try {
    if (formId === "login-form") {
      load();
      signIn(await authenticate(demo, form.get("email"), form.get("password")));
      return;
    }
    if (formId === "registration-form") {
      const account = await volunteerRegistration(form.get("name"), form.get("email"), form.get("password"));
      await changeDemo((latest) => addVolunteer(latest, account));
      signIn(account);
      return;
    }
    if (formId === "preferences-form") {
      const preferences = readPreferences(form);
      await changeDemo((latest) => ({
        ...latest, preferences: { ...latest.preferences, [latest.accountEmail]: preferences },
      }));
      message("Schedule recommendations updated.");
      render();
      document.querySelector("#batch-form h3")?.focus();
      return;
    }
    if (formId === "batch-form") {
      await changeDemo((latest) => submitBatch(latest, form.get("label"), form.getAll("shift").map(Number), Date.now()));
      screen = "mine";
      message("Selected requests submitted for review.");
      render();
      app.querySelector("h1")?.focus();
      return;
    }
    if (planAction) {
      const shift = Number(form.get("shift"));
      await changeDemo((latest) => planAction === "settings"
        ? staffingSettings(latest, shift, Number(form.get("coverage")), Number(form.get("capacity")), form.get("priority"))
        : requestChange(latest, Number(form.get("id")), planAction, shift, Date.now()));
      message(planAction === "settings" ? "Staffing plan updated." : "Request history updated.");
      render();
      return;
    }
    await changeDemo((latest) => submitRequest(latest, form.get("label") || "", form.get("shift"), Date.now(), form.get("date")));
    currentReceipt = demo.nextId - 1;
    screen = "receipt";
    message(`Request #${currentReceipt} submitted. It is pending review.`);
  } catch (error) {
    message(error.message, true);
    return;
  } finally {
    if (submit) submit.disabled = false;
  }
  render();
  app.querySelector("h1")?.focus();
});

function signOut(text) {
  sessionStorage.removeItem(ACCOUNT_KEY);
  load();
  screen = "home";
  currentReceipt = null;
  message(text);
  render();
  document.querySelector("#login-email")?.focus();
}

switchRole.addEventListener("click", () => signOut("Signed out. Sign in to another demo account."));

resetButton.addEventListener("click", async () => {
  if (!window.confirm("Reset demo accounts, requests, and decisions in this browser?")) return;
  try {
    await changeDemo(() => freshDemo(Date.now()));
    signOut("Demo reset. The public accounts and sample requests are ready.");
  } catch (error) { message(error.message, true); }
});

window.addEventListener("storage", (event) => {
  if (event.key !== KEY) return;
  load();
  if (demo.role === "admin" || screen === "mine" || screen === "receipt" || demo.preferences?.[demo.accountEmail]) render();
});

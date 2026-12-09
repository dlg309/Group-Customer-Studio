import { minutes, overlaps, recommendations, slotFacts, staffingPlan } from "./planning.mjs";

const dateLabel = (date) => new Date(date + "T12:00:00Z").toLocaleDateString(undefined, {
  weekday: "short", month: "short", day: "numeric", timeZone: "UTC",
});
const slotText = (slot) => `${slot.label} · ${dateLabel(slot.date)} · ${slot.start}–${slot.end} ET`;
const hourLabel = (total) => `${Math.floor(total / 60)}h${total % 60 ? ` ${total % 60}m` : ""}`;

export function recommendationRows(demo, preference) {
  if (!preference) return `<p class="hint">Choose the days and hours you can volunteer to see available shifts.</p>`;
  const slots = slotFacts(demo);
  const active = demo.requests.filter((row) => row.owner === demo.accountEmail && row.status !== "rejected").map((row) => row.shiftId);
  const result = recommendations(slots, preference, active);
  const choices = slots.filter((slot) => !active.includes(slot.id) && preference.availability.some((window) =>
    window.date === slot.date && window.start <= slot.start && slot.end <= window.end));
  return `<p class="hint">${result.length ? "Selected shifts fit your availability and hour goal. Adjust the selection before submitting." : "No open shifts match all preferences. Try changing your hours or activities."}</p>
    ${choices.map((slot) => `<label class="planning-choice"><input type="checkbox" name="shift" value="${slot.id}" ${result.includes(slot.id) ? "checked" : ""}>
      <span><strong>${slot.label}</strong><small>${dateLabel(slot.date)} · ${slot.start}–${slot.end} ET · ${slot.open} open${result.includes(slot.id) ? " · Recommended" : ""}</small></span>
    </label>`).join("")}`;
}

export function selectionSummary(form, demo) {
  const ids = new FormData(form).getAll("shift").map(Number);
  const selected = slotFacts(demo).filter((slot) => ids.includes(slot.id));
  const hours = selected.reduce((total, slot) => total + minutes(slot.end) - minutes(slot.start), 0);
  const conflict = selected.some((slot, index) => selected.slice(index + 1).some((other) => overlaps(slot, other)));
  form.querySelector(".recommendation-summary").textContent = `${selected.length} selected · ${hourLabel(hours)}${conflict ? " · Selected shifts overlap" : ""}`;
  form.querySelector("button[type=submit]").disabled = !selected.length || conflict;
}

export function volunteerPlanner(demo, escapeHTML) {
  const slots = slotFacts(demo);
  const dates = [...new Set(slots.map((slot) => slot.date))].sort();
  const saved = demo.preferences?.[demo.accountEmail];
  return `<div class="volunteer-plan-grid"><section class="panel"><h2>Availability</h2>
    <form id="preferences-form" class="account-form">
      <fieldset><legend>Available days and times · Eastern</legend>${dates.map((date) => {
        const [window, extra] = saved?.availability.filter((item) => item.date === date) ?? [];
        return `<div class="availability-row">
          <label class="day-choice"><input type="checkbox" name="day" value="${date}" ${window ? "checked" : ""}> ${dateLabel(date)}</label>
          <label>Start <input type="time" name="start-${date}" required value="${window?.start ?? "08:00"}"></label>
          <label>End <input type="time" name="end-${date}" required value="${window?.end ?? "16:00"}"></label>
        </div>
        <details class="extra-range" ${extra ? "open" : ""}><summary>Additional hours on ${dateLabel(date)}</summary>
          <div class="availability-row">
            <label class="day-choice"><input type="checkbox" name="extra-day" value="${date}" ${extra ? "checked" : ""}> Use range</label>
            <label>Start <input type="time" name="extra-start-${date}" value="${extra?.start ?? "16:00"}"></label>
            <label>End <input type="time" name="extra-end-${date}" value="${extra?.end ?? "18:00"}"></label>
          </div>
        </details>`;
      }).join("")}</fieldset>
      <fieldset><legend>Preferred activities</legend><div class="choice-list">${slots.map((slot) => `<label class="planning-choice"><input type="checkbox" name="activity" value="${slot.id}" ${saved?.activities.includes(slot.id) ? "checked" : ""}> ${slot.label}</label>`).join("")}</div></fieldset>
      <label>Weekly hour goal <input type="number" name="goal" min="1" max="40" required value="${saved?.goal ?? 4}"></label>
      <button type="submit">Save availability</button>
    </form></section><section class="panel recommendation-panel"><h2>Recommended schedule</h2>
      <form id="batch-form" class="account-form">
        <h3 tabindex="-1">Choose shifts to request</h3>
        <p class="recommendation-summary" aria-live="polite"></p>
        <div data-recommendation-rows>${recommendationRows(demo, saved)}</div>
        <label for="batch-name">Name for these requests</label><input id="batch-name" name="label" maxlength="40" required value="${escapeHTML(demo.accounts.find((account) => account.email === demo.accountEmail)?.name ?? "")}">
        <button type="submit">Submit selected requests</button>
      </form>
    </section></div>`;
}

export function staffingUI(slots, plans) {
  return `<details id="settings" class="panel workspace-settings staffing-settings"><summary>Staffing settings</summary>
    ${slots.map((slot) => {
      const plan = plans[slot.id];
      return `<form class="staffing-form" data-plan="settings"><h3>${slotText(slot)}</h3>
        <p>${slot.shortage} below coverage${plan.surplus ? ` · ${plan.surplus} above target` : ""} · ${plan.overflow} pending beyond available places${plan.overlaps.length ? ` · ${plan.overlaps.length} volunteer conflicts` : ""}</p>
        ${plan.split ? `<p>Two volunteers have partial availability. Consider separate ${slot.start}–${plan.split} and ${plan.split}–${slot.end} slots to cover this gap.</p>` : ""}
        <input type="hidden" name="shift" value="${slot.id}">
        <div class="planning-fields">
          <label>Required coverage <input name="coverage" type="number" min="0" max="100" value="${slot.coverage}" required></label>
          <label>Maximum capacity <input name="capacity" type="number" min="0" max="100" value="${slot.capacity}" required></label>
          <label>Queue preference <select name="priority"><option value="oldest">Oldest request</option><option value="newest" ${slot.priority === "newest" ? "selected" : ""}>Newest request</option></select></label>
          <button class="small" type="submit">Save staffing</button>
        </div>
      </form>`;
    }).join("")}</details>`;
}

function alternateSlots(demo, item, openOnly = false) {
  const preference = demo.preferences?.[item.owner];
  return slotFacts(demo).filter((slot) => slot.id !== item.shiftId && (!openOnly || slot.open > 0)).map((slot) => ({
    ...slot, fits: Boolean(preference?.availability.some((window) =>
      window.date === slot.date && window.start <= slot.start && slot.end <= window.end)),
  })).sort((a, b) => Number(b.fits) - Number(a.fits) || b.shortage - a.shortage);
}

export function proposalForm(demo, item) {
  const slots = alternateSlots(demo, item, true);
  if (!slots.length || item.owner === "fixture") return "";
  return `<form class="planner-action" data-plan="propose">
    <input type="hidden" name="id" value="${item.id}">
    <label>Alternative shift <select name="shift">${slots.map((slot) => `<option value="${slot.id}" ${slot.id === item.proposal ? "selected" : ""}>${slotText(slot)}${slot.fits ? " · Fits availability" : ""}</option>`).join("")}</select></label>
    <button type="submit" class="secondary small">${item.proposal ? "Edit Proposal" : "Send Proposal"}</button>
  </form>`;
}

export function requestControls(demo, item) {
  if (item.withdrawn || !["pending", "approved"].includes(item.status)) return "";
  const slots = alternateSlots(demo, item);
  const proposal = slotFacts(demo).find((slot) => slot.id === item.proposal);
  const button = (action, label) => `<button type="button" class="secondary small" data-action="request-change" data-target="${action}" data-id="${item.id}" data-shift="${item.proposal ?? ""}">${label}</button>`;
  return `${item.status === "pending" && proposal ? `<dl class="proposal-compare"><div><dt>Original shift</dt><dd>${slotText(slotFacts(demo).find((slot) => slot.id === item.shiftId))}</dd></div><div><dt>Proposed shift</dt><dd>${slotText(proposal)}</dd></div></dl>${button("accept", "Accept")}${button("decline-proposal", "Decline")}` : ""}
    ${button("withdraw", "Withdraw")}
    ${item.status === "pending" && slots.length ? `<form class="planner-action" data-plan="edit">
    <input type="hidden" name="id" value="${item.id}">
    <label>Change shift <select name="shift">${slots.map((slot) => `<option value="${slot.id}">${slotText(slot)}</option>`).join("")}</select></label>
    <button class="secondary small" type="submit">Edit</button></form>` : ""}`;
}

export function getStaffing(demo) {
  const slots = slotFacts(demo);
  const plans = {};
  const recommended = [];
  const priority = [...slots].sort((a, b) => b.shortage - a.shortage || a.date.localeCompare(b.date) || a.start.localeCompare(b.start));
  for (const slot of priority) {
    const plan = staffingPlan(slot, demo.requests, slots, demo.preferences, recommended);
    plans[slot.id] = plan;
    recommended.push(...plan.shortlist);
  }
  return [slots, plans];
}

export function readPreferences(form) {
  const availability = ["", "extra-"].flatMap((prefix) => form.getAll(prefix + "day").map((date) => ({ date, start: form.get(prefix + "start-" + date), end: form.get(prefix + "end-" + date) })));
  if (!availability.length || availability.some(({ start, end }) => !start || !end || minutes(start) >= minutes(end))) {
    throw new Error("Select an available day and enter a start time before its end time.");
  }
  const goal = Number(form.get("goal"));
  if (!Number.isInteger(goal) || goal < 1 || goal > 40) throw new Error("Enter a weekly goal between 1 and 40 hours.");
  return { availability, activities: form.getAll("activity").map(Number), goal };
}

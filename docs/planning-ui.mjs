import { clock, minutes, recommendations, slotFacts, staffingPlan } from "./planning.mjs";

const slotText = (slot) => `${slot.label} · ${slot.date} · ${slot.start}–${slot.end} Eastern`;

export function volunteerPlanner(demo, escapeHTML) {
  const slots = slotFacts(demo);
  const dates = [...new Set(slots.map((slot) => slot.date))].sort();
  const saved = demo.preferences?.[demo.accountEmail];
  const result = saved ? recommendations(slots, saved, demo.requests
    .filter((row) => row.owner === demo.accountEmail && row.status !== "rejected").map((row) => row.shiftId)) : [];
  return `<section class="panel planning-panel"><h2>Plan my week</h2>
    <form id="preferences-form" class="account-form">
      <fieldset><legend>Available days and times</legend>${dates.map((date) => {
        const window = saved?.availability.find((item) => item.date === date);
        return `<div class="planning-fields">
          <label><input type="checkbox" name="day" value="${date}" ${window ? "checked" : ""}> ${date}</label>
          <label>Start <input type="time" name="start-${date}" required value="${window?.start ?? "08:00"}"></label>
          <label>End <input type="time" name="end-${date}" required value="${window?.end ?? "16:00"}"></label>
        </div>`;
      }).join("")}</fieldset>
      <fieldset><legend>Preferred activities</legend>${slots.map((slot) => `<label class="planning-choice"><input type="checkbox" name="activity" value="${slot.id}" ${saved?.activities.includes(slot.id) ? "checked" : ""}> ${slot.label}</label>`).join("")}</fieldset>
      <label>Weekly hour goal <input type="number" name="goal" min="1" max="40" required value="${saved?.goal ?? 4}"></label>
      <button type="submit">Find matching shifts</button>
    </form>
    ${saved ? `<form id="batch-form" class="account-form">
      <h3 tabindex="-1">Choose shifts to request</h3>
      <p>${result.length ? "Suggested shifts fit your hours, availability, and preferences. Edit the selection before submitting." : "No open shifts fit your current preferences. Update them or choose an individual shift below."}</p>
      ${slots.filter((slot) => saved.availability.some((window) => window.date === slot.date && window.start <= slot.start && slot.end <= window.end)
        && !demo.requests.some((row) => row.owner === demo.accountEmail && row.shiftId === slot.id && row.status !== "rejected"))
        .map((slot) => `<label class="planning-choice"><input type="checkbox" name="shift" value="${slot.id}" ${result.includes(slot.id) ? "checked" : ""}> ${slotText(slot)} · ${slot.open} open${result.includes(slot.id) ? " · Recommended" : ""}</label>`).join("")}
      <label for="batch-name">Name for these requests</label><input id="batch-name" name="label" maxlength="40" required value="${escapeHTML(demo.accounts.find((account) => account.email === demo.accountEmail)?.name ?? "")}">
      <button type="submit">Submit selected requests</button>
    </form>` : ""}</section>`;
}

export function staffingUI(slots, plans) {
  return `<section class="panel planning-panel"><h2>Staffing plan</h2>
    ${slots.map((slot) => {
      const plan = plans[slot.id];
      return `<form class="staffing-form" data-plan="settings"><h3>${slotText(slot)}</h3>
        <p>${slot.shortage} below coverage · ${plan.overflow} pending beyond available places${plan.overlaps.length ? ` · ${plan.overlaps.length} volunteer conflicts` : ""}</p>
        ${plan.split ? `<p>Two volunteers have partial availability. Consider separate ${slot.start}–${plan.split} and ${plan.split}–${slot.end} slots to cover this gap.</p>` : ""}
        <input type="hidden" name="shift" value="${slot.id}">
        <div class="planning-fields">
          <label>Required coverage <input name="coverage" type="number" min="0" max="100" value="${slot.coverage}" required></label>
          <label>Maximum capacity <input name="capacity" type="number" min="0" max="100" value="${slot.capacity}" required></label>
          <label>Queue preference <select name="priority"><option value="oldest">Oldest request</option><option value="newest" ${slot.priority === "newest" ? "selected" : ""}>Newest request</option></select></label>
          <button class="small" type="submit">Save staffing</button>
        </div>
      </form>`;
    }).join("")}</section>`;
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
  return `${item.status === "pending" && proposal ? `<p>Proposed change: ${slotText(proposal)}</p>${button("accept", "Accept")}${button("decline-proposal", "Decline")}` : ""}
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
  const availability = form.getAll("day").map((date) => ({ date, start: form.get("start-" + date), end: form.get("end-" + date) }));
  if (!availability.length || availability.some(({ start, end }) => !start || !end || minutes(start) >= minutes(end))) {
    throw new Error("Select an available day and enter a start time before its end time.");
  }
  return { availability, activities: form.getAll("activity").map(Number), goal: Number(form.get("goal")) };
}

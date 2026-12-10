import { openPlaces, SHIFTS, shiftDate } from "./demo.mjs";

export const minutes = (time) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5));
export const clock = (value) => String(Math.floor(value / 60)).padStart(2, "0") + ":" + String(value % 60).padStart(2, "0");
export const overlaps = (a, b) => a.date === b.date && a.start < b.end && b.start < a.end;

export function slotFacts(demo) {
  return SHIFTS.map((slot) => {
    const open = openPlaces(demo, slot.id);
    const settings = demo.staffing?.[slot.id] ?? { coverage: slot.capacity, capacity: slot.capacity, priority: "oldest" };
    return {
      ...slot, ...settings, date: shiftDate(demo, slot.id), open,
      shortage: Math.max(0, settings.coverage - (settings.capacity - open)),
    };
  });
}

function weekKey(date) {
  const day = new Date(date + "T00:00:00Z");
  day.setUTCDate(day.getUTCDate() - ((day.getUTCDay() + 6) % 7));
  return day.toISOString().slice(0, 10);
}

export function recommendations(slots, preference, active) {
  const current = slots.filter((slot) => active.includes(slot.id));
  const candidates = slots.filter((slot) => slot.open > 0 && !active.includes(slot.id)
    && (!preference.activities.length || preference.activities.includes(slot.id))
    && preference.availability.some(({ date, start, end }) => date === slot.date && start <= slot.start && slot.end <= end)
    && !current.some((other) => overlaps(slot, other)));
  let plans = [[]];
  for (const slot of candidates) {
    plans = plans.concat(plans.filter((plan) => plan.every((other) => !overlaps(slot, other))).map((plan) => [...plan, slot]));
  }
  const goal = (preference.goal ?? 40) * 60;
  function score(plan) {
    const weekly = new Map();
    for (const slot of [...current, ...plan]) {
      const week = weekKey(slot.date);
      weekly.set(week, (weekly.get(week) ?? 0) + minutes(slot.end) - minutes(slot.start));
    }
    if (plan.some((slot) => weekly.get(weekKey(slot.date)) > goal)) return [-1, -1, -1];
    return [[...weekly.values()].reduce((total, value) => total + Math.min(goal, value), 0),
      plan.filter((slot) => slot.shortage > 0).length, plan.reduce((total, slot) => total + slot.open, 0)];
  }
  return plans.reduce((best, plan) => {
    const currentScore = score(plan);
    const bestScore = score(best);
    const difference = currentScore.findIndex((value, index) => value !== bestScore[index]);
    return difference >= 0 && currentScore[difference] > bestScore[difference] ? plan : best;
  }, []).map((slot) => slot.id);
}

export function staffingPlan(slot, requests, slots, preferences = {}, alreadyRecommended = []) {
  const pending = requests.filter((row) => row.shiftId === slot.id && row.status === "pending");
  const active = requests.filter((row) => row.status !== "rejected");
  const overlapWith = (row, other) => row.id !== other.id
    && (row.owner === "fixture" ? row.label === other.label : row.owner === other.owner)
    && overlaps(slot, slots.find((candidate) => candidate.id === other.shiftId));
  const conflicts = pending.filter((row) => active.some((other) => overlapWith(row, other)));
  const blocked = active.filter((row) => row.status === "approved" || alreadyRecommended.includes(row.id));
  const available = pending.filter((row) => !row.proposal && !blocked.some((other) => overlapWith(row, other)));
  if (slot.priority === "newest") available.reverse();
  const shortlist = available.slice(0, Math.min(slot.shortage, slot.open)).map((row) => row.id);
  return { shortlist, overlaps: conflicts.map((row) => row.id), surplus: Math.max(0, slot.capacity - slot.open - slot.coverage), overflow: Math.max(0, pending.length - slot.open),
    split: slot.shortage > shortlist.length ? splitPoint(slot, preferences) : null };
}

export function splitPoint(slot, preferences) {
  const start = minutes(slot.start);
  const end = minutes(slot.end);
  const windows = Object.entries(preferences).flatMap(([owner, preference]) =>
    preference.availability.filter((window) => window.date === slot.date)
      .map((window) => ({ owner, left: minutes(window.start), right: minutes(window.end) })));
  const boundaries = [...new Set(windows.flatMap(({ left, right }) => [left, right]))].sort((a, b) => a - b);
  for (const cut of boundaries) {
    if (cut < start + 60 || cut > end - 60) continue;
    const early = windows.filter(({ left, right }) => left <= start && cut <= right && right < end);
    const late = windows.filter(({ left, right }) => start < left && left <= cut && end <= right);
    if (early.some((first) => late.some((second) => first.owner !== second.owner))) return clock(cut);
  }
  return null;
}

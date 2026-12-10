import { ownRequests } from "./accounts.mjs";
import { SHIFTS, shiftDate } from "./demo.mjs";

const day = 24 * 60 * 60 * 1000;
const eastern = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York", hourCycle: "h23",
  year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit",
});

function easternWallTime(instant) {
  const parts = Object.fromEntries(eastern.formatToParts(instant).map(({ type, value }) => [type, value]));
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`;
}

export function easternInstant(date, time) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !/^\d{2}:\d{2}$/.test(time)) return null;
  const wallTime = date + "T" + time;
  const asUTC = new Date(wallTime + "Z");
  if (!Number.isFinite(asUTC.getTime()) || !asUTC.toISOString().startsWith(wallTime + ":")) return null;

  const reference = asUTC.getTime();
  // Try the offsets on both sides of an Eastern clock change and round-trip each candidate.
  const offsets = new Set([reference - day, reference, reference + day]
    .map((sample) => Date.parse(easternWallTime(sample) + "Z") - sample));
  const matches = [...offsets].map((offset) => reference - offset)
    .filter((instant) => easternWallTime(instant) === wallTime);
  return matches.length === 1 ? matches[0] : null;
}

export function confirmedShift(demo, request) {
  if (request?.status !== "approved" || request.withdrawn) return null;
  const shift = SHIFTS.find(({ id }) => id === request.shiftId);
  if (!shift) return null;
  const date = shiftDate(demo, shift.id);
  const start = easternInstant(date, shift.start);
  const end = easternInstant(date, shift.end);
  if (start === null || end === null || end <= start) return null;
  return { id: request.id, shift, date, start, end };
}

export function scheduleSummary(demo, email, now) {
  const active = ownRequests(demo, email).filter((item) => !item.withdrawn);
  const confirmed = active.filter((item) => item.status === "approved");
  const scheduled = confirmed.map((item) => confirmedShift(demo, item)).filter(Boolean);
  const upcoming = scheduled.filter(({ start }) => start >= now)
    .sort((a, b) => a.start - b.start || a.id - b.id);
  return {
    confirmed: confirmed.length,
    pending: active.filter((item) => item.status === "pending").length,
    minutes: scheduled.reduce((total, { start, end }) => total + (end - start) / 60000, 0),
    unavailable: confirmed.length - scheduled.length,
    upcoming,
  };
}

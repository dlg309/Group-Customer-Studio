import { VOLUNTEER } from "./accounts.mjs";

export const SHIFTS = [
  { id: 1, label: "Pantry packing", capacity: 2, dayOffset: 2, start: "09:00", end: "11:00", location: "Harbor pantry", requirements: "Food-safe handling" },
  { id: 2, label: "Garden crew", capacity: 2, dayOffset: 2, start: "10:30", end: "12:30", location: "East pier garden", requirements: "Outdoor work" },
  { id: 3, label: "Supply sorting", capacity: 2, dayOffset: 4, start: "13:00", end: "15:00", location: "Pier 4 warehouse", requirements: "Lift up to 25 lb" },
];
export const LABELS = { pending: "Pending review", approved: "Confirmed", rejected: "Declined" };

export function freshDemo(now) {
  const seeded = [["Finch", 1], ["Puffin", 1], ["Tern", 1], ["Heron", 2]];
  return {
    version: 3,
    accounts: [],
    createdAt: now,
    nextId: 5,
    role: null,
    requests: seeded.map(([label, shiftId], index) => ({
      id: index + 1,
      label,
      shiftId,
      status: "pending",
      owner: "fixture",
      history: [{ from: null, to: "pending", at: now }],
    })),
  };
}

export function resumeDemo(saved, now) {
  if (![2, 3].includes(saved?.version) || !Array.isArray(saved.requests) || !Number.isFinite(saved.createdAt)) {
    return freshDemo(now);
  }
  if (saved.version === 3 && Array.isArray(saved.accounts)) return saved;
  if (saved.version !== 2) return freshDemo(now);
  return {
    ...freshDemo(saved.createdAt),
    nextId: saved.nextId,
    requests: saved.requests.map((item) => ({
      ...item, owner: item.owner === "customer" ? VOLUNTEER : item.owner,
    })),
  };
}

export function openPlaces(demo, shiftId) {
  const shift = SHIFTS.find((item) => item.id === shiftId);
  if (!shift) throw new Error("Choose a shift from the list.");
  return (demo.staffing?.[shiftId]?.capacity ?? shift.capacity) - demo.requests.filter((item) => item.shiftId === shiftId && item.status === "approved").length;
}

export function shiftDate(demo, shiftId) {
  const shift = SHIFTS.find((item) => item.id === shiftId);
  if (!shift) throw new Error("Choose a shift from the list.");
  const date = new Date(demo.createdAt);
  date.setUTCDate(date.getUTCDate() + shift.dayOffset);
  return date.toISOString().slice(0, 10);
}

export function scheduleConflict(demo, label, shiftId) {
  const candidate = SHIFTS.find((item) => item.id === Number(shiftId));
  if (!candidate) return null;
  const candidateDate = shiftDate(demo, candidate.id);
  const [candidateStart, candidateEnd] = [candidate.start, candidate.end].map((time) => Number(time.replace(":", "")));
  const other = demo.requests.find((request) => {
    if (request.label.trim().toLocaleLowerCase() !== label.trim().toLocaleLowerCase() || request.status === "rejected" || request.shiftId === candidate.id) return false;
    const shift = SHIFTS.find((item) => item.id === request.shiftId);
    if (shiftDate(demo, shift.id) !== candidateDate) return false;
    const [start, end] = [shift.start, shift.end].map((time) => Number(time.replace(":", "")));
    return candidateStart < end && start < candidateEnd;
  });
  return other ? SHIFTS.find((item) => item.id === other.shiftId) : null;
}

export function queueMetrics(demo) {
  const decided = demo.requests.filter((item) => item.status === "approved" || item.status === "rejected");
  const turnarounds = decided.map((item) => item.history.at(-1).at - item.history[0].at);
  const shiftsNeedingHelp = SHIFTS.filter((shift) => {
    const pending = demo.requests.filter((item) => item.shiftId === shift.id && item.status === "pending").length;
    return pending > openPlaces(demo, shift.id);
  }).length;
  const totalCapacity = SHIFTS.reduce((total, shift) => total + (demo.staffing?.[shift.id]?.capacity ?? shift.capacity), 0);
  return {
    open: SHIFTS.reduce((total, shift) => total + openPlaces(demo, shift.id), 0),
    pending: demo.requests.filter((item) => item.status === "pending").length,
    fillRate: Math.round((SHIFTS.reduce((total, shift) => total + (demo.staffing?.[shift.id]?.capacity ?? shift.capacity) - openPlaces(demo, shift.id), 0) / (totalCapacity || 1)) * 100),
    needsHelp: shiftsNeedingHelp,
    approvalRate: decided.length ? Math.round(decided.filter((item) => item.status === "approved").length / decided.length * 100) : null,
    avgTurnaround: turnarounds.length ? Math.round(turnarounds.reduce((sum, value) => sum + value, 0) / turnarounds.length / 60000) : null,
  };
}

export function submitRequest(demo, labelInput, shiftInput, now, dateInput = null) {
  if (demo.role !== "customer") throw new Error("Switch to the customer view to request a shift.");
  const label = labelInput.trim();
  if (label.length < 1 || label.length > 40) throw new Error("Use a fictional volunteer label of 1 to 40 characters.");
  const shiftId = Number(shiftInput);
  if (!SHIFTS.some((shift) => shift.id === shiftId)) throw new Error("Choose a shift from the list.");
  if (dateInput !== null && dateInput !== shiftDate(demo, shiftId)) {
    throw new Error("Choose a time slot on the selected date.");
  }
  if (demo.requests.some((item) => item.shiftId === shiftId && item.status !== "rejected" && ((demo.accountEmail && item.owner === demo.accountEmail) || item.label.trim().toLocaleLowerCase() === label.toLocaleLowerCase()))) {
    throw new Error("This volunteer already has an active request for this shift.");
  }
  const id = demo.nextId;
  return {
    ...demo,
    nextId: id + 1,
    requests: [...demo.requests, { id, label, shiftId, status: "pending", owner: demo.accountEmail || VOLUNTEER, history: [{ from: null, to: "pending", at: now }] }],
  };
}

export function decide(demo, id, target, now) {
  if (demo.role !== "admin") throw new Error("Switch to the admin view to decide a request.");
  if (target !== "approved" && target !== "rejected") throw new Error("Choose Confirm or Decline.");
  const request = demo.requests.find((item) => item.id === id);
  if (!request) throw new Error("Request not found.");
  if (request.status !== "pending") throw new Error("This decision is final.");
  if (target === "approved" && openPlaces(demo, request.shiftId) <= 0) {
    throw new Error("Shift full. This request is still pending review.");
  }
  return {
    ...demo,
    requests: demo.requests.map((item) => item.id === id ? {
      ...item,
      status: target,
      history: [...item.history, { from: "pending", to: target, at: now }],
    } : item),
  };
}

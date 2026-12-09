import { overlaps, slotFacts } from "./planning.mjs";
import { decide, openPlaces, SHIFTS, submitRequest } from "./demo.mjs";

export function submitBatch(demo, label, ids, now) {
  if (!ids.length || new Set(ids).size !== ids.length) throw new Error("Select at least one shift.");
  if (demo.requests.some((row) => row.owner === demo.accountEmail && row.status !== "rejected" && ids.includes(row.shiftId))) {
    throw new Error("One of those shifts already has an active request on this account.");
  }
  const slots = slotFacts(demo).filter((slot) => ids.includes(slot.id));
  if (slots.some((slot, index) => slots.slice(index + 1).some((other) => overlaps(slot, other)))) {
    throw new Error("Selected shifts overlap. Choose separate time slots.");
  }
  return ids.reduce((current, id) => submitRequest(current, label, id, now), demo);
}

export function staffingSettings(demo, shiftId, coverage, capacity, priority) {
  const shift = SHIFTS.find((candidate) => candidate.id === shiftId);
  if (demo.role !== "admin" || !shift || !Number.isInteger(coverage) || !Number.isInteger(capacity)
    || coverage < 0 || coverage > capacity || capacity > 100 || !["oldest", "newest"].includes(priority)) {
    throw new Error("Set coverage between zero and maximum capacity (up to 100).");
  }
  const approved = demo.requests.filter((row) => row.shiftId === shiftId && row.status === "approved").length;
  if (capacity < approved) throw new Error("Maximum capacity cannot be below confirmed staffing.");
  return { ...demo, staffing: { ...demo.staffing, [shiftId]: { coverage, capacity, priority } } };
}

export function requestChange(demo, id, action, shiftId, now) {
  const item = demo.requests.find((row) => row.id === id);
  if (!item || item.withdrawn || item.follows) throw new Error("That request is no longer active.");
  const coordinator = demo.role === "admin";
  const owner = demo.role === "customer" && item.owner === demo.accountEmail;
  const target = SHIFTS.find((shift) => shift.id === shiftId);
  let update;
  let label;
  let added;
  if (action === "propose" && coordinator && item.status === "pending" && item.owner !== "fixture") {
    if (!target || shiftId === item.shiftId || openPlaces(demo, shiftId) <= 0) throw new Error("Choose a different shift with room.");
    update = { proposal: shiftId };
    label = item.proposal ? "Edited proposal" : "Sent proposal";
  } else if (action === "decline-proposal" && owner && item.proposal && item.status === "pending") {
    update = { proposal: null };
    label = "Declined proposal";
  } else if (action === "withdraw" && owner && ["pending", "approved"].includes(item.status)) {
    update = { status: "rejected", withdrawn: true, proposal: null };
    label = "Withdrew request";
  } else if (["accept", "edit"].includes(action) && owner && item.status === "pending") {
    const replacement = action === "accept" ? item.proposal : shiftId;
    if (!replacement || replacement === item.shiftId) throw new Error("Choose a different shift.");
    if (action === "accept" && shiftId !== item.proposal) throw new Error("The proposal changed. Review the new time before accepting.");
    if (action === "accept" && openPlaces(demo, replacement) <= 0) throw new Error("The proposed shift filled. Choose another shift.");
    const next = submitBatch(demo, item.label, [replacement], now);
    added = { ...next.requests.at(-1), replaces: item.id };
    update = { status: "rejected", withdrawn: true, proposal: null, follows: added.id };
    label = action === "accept" ? "Accepted proposal" : "Edited shift";
  } else {
    throw new Error("This action is unavailable for that request.");
  }
  const history = [...item.history, { from: item.status, to: update.status ?? item.status, at: now, label, shiftId: added?.shiftId ?? shiftId ?? item.proposal }];
  const requests = demo.requests.map((row) => row.id === id ? { ...row, ...update, history } : row);
  if (added) requests.push(added);
  return { ...demo, requests, nextId: demo.nextId + Number(Boolean(added)) };
}

export function decideWithProposal(demo, id, target, now) {
  const result = decide(demo, id, target, now);
  return { ...result, requests: result.requests.map((row) => row.id === id ? { ...row, proposal: null } : row) };
}

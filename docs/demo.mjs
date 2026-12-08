export const SHIFTS = [
  { id: 1, label: "Pantry packing", capacity: 2 },
  { id: 2, label: "Garden crew", capacity: 2 },
  { id: 3, label: "Supply sorting", capacity: 2 },
];
export const SESSION_MS = 30 * 60 * 1000;
export const LABELS = { pending: "Pending review", approved: "Confirmed", rejected: "Declined" };

export function freshDemo(now) {
  const seeded = [["Finch", 1], ["Puffin", 1], ["Tern", 1], ["Heron", 2]];
  return {
    version: 1,
    lastActive: now,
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
  if (!saved || saved.version !== 1 || !Array.isArray(saved.requests) ||
      !Number.isFinite(saved.lastActive) || now < saved.lastActive ||
      now - saved.lastActive >= SESSION_MS) {
    return freshDemo(now);
  }
  return { ...saved, lastActive: now };
}

export function openPlaces(demo, shiftId) {
  const shift = SHIFTS.find((item) => item.id === shiftId);
  if (!shift) throw new Error("Choose a shift from the list.");
  return shift.capacity - demo.requests.filter((item) => item.shiftId === shiftId && item.status === "approved").length;
}

export function submitRequest(demo, labelInput, shiftInput, now) {
  if (demo.role !== "customer") throw new Error("Switch to the customer view to request a shift.");
  const label = labelInput.trim();
  if (label.length < 1 || label.length > 40) throw new Error("Use a fictional volunteer label of 1 to 40 characters.");
  const shiftId = Number(shiftInput);
  if (!SHIFTS.some((shift) => shift.id === shiftId)) throw new Error("Choose a shift from the list.");
  if (demo.requests.some((item) => item.shiftId === shiftId && item.status !== "rejected" && item.label.trim().toLocaleLowerCase() === label.toLocaleLowerCase())) {
    throw new Error("This volunteer already has an active request for this shift.");
  }
  const id = demo.nextId;
  return {
    ...demo,
    nextId: id + 1,
    requests: [...demo.requests, { id, label, shiftId, status: "pending", owner: "customer", history: [{ from: null, to: "pending", at: now }] }],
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

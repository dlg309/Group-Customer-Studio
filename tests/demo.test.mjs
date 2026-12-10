import { requestChange, staffingSettings, submitBatch } from "../docs/negotiation.mjs";
import { recommendations, slotFacts, splitPoint, staffingPlan } from "../docs/planning.mjs";
import { packDay } from "../docs/calendar.mjs";
import test from "node:test";
import assert from "node:assert/strict";
import { addVolunteer, authenticate, COORDINATOR, ownRequests, VOLUNTEER, volunteerRegistration } from "../docs/accounts.mjs";
import { decide, freshDemo, openPlaces, resumeDemo, submitRequest } from "../docs/demo.mjs";
import { matchesRequest, summarizeRequests } from "../docs/request-view.mjs";
import { easternInstant, scheduleSummary } from "../docs/schedule-summary.mjs";
import { calendarFile } from "../docs/calendar-download.mjs";

test("Eastern schedule times round-trip without accepting gaps or repeated times", () => {
  assert.equal(easternInstant("2026-01-09", "09:00"), Date.UTC(2026, 0, 9, 14));
  assert.equal(easternInstant("2026-07-09", "09:00"), Date.UTC(2026, 6, 9, 13));
  assert.equal(easternInstant("2026-03-08", "02:30"), null);
  assert.equal(easternInstant("2026-11-01", "01:30"), null);
  assert.equal(easternInstant("2026-11-01", "02:30"), Date.UTC(2026, 10, 1, 7, 30));
  assert.equal(easternInstant("2026-02-30", "09:00"), null);
  assert.equal(easternInstant("2026-12-09", "24:00"), null);
});

test("My Schedule counts only the volunteer's active shifts and preserves scheduled hours for past shifts", () => {
  const demo = freshDemo(Date.UTC(2026, 11, 9));
  const owner = VOLUNTEER;
  demo.requests.push(
    { id: 9, owner, shiftId: 3, status: "approved" },
    { id: 8, owner, shiftId: 1, status: "approved" },
    { id: 5, owner, shiftId: 1, status: "approved" },
    { id: 10, owner, shiftId: 77, status: "approved" },
    { id: 6, owner, shiftId: 2, status: "pending" },
    { id: 7, owner, shiftId: 2, status: "approved", withdrawn: true },
    { id: 12, owner, shiftId: 2, status: "rejected" },
    { id: 11, owner: "other@harbor.example", shiftId: 1, status: "approved" },
  );
  const summary = scheduleSummary(demo, owner, Date.UTC(2026, 11, 9));
  assert.deepEqual([summary.confirmed, summary.pending, summary.minutes, summary.unavailable], [4, 1, 360, 1]);
  assert.deepEqual(summary.upcoming.map(({ id }) => id), [5, 8, 9]);
  assert.equal(summary.upcoming[0].shift.location, "Harbor pantry");
  const later = scheduleSummary(demo, owner, Date.UTC(2026, 11, 12));
  assert.deepEqual(later.upcoming.map(({ id }) => id), [9]);
  assert.equal(later.minutes, 360);
  const bulk = calendarFile(later.upcoming, demo.createdAt, Date.UTC(2026, 11, 12));
  assert.equal(bulk.match(/BEGIN:VEVENT/g).length, 1);
  assert.ok(bulk.includes("DTSTART:20261213T180000Z\r\n"));
  assert.ok(bulk.includes("SUMMARY:Supply sorting\r\n"));
  assert.deepEqual(scheduleSummary(demo, "empty@harbor.example", 0), {
    confirmed: 0, pending: 0, minutes: 0, unavailable: 0, upcoming: [],
  });
});

test("calendar files keep stable UIDs and fold and escape UTF-8 event text", () => {
  const location = "Café, East; " + "é".repeat(40) + "\nRoom\\B";
  const event = {
    id: 5, shift: { label: "Pantry packing", location },
    start: easternInstant("2026-07-09", "09:00"), end: easternInstant("2026-07-09", "11:00"),
  };
  const individual = calendarFile([event], 1234, 0);
  const bulk = calendarFile([event, { ...event, id: 7 }], 1234, 1000);
  const uid = "UID:demo-1234-5@harbor-helpers.example";
  assert.ok(individual.includes(uid) && bulk.includes(uid));
  assert.equal(bulk.match(/BEGIN:VEVENT/g).length, 2);
  assert.ok(individual.includes("DTSTART:20260709T130000Z\r\nDTEND:20260709T150000Z\r\n"));
  const unfolded = individual.replaceAll("\r\n ", "");
  assert.ok(unfolded.includes("LOCATION:Café\\, East\\; " + "é".repeat(40) + "\\nRoom\\\\B"));
  assert.ok(individual.split("\r\n").every((line) => Buffer.byteLength(line) <= 75));
});

test("request summary separates withdrawals and search matches exact IDs or activities", () => {
  const requests = [
    { id: 5, status: "pending" },
    { id: 51, status: "approved" },
    { id: 52, status: "rejected" },
    { id: 53, status: "rejected", withdrawn: true },
  ];
  assert.deepEqual(summarizeRequests(requests), { all: 4, pending: 1, approved: 1, rejected: 1, withdrawn: 1 });
  for (const query of ["5", "#5", " Request #5 ", "PanTRy"]) {
    assert.equal(matchesRequest(requests[0], "Pantry packing", "pending", query), true);
  }
  assert.equal(matchesRequest(requests[1], "Garden crew", "all", "#5"), false);
  assert.equal(matchesRequest(requests[3], "Garden crew", "rejected", "garden"), false);
  assert.equal(matchesRequest(requests[3], "Garden crew", "withdrawn", "garden"), true);
});

test("a customer request stays pending, has history, and does not reserve capacity", () => {
  const demo = { ...freshDemo(1000), role: "customer" };
  const result = submitRequest(demo, "  Sparrow  ", "1", 2000);
  assert.equal(result.requests.at(-1).label, "Sparrow");
  assert.equal(result.requests.at(-1).status, "pending");
  assert.deepEqual(result.requests.at(-1).history, [{ from: null, to: "pending", at: 2000 }]);
  assert.equal(openPlaces(result, 1), 2);
  assert.equal(demo.requests.length, 4);
  assert.throws(() => submitRequest(result, "sPARROW", 1, 3000), /already has an active request/);
  assert.throws(() => submitRequest(result, "  ", 1, 3000), /1 to 40/);
  assert.throws(() => submitRequest(result, "Name", 999, 3000), /Choose a shift/);
});

test("admin decisions enforce capacity and final states without changing rejected attempts", () => {
  let demo = { ...freshDemo(1000), role: "admin" };
  demo = decide(demo, 1, "approved", 2000);
  demo = decide(demo, 2, "approved", 3000);
  assert.equal(openPlaces(demo, 1), 0);
  assert.throws(() => decide(demo, 3, "approved", 4000), /Shift full/);
  assert.equal(demo.requests[2].status, "pending");
  assert.equal(demo.requests[2].history.length, 1);
  assert.throws(() => decide(demo, 1, "rejected", 4000), /decision is final/);
  demo = decide(demo, 3, "rejected", 5000);
  assert.equal(demo.requests[2].history.length, 2);
  assert.equal(openPlaces(demo, 1), 0);
});

test("role switching preserves one demo and restricts actions", () => {
  let demo = { ...freshDemo(1000), role: "customer" };
  demo = submitRequest(demo, "Sparrow", 3, 2000);
  assert.throws(() => decide(demo, 5, "approved", 3000), /admin view/);
  demo = { ...demo, role: "admin" };
  demo = decide(demo, 5, "approved", 3000);
  assert.throws(() => submitRequest(demo, "Robin", 2, 4000), /customer view/);
  demo = { ...demo, role: "customer" };
  assert.equal(demo.requests.at(-1).status, "approved");
});

test("persistent data resumes without expiry and legacy requests migrate to the public volunteer", () => {
  const first = submitRequest({ ...freshDemo(0), role: "customer" }, "Sparrow", 1, 100);
  assert.equal(resumeDemo(JSON.parse(JSON.stringify(first)), 86400000).requests.length, 5);
  const legacy = { ...first, version: 2, requests: first.requests.map((item) => item.id === 5 ? { ...item, owner: "customer" } : item) };
  assert.equal(ownRequests(resumeDemo(legacy, 86400000), VOLUNTEER).length, 1);
  assert.equal(freshDemo(86400000).requests.length, 4);
  assert.equal(resumeDemo(null, 1000).role, null);
});

test("fictional registration, public credentials, and account-specific decisions", async () => {
  let demo = freshDemo(1000);
  await assert.rejects(volunteerRegistration("Sparrow", "sparrow@example.com", "fake1234"), /fictional email/);
  await assert.rejects(volunteerRegistration("Sparrow", "sparrow@harbor.example", "short"), /8 to 64/);
  await assert.rejects(authenticate(demo, VOLUNTEER, "incorrect"), /incorrect/);
  const publicVolunteer = await authenticate(demo, VOLUNTEER, "HarborVolunteer26!");
  const coordinator = await authenticate(demo, COORDINATOR, "HarborCoordinator26!");
  const account = await volunteerRegistration(" Sparrow ", " SPARROW@harbor.example ", "fictional123");
  demo = addVolunteer(demo, account);
  assert.throws(() => addVolunteer(demo, account), /already has/);
  assert.throws(() => addVolunteer(demo, coordinator), /already has/);
  assert.equal(account.password, undefined);
  demo = resumeDemo(JSON.parse(JSON.stringify(demo)), 2000);
  assert.equal((await authenticate(demo, account.email, "fictional123")).role, "customer");
  demo = submitRequest({ ...demo, role: account.role, accountEmail: account.email }, account.name, 2, 3000);
  demo = submitRequest({ ...demo, role: publicVolunteer.role, accountEmail: publicVolunteer.email }, "Robin", 2, 4000);
  assert.throws(() => decide(demo, 5, "approved", 5000), /admin view/);
  demo = decide({ ...demo, role: coordinator.role }, 5, "approved", 5000);
  demo = decide(demo, 6, "rejected", 6000);
  assert.equal(openPlaces(demo, 2), 1);
  assert.deepEqual(ownRequests(demo, account.email).map(({ status, history }) => [status, history.at(-1).at]), [["approved", 5000]]);
  assert.deepEqual(ownRequests(demo, VOLUNTEER).map(({ status, history }) => [status, history.at(-1).at]), [["rejected", 6000]]);
});

test("prototype lanes separate chained overlaps and reset at an adjacent slot", () => {
  const events = [
    { start: 120, end: 150 },
    { start: 90, end: 120 },
    { start: 30, end: 95 },
    { start: 0, end: 60 },
  ];
  const packed = packDay(events);
  assert.deepEqual(packed.map(({ lane, lanes }) => [lane, lanes]), [[0, 2], [1, 2], [0, 2], [0, 1]]);
  assert.equal(events[0].start, 120);
});

test("planning recommends compatible slots and negotiation preserves both request histories", () => {
  const now = Date.UTC(2026, 11, 8);
  let demo = { ...freshDemo(now), role: "customer", accountEmail: VOLUNTEER };
  const slots = slotFacts(demo);
  const availability = slots.map((slot) => ({ date: slot.date, start: "08:00", end: "16:00" }));
  assert.deepEqual(recommendations(slots, { availability, activities: [1, 3], goal: 4 }, []), [1, 3]);
  assert.equal(splitPoint(slots[0], {
    a: { availability: [{ date: slots[0].date, start: "09:00", end: "10:00" }] },
    b: { availability: [{ date: slots[0].date, start: "10:00", end: "11:00" }] },
  }), "10:00");
  assert.throws(() => submitBatch(demo, "Sparrow", [1, 99], now), /Choose a shift/);
  assert.equal(demo.requests.length, 4);
  demo = submitBatch(demo, "Sparrow", [1, 3], now);
  demo = staffingSettings({ ...demo, role: "admin" }, 1, 1, 1, "newest");
  const updated = slotFacts(demo);
  assert.deepEqual(staffingPlan(updated[0], demo.requests, updated).shortlist, [5]);
  demo = requestChange(demo, 5, "propose", 2, now + 1);
  assert.throws(() => requestChange({ ...demo, role: "customer", accountEmail: "someone@harbor.example" }, 5, "accept", 2, now + 2), /unavailable/);
  demo = { ...demo, role: "customer" };
  assert.throws(() => requestChange(demo, 5, "accept", 3, now + 2), /proposal changed/);
  demo = requestChange(demo, 5, "accept", 2, now + 2);
  assert.equal(demo.requests[4].follows, 7);
  assert.equal(demo.requests[4].history.at(-1).label, "Accepted proposal");
  assert.equal(demo.requests.at(-1).status, "pending");
  assert.equal(openPlaces(demo, 2), 2);
});

test("declining a proposal keeps the original pending; editing and withdrawing remain auditable", () => {
  let demo = { ...freshDemo(1000), role: "customer", accountEmail: VOLUNTEER };
  demo = submitBatch(demo, "Sparrow", [1], 2000);
  demo = requestChange({ ...demo, role: "admin" }, 5, "propose", 2, 3000);
  demo = requestChange({ ...demo, role: "customer" }, 5, "decline-proposal", 2, 4000);
  assert.equal(demo.requests.at(-1).status, "pending");
  assert.equal(demo.requests.at(-1).proposal, null);
  demo = requestChange(demo, 5, "edit", 3, 5000);
  assert.equal(demo.requests.at(-1).shiftId, 3);
  demo = requestChange(demo, 6, "withdraw", null, 6000);
  assert.equal(demo.requests.at(-1).history.at(-1).label, "Withdrew request");
  assert.equal(openPlaces(demo, 3), 2);
});

test("a batch refuses overlapping requests without saving either slot", () => {
  const demo = { ...freshDemo(Date.UTC(2026, 11, 9)), role: "customer", accountEmail: VOLUNTEER };
  assert.throws(() => submitBatch(demo, "Sparrow", [1, 2], Date.UTC(2026, 11, 9)), /Selected shifts overlap/);
  assert.equal(demo.requests.length, 4);
  assert.equal(ownRequests(demo, VOLUNTEER).length, 0);
});

test("a submitted slot must match the chosen date", () => {
  const now = Date.UTC(2026, 11, 8);
  const demo = { ...freshDemo(now), role: "customer" };
  assert.throws(() => submitRequest(demo, "Osprey", 1, now, "2026-12-12"), /selected date/);
  const next = submitRequest(demo, "Osprey", 3, now, "2026-12-12");
  assert.equal(next.requests.at(-1).shiftId, 3);
  assert.equal(next.requests.at(-1).history[0].to, "pending");
});

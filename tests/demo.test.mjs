import { packDay } from "../docs/calendar.mjs";
import test from "node:test";
import assert from "node:assert/strict";
import { addVolunteer, authenticate, COORDINATOR, ownRequests, VOLUNTEER, volunteerRegistration } from "../docs/accounts.mjs";
import { decide, freshDemo, openPlaces, resumeDemo, submitRequest } from "../docs/demo.mjs";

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

test("a submitted slot must match the chosen date", () => {
  const now = Date.UTC(2026, 11, 8);
  const demo = { ...freshDemo(now), role: "customer" };
  assert.throws(() => submitRequest(demo, "Osprey", 1, now, "2026-12-12"), /selected date/);
  const next = submitRequest(demo, "Osprey", 3, now, "2026-12-12");
  assert.equal(next.requests.at(-1).shiftId, 3);
  assert.equal(next.requests.at(-1).history[0].to, "pending");
});

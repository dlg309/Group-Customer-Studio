// Overlap lanes adapted from packDay in prototypes/harbor-week.html.
export function packDay(requests) {
  const positioned = [];
  let group = [];
  let laneEnds = [];
  let groupEnd = 0;
  const flush = () => {
    positioned.push(...group.map((item) => ({ ...item, lanes: laneEnds.length })));
    group = [];
    laneEnds = [];
    groupEnd = 0;
  };
  for (const request of [...requests].sort((a, b) => a.start - b.start || b.end - a.end)) {
    if (request.start >= groupEnd) flush();
    let lane = laneEnds.findIndex((end) => end <= request.start);
    if (lane < 0) lane = laneEnds.length;
    laneEnds[lane] = request.end;
    groupEnd = Math.max(groupEnd, request.end);
    group.push({ request, lane });
  }
  flush();
  return positioned;
}

const DAY = 86400000;
const dateAt = (iso) => new Date(iso + "T00:00:00Z");
const isoAt = (date, offset = 0) => new Date(+date + offset * DAY).toISOString().slice(0, 10);
const format = (iso) => dateAt(iso).toLocaleDateString(undefined, {
  weekday: "short", month: "short", day: "numeric", timeZone: "UTC",
});
const minutes = (time) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5));

function add(parent, tag, value, className) {
  const element = document.createElement(tag);
  if (value) element.textContent = value;
  if (className) element.className = className;
  parent.append(element);
  return element;
}

export function displayTime(value) {
  const total = typeof value === "number" ? value : minutes(value);
  const hours = Math.floor(total / 60);
  const remainder = total % 60;
  return (hours % 12 || 12) + ":" + String(remainder).padStart(2, "0") + (hours < 12 ? " AM" : " PM");
}

export function mountCalendar(root, requests, initialDate, view = {}) {
  if (!root || !initialDate) return;
  const events = [...requests.filter((item) => item.status !== "rejected"), ...(view.windows ?? [])].map((item) => ({
    ...item, start: minutes(item.start), end: minutes(item.end),
    time: displayTime(item.start) + "–" + displayTime(item.end),
  }));
  const initial = dateAt(initialDate);
  const monday = dateAt(isoAt(initial, -((initial.getUTCDay() + 6) % 7)));
  let week = view.week ?? 0;
  let mobileDay = view.mobileDay ?? (initial.getUTCDay() + 6) % 7;
  const start = Math.min(8, ...events.map((item) => Math.floor(item.start / 60))) * 60;
  const end = Math.max(16, ...events.map((item) => Math.ceil(item.end / 60))) * 60;

  root.replaceChildren();
  add(root, "h2", "Weekly schedule").id = "weekly-schedule-title";
  root.setAttribute("aria-labelledby", "weekly-schedule-title");
  const toolbar = add(root, "div", "", "week-toolbar");
  const previous = add(toolbar, "button", "Previous week", "secondary");
  const next = add(toolbar, "button", "Next week", "secondary");
  const range = add(root, "p", "", "week-range");
  range.setAttribute("aria-live", "polite");
  const dayLabel = add(root, "label", "Show day ", "week-day-picker");
  const picker = add(dayLabel, "select");
  const frame = add(root, "div", "", "week-scroll");
  frame.tabIndex = 0;
  frame.setAttribute("role", "region");
  frame.setAttribute("aria-label", "Scrollable weekly calendar");
  const grid = add(frame, "div", "", "week-grid");
  const empty = add(root, "p", "No active requests this week.", "hint");
  const details = add(root, "p", "", "week-details");
  details.setAttribute("aria-live", "polite");
  const inspector = view.inspect ? add(root, "dialog", "", "week-inspector") : null;
  if (inspector) inspector.setAttribute("aria-label", "Request details");
  const hint = add(root, "p", "Scroll within the calendar to see all columns.", "week-overflow-hint");
  function showInspector(request, summary) {
    if (!inspector) {
      details.textContent = summary;
      return;
    }
    inspector.replaceChildren();
    add(inspector, "h2", request.shift);
    add(inspector, "p", summary);
    if (!request.window && view.requestsLink) {
      const queue = add(inspector, "a", "Go to requests", "workspace-button secondary");
      queue.href = view.requestsLink;
      queue.addEventListener("click", () => inspector.close());
    }
    if (request.detail) add(inspector, "p", request.detail);
    const close = add(inspector, "button", "Close", "secondary");
    close.addEventListener("click", () => inspector.close());
    inspector.showModal();
  }
  function clearDetails() { details.textContent = ""; }

  function draw(scroll = 0) {
    const days = Array.from({ length: 7 }, (_, index) => isoAt(monday, week * 7 + index));
    const packed = days.map((day) => packDay(events.filter((item) => item.date === day)));
    range.textContent = format(days[0]) + " – " + format(days[6]) + " · " + days[0].slice(0, 4) + " · Eastern time";
    empty.hidden = packed.some((items) => items.length);
    picker.replaceChildren();
    days.forEach((day, index) => { add(picker, "option", format(day)).value = index; });
    picker.value = mobileDay;
    grid.replaceChildren();
    const scale = add(grid, "div", "", "week-column week-scale");
    scale.setAttribute("aria-hidden", "true");
    add(scale, "div", "Time", "week-heading");
    const hours = add(scale, "div", "", "week-hours");
    for (let time = start; time < end; time += 60) {
      add(hours, "div", displayTime(time));
    }
    const widths = packed.map((items) => Math.max(92, ...items.map(({ lanes }) => lanes * 96)));
    grid.style.setProperty("--week-columns", "4.25rem " + widths.map((width) => "minmax(" + width + "px, 1fr)").join(" "));
    grid.style.setProperty("--day-width", widths[mobileDay] + "px");
    grid.style.setProperty("--hour-count", (end - start) / 60);
    days.forEach((day, index) => {
      const column = add(grid, "section", "", "week-column" + (index === mobileDay ? "" : " week-other-day"));
      column.setAttribute("aria-label", format(day));
      add(column, "h3", format(day), "week-heading");
      const timeline = add(column, "div", "", "week-timeline");
      if (!packed[index].length) add(timeline, "p", "No active requests", "week-empty");
      for (const { request, lane, lanes } of packed[index]) {
        const button = add(timeline, "button", "", "week-event");
        button.type = "button";
        if (!request.window) button.dataset.requestId = request.id;
        button.dataset.color = lane % 4;
        if (request.window) button.dataset.window = "";
        const summary = [format(day), request.time, request.shift, request.name, request.label,
          request.window ? "" : "Request #" + request.id].filter(Boolean).join(" · ");
        button.setAttribute("aria-label", summary);
        button.style.insetBlockStart = (request.start - start) / (end - start) * 100 + "%";
        button.style.blockSize = "calc(" + (request.end - request.start) / (end - start) * 100 + "% - 2px)";
        button.style.insetInlineStart = "calc(" + lane / lanes * 100 + "% + 2px)";
        button.style.inlineSize = "calc(" + 100 / lanes + "% - 4px)";
        add(button, "strong", request.window ? request.label : request.name);
        add(button, "span", request.shift);
        add(button, "span", request.time);
        if (!request.window) add(button, "span", view.inspect && request.status === "pending" ? "Pending" : request.label);
        if (request.recommended) add(button, "span", "Recommended", "week-recommendation");
        button.addEventListener("click", () => showInspector(request, summary));
      }
    });
    frame.scrollLeft = scroll;
    hint.hidden = frame.scrollWidth <= frame.clientWidth;
  }
  previous.type = next.type = "button";
  previous.addEventListener("click", () => { week--; clearDetails(); draw(); });
  next.addEventListener("click", () => { week++; clearDetails(); draw(); });
  picker.addEventListener("change", () => { mobileDay = Number(picker.value); clearDetails(); draw(); });
  draw(view.scrollLeft);
  return () => ({ week, mobileDay, scrollLeft: frame.scrollLeft });
}

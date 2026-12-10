const preferences = document.querySelector("[data-planner-preview]");
const results = document.querySelector("[data-planner-results]");
const summary = results.querySelector("[data-selection-summary]");
const picks = [...results.querySelectorAll("input[name=shift_ids]")];

function updateTotal() {
  const selected = picks.filter((input) => input.checked);
  const minutes = selected.reduce((total, input) => total + Number(input.dataset.duration), 0);
  const conflict = selected.some((first, index) => selected.slice(index + 1).some((second) =>
    first.dataset.day === second.dataset.day && first.dataset.start < second.dataset.end && second.dataset.start < first.dataset.end));
  summary.textContent = `${selected.length} selected · ${Math.floor(minutes / 60)}h${minutes % 60 ? ` ${minutes % 60}m` : ""}${conflict ? " · Selected shifts overlap" : ""}`;
  results.querySelector("button[type=submit], button[name=action]").disabled = !selected.length || conflict;
}

let revision = 0;
let timer;
preferences.addEventListener("input", (event) => {
  if (!event.target.closest("[data-availability]") || event.target.name === "label") return;
  const any = preferences.elements["any-activity"];
  if (event.target.name === "activity") any.checked = !preferences.querySelector("[name=activity]:checked");
  if (event.target === any && any.checked) {
    for (const activity of preferences.querySelectorAll("[name=activity]")) activity.checked = false;
  }
  clearTimeout(timer);
  const current = ++revision;
  timer = setTimeout(async () => {
    const message = document.querySelector("[data-preview-message]");
    try {
      const response = await fetch(preferences.dataset.plannerPreview, { method: "POST", body: new FormData(preferences) });
      if (current !== revision) return;
      if (!response.ok) {
        for (const pick of picks) {
          pick.checked = false;
          const choice = pick.closest("[data-shift-choice]");
          choice.hidden = true;
          choice.querySelector("[data-recommendation]").hidden = true;
        }
        message.textContent = "Choose dates and valid start and end times.";
      } else {
        const { suggested, compatible } = await response.json();
        if (current !== revision) return;
        for (const pick of picks) {
          const id = Number(pick.value);
          const choice = pick.closest("[data-shift-choice]");
          choice.hidden = !compatible.includes(id);
          pick.checked = suggested.includes(id);
          choice.querySelector("[data-recommendation]").hidden = !pick.checked;
        }
        message.textContent = suggested.length ? "Check the shifts you’d like to request." : "No open shifts match all preferences.";
      }
      updateTotal();
    } catch {
      if (current === revision) message.textContent = "We couldn’t refresh the shifts. Try changing a time again.";
    }
  }, 180);
});
results.addEventListener("input", updateTotal);
updateTotal();

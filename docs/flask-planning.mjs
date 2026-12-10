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
preferences.addEventListener("input", () => {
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
          pick.closest("[data-shift-choice]").querySelector("[data-recommendation]").hidden = true;
        }
        message.textContent = "Choose a day, valid hours, and a weekly goal to see matches.";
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
        message.textContent = suggested.length ? "Adjust the suggested selection before submitting." : "No open shifts match all preferences.";
      }
      updateTotal();
    } catch {
      if (current === revision) message.textContent = "Live preview is unavailable. Use Find matching shifts to refresh.";
    }
  }, 180);
});
results.addEventListener("formdata", (event) => {
  const availability = new FormData(preferences);
  if (!availability.has("day") && !availability.has("extra-day")) return;
  for (const [name, value] of availability) if (name !== "csrf") event.formData.append(name, value);
});
results.addEventListener("input", updateTotal);
updateTotal();

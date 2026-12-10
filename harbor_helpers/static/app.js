document.querySelectorAll("[data-dismiss]").forEach((button) => {
  button.addEventListener("click", () => {
    const notice = button.closest("[data-notice]");
    document.querySelector("h1")?.setAttribute("tabindex", "-1");
    document.querySelector("h1")?.focus();
    notice.remove();
  });
});

document.querySelector("[data-print-receipt]")?.addEventListener("click", () => {
  window.print();
});

const intake = document.querySelector("[data-intake]");
if (intake) {
  const name = intake.querySelector('[name="volunteer_label"]');
  const submit = intake.querySelector("[data-submit]");
  const validate = () => {
    submit.disabled =
      !name.value.trim() || !intake.querySelector('[name="shift_id"]:checked');
  };
  intake.addEventListener("input", validate);
  intake.addEventListener("change", validate);
  window.addEventListener("pageshow", validate);
  intake.addEventListener("submit", (event) => {
    validate();
    if (submit.disabled) event.preventDefault();
    else {
      submit.disabled = true;
      submit.textContent = "Submitting…";
    }
  });
  validate();
}

function updateTimes() {
  document.querySelectorAll("time[data-relative]").forEach((time) => {
    const seconds = Math.max(
      0,
      Math.floor((Date.now() - Date.parse(time.dateTime)) / 1000),
    );
    if (!Number.isFinite(seconds)) return;
    const [count, unit] =
      seconds < 3600
        ? [Math.floor(seconds / 60), "min"]
        : seconds < 86400
          ? [Math.floor(seconds / 3600), "hour"]
          : [Math.floor(seconds / 86400), "day"];
    time.textContent =
      seconds < 60
        ? "just now"
        : `${count} ${unit}${count === 1 ? "" : "s"} ago`;
  });
}
updateTimes();
setInterval(updateTimes, 60000);

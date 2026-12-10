const encoder = new TextEncoder();

function calendarText(value) {
  return value.replaceAll("\\", "\\\\").replace(/\r\n|\r|\n/g, "\\n")
    .replace(/[;,]/g, "\\$&");
}

function utcStamp(instant) {
  return new Date(instant).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
}

function fold(line) {
  let result = "";
  let size = 0;
  for (const character of line) {
    const width = encoder.encode(character).length;
    if (size + width > 75) {
      result += "\r\n ";
      size = 1;
    }
    result += character;
    size += width;
  }
  return result;
}

export function calendarFile(events, demoCreatedAt, exportedAt) {
  const stamp = utcStamp(exportedAt);
  const lines = [
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Harbor Helpers//Volunteer shifts//EN",
    ...events.flatMap(({ id, shift, start, end }) => [
      "BEGIN:VEVENT",
      `UID:demo-${demoCreatedAt}-${id}@harbor-helpers.example`,
      `DTSTAMP:${stamp}`, `DTSTART:${utcStamp(start)}`, `DTEND:${utcStamp(end)}`,
      `SUMMARY:${calendarText(shift.label)}`,
      ...(shift.location ? [`LOCATION:${calendarText(shift.location)}`] : []),
      "END:VEVENT",
    ]),
    "END:VCALENDAR",
  ];
  return lines.map(fold).join("\r\n") + "\r\n";
}

export function downloadCalendar(content, filename) {
  const url = URL.createObjectURL(new Blob([content], { type: "text/calendar;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

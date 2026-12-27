import type { Stamp } from "./types";

const formatter = new Intl.DateTimeFormat("en-US", {
  weekday: "short",
  month: "short",
  day: "numeric",
  hour: "numeric",
  minute: "2-digit",
  timeZone: "UTC",
});

/** Show the time as it reads at that location, not in the viewer's time zone. */
export function formatStamp({ iso, zone }: Stamp): string {
  return `${formatter.format(new Date(`${iso.slice(0, 16)}Z`))} ${zone}`;
}

export function formatHours(hours: number): string {
  const minutes = Math.round(hours * 60);
  return `${Math.floor(minutes / 60)}h ${String(minutes % 60).padStart(2, "0")}m`;
}

/** The clock time `hours` after a stamp, in the same zone. */
export function addHours({ iso, zone }: Stamp, hours: number): Stamp {
  const shifted = new Date(Date.parse(`${iso.slice(0, 16)}Z`) + hours * 3_600_000);
  return { iso: shifted.toISOString(), zone };
}

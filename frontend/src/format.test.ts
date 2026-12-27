import { describe, expect, it } from "vitest";
import { errorMessage } from "./api";
import { addHours, formatHours, formatStamp } from "./format";

const chicago = { iso: "2027-01-02T23:30-06:00", zone: "CST" };

describe("times", () => {
  it("shows the time at the place, whatever the viewer's zone", () => {
    expect(formatStamp(chicago)).toBe("Sat, Jan 2, 11:30 PM CST");
  });

  it("rolls over midnight when the slider moves", () => {
    expect(formatStamp(addHours(chicago, 1))).toBe("Sun, Jan 3, 12:30 AM CST");
  });

  it("formats durations without reaching 60 minutes", () => {
    expect(formatHours(1.999)).toBe("2h 00m");
  });
});

describe("API errors", () => {
  it("reads both error shapes Django returns", () => {
    expect(errorMessage({ detail: "Too far ahead." })).toBe("Too far ahead.");
    expect(errorMessage({ departure: ["In the past."] })).toBe("departure: In the past.");
  });
});

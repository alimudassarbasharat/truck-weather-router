import { describe, expect, it } from "vitest";
import { labelPoint, pointAtMile, truckAt } from "./truck";
import type { Checkpoint, RouteResult } from "./types";

const departure = { iso: "2027-01-02T08:00-06:00", zone: "CST" };

const stop = (mile: number, iso: string) => ({ mile, eta: { iso, zone: "" } }) as Checkpoint;

const route = {
  distance_miles: 100,
  geometry: [
    [-90, 40],
    [-89, 40],
  ],
  // the second stop is in the next time zone east, one hour ahead
  checkpoints: [
    stop(0, "2027-01-02T08:00-06:00"),
    stop(50, "2027-01-02T10:00-05:00"),
    stop(100, "2027-01-02T11:00-05:00"),
  ],
} as RouteResult;

describe("truck position", () => {
  it("moves between checkpoints across time zones", () => {
    const truck = truckAt(route, departure, 0.5);
    expect(truck.mile).toBeCloseTo(25);
    expect(truck.stop.mile).toBe(0);
  });

  it("stays at the destination after arriving", () => {
    expect(truckAt(route, departure, 30)).toMatchObject({ mile: 100, arrived: true });
  });

  it("follows the route line", () => {
    expect(pointAtMile(route, 50)[0]).toBeCloseTo(-89.5);
    expect(pointAtMile(route, 500)).toEqual([-89, 40]);
  });

  it("pins a route letter where the route runs on its own", () => {
    const shared = {
      ...route,
      geometry: [
        [-90, 40],
        [-89.5, 40],
        [-89, 41],
      ],
    } as RouteResult;
    expect(labelPoint(shared, [route, shared])[1]).toBeGreaterThan(40);
  });
});

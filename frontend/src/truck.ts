import type { Checkpoint, RouteResult, Stamp } from "./types";

/** Hours after departure at which the truck reaches a checkpoint. */
export function hoursTo(departure: Stamp, stop: Checkpoint): number {
  return (Date.parse(stop.eta.iso) - Date.parse(departure.iso)) / 3_600_000;
}

/**
 * Where the truck is `hour` hours into the trip, interpolated between the two
 * checkpoints around that time. `stop` is the last one it has reached.
 */
export function truckAt(route: RouteResult, departure: Stamp, hour: number) {
  const stops = route.checkpoints;
  const next = stops.findIndex((stop) => hoursTo(departure, stop) > hour);
  if (next === -1) return { mile: route.distance_miles, stop: stops[stops.length - 1], arrived: true };

  const from = stops[Math.max(next - 1, 0)];
  const to = stops[next];
  const span = hoursTo(departure, to) - hoursTo(departure, from);
  const share = span > 0 ? (hour - hoursTo(departure, from)) / span : 0;
  return { mile: from.mile + (to.mile - from.mile) * share, stop: from, arrived: false };
}

// The slider asks for a position on every tick, so measure each road line once.
const measured = new WeakMap<RouteResult["geometry"], number[]>();

/** Length of the line up to each of its points. Flat-earth is enough to share out the mileage. */
function cumulative(line: RouteResult["geometry"]): number[] {
  let lengths = measured.get(line);
  if (!lengths) {
    lengths = [0];
    for (let i = 1; i < line.length; i++) {
      const [lon0, lat0] = line[i - 1];
      const [lon1, lat1] = line[i];
      lengths.push(lengths[i - 1] + Math.hypot((lon1 - lon0) * Math.cos((lat1 * Math.PI) / 180), lat1 - lat0));
    }
    measured.set(line, lengths);
  }
  return lengths;
}

/** The point `mile` miles along the route line, so the truck stays on the road. */
export function pointAtMile(route: RouteResult, mile: number): [number, number] {
  const line = route.geometry;
  const lengths = cumulative(line);
  const target =
    (Math.min(Math.max(mile, 0), route.distance_miles) / route.distance_miles) * lengths[line.length - 1];
  // Binary search for the first point at or beyond the target.
  let low = 1;
  let high = line.length - 1;
  while (low < high) {
    const middle = (low + high) >> 1;
    if (lengths[middle] < target) low = middle + 1;
    else high = middle;
  }
  const share = (target - lengths[low - 1]) / (lengths[low] - lengths[low - 1] || 1);
  const [lon0, lat0] = line[low - 1];
  const [lon1, lat1] = line[low];
  return [lon0 + (lon1 - lon0) * share, lat0 + (lat1 - lat0) * share];
}

/** The stretch of road each checkpoint speaks for: halfway to its neighbours. */
export function stretch(route: RouteResult, index: number): [number, number] {
  const stops = route.checkpoints;
  const mile = stops[index].mile;
  return [
    index === 0 ? 0 : (stops[index - 1].mile + mile) / 2,
    index === stops.length - 1 ? route.distance_miles : (mile + stops[index + 1].mile) / 2,
  ];
}

/** The route line from one mile to another, keeping every bend of the road. */
export function lineBetween(route: RouteResult, from: number, to: number): [number, number][] {
  const lengths = cumulative(route.geometry);
  const scale = lengths[lengths.length - 1] / route.distance_miles;
  return [
    pointAtMile(route, from),
    ...route.geometry.filter((_, i) => lengths[i] > from * scale && lengths[i] < to * scale),
    pointAtMile(route, to),
  ];
}

/** Where to pin a route's letter: the spot on it farthest from the other routes. */
export function labelPoint(route: RouteResult, routes: RouteResult[]): [number, number] {
  const others = routes.filter((other) => other !== route).flatMap((other) => other.geometry);
  const clearance = ([lon, lat]: [number, number]) =>
    others.reduce((nearest, [x, y]) => Math.min(nearest, Math.hypot(x - lon, y - lat)), Infinity);
  // Middle first, so routes with no clear difference are labelled mid-way.
  return [0.5, 0.4, 0.6, 0.3, 0.7]
    .map((share) => pointAtMile(route, route.distance_miles * share))
    .reduce((best, point) => (clearance(point) > clearance(best) ? point : best));
}

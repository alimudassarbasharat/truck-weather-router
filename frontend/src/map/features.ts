import type { Feature, FeatureCollection } from "geojson";
import { formatHours, formatStamp } from "../format";
import { LEVELS } from "../risk";
import { lineBetween, stretch } from "../truck";
import type { Checkpoint, HeatPoint, RouteResult } from "../types";

/** GeoJSON for each map source. No map calls here, so it stays easy to test. */

export const EMPTY: FeatureCollection = { type: "FeatureCollection", features: [] };

const collection = (features: Feature[]): FeatureCollection => ({ type: "FeatureCollection", features });

const pointAt = (lon: number, lat: number, properties: Feature["properties"] = {}): Feature => ({
  type: "Feature",
  geometry: { type: "Point", coordinates: [lon, lat] },
  properties,
});

export const heatFeatures = (points: HeatPoint[]) =>
  collection(
    points.map((point) =>
      pointAt(point.lon, point.lat, Object.fromEntries(point.risk.map((level, hour) => [`h${hour}`, level]))),
    ),
  );

export const routeFeatures = (routes: RouteResult[], selectedId: string) =>
  collection(
    routes.map((route) => ({
      type: "Feature",
      geometry: { type: "LineString", coordinates: route.geometry },
      properties: {
        id: route.id,
        selected: route.id === selectedId,
        order: route.id === selectedId ? 1 : 0,
        title: `${route.name}: ${Math.round(route.distance_miles)} mi, ${formatHours(route.total_hours)}`,
        detail: `Arrives ${formatStamp(route.arrival)}. Worst risk: ${LEVELS[route.worst_level].name}`,
      },
    })),
  );

/** Every checkpoint, with the selected route's last so that they draw on top. */
export const stopFeatures = (routes: RouteResult[], selectedId: string) =>
  collection(
    [...routes]
      .sort((x, y) => Number(x.id === selectedId) - Number(y.id === selectedId))
      .flatMap((route) =>
        route.checkpoints.map((stop) =>
          pointAt(stop.lon, stop.lat, {
            selected: route.id === selectedId,
            level: stop.level,
            title: `${route.name}, mile ${Math.round(stop.mile)}: ${LEVELS[stop.level].name}`,
            detail: `${formatStamp(stop.eta)}. ${stop.reasons.join(", ") || "No weather concerns"}`,
          }),
        ),
      ),
  );

/** The selected road cut into stretches, each coloured by the weather met there. */
export function riskFeatures(route: RouteResult | undefined) {
  return collection(
    (route?.checkpoints ?? []).map((stop, i) => ({
      type: "Feature",
      geometry: { type: "LineString", coordinates: lineBetween(route!, ...stretch(route!, i)) },
      properties: { level: stop.level },
    })),
  );
}

export const activeFeature = (stop: Checkpoint | null) =>
  stop ? collection([pointAt(stop.lon, stop.lat)]) : EMPTY;

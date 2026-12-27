import type { ExpressionSpecification, Map } from "maplibre-gl";
import { LEVELS } from "../risk";
import { EMPTY } from "./features";

export const levelColor = (property: string): ExpressionSpecification => [
  "match",
  ["get", property],
  1,
  LEVELS[1].color,
  2,
  LEVELS[2].color,
  3,
  LEVELS[3].color,
  4,
  LEVELS[4].color,
  LEVELS[0].color,
];

export const heatOpacity = (hour: number): ExpressionSpecification => [
  "case",
  ["==", ["get", `h${hour}`], 0],
  0.1,
  0.45,
];

export function addLayers(map: Map) {
  for (const id of ["heat", "routes", "risk", "stops", "active"])
    map.addSource(id, { type: "geojson", data: EMPTY });

  // Soft circles coloured by risk. A density heatmap would make crowded points
  // look dangerous; here the colour always means the forecast at that spot.
  map.addLayer({
    id: "heat",
    type: "circle",
    source: "heat",
    paint: {
      // about 25 miles on the ground at any zoom
      "circle-radius": ["interpolate", ["exponential", 2], ["zoom"], 3, 5.5, 12, 2800],
      "circle-blur": 0.8,
      "circle-color": levelColor("h0"),
      "circle-opacity": heatOpacity(0),
    },
  });
  map.addLayer({
    id: "routes",
    type: "line",
    source: "routes",
    layout: { "line-cap": "round", "line-join": "round", "line-sort-key": ["get", "order"] },
    paint: {
      "line-color": "#8a94a6",
      "line-width": 4,
    },
  });
  // The chosen road: a dark edge, then its risk colours on top.
  map.addLayer({
    id: "casing",
    type: "line",
    source: "risk",
    layout: { "line-cap": "round", "line-join": "round" },
    paint: { "line-color": "#14213d", "line-width": 11 },
  });
  map.addLayer({
    id: "risk",
    type: "line",
    source: "risk",
    layout: { "line-cap": "round", "line-join": "round" },
    paint: { "line-color": levelColor("level"), "line-width": 6 },
  });
  map.addLayer({
    id: "stops",
    type: "circle",
    source: "stops",
    paint: {
      "circle-radius": ["case", ["get", "selected"], 4, 3],
      "circle-opacity": ["case", ["get", "selected"], 1, 0.75],
      "circle-color": levelColor("level"),
      "circle-stroke-color": "#fff",
      "circle-stroke-width": ["case", ["get", "selected"], 1.5, 0.5],
    },
  });
  // A ring around the highlighted mile.
  map.addLayer({
    id: "active",
    type: "circle",
    source: "active",
    paint: {
      "circle-radius": 13,
      "circle-color": "rgba(37, 87, 214, 0.18)",
      "circle-stroke-color": "#2557d6",
      "circle-stroke-width": 3,
    },
  });
}

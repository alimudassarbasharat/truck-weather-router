import maplibregl, { type GeoJSONSource } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import "maplibre-gl/dist/maplibre-gl.css";
import { endpoint, routeTag, truckIcon } from "../map/elements";
import { activeFeature, heatFeatures, riskFeatures, routeFeatures, stopFeatures } from "../map/features";
import { addLayers, heatOpacity, levelColor } from "../map/layers";
import { labelPoint } from "../truck";
import type { Checkpoint, Plan } from "../types";

const STYLE_URL = import.meta.env.VITE_MAP_STYLE ?? "https://tiles.openfreemap.org/styles/positron";

interface Props {
  plan: Plan | null;
  selectedId: string;
  hour: number;
  focus: Checkpoint | null;
  active: Checkpoint | null;
  truck: [number, number] | null;
  onSelect: (id: string) => void;
}

export default function RouteMap({ plan, selectedId, hour, focus, active, truck, onSelect }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [ready, setReady] = useState(false);
  const marker = useRef<maplibregl.Marker | null>(null);
  const select = useRef(onSelect);
  select.current = onSelect;

  useEffect(() => {
    const map = new maplibregl.Map({
      container: container.current!,
      style: STYLE_URL,
      center: [-96, 39],
      zoom: 3.5,
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    map.on("load", () => {
      addLayers(map);
      // One click handler, so a checkpoint sitting on a line opens only its own popup.
      map.on("click", (event) => {
        const [feature] = map.queryRenderedFeatures(event.point, { layers: ["stops", "routes"] });
        if (!feature) return;
        const { id, title, detail } = feature.properties;
        if (feature.layer.id === "routes") select.current(id);
        const content = document.createElement("div");
        const heading = document.createElement("strong");
        heading.textContent = title;
        content.append(heading, document.createElement("br"), detail);
        new maplibregl.Popup().setLngLat(event.lngLat).setDOMContent(content).addTo(map);
      });
      for (const layer of ["routes", "stops"]) {
        map.on("mouseenter", layer, () => (map.getCanvas().style.cursor = "pointer"));
        map.on("mouseleave", layer, () => (map.getCanvas().style.cursor = ""));
      }
      setReady(true);
    });
    mapRef.current = map;
    return () => {
      setReady(false);
      map.remove();
      marker.current = null;
    };
  }, []);

  const forecastHour = Math.floor(hour); // repaint the heatmap once an hour, not on every step

  // Heat data holds all 49 hours, so the slider only swaps a paint expression.
  useEffect(() => {
    if (!ready) return;
    mapRef.current!.getSource<GeoJSONSource>("heat")!.setData(heatFeatures(plan?.heatmap ?? []));
    if (!plan) return;
    const bounds = new maplibregl.LngLatBounds();
    plan.routes.forEach((route) => route.geometry.forEach((point) => bounds.extend(point)));
    // The details panel has just taken some height, so measure again before fitting.
    mapRef.current!.resize();
    // Leave room for the timeline that floats over the bottom of the map.
    // A phone has no width to spare, and its timeline sits under the map instead.
    const narrow = window.matchMedia("(max-width: 860px)").matches;
    const padding = narrow ? 24 : { top: 50, left: 50, right: 50, bottom: 150 };
    mapRef.current!.fitBounds(bounds, { padding, duration: 600 });

    const line = plan.routes[0].geometry;
    const markers = [
      new maplibregl.Marker({ element: endpoint("A") }).setLngLat(line[0]),
      new maplibregl.Marker({ element: endpoint("B") }).setLngLat(line[line.length - 1]),
    ];
    markers.forEach((marker) => marker.addTo(mapRef.current!));
    return () => markers.forEach((marker) => marker.remove());
  }, [plan, ready]);

  useEffect(() => {
    if (!ready || !focus) return;
    mapRef.current!.easeTo({ center: [focus.lon, focus.lat], zoom: 7, duration: 600 });
  }, [focus, ready]);

  useEffect(() => {
    if (!ready) return;
    mapRef.current!.setPaintProperty("heat", "circle-color", levelColor(`h${forecastHour}`));
    mapRef.current!.setPaintProperty("heat", "circle-opacity", heatOpacity(forecastHour));
  }, [forecastHour, ready]);

  useEffect(() => {
    if (!ready) return;
    const map = mapRef.current!;
    const routes = plan?.routes ?? [];
    map.getSource<GeoJSONSource>("routes")!.setData(routeFeatures(routes, selectedId));
    map.getSource<GeoJSONSource>("risk")!.setData(riskFeatures(routes.find((route) => route.id === selectedId)));
    map.getSource<GeoJSONSource>("stops")!.setData(stopFeatures(routes, selectedId));
  }, [plan, selectedId, ready]);

  useEffect(() => {
    if (!ready) return;
    mapRef.current!.getSource<GeoJSONSource>("active")!.setData(activeFeature(active));
  }, [active, ready]);

  useEffect(() => {
    if (!ready || !truck) {
      marker.current?.remove();
      marker.current = null;
      return;
    }
    if (!marker.current) {
      marker.current = new maplibregl.Marker({ element: truckIcon() }).setLngLat(truck).addTo(mapRef.current!);
    }
    marker.current.setLngLat(truck);
  }, [truck, ready]);

  // The A, B and C tags, so each line can be matched to its card.
  useEffect(() => {
    if (!ready || !plan) return;
    const tags = plan.routes.map((route, i) => {
      const element = routeTag(route, route.id === selectedId, () => select.current(route.id));
      // Stepped up and down, so routes that share a road keep readable tags.
      return new maplibregl.Marker({ element, offset: [0, (i - 1) * 24] })
        .setLngLat(labelPoint(route, plan.routes))
        .addTo(mapRef.current!);
    });
    return () => tags.forEach((tag) => tag.remove());
  }, [plan, selectedId, ready]);

  return <div ref={container} className="map" />;
}

import { formatHours } from "../format";
import { LEVELS } from "../risk";
import type { RouteResult } from "../types";

/** The HTML elements placed on the map as markers. */

function element<K extends keyof HTMLElementTagNameMap>(tag: K, className: string, text: string) {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

export const endpoint = (letter: string) => element("div", "endpoint", letter);

export function truckIcon() {
  const node = element("div", "truck-marker", "🚚");
  node.title = "Where the truck is at this hour";
  return node;
}

/** A route's name, travel time and worst risk, readable without leaving the map. */
export function routeTag(route: RouteResult, selected: boolean, onClick: () => void) {
  const node = element("button", selected ? "route-tag selected" : "route-tag", "");
  const dot = element("span", "dot", "");
  dot.style.color = LEVELS[route.worst_level].color;
  node.append(dot, element("strong", "", route.name), element("span", "", formatHours(route.total_hours)));
  node.type = "button";
  node.title = `Worst risk: ${LEVELS[route.worst_level].name}`;
  node.addEventListener("click", (event) => {
    event.stopPropagation(); // the map below must not open a popup as well
    onClick();
  });
  return node;
}

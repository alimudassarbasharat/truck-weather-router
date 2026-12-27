import type { Place, Plan, TripRequest } from "./types";

/** Django returns either {detail} or a map of field errors. */
export function errorMessage(body: unknown): string {
  const messages: string[] = [];
  const walk = (value: unknown, field: string) => {
    if (typeof value === "string") messages.push(field ? `${field}: ${value}` : value);
    else if (value && typeof value === "object") {
      for (const [key, child] of Object.entries(value)) {
        walk(child, /^\d+$/.test(key) || key === "detail" || key === "non_field_errors" ? field : key);
      }
    }
  };
  walk(body, "");
  return messages.join(" ") || "Something went wrong. Please try again.";
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) throw new Error(errorMessage(body));
  return body as T;
}

export const searchPlaces = (query: string, signal: AbortSignal) =>
  request<Place[]>(`/api/places?q=${encodeURIComponent(query)}`, { signal });

export const planTrip = (trip: TripRequest) =>
  request<Plan>("/api/plan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(trip),
  });

export interface Place {
  label: string;
  lat: number;
  lon: number;
}

export interface TripRequest {
  origin: Place;
  destination: Place;
  departure: string;
  load_lbs: number;
  sample_miles: number;
  include_breaks: boolean;
  height_ft: number;
  hazmat: boolean;
}

/** Local wall-clock time at a location, e.g. "2027-01-02T14:00-06:00" + "CST". */
export interface Stamp {
  iso: string;
  zone: string;
}

export interface Checkpoint {
  mile: number;
  lat: number;
  lon: number;
  eta: Stamp;
  level: number;
  reasons: string[];
  wind_mph: number;
  gust_mph: number;
  rain_in_hr: number;
  snow_in_hr: number;
  temperature_f: number;
}

export interface RouteResult {
  id: string;
  name: string;
  rank: number;
  distance_miles: number;
  drive_hours: number;
  total_hours: number;
  arrival: Stamp;
  geometry: [number, number][];
  checkpoints: Checkpoint[];
  miles_by_level: number[];
  average_risk: number;
  worst_level: number;
  viable: boolean;
  hazard: Hazard | null;
}

export interface Hazard {
  level: number;
  from_mile: number;
  to_mile: number;
  eta: Stamp;
  reason: string;
}

export interface DepartureOption {
  offset_hours: number;
  safer_than_now: boolean;
  departure: Stamp;
  route_name: string;
  viable: boolean;
  severe_miles: number;
  high_miles: number;
  average_risk: number;
}

export interface HeatPoint {
  lat: number;
  lon: number;
  risk: number[];
}

export interface Plan {
  departure: Stamp;
  routes: RouteResult[];
  recommended_id: string | null;
  recommendation: string;
  departure_options: DepartureOption[];
  heatmap: HeatPoint[];
  warnings: string[];
}

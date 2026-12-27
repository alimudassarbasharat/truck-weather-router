import { useState } from "react";
import type { Place, TripRequest } from "../types";
import PlaceInput from "./PlaceInput";

const EXAMPLES = [
  {
    name: "Chicago to Denver",
    origin: { label: "Chicago, Illinois", lat: 41.8781, lon: -87.6298 },
    destination: { label: "Denver, Colorado", lat: 39.7392, lon: -104.9903 },
  },
  {
    name: "Dallas to Atlanta",
    origin: { label: "Dallas, Texas", lat: 32.7767, lon: -96.797 },
    destination: { label: "Atlanta, Georgia", lat: 33.749, lon: -84.388 },
  },
];

function tomorrowMorning(): string {
  const date = new Date();
  date.setDate(date.getDate() + 1);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T08:00`;
}

interface Props {
  busy: boolean;
  collapsed: boolean;
  onSubmit: (trip: TripRequest) => void;
}

export default function TripForm({ busy, collapsed, onSubmit }: Props) {
  const [origin, setOrigin] = useState<Place | null>(null);
  const [destination, setDestination] = useState<Place | null>(null);
  const [departure, setDeparture] = useState(tomorrowMorning);
  const [load, setLoad] = useState("35000");
  const [sampleMiles, setSampleMiles] = useState(25);
  const [breaks, setBreaks] = useState(true);
  const [height, setHeight] = useState("13.5");
  const [hazmat, setHazmat] = useState(false);
  const ready = origin && destination && departure && load !== "" && height !== "";
  const [editing, setEditing] = useState(true);

  // Once there are results the form folds into one line so the routes get the room.
  if (collapsed && !editing && ready) {
    return (
      <div className="panel trip-summary">
        <div>
          <strong>
            {origin.label.split(",")[0]} → {destination.label.split(",")[0]}
          </strong>
          <span className="muted">
            {Number(load).toLocaleString("en-US")} lb · every {sampleMiles} mi
          </span>
        </div>
        <button type="button" className="chip" onClick={() => setEditing(true)}>
          Edit trip
        </button>
      </div>
    );
  }

  return (
    <form
      className="panel"
      onSubmit={(event) => {
        event.preventDefault();
        if (!ready) return;
        setEditing(false);
        onSubmit({
          origin,
          destination,
          departure,
          load_lbs: Number(load),
          sample_miles: sampleMiles,
          include_breaks: breaks,
          height_ft: Number(height),
          hazmat,
        });
      }}
    >
      <div className="places">
        <PlaceInput label="Origin" value={origin} onChange={setOrigin} />
        <PlaceInput label="Destination" value={destination} onChange={setDestination} />
        <button
          type="button"
          className="swap"
          disabled={!ready}
          title="Swap origin and destination"
          aria-label="Swap origin and destination"
          onClick={() => {
            setOrigin(destination);
            setDestination(origin);
          }}
        >
          ⇅
        </button>
      </div>
      <div className="field">
        <label htmlFor="departure">Departure (local time at origin)</label>
        <input
          id="departure"
          type="datetime-local"
          value={departure}
          onChange={(e) => setDeparture(e.target.value)}
          required
        />
      </div>
      <div className="row">
        <div className="field">
          <label htmlFor="load">Load weight (lb)</label>
          <input
            id="load"
            type="number"
            min={0}
            max={80000}
            step={500}
            value={load}
            onChange={(e) => setLoad(e.target.value)}
            required
          />
        </div>
        <div className="field">
          <label htmlFor="sample">Check weather every</label>
          <select id="sample" value={sampleMiles} onChange={(e) => setSampleMiles(Number(e.target.value))}>
            {[10, 25, 50].map((miles) => (
              <option key={miles} value={miles}>
                {miles} miles
              </option>
            ))}
          </select>
        </div>
      </div>
      <div className="row">
        <div className="field">
          <label htmlFor="height">Truck height (ft)</label>
          <input
            id="height"
            type="number"
            min={8}
            max={16}
            step={0.1}
            value={height}
            onChange={(e) => setHeight(e.target.value)}
            required
          />
        </div>
        <label className="check">
          <input type="checkbox" checked={hazmat} onChange={(e) => setHazmat(e.target.checked)} />
          Hazardous load
        </label>
      </div>
      <label className="check">
        <input type="checkbox" checked={breaks} onChange={(e) => setBreaks(e.target.checked)} />
        Include driver hours-of-service breaks in ETAs
      </label>
      <button type="submit" className="primary" disabled={!ready || busy}>
        {busy ? "Checking routes and weather…" : "Plan trip"}
      </button>
      {!origin && !destination && (
        <div className="examples">
          <span className="muted">Try</span>
          {EXAMPLES.map((example) => (
            <button
              key={example.name}
              type="button"
              className="chip"
              onClick={() => {
                setOrigin(example.origin);
                setDestination(example.destination);
              }}
            >
              {example.name}
            </button>
          ))}
        </div>
      )}
    </form>
  );
}

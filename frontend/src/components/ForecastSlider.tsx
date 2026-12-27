import { useEffect, useState } from "react";
import { FORECAST_HOURS, PLAY_STEPS_PER_HOUR, PLAY_TICK_MS } from "../constants";
import { addHours, formatStamp } from "../format";
import { LEVELS } from "../risk";
import type { Stamp } from "../types";

interface Props {
  departure: Stamp;
  hour: number;
  position: string | null;
  onChange: (hour: number) => void;
}

export default function ForecastSlider({ departure, hour, position, onChange }: Props) {
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!playing) return;
    // Counting whole steps keeps the hours exact, with no floating point drift.
    const next = (Math.round(hour * PLAY_STEPS_PER_HOUR) + 1) / PLAY_STEPS_PER_HOUR;
    const timer = setTimeout(() => onChange(next > FORECAST_HOURS ? 0 : next), PLAY_TICK_MS);
    return () => clearTimeout(timer);
  }, [playing, hour, onChange]);

  // The forecast is hourly; only the truck moves between the hours.
  const forecastHour = Math.floor(hour);

  return (
    <div className="timeline">
      <button type="button" className="play" onClick={() => setPlaying((value) => !value)}>
        {playing ? "Pause" : "Play"}
      </button>
      <div className="timeline-body">
        <div className="timeline-head">
          <span>
            Weather at <strong>{formatStamp(addHours(departure, forecastHour))}</strong>
          </span>
          <output>
            {position && <span className="position">{position} · </span>}+{forecastHour}h
          </output>
        </div>
        <input
          type="range"
          min={0}
          max={FORECAST_HOURS}
          value={forecastHour}
          aria-label="Forecast hours after departure"
          onChange={(event) => onChange(Number(event.target.value))}
        />
        <div className="legend">
          {LEVELS.map((level) => (
            <span key={level.name} style={{ color: level.color }}>
              <span className="dot" />
              <span className="legend-name">{level.name}</span>
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

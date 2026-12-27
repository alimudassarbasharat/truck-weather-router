import { useEffect, useRef } from "react";
import { formatStamp } from "../format";
import { LEVELS } from "../risk";
import type { Checkpoint, RouteResult } from "../types";

interface Props {
  route: RouteResult;
  riskyOnly: boolean;
  activeMile: number | undefined;
  onFocus: (stop: Checkpoint) => void;
}

export default function CheckpointTable({ route, riskyOnly, activeMile, onFocus }: Props) {
  const activeRow = useRef<HTMLTableRowElement>(null);

  useEffect(() => {
    // Scroll only the table, never the whole page.
    const row = activeRow.current;
    const box = row?.closest(".scroll");
    if (!row || !box) return;
    box.scrollTop = row.offsetTop - box.clientHeight / 2;
  }, [activeMile, route.id]);

  const stops = riskyOnly ? route.checkpoints.filter((stop) => stop.level > 0) : route.checkpoints;
  if (!stops.length) return <p className="empty">No weather concerns anywhere on {route.name}.</p>;

  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>Mile</th>
            <th>Truck arrives</th>
            <th>Risk</th>
            <th>Why</th>
            <th>Wind / gust (mph)</th>
            <th>Rain (in/hr)</th>
            <th>Snow (in/hr)</th>
            <th>Temp</th>
          </tr>
        </thead>
        <tbody>
          {stops.map((stop) => (
            <tr
              key={stop.mile}
              ref={stop.mile === activeMile ? activeRow : undefined}
              className={stop.mile === activeMile ? "active" : undefined}
              aria-current={stop.mile === activeMile ? "true" : undefined}
            >
              <td>
                <button type="button" className="mile" onClick={() => onFocus(stop)} title="Show on map">
                  {Math.round(stop.mile)}
                </button>
              </td>
              <td>{formatStamp(stop.eta)}</td>
              <td>
                <span style={{ color: LEVELS[stop.level].color }}>
                  <span className="dot" />
                </span>
                {LEVELS[stop.level].name}
              </td>
              <td className="muted">{stop.reasons.join(", ") || "Clear"}</td>
              <td>
                {stop.wind_mph} / {stop.gust_mph}
              </td>
              <td>{stop.rain_in_hr.toFixed(2)}</td>
              <td>{stop.snow_in_hr.toFixed(2)}</td>
              <td>{stop.temperature_f}°F</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

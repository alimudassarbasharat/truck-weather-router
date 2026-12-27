import { formatHours, formatStamp } from "../format";
import { LEVELS } from "../risk";
import type { Plan } from "../types";
import RiskRibbon from "./RiskRibbon";

interface Props {
  plan: Plan;
  selectedId: string;
  onSelect: (id: string) => void;
}

export default function RouteCards({ plan, selectedId, onSelect }: Props) {
  const fastest = Math.min(...plan.routes.map((route) => route.total_hours));

  return (
    <ol className="cards">
      {plan.routes.map((route) => {
        const slower = route.total_hours - fastest;
        return (
          <li key={route.id}>
            <button
              type="button"
              className="card"
              aria-pressed={route.id === selectedId}
              onClick={() => onSelect(route.id)}
            >
              <span className="card-head">
                <span className="route-name">
                  <span
                    className="letter"
                    style={{ background: LEVELS[route.worst_level].color }}
                    aria-hidden="true"
                  >
                    {route.name.slice(-1)}
                  </span>
                  {route.name}
                </span>
                {route.id === plan.recommended_id && <span className="badge good">Recommended</span>}
                {!route.viable && <span className="badge blocked">No travel</span>}
                <span className="worst" style={{ color: LEVELS[route.worst_level].color }}>
                  <span className="dot" />
                  Worst: {LEVELS[route.worst_level].name}
                </span>
              </span>
              <span className="figures">
                <span className="time">{formatHours(route.total_hours)}</span>
                <span>{Math.round(route.distance_miles).toLocaleString("en-US")} mi</span>
                <span className="muted">{slower < 0.05 ? "Fastest" : `+${formatHours(slower)}`}</span>
              </span>
              <RiskRibbon route={route} />
              {route.hazard && (
                <span className="hazard" style={{ borderColor: LEVELS[route.hazard.level].color }}>
                  <strong>
                    Mile {route.hazard.from_mile} to {route.hazard.to_mile}
                  </strong>{" "}
                  from {formatStamp(route.hazard.eta)}: {route.hazard.reason}
                </span>
              )}
              <span className="muted">
                Arrives {formatStamp(route.arrival)} · {formatHours(route.drive_hours)} driving
              </span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}

import { formatHours, formatStamp } from "../format";
import type { Plan, RouteResult } from "../types";

/** The figures the ranking is decided on, in its order. */
function figures(route: RouteResult) {
  return [
    ["Severe", `${Math.round(route.miles_by_level[3])} mi`],
    ["High", `${Math.round(route.miles_by_level[2])} mi`],
    ["Avg risk", route.average_risk.toFixed(2)],
    ["Time", formatHours(route.total_hours)],
  ];
}

export default function Verdict({ plan }: { plan: Plan }) {
  const best = plan.routes.find((route) => route.id === plan.recommended_id);
  const safer = plan.departure_options.find((option) => option.safer_than_now && option.viable);
  return (
    <section className={best ? "verdict" : "verdict stop"}>
      <span className="eyebrow">{best ? "Recommended" : "Warning"}</span>
      <h2>{best ? `Take ${best.name}` : "Do not travel"}</h2>
      {best && (
        <dl className="stats">
          {figures(best).map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      )}
      <p>{plan.recommendation}</p>
      {safer && (
        <p className="tip">
          <strong>Safer if you wait {safer.offset_hours} h:</strong> leave {formatStamp(safer.departure)} and take{" "}
          {safer.route_name}.
        </p>
      )}
    </section>
  );
}

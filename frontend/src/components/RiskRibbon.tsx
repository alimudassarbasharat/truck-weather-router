import { LEVELS } from "../risk";
import { stretch } from "../truck";
import type { RouteResult } from "../types";

/** The route drawn as a straight road, coloured by the weather met along it. */
export default function RiskRibbon({ route }: { route: RouteResult }) {
  const summary = route.miles_by_level
    .map((miles, level) => ({ miles, level }))
    .filter(({ miles }) => miles >= 0.5)
    .map(({ miles, level }) => `${LEVELS[level].name} ${Math.round(miles)} mi`)
    .join(", ");

  return (
    <span className="ribbon" role="img" aria-label={`Risk from start to finish: ${summary}`}>
      {route.checkpoints.map((stop, i) => {
        const [from, to] = stretch(route, i);
        return <i key={stop.mile} style={{ flexGrow: to - from, background: LEVELS[stop.level].color }} />;
      })}
    </span>
  );
}

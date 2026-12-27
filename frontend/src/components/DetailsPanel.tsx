import { memo, useState } from "react";
import type { Checkpoint, Plan, RouteResult } from "../types";
import CheckpointTable from "./CheckpointTable";
import DepartureOptions from "./DepartureOptions";

interface Props {
  plan: Plan;
  route: RouteResult;
  activeMile: number | undefined;
  onFocus: (stop: Checkpoint) => void;
}

function DetailsPanel({ plan, route, activeMile, onFocus }: Props) {
  const [tab, setTab] = useState<"stops" | "later">("stops");
  const [riskyOnly, setRiskyOnly] = useState(false);

  return (
    <section className="details">
      <div className="tabs">
        <button type="button" aria-pressed={tab === "stops"} onClick={() => setTab("stops")}>
          Checkpoints on {route.name}
        </button>
        <button type="button" aria-pressed={tab === "later"} onClick={() => setTab("later")}>
          Would leaving later be safer?
        </button>
        {tab === "stops" && (
          <label className="check">
            <input type="checkbox" checked={riskyOnly} onChange={(e) => setRiskyOnly(e.target.checked)} />
            Only risky ones
          </label>
        )}
      </div>
      {tab === "stops" ? (
        <CheckpointTable route={route} riskyOnly={riskyOnly} activeMile={activeMile} onFocus={onFocus} />
      ) : (
        <DepartureOptions options={plan.departure_options} />
      )}
    </section>
  );
}

// Playback redraws the app many times a second; the table only needs to when its props change.
export default memo(DetailsPanel);

import { lazy, Suspense, useCallback, useState } from "react";
import DetailsPanel from "./components/DetailsPanel";
import ForecastSlider from "./components/ForecastSlider";
import RouteCards from "./components/RouteCards";
import TripForm from "./components/TripForm";
import Verdict from "./components/Verdict";
import { FORECAST_HOURS } from "./constants";
import { hoursTo, pointAtMile, truckAt } from "./truck";
import type { Checkpoint } from "./types";
import { useTripPlan } from "./useTripPlan";

// The map library is most of the bundle, so the form does not wait for it.
const RouteMap = lazy(() => import("./components/RouteMap"));

export default function App() {
  const [selectedId, setSelectedId] = useState("");
  const [hour, setHour] = useState(0);
  const [focus, setFocus] = useState<Checkpoint | null>(null);
  const { plan, busy, error, submit } = useTripPlan((result) => {
    setSelectedId(result.recommended_id ?? result.routes[0].id);
    setHour(0);
    setFocus(null);
  });

  const selected = plan?.routes.find((route) => route.id === selectedId);
  const truck = plan && selected ? truckAt(selected, plan.departure, hour) : null;
  // A mile the user clicked wins; otherwise highlight the one the truck has reached.
  const active = focus ?? truck?.stop ?? null;
  // The slider moves in whole hours, so a clicked mile also places the truck exactly there.
  const truckMile = focus?.mile ?? truck?.mile;
  const arrived = !focus && truck?.arrived;

  const moveTime = (value: number) => {
    setFocus(null);
    setHour(value);
  };
  const departure = plan?.departure;
  const showStop = useCallback(
    (stop: Checkpoint) => {
      setFocus({ ...stop });
      // Bring the heatmap to the time the truck gets there, within the hours it covers.
      if (departure) setHour(Math.min(FORECAST_HOURS, Math.round(hoursTo(departure, stop))));
    },
    [departure],
  );
  const selectRoute = (id: string) => {
    setFocus(null);
    setSelectedId(id);
  };

  return (
    <div className="app">
      <header className="topbar">
        <h1>Weather-Aware Truck Routing</h1>
        <p>Routes compared by the weather your truck will actually meet</p>
      </header>
      <aside>
        <TripForm busy={busy} collapsed={plan !== null} onSubmit={submit} />
        <div aria-live="polite" className="results">
          {error && (
            <p className="error-box" role="alert">
              {error}
            </p>
          )}
          {busy && (
            <div className="skeleton" aria-label="Loading routes">
              <i />
              <i />
              <i />
            </div>
          )}
          {plan && (
            <>
              <Verdict plan={plan} />
              <RouteCards plan={plan} selectedId={selectedId} onSelect={selectRoute} />
              {plan.warnings.map((warning) => (
                <p key={warning} className="muted">
                  {warning}
                </p>
              ))}
            </>
          )}
        </div>
      </aside>
      <main>
        <div className="stage">
          <Suspense fallback={<div className="map" />}>
            <RouteMap
              plan={plan}
              selectedId={selectedId}
              hour={hour}
              focus={focus}
              active={active}
              truck={selected && truckMile !== undefined ? pointAtMile(selected, truckMile) : null}
              onSelect={selectRoute}
            />
          </Suspense>
          {plan && (
            <ForecastSlider
              departure={plan.departure}
              hour={hour}
              position={arrived ? "Truck has arrived" : `Truck at mile ${Math.round(truckMile ?? 0)}`}
              onChange={moveTime}
            />
          )}
        </div>
        {plan && selected && (
          <DetailsPanel plan={plan} route={selected} activeMile={active?.mile} onFocus={showStop} />
        )}
      </main>
    </div>
  );
}

import { useState } from "react";
import { planTrip } from "./api";
import type { Plan, TripRequest } from "./types";

/** Requests a plan and tracks the loading and error states around it. */
export function useTripPlan(onPlanned: (plan: Plan) => void) {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (trip: TripRequest) => {
    setBusy(true);
    setError("");
    setPlan(null); // never leave an old answer on screen beside new inputs
    try {
      const result = await planTrip(trip);
      setPlan(result);
      onPlanned(result);
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return { plan, busy, error, submit };
}

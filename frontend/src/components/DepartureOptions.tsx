import { formatStamp } from "../format";
import type { DepartureOption } from "../types";

export default function DepartureOptions({ options }: { options: DepartureOption[] }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>Leave</th>
            <th>Best route then</th>
            <th>Severe miles</th>
            <th>High miles</th>
            <th>Average risk (0 to 4)</th>
          </tr>
        </thead>
        <tbody>
          {options.map((option) => (
            <tr key={option.offset_hours}>
              <td>
                {formatStamp(option.departure)}
                <span className="muted">
                  {option.offset_hours ? ` (+${option.offset_hours}h)` : " (your time)"}
                </span>
              </td>
              <td>{option.viable ? option.route_name : <span className="badge blocked">Do not travel</span>}</td>
              <td>{option.severe_miles}</td>
              <td>{option.high_miles}</td>
              <td>
                <span className="meter">
                  <i style={{ width: `${(option.average_risk / 4) * 100}%` }} />
                </span>
                {option.average_risk.toFixed(2)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

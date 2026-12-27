import { useEffect, useId, useState } from "react";
import { searchPlaces } from "../api";
import type { Place } from "../types";

interface Props {
  label: string;
  value: Place | null;
  onChange: (place: Place | null) => void;
}

export default function PlaceInput({ label, value, onChange }: Props) {
  const id = useId();
  const [text, setText] = useState(value?.label ?? "");
  const [options, setOptions] = useState<Place[]>([]);
  const [active, setActive] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => setText((current) => value?.label ?? current), [value]);

  useEffect(() => {
    if (value || text.trim().length < 3) {
      setOptions([]);
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        setOptions(await searchPlaces(text.trim(), controller.signal));
        setActive(0);
        setError("");
      } catch (cause) {
        if (!controller.signal.aborted) setError((cause as Error).message);
      }
    }, 300);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [text, value]);

  const choose = (place: Place) => {
    onChange(place);
    setText(place.label);
    setOptions([]);
    setError("");
  };

  const handleKey = (event: React.KeyboardEvent) => {
    if (!options.length) return;
    if (event.key === "ArrowDown") setActive((i) => (i + 1) % options.length);
    else if (event.key === "ArrowUp") setActive((i) => (i - 1 + options.length) % options.length);
    else if (event.key === "Enter") choose(options[active]);
    else if (event.key === "Escape") setOptions([]);
    else return;
    event.preventDefault();
  };

  return (
    <div className="field place">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        value={text}
        placeholder="City or address"
        autoComplete="off"
        role="combobox"
        aria-expanded={options.length > 0}
        aria-controls={`${id}-list`}
        onKeyDown={handleKey}
        onBlur={() => setOptions([])}
        onChange={(event) => {
          setText(event.target.value);
          onChange(null);
        }}
      />
      {options.length > 0 && (
        <ul id={`${id}-list`} role="listbox">
          {options.map((place, index) => (
            <li
              key={`${place.lat},${place.lon},${index}`}
              role="option"
              aria-selected={index === active}
              // mousedown fires before the input's blur closes the list
              onMouseDown={(event) => {
                event.preventDefault();
                choose(place);
              }}
            >
              {place.label}
            </li>
          ))}
        </ul>
      )}
      {error && <small className="error">{error}</small>}
    </div>
  );
}

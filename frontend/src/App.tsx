import { useEffect, useState, type ReactNode } from "react";
import { getOptions, type SimulationInput } from "./api";
import ProvinceCropPicker from "./components/ProvinceCropPicker";
import ForecastPage from "./pages/ForecastPage";
import ImpactPage from "./pages/ImpactPage";
import SimulationPage from "./pages/SimulationPage";
import type { Options } from "./types";

// The three simulation assumptions. Defaults and ranges match backend/app/api/simulation.py.
const assumptionInputs = [
  { name: "pump_share", label: "Pump share (0 to 1)", max: 1, step: 0.05, initial: 0.2 },
  { name: "switch_share", label: "Switch share (0 to 1)", max: 1, step: 0.05, initial: 0.1 },
  { name: "irrigation_gain", label: "Irrigation gain, points (0 to 10)", max: 10, step: 0.1, initial: 3.6 },
] as const;
type AssumptionName = (typeof assumptionInputs)[number]["name"];
// undefined (an empty box) is left out of the URL, so the back end uses its default.
type Assumptions = Pick<SimulationInput, AssumptionName>;

function App() {
  const [options, setOptions] = useState<Options | null>(null);
  const [optionsError, setOptionsError] = useState<string | null>(null);
  const [yearText, setYearText] = useState("");
  // The applied year; null means the live forecast. It changes only on Show, Enter or "Live forecast".
  const [year, setYear] = useState<number | null>(null);
  const [yearError, setYearError] = useState<string | null>(null);
  // The year whose forecast came back as a hindcast. /api/map has no mode, so the map learns it from here.
  const [hindcastYear, setHindcastYear] = useState<number | null>(null);
  // An empty string means nothing is chosen yet.
  const [province, setProvince] = useState("");
  const [crop, setCrop] = useState("");
  const [irrigation, setIrrigation] = useState(false);
  const [switching, setSwitching] = useState(false);
  const [assumptions, setAssumptions] = useState<Assumptions>(() =>
    Object.fromEntries(assumptionInputs.map((input) => [input.name, input.initial])),
  );

  useEffect(() => {
    // In development, StrictMode runs effects twice. The flag stops the first call from setting state.
    let ignore = false;
    getOptions()
      .then((result) => {
        if (!ignore) setOptions(result);
      })
      .catch((error: Error) => {
        if (!ignore) setOptionsError(error.message);
      });
    return () => {
      ignore = true;
    };
  }, []);

  const applyAssumption = (name: AssumptionName, text: string) => {
    const value = text.trim() === "" ? undefined : Number(text);
    // Returning the same object when nothing changed means no new simulation run (about 1.5 seconds each).
    setAssumptions((previous) =>
      previous[name] === value ? previous : { ...previous, [name]: value },
    );
  };

  const isHindcast = year !== null && hindcastYear === year;

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b bg-white px-6 py-4">
        <h1 className="mx-auto max-w-5xl text-xl font-semibold">
          El Niño Impact on Philippine Agriculture
        </h1>
      </header>
      <main className="mx-auto max-w-5xl space-y-10 p-6">
        <section className="space-y-4 rounded-lg bg-white p-6 shadow-sm">
          {/* noValidate: the year is checked below, so the browser's own pop-up does not appear. */}
          <form
            noValidate
            onSubmit={(event) => {
              event.preventDefault();
              const typedYear = Number(yearText.trim());
              // Same range as the back end's year parameter, so a bad year sends no request at all.
              if (!Number.isInteger(typedYear) || typedYear < 1960 || typedYear > 2100) {
                setYearError("Enter a whole year from 1960 to 2100.");
                return;
              }
              setYearError(null);
              setYear(typedYear);
            }}
            className="flex flex-wrap items-end gap-4"
          >
            <label className="flex flex-col text-sm text-gray-500">
              Target year (optional)
              <input
                type="number"
                value={yearText}
                onChange={(event) => {
                  setYearText(event.target.value);
                  setYearError(null);
                }}
                className="mt-1 w-40 rounded border px-3 py-2 text-base text-gray-900"
              />
            </label>
            <button
              type="submit"
              disabled={yearText.trim() === ""}
              className="rounded bg-blue-600 px-6 py-2 text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-gray-300"
            >
              Show
            </button>
            <button
              type="button"
              onClick={() => {
                setYearText("");
                setYearError(null);
                setYear(null);
              }}
              className="rounded border px-6 py-2 hover:bg-gray-50"
            >
              Live forecast
            </button>
          </form>
          {yearError && <p className="text-sm text-red-600">{yearError}</p>}

          {optionsError && (
            <p className="text-red-600">
              Could not load provinces and crops: {optionsError}
            </p>
          )}
          {!options && !optionsError && <p>Loading provinces and crops...</p>}
          {options && (
            <ProvinceCropPicker
              options={options}
              province={province}
              crop={crop}
              onProvinceChange={setProvince}
              onCropChange={setCrop}
            />
          )}

          <div className="flex flex-wrap gap-6">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={irrigation} onChange={(event) => setIrrigation(event.target.checked)} />
              Irrigation support (pumps for rainfed palay farmers)
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={switching} onChange={(event) => setSwitching(event.target.checked)} />
              Crop switching (rainfed palay to corn)
            </label>
          </div>

          <details>
            <summary className="cursor-pointer text-sm text-gray-500">Assumptions</summary>
            <div className="mt-3 flex flex-wrap gap-4">
              {assumptionInputs.map((input) => (
                <label key={input.name} className="flex flex-col text-sm text-gray-500">
                  {input.label}
                  {/* Uncontrolled: applied on blur or Enter only, so typing "0.25" does not start four runs. */}
                  <input
                    type="number"
                    min={0}
                    max={input.max}
                    step={input.step}
                    defaultValue={input.initial}
                    onBlur={(event) => applyAssumption(input.name, event.currentTarget.value)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter") applyAssumption(input.name, event.currentTarget.value);
                    }}
                    className="mt-1 w-40 rounded border px-3 py-2 text-base text-gray-900"
                  />
                </label>
              ))}
            </div>
          </details>
        </section>

        <PageSection title="El Niño forecast">
          <ForecastPage year={year} onHindcastYear={setHindcastYear} />
        </PageSection>
        <PageSection title="Impact on rainfall and crops">
          <ImpactPage province={province} crop={crop} year={year} isHindcast={isHindcast} />
        </PageSection>
        {options && (
          <PageSection title="Policy simulation (what-if)">
            <SimulationPage
              options={options}
              province={province}
              crop={crop}
              year={year}
              irrigation={irrigation}
              switching={switching}
              assumptions={assumptions}
            />
          </PageSection>
        )}
      </main>
    </div>
  );
}

function PageSection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-4">
      <h2 className="text-2xl font-semibold">{title}</h2>
      {children}
    </section>
  );
}

export default App;

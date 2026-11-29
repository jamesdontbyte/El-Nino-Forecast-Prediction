import { useEffect, useState, type ReactNode } from "react";
import { ChevronRight } from "lucide-react";
import { getForecast, getForecastForYear, getImpact, getMap, getOptions, getSimulation, type SimulationInput } from "./api";
import ProvinceCropPicker from "./components/ProvinceCropPicker";
import RiskGauges from "./components/RiskGauges";
import SummaryRow from "./components/SummaryRow";
import TopBar from "./components/TopBar";
import { Button } from "./components/ui/button";
import { Card, CardContent } from "./components/ui/card";
import { Input } from "./components/ui/input";
import { Switch } from "./components/ui/switch";
import ForecastPage from "./pages/ForecastPage";
import ImpactPage from "./pages/ImpactPage";
import SimulationPage from "./pages/SimulationPage";
import type { Options } from "./types";
import { useKeyedFetch } from "./useKeyedFetch";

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
  // An empty string means nothing is chosen yet.
  const [province, setProvince] = useState("");
  const [crop, setCrop] = useState("");
  const [irrigation, setIrrigation] = useState(false);
  const [switching, setSwitching] = useState(false);
  const [assumptions, setAssumptions] = useState<Assumptions>(() =>
    Object.fromEntries(assumptionInputs.map((input) => [input.name, input.initial])),
  );
  // The simulation's Scenario: '' means the live forecast or the chosen year, otherwise a replay_events key.
  // It lives here because the summary row shows the same simulation run.
  const [event, setEvent] = useState("");
  const [assumptionsOpen, setAssumptionsOpen] = useState(false);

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

  // Each request runs when its choice string changes. The choice holds every input the request uses.
  const chosen = province !== "" && crop !== "";
  const forecast = useKeyedFetch(String(year), () => (year === null ? getForecast() : getForecastForYear(year)));
  const impact = useKeyedFetch(chosen ? JSON.stringify([province, crop, year]) : null, () => getImpact(province, crop, year));
  // getMap keeps one request per year, so this and the map inside the Impact section share it.
  const map = useKeyedFetch(String(year), () => getMap(year));
  // A replay sends no year (the back end refuses both), so changing the year does not rerun a replay.
  const sentYear = event === "" ? year : null;
  // A run takes about 1.5 seconds and each change starts one; the keyed result only stops old results from showing.
  const simulation = useKeyedFetch(
    chosen ? JSON.stringify([province, crop, sentYear, irrigation, switching, assumptions, event]) : null,
    () =>
      getSimulation({
        province, crop, irrigation, switching, ...assumptions,
        year: sentYear ?? undefined,
        event: event || undefined,
      }),
  );

  const applyAssumption = (name: AssumptionName, text: string) => {
    const value = text.trim() === "" ? undefined : Number(text);
    // Returning the same object when nothing changed means no new simulation run.
    setAssumptions((previous) => (previous[name] === value ? previous : { ...previous, [name]: value }));
  };

  return (
    <div className="min-h-screen bg-background text-foreground">
      <TopBar />
      <main className="mx-auto max-w-6xl space-y-10 px-4 py-6">
        <Card className="bg-muted/60">
          <CardContent className="space-y-4">
            {/* noValidate: the year is checked below, so the browser's own pop-up does not appear. */}
            <form
              noValidate
              onSubmit={(submit) => {
                submit.preventDefault();
                const typedYear = Number(yearText.trim());
                // Same range as the back end's year parameter, so a bad year sends no request at all.
                if (!Number.isInteger(typedYear) || typedYear < 1960 || typedYear > 2100) {
                  setYearError("Enter a whole year from 1960 to 2100.");
                  return;
                }
                setYearError(null);
                setYear(typedYear);
              }}
              className="flex flex-wrap items-end gap-3"
            >
              <label className="flex flex-col gap-1 text-sm text-muted-foreground">
                Target year (optional)
                <Input
                  type="number"
                  value={yearText}
                  onChange={(change) => {
                    setYearText(change.target.value);
                    setYearError(null);
                  }}
                  aria-invalid={yearError !== null}
                  className="w-40 bg-background"
                />
              </label>
              <Button type="submit" disabled={yearText.trim() === ""}>Show</Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setYearText("");
                  setYearError(null);
                  setYear(null);
                }}
              >
                Live forecast
              </Button>
            </form>
            {yearError && <p role="alert" className="text-sm text-destructive">{yearError}</p>}

            {optionsError && (
              <p role="alert" className="text-sm text-destructive">Could not load provinces and crops: {optionsError}</p>
            )}
            {!options && !optionsError && <p className="text-sm text-muted-foreground">Loading provinces and crops...</p>}
            {options && (
              <ProvinceCropPicker
                options={options}
                province={province}
                crop={crop}
                onProvinceChange={setProvince}
                onCropChange={setCrop}
              />
            )}

            <div className="flex flex-wrap gap-6 text-sm">
              <label className="flex items-center gap-2">
                <Switch checked={irrigation} onCheckedChange={setIrrigation} />
                Irrigation support (pumps for rainfed palay farmers)
              </label>
              <label className="flex items-center gap-2">
                <Switch checked={switching} onCheckedChange={setSwitching} />
                Crop switching (rainfed palay to corn)
              </label>
            </div>

            <div>
              <button
                type="button"
                aria-expanded={assumptionsOpen}
                aria-controls="assumptions-panel"
                onClick={() => setAssumptionsOpen((open) => !open)}
                className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
              >
                <ChevronRight
                  className={`size-4 transition-transform motion-reduce:transition-none ${assumptionsOpen ? "rotate-90" : ""}`}
                />
                Assumptions
              </button>
              {/* Panel reveal (transitions.dev). The grid row grows from 0 to the panel's height, so a closed
                  panel takes no space; inert stops a closed panel's inputs from being tabbed into. */}
              <div
                className={`grid transition-[grid-template-rows] duration-300 motion-reduce:transition-none ${assumptionsOpen ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}
              >
                <div className="overflow-hidden">
                  <div
                    id="assumptions-panel"
                    inert={!assumptionsOpen}
                    data-open={assumptionsOpen}
                    className="t-panel-slide flex flex-wrap gap-4 p-1 pt-3"
                  >
                    {assumptionInputs.map((input) => (
                      <label key={input.name} className="flex flex-col gap-1 text-sm text-muted-foreground">
                        {input.label}
                        {/* Uncontrolled: applied on blur or Enter only, so typing "0.25" does not start four runs. */}
                        <Input
                          type="number"
                          min={0}
                          max={input.max}
                          step={input.step}
                          defaultValue={input.initial}
                          onBlur={(blur) => applyAssumption(input.name, blur.currentTarget.value)}
                          onKeyDown={(key) => {
                            if (key.key === "Enter") applyAssumption(input.name, key.currentTarget.value);
                          }}
                          className="w-40 bg-background"
                        />
                      </label>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <PageSection id="summary" title="Summary">
          <SummaryRow
            forecast={forecast}
            impact={impact}
            simulation={simulation}
            chosen={chosen}
            policiesOn={irrigation || switching}
          />
        </PageSection>
        <PageSection id="forecast" title="El Niño forecast">
          <ForecastPage forecast={forecast} />
        </PageSection>
        <PageSection id="risk" title="Dryness risk">
          <RiskGauges impact={impact} chosen={chosen} />
        </PageSection>
        <PageSection id="impact" title="Impact on rainfall and crops">
          <ImpactPage impact={impact} map={map} chosen={chosen} province={province} year={year} />
        </PageSection>
        <PageSection id="simulation" title="Policy simulation (what-if)">
          {options && (
            <SimulationPage
              options={options}
              simulation={simulation}
              chosen={chosen}
              year={year}
              event={event}
              onEventChange={setEvent}
            />
          )}
        </PageSection>
      </main>
    </div>
  );
}

function PageSection({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    // scroll-mt keeps the heading below the sticky top bar after a section link is clicked.
    <section id={id} className="scroll-mt-28 space-y-4 sm:scroll-mt-20">
      <h2 className="text-2xl font-semibold">{title}</h2>
      {children}
    </section>
  );
}

export default App;

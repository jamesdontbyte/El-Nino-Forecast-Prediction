import { Area, AreaChart } from "recharts";
import { ChartContainer, type ChartConfig } from "@/components/ui/chart";
import { signed, signedPercent } from "@/format";
import { YIELD_CAVEAT } from "@/pages/ImpactPage";
import type { Climatology, Forecast, Impact, Simulation, SimulationQuarter } from "@/types";
import type { FetchState } from "@/useKeyedFetch";
import { KpiCard, type Tone } from "./KpiCard";
import ModeLabel from "./ModeLabel";

const sparklineConfig = { oni: { label: "ONI", color: "var(--chart-1)" } } satisfies ChartConfig;

const toneOf = (value: number): Tone => (value > 0 ? "good" : value < 0 ? "bad" : "neutral");

interface Props {
  forecast: FetchState<Forecast | Climatology>;
  impact: FetchState<Impact>;
  simulation: FetchState<Simulation>;
  chosen: boolean; // province and crop both picked
  policiesOn: boolean; // irrigation or switching is turned on
}

// Four headline numbers, each taken straight from a field the API already returns.
function SummaryRow({ forecast, impact, simulation, chosen, policiesOn }: Props) {
  const forecastData = forecast.data;
  // The historical average has no forecast series, so the ONI card has nothing to show.
  const series = forecastData && forecastData.mode !== "historical_average" ? forecastData.forecast_series : null;
  const peak = series?.reduce((best, row) => (row.oni > best.oni ? row : best));
  const oniChange = series && series.length > 1 ? series[series.length - 1].oni - series[0].oni : null;
  const predicted = forecastData?.mode === "hindcast" ? "Predicted peak" : "Peak";

  const quarters = impact.data?.quarters ?? [];
  const rainQuarter = quarters[0];
  // The yield card uses the first quarter with enough crop data.
  const yieldQuarter = quarters.find((quarter) => quarter.enough_data);

  const sim = simulation.data;
  const replay = sim?.mode === "replay";
  // The policy card uses the driest simulated quarter with a result, picked by rain, not by the result.
  // Not the first quarter: policies never act in it (its crop is already planted), so it always shows 0.
  const simQuarter = sim?.quarters
    .filter((quarter) => quarter.with && quarter.without)
    .reduce<SimulationQuarter | undefined>((driest, quarter) => (!driest || quarter.rain_pct < driest.rain_pct ? quarter : driest), undefined);
  const gain = simQuarter?.with && simQuarter.without
    ? simQuarter.with.avg_yield_change_pct - simQuarter.without.avg_yield_change_pct
    : null;

  const notChosen = chosen ? undefined : "Choose a province and crop.";

  return (
    <div className="space-y-3">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          title="El Niño index (ONI)"
          subtitle={peak && `${predicted} in ${peak.month}`}
          loading={forecast.loading}
          error={forecast.error}
          empty={forecastData?.mode === "historical_average" ? "No forecast: historical average for this year." : undefined}
          value={peak?.oni.toFixed(2)}
          badge={oniChange === null ? undefined : {
            text: signed(oniChange, 2),
            tone: "neutral",
            label: `ONI change over the forecast: ${signed(oniChange, 2)}`,
          }}
        >
          {series && (
            <ChartContainer config={sparklineConfig} className="aspect-auto h-10 w-full">
              <AreaChart data={series} margin={{ top: 2, bottom: 2, left: 0, right: 0 }}>
                <Area dataKey="oni" type="monotone" stroke="var(--color-oni)" fill="var(--color-oni)" fillOpacity={0.15} strokeWidth={2} />
              </AreaChart>
            </ChartContainer>
          )}
        </KpiCard>

        <KpiCard
          title="Rainfall vs normal"
          subtitle={rainQuarter && `${rainQuarter.quarter}, province rainfall`}
          loading={impact.loading}
          error={impact.error}
          empty={notChosen}
          value={rainQuarter && `${Math.round(rainQuarter.rain_pct)}%`}
          badge={rainQuarter && {
            text: `${signed(rainQuarter.rain_pct - 100, 0)}%`,
            tone: rainQuarter.colour === "green" ? "good" : rainQuarter.colour === "grey" ? "neutral" : "bad",
            label: `${signed(rainQuarter.rain_pct - 100, 0)} percent compared with normal rain`,
          }}
        />

        <KpiCard
          title="Crop yield"
          subtitle={yieldQuarter && `${yieldQuarter.quarter}, province estimate`}
          loading={impact.loading}
          error={impact.error}
          empty={notChosen ?? (impact.data && !yieldQuarter ? "Not enough data to predict the yield for this crop here." : undefined)}
          // When enough_data is true the back end always fills the yield fields, hence the `!`.
          value={yieldQuarter && `${yieldQuarter.predicted_yield_t_per_ha!.toFixed(2)} t/ha`}
          badge={yieldQuarter && {
            text: signedPercent(yieldQuarter.yield_change_pct!),
            tone: toneOf(yieldQuarter.yield_change_pct!),
            label: `${signedPercent(yieldQuarter.yield_change_pct!)} compared with the normal yield`,
          }}
        />

        <KpiCard
          title="What-if: yield with policies"
          subtitle={simQuarter && `${replay ? `Replay ${sim?.event}, ` : ""}${simQuarter.quarter}, ${signedPercent(simQuarter.without!.avg_yield_change_pct)} without`}
          loading={simulation.loading}
          error={simulation.error}
          empty={
            notChosen ??
            (!policiesOn ? "Turn on a policy to compare." : sim && !simQuarter ? "Not enough data to simulate this crop here." : undefined)
          }
          value={simQuarter?.with && signedPercent(simQuarter.with.avg_yield_change_pct)}
          badge={gain === null ? undefined : {
            text: `${signed(gain)} pts`,
            tone: toneOf(gain),
            label: `${signed(gain)} percentage points compared with no policies`,
          }}
        />
      </div>
      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        {forecastData && <ModeLabel label={`Forecast: ${forecastData.mode_label}`} />}
        {impact.data && <ModeLabel label={`Impact: ${impact.data.mode_label}`} />}
        {sim && <ModeLabel label={`Simulation: ${sim.mode_label}`} />}
        {chosen && <span>{YIELD_CAVEAT} The policy result is a what-if under stated assumptions, not a forecast.</span>}
      </div>
    </div>
  );
}

export default SummaryRow;

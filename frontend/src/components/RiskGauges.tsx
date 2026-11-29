import { Gauge } from "@/components/charts/gauge";
import { colourInfo } from "@/colours";
import type { Impact } from "@/types";
import type { FetchState } from "@/useKeyedFetch";
import { ChartCard, Tile } from "./ChartCard";
import ModeLabel from "./ModeLabel";

// The gauge runs from 0 to 150% of normal rain. The Bklit gauge takes 0 to 100, so values are scaled.
const GAUGE_MAX = 150;
const toGauge = (rainPct: number) => (Math.min(Math.max(rainPct, 0), GAUGE_MAX) / GAUGE_MAX) * 100;

// Background bands at the PAGASA rain limits (40% and 80% of normal), the same bands the API colours use.
const zones = [
  { from: 0, to: toGauge(40), color: colourInfo.red.hex },
  { from: toGauge(40), to: toGauge(80), color: colourInfo.yellow.hex },
  { from: toGauge(80), to: 100, color: colourInfo.green.hex },
];

// One gauge per impact quarter, side by side: province rainfall as a share of normal.
function RiskGauges({ impact, chosen }: { impact: FetchState<Impact>; chosen: boolean }) {
  const quarters = impact.data?.quarters ?? [];
  return (
    <ChartCard
      title="Rainfall risk by quarter"
      description={`Province rainfall as a share of normal. The dial stops at ${GAUGE_MAX}%; the number shows the real value.`}
      action={impact.data && <ModeLabel label={impact.data.mode_label} />}
      loading={impact.loading}
      error={impact.error}
      errorPrefix="Could not load the impact"
      empty={!chosen ? "Choose a province and crop." : impact.data && quarters.length === 0 ? "No quarters returned." : undefined}
      skeletonClassName="h-56"
    >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {quarters.map((quarter) => {
          // The fill colour is the API's own colour for this quarter, so the gauge and the map always agree.
          const colour = colourInfo[quarter.colour];
          return (
            <div key={quarter.quarter} className="space-y-2 rounded-xl bg-background p-3">
              <p className="text-sm font-medium">{quarter.quarter}</p>
              <Gauge
                value={toGauge(quarter.rain_pct)}
                centerValue={Math.round(quarter.rain_pct)}
                suffix="%"
                defaultLabel="of normal rain"
                activeFill={colour.hex}
                useGradient={false}
                zones={zones}
                zoneDisplay="band"
                totalNotches={30}
              />
              <Tile label={colour.label} swatch={colour.hex} value={`${quarter.rain_pct.toFixed(1)}% of normal`} className="bg-muted/60" />
              {quarter.rain_low !== null && quarter.rain_high !== null && (
                <p className="text-xs text-muted-foreground">
                  Range {quarter.rain_low.toFixed(1)}% to {quarter.rain_high.toFixed(1)}% (from the ONI forecast range)
                </p>
              )}
            </div>
          );
        })}
      </div>
    </ChartCard>
  );
}

export default RiskGauges;

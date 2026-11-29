import type { ReactNode } from 'react'
import { ChartCard, Tile } from '@/components/ChartCard'
import DrynessMap from '@/components/DrynessMap'
import ModeLabel from '@/components/ModeLabel'
import RainHeatmap from '@/components/RainHeatmap'
import { Badge } from '@/components/ui/badge'
import { colourInfo } from '@/colours'
import { signedPercent } from '@/format'
import type { Impact, ImpactQuarter, MapResponse, Training } from '@/types'
import type { FetchState } from '@/useKeyedFetch'

// Shown once per section with yield numbers (specs/yield-honesty.md). Update the years if the hindcast years change.
export const YIELD_CAVEAT =
  'Low confidence: in tests on 2002-2025, this yield model was not better than assuming no change (0%).'

interface Props {
  impact: FetchState<Impact> // fetched in App
  map: FetchState<MapResponse> // fetched in App; DrynessMap shares the same cached request
  chosen: boolean // province and crop both picked
  province: string
  year: number | null // null means the live forecast
}

function ImpactPage({ impact: impactState, map, chosen, province, year }: Props) {
  const impact = impactState.data

  return (
    <div className="space-y-4">
      {impact?.mode === 'hindcast' && <HindcastNote year={year} training={impact.training} />}
      {impact?.mode === 'historical_average' && (
        <p className="text-sm text-muted-foreground">
          Rain is the average of past El Niño quarters, not a forecast for {year}. The normal yield is the newest
          trend in the crop data, not the trend for {year}.
        </p>
      )}
      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard
          title="Crop yield by quarter"
          description={impact && `${impact.crop} in ${impact.province}, province estimate. ${YIELD_CAVEAT}`}
          action={impact && <ModeLabel label={impact.mode_label} />}
          loading={impactState.loading}
          error={impactState.error}
          errorPrefix="Could not load the impact"
          empty={chosen ? undefined : 'Choose a province and crop.'}
          skeletonClassName="h-48"
        >
          <div className="grid gap-3 sm:grid-cols-2">
            {impact?.quarters.map((quarter) => <QuarterCard key={quarter.quarter} quarter={quarter} />)}
          </div>
        </ChartCard>
        <RainHeatmap map={map} province={chosen ? province : ''} />
      </div>
      {/* The key starts the map fresh for each year: its data, chosen quarter and municipal colours reset. */}
      <DrynessMap key={year ?? 'live'} province={province} year={year} />
    </div>
  )
}

// Shared with the Simulation section, which adds its own line through `children`.
export function HindcastNote({ year, training, children }: {
  year: number | null
  training: Training | null
  children?: ReactNode
}) {
  return (
    <section className="rounded-xl bg-muted/60 p-4 ring-1 ring-foreground/10">
      <h3 className="font-semibold">Hindcast for {year}</h3>
      {training && (
        <p className="mt-1 text-sm text-muted-foreground">
          The rain and yield models for {year} were trained only on data up to {training.trained_up_to} (rain{' '}
          {training.rain_years}, yield {training.yield_years}: {training.yield_training_years} years).
        </p>
      )}
      {children}
      <details className="mt-2">
        <summary className="cursor-pointer text-sm text-muted-foreground">More details</summary>
        <p className="mt-1 text-sm text-muted-foreground">
          The model types were chosen using 2009-2016 data, so hindcasts up to 2016 are not perfectly clean.
        </p>
      </details>
    </section>
  )
}

export function QuarterCard({ quarter }: { quarter: ImpactQuarter }) {
  const colour = colourInfo[quarter.colour]
  const change = quarter.yield_change_pct
  return (
    <div className="space-y-2 rounded-xl bg-background p-3">
      <div className="flex items-center justify-between gap-2">
        <p className="font-medium">{quarter.quarter}</p>
        {/* When enough_data is true the back end always fills the three yield fields, hence the `!`. */}
        {quarter.enough_data && (
          <Badge
            className={`rounded-full ${change! < 0 ? 'bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300' : 'bg-green-100 text-green-800 dark:bg-green-950 dark:text-green-300'}`}
          >
            {signedPercent(change!)} yield
          </Badge>
        )}
      </div>
      {quarter.enough_data ? (
        <div className="grid grid-cols-2 gap-2">
          <Tile label="Normal" value={`${quarter.normal_yield_t_per_ha!.toFixed(2)} t/ha`} className="bg-muted/60" />
          <Tile label="Predicted" value={`${quarter.predicted_yield_t_per_ha!.toFixed(2)} t/ha`} className="bg-muted/60" />
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">Not enough data to predict the yield for this crop here.</p>
      )}
      <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
        <span className="inline-block size-2.5 shrink-0 rounded-full" style={{ backgroundColor: colour.hex }} />
        Province rainfall {quarter.rain_pct.toFixed(1)}% of normal: {colour.label}
      </p>
    </div>
  )
}

export default ImpactPage

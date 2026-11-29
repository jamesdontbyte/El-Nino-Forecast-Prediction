import type { ReactNode } from 'react'
import { Area, Bar, BarChart, CartesianGrid, ComposedChart, Line, ReferenceLine, XAxis, YAxis } from 'recharts'
import { ChartCard, Tile } from '@/components/ChartCard'
import ModeLabel from '@/components/ModeLabel'
import { Badge } from '@/components/ui/badge'
import { ChartContainer, ChartTooltip, type ChartConfig } from '@/components/ui/chart'
import type { Climatology, EventStatus, Forecast } from '@/types'
import type { FetchState } from '@/useKeyedFetch'

// Display names for the back end's model and status codes. An unknown model name is shown as sent.
const modelNames: Record<string, string> = {
  linear_regression: 'Linear regression',
  random_forest: 'Random forest',
  xgboost: 'XGBoost',
}
const statusNames: Record<EventStatus, string> = {
  'El Nino': 'El Niño',
  Neutral: 'Neutral',
  'La Nina': 'La Niña',
}
const shortMonths = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const hindcastSuffix = ' (hindcast)'

const oniConfig = {
  oni: { label: 'ONI', color: 'var(--chart-1)' },
  band: { label: 'Likely range', color: 'var(--chart-1)' },
  observed: { label: 'Actual ONI (observed)', color: 'var(--foreground)' },
} satisfies ChartConfig

const shareConfig = {
  el_nino: { label: 'El Niño', color: 'var(--chart-2)' },
  neutral: { label: 'Neutral', color: 'var(--chart-3)' },
  la_nina: { label: 'La Niña', color: 'var(--chart-5)' },
} satisfies ChartConfig

interface Props {
  forecast: FetchState<Forecast | Climatology> // fetched in App, keyed by the applied year
}

function ForecastPage({ forecast }: Props) {
  const data = forecast.data
  if (!data) {
    return (
      <ChartCard
        title="ONI forecast"
        loading={forecast.loading}
        error={forecast.error}
        errorPrefix="Could not load the forecast"
        skeletonClassName="h-72"
      />
    )
  }
  return data.mode === 'historical_average' ? <ClimatologyDetails climatology={data} /> : <ForecastDetails forecast={data} />
}

function ClimatologyDetails({ climatology }: { climatology: Climatology }) {
  const rows = climatology.climatology.map((row) => ({
    month: shortMonths[row.month - 1],
    el_nino: Math.round(row.el_nino_share * 100),
    neutral: Math.round(row.neutral_share * 100),
    la_nina: Math.round(row.la_nina_share * 100),
    start: Math.round(row.event_start_share * 100),
  }))
  return (
    <div className="space-y-4">
      <section role="note" className="rounded-xl border-2 border-amber-400 bg-amber-50 p-4 dark:bg-amber-950/40">
        <h3 className="font-semibold">Historical average, not a forecast</h3>
        <p className="mt-1 text-sm font-medium text-amber-900 dark:text-amber-200">{climatology.note}</p>
      </section>
      <ChartCard
        title={`Share of years in each status, by month (${climatology.target_year})`}
        description="ONI is a difference from normal, so its average is near 0 in every month. The shares of years are the useful part."
        action={<ModeLabel label={climatology.mode_label} />}
      >
        <ChartContainer config={shareConfig} className="aspect-auto h-72 w-full">
          <BarChart data={rows} margin={{ left: -16, right: 8 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="month" tickLine={false} axisLine={false} />
            <YAxis unit="%" domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} allowDataOverflow tickLine={false} axisLine={false} />
            <ChartTooltip
              cursor={false}
              content={({ active, payload }) =>
                active && payload?.length ? (
                  <TooltipBox title={payload[0].payload.month}>
                    <p>El Niño: {payload[0].payload.el_nino}% of years</p>
                    <p>Neutral: {payload[0].payload.neutral}% of years</p>
                    <p>La Niña: {payload[0].payload.la_nina}% of years</p>
                    <p>El Niño start: {payload[0].payload.start}% of years</p>
                  </TooltipBox>
                ) : null
              }
            />
            <Bar dataKey="la_nina" stackId="share" fill="var(--color-la_nina)" />
            <Bar dataKey="neutral" stackId="share" fill="var(--color-neutral)" />
            <Bar dataKey="el_nino" stackId="share" fill="var(--color-el_nino)" radius={[6, 6, 0, 0]} />
          </BarChart>
        </ChartContainer>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <Tile label="El Niño" swatch="var(--chart-2)" value="Share of years" />
          <Tile label="Neutral" swatch="var(--chart-3)" value="Share of years" />
          <Tile label="La Niña" swatch="var(--chart-5)" value="Share of years" />
          <Tile label="Model" value="No model (historical average)" />
        </div>
      </ChartCard>
    </div>
  )
}

// Kept apart from the fetching so it can be rendered with a fake forecast in a check.
export function ForecastDetails({ forecast }: { forecast: Forecast }) {
  const hindcast = forecast.mode === 'hindcast'
  const year = forecast.target_year
  // The back end marks hindcasts by a suffix on the model name; split it off so the name lookup still works.
  const baseModel = forecast.model_used.endsWith(hindcastSuffix)
    ? forecast.model_used.slice(0, -hindcastSuffix.length)
    : forecast.model_used
  const modelName = (modelNames[baseModel] ?? baseModel) + (baseModel !== forecast.model_used ? hindcastSuffix : '')
  const dataSource = forecast.era5_used
    ? `ONI and ERA5 Pacific reanalysis${hindcast ? '' : '. The newest ERA5 months are an early release (ERA5T) and may still be revised.'}`
    : 'ONI only (ERA5 file not built, so the ONI-only model was used)'

  // Recharts draws a range when a value is a [low, high] pair.
  const rows = forecast.forecast_series.map((row, index) => ({
    month: row.month,
    oni: row.oni,
    band: [row.lower, row.upper],
    lower: row.lower,
    upper: row.upper,
    observed: row.observed_oni ?? null,
    status: statusNames[forecast.event_status[index]],
  }))

  return (
    <div className="space-y-4">
      {forecast.mode && (
        <section className="rounded-xl bg-muted/60 p-4 ring-1 ring-foreground/10">
          <h3 className="font-semibold">
            {hindcast
              ? `Hindcast for ${year}: what the model would have said in March ${year}. Not a live forecast.`
              : `Forecast for ${year}`}
          </h3>
          <p className="mt-1 text-sm">{forecast.note}</p>
          {hindcast && (
            <p className="mt-1 text-sm text-muted-foreground">
              Hindcasts look better than real forecasts were: past data is cleaner now, and the model was chosen on 2009 to 2016 data.
            </p>
          )}
        </section>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <ChartCard title={hindcast ? `As forecast in March ${year}` : 'El Niño status'} action={<ModeLabel label={forecast.mode_label} />}>
          {forecast.event_underway ? (
            <div className="space-y-3">
              <Badge className="rounded-full bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300">El Niño underway</Badge>
              <div className="grid grid-cols-2 gap-2">
                <Tile label="Started" value={forecast.start_month} />
                <Tile label="Strength" value={<span className="capitalize">{forecast.strength}</span>} />
                <Tile
                  label="Duration"
                  className="col-span-2"
                  value={
                    <>
                      {forecast.duration_months?.text}
                      {forecast.duration_open_ended && (
                        <span className="block text-xs font-normal text-muted-foreground">
                          The event is still going at the end of the forecast, so it may last longer.
                        </span>
                      )}
                    </>
                  }
                />
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <Badge variant="outline" className="rounded-full bg-background">No event underway</Badge>
              {/* start_month and strength are only set here when the forecast predicts an event. */}
              {forecast.start_month && forecast.strength ? (
                <div className="grid grid-cols-2 gap-2">
                  <Tile label="Predicted El Niño starts" value={forecast.start_month} />
                  <Tile label="Predicted strength" value={<span className="capitalize">{forecast.strength}</span>} />
                </div>
              ) : (
                <p className="text-sm">No El Niño is predicted in the forecast period.</p>
              )}
            </div>
          )}
          <div className="grid gap-2">
            <Tile label="Model" value={modelName} />
            <Tile label="Data" value={<span className="font-normal">{dataSource}</span>} />
          </div>
        </ChartCard>

        <ChartCard
          className="lg:col-span-2"
          title="ONI forecast"
          description="ONI is the ocean temperature index used to define El Niño (+0.5 or above) and La Niña (−0.5 or below)."
        >
          <ChartContainer config={oniConfig} className="aspect-auto h-72 w-full">
            <ComposedChart data={rows} margin={{ left: -16, right: 8 }}>
              <defs>
                <linearGradient id="oni-fill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="var(--color-oni)" stopOpacity={0.5} />
                  <stop offset="95%" stopColor="var(--color-oni)" stopOpacity={0.05} />
                </linearGradient>
              </defs>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="month" tickLine={false} axisLine={false} minTickGap={16} />
              {/* Always include the ±0.5 lines, so the El Niño and La Niña limits are visible. */}
              <YAxis tickLine={false} axisLine={false} domain={[(min: number) => Math.min(min, -0.6), (max: number) => Math.max(max, 0.6)]} tickFormatter={(value: number) => value.toFixed(1)} />
              <ReferenceLine y={0.5} stroke="var(--muted-foreground)" strokeDasharray="2 4" />
              <ReferenceLine y={-0.5} stroke="var(--muted-foreground)" strokeDasharray="2 4" />
              <ChartTooltip
                cursor={false}
                content={({ active, payload }) => {
                  const row = active && payload?.length ? payload[0].payload : null
                  return row ? (
                    <TooltipBox title={row.month}>
                      <p>{hindcast ? 'Predicted ONI' : 'ONI'}: {row.oni.toFixed(2)}</p>
                      <p>Likely range: {row.lower.toFixed(2)} to {row.upper.toFixed(2)}</p>
                      {hindcast && <p>Actual ONI (observed): {row.observed === null ? 'not observed' : row.observed.toFixed(2)}</p>}
                      <p>{hindcast ? 'Predicted status' : 'Status'}: {row.status}</p>
                    </TooltipBox>
                  ) : null
                }}
              />
              <Area dataKey="band" type="monotone" stroke="none" fill="var(--color-band)" fillOpacity={0.12} />
              <Area dataKey="oni" type="monotone" stroke="var(--color-oni)" strokeWidth={2} fill="url(#oni-fill)" />
              {hindcast && (
                <Line dataKey="observed" type="monotone" stroke="var(--color-observed)" strokeDasharray="5 5" strokeWidth={2} dot={false} connectNulls={false} />
              )}
            </ComposedChart>
          </ChartContainer>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Tile label={hindcast ? 'Predicted ONI' : 'ONI'} swatch="var(--chart-1)" value={`Peak ${Math.max(...rows.map((row) => row.oni)).toFixed(2)}`} />
            <Tile label="Likely range" swatch="color-mix(in oklch, var(--chart-1) 25%, transparent)" value="Shaded band" />
            {hindcast && <Tile label="Actual ONI (observed)" swatch="var(--foreground)" value="Dashed line" />}
            <Tile label="El Niño / La Niña line" value="Dotted at ±0.5" />
          </div>
        </ChartCard>
      </div>
    </div>
  )
}

// Small box shared by the chart tooltips on this page.
function TooltipBox({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-lg border bg-background px-3 py-2 text-xs shadow-md">
      <p className="mb-1 font-medium">{title}</p>
      {children}
    </div>
  )
}

export default ForecastPage

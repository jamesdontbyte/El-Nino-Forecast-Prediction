import { Bar, BarChart, CartesianGrid, ReferenceLine, XAxis, YAxis } from 'recharts'
import { ChartCard, Tile } from '@/components/ChartCard'
import ModeLabel from '@/components/ModeLabel'
import { ChartContainer, ChartTooltip, type ChartConfig } from '@/components/ui/chart'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { colourInfo } from '@/colours'
import { signed, signedPercent } from '@/format'
import type { Options, Simulation, SimulationGroup, SimulationQuarter } from '@/types'
import type { FetchState } from '@/useKeyedFetch'
import { HindcastNote, YIELD_CAVEAT } from './ImpactPage'

const assumptionNames: Record<string, string> = {
  farmers: 'Farmers simulated',
  pump_share: 'Pump share',
  switch_share: 'Switch share',
  irrigation_gain: 'Irrigation gain (points)',
}

// Radix Select items cannot have '' as a value, so the default scenario uses this stand-in.
const CURRENT = 'current'

const barConfig = {
  without: { label: 'Without policies', color: 'var(--chart-4)' },
  with: { label: 'With policies', color: 'var(--chart-1)' },
} satisfies ChartConfig

interface Props {
  options: Options
  simulation: FetchState<Simulation> // fetched in App, so the summary row shows the same run
  chosen: boolean // province and crop both picked
  year: number | null // null means the live forecast
  event: string // '' means the live forecast or the chosen year, otherwise a replay_events key
  onEventChange: (event: string) => void
}

function SimulationPage({ options, simulation, chosen, year, event, onEventChange }: Props) {
  return (
    <div className="space-y-4">
      <label className="flex flex-col gap-1 text-sm text-muted-foreground">
        Scenario
        <Select value={event || CURRENT} onValueChange={(value) => onEventChange(value === CURRENT ? '' : value)}>
          <SelectTrigger className="w-72 bg-background text-foreground" aria-label="Scenario">
            <SelectValue />
          </SelectTrigger>
          <SelectContent className="z-[1200]">
            <SelectItem value={CURRENT}>Live forecast or chosen year</SelectItem>
            {options.replay_events.map((replay) => (
              <SelectItem key={replay.key} value={replay.key}>Replay: {replay.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </label>

      {simulation.data ? (
        <SimulationResults simulation={simulation.data} year={year} />
      ) : (
        <ChartCard
          title="Yield change by farmer group"
          loading={simulation.loading}
          error={simulation.error}
          errorPrefix="Could not run the simulation"
          empty={chosen ? undefined : 'Choose a province and crop.'}
          description={simulation.loading ? 'Running the simulation (this takes a few seconds)...' : undefined}
        />
      )}
    </div>
  )
}

export function SimulationResults({ simulation, year }: { simulation: Simulation; year: number | null }) {
  return (
    <div className="space-y-4">
      <section className="space-y-2 rounded-xl bg-muted/60 p-4 ring-1 ring-foreground/10">
        <ModeLabel label={simulation.mode_label} />
        <p className="text-sm font-medium">
          What-if under stated assumptions: these numbers show what would happen to yields if the assumptions listed
          below hold. They are not a forecast.
        </p>
        <p className="text-sm text-muted-foreground">{YIELD_CAVEAT}</p>
        {simulation.irrigated_share !== null && (
          <p className="text-sm">
            Share of {simulation.province} palay farmland that is irrigated: {(simulation.irrigated_share * 100).toFixed(1)}%
          </p>
        )}
      </section>
      {simulation.mode === 'replay' && (
        <section role="note" className="rounded-xl border-2 border-amber-400 bg-amber-50 p-4 dark:bg-amber-950/40">
          <h3 className="font-semibold">Replay: {simulation.event}</h3>
          <p className="mt-1 text-sm font-medium text-amber-900 dark:text-amber-200">{simulation.replay_note}</p>
          <p className="mt-1 text-sm text-amber-900 dark:text-amber-200">The year input does not apply to the replay.</p>
        </section>
      )}
      {simulation.mode === 'hindcast' && (
        <HindcastNote year={year} training={simulation.training}>
          <p className="mt-1 text-sm font-medium text-amber-900 dark:text-amber-200">
            This simulation is only partly a hindcast: the crop gaps and the +3.6 irrigation gain come from all years
            (1997-2026).
          </p>
        </HindcastNote>
      )}
      <div className="grid gap-4 lg:grid-cols-2">
        {simulation.quarters.map((quarter) => <QuarterResult key={quarter.quarter} quarter={quarter} />)}
      </div>
      <ChartCard title="Assumptions">
        <div className="grid gap-2 sm:grid-cols-2">
          {simulation.assumptions.map((item) => (
            <Tile
              key={item.name}
              label={assumptionNames[item.name] ?? item.name}
              value={<>{item.value} <span className="font-normal text-muted-foreground">({item.note})</span></>}
            />
          ))}
        </div>
        <p className="text-sm font-medium">{simulation.disclaimer}</p>
      </ChartCard>
    </div>
  )
}

// One row per farmer group, with the "without" and "with" result side by side.
function groupRows(quarter: SimulationQuarter) {
  const names = [...new Set([...(quarter.without?.groups ?? []), ...(quarter.with?.groups ?? [])].map((group) => group.group))]
  const find = (groups: SimulationGroup[] | undefined, name: string) => groups?.find((group) => group.group === name)
  return names.map((name) => {
    const without = find(quarter.without?.groups, name)
    const withPolicies = find(quarter.with?.groups, name)
    return {
      group: name,
      without: without?.yield_change_pct ?? null,
      with: withPolicies?.yield_change_pct ?? null,
      withoutGroup: without,
      withGroup: withPolicies,
    }
  })
}

function QuarterResult({ quarter }: { quarter: SimulationQuarter }) {
  const colour = colourInfo[quarter.colour]
  const rows = groupRows(quarter)
  return (
    <ChartCard
      title={quarter.quarter}
      description={
        <span className="flex items-center gap-1.5">
          <span className="inline-block size-2.5 rounded-full" style={{ backgroundColor: colour.hex }} />
          Province rainfall: {quarter.rain_pct.toFixed(1)}% of normal ({colour.label})
        </span>
      }
    >
      {/* When enough_data is false the back end sends no outcomes, and the notes below say why. */}
      {!(quarter.without && quarter.with) && <p className="text-sm text-muted-foreground">No simulation result for this quarter.</p>}
      {quarter.without && quarter.with && (
        <>
          <ChartContainer config={barConfig} className="aspect-auto h-56 w-full">
            <BarChart data={rows} margin={{ left: -16, right: 8 }}>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="group" tickLine={false} axisLine={false} interval={0} tick={{ fontSize: 11 }} />
              {/* Always include 0, so a bar's length is its real change from normal. */}
              <YAxis unit="%" tickLine={false} axisLine={false} domain={[(min: number) => Math.min(min, 0), (max: number) => Math.max(max, 0)]} tickFormatter={(value: number) => value.toFixed(1)} />
              <ReferenceLine y={0} stroke="var(--muted-foreground)" />
              <ChartTooltip
                cursor={false}
                content={({ active, payload }) => {
                  const row = active && payload?.length ? payload[0].payload as ReturnType<typeof groupRows>[number] : null
                  return row ? (
                    <div className="rounded-lg border bg-background px-3 py-2 text-xs shadow-md">
                      <p className="mb-1 font-medium">{row.group}</p>
                      {([['Without policies', row.withoutGroup], ['With policies', row.withGroup]] as const).map(([label, group]) =>
                        group ? (
                          <p key={label}>
                            {label}: {signedPercent(group.yield_change_pct)}, {group.farmers} farmers
                            {group.yield_t_per_ha === null ? '' : `, ${group.yield_t_per_ha.toFixed(2)} t/ha`}
                          </p>
                        ) : null,
                      )}
                    </div>
                  ) : null
                }}
              />
              {/* `background` draws the muted track behind each bar. */}
              <Bar dataKey="without" fill="var(--color-without)" radius={6} background={{ fill: 'var(--muted)', radius: 6 }} />
              <Bar dataKey="with" fill="var(--color-with)" radius={6} background={{ fill: 'var(--muted)', radius: 6 }} />
            </BarChart>
          </ChartContainer>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Tile label="Without policies" swatch="var(--chart-4)" value={`${signedPercent(quarter.without.avg_yield_change_pct)} average`} />
            <Tile
              label="With policies"
              swatch="var(--chart-1)"
              value={`${signedPercent(quarter.with.avg_yield_change_pct)} (${signed(quarter.with.avg_yield_change_pct - quarter.without.avg_yield_change_pct)} pts)`}
            />
            <Tile label="Pumps given" value={quarter.with.pumps_given} />
            <Tile label="Farmers switched" value={quarter.with.switched} />
          </div>
        </>
      )}
      {quarter.notes.length > 0 && (
        <ul className="list-disc pl-5 text-sm text-muted-foreground">
          {quarter.notes.map((note) => <li key={note}>{note}</li>)}
        </ul>
      )}
    </ChartCard>
  )
}

export default SimulationPage

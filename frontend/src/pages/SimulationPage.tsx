import { useEffect, useState, type ReactNode } from 'react'
import { getSimulation, isYearLimit, type SimulationInput } from '../api'
import { colourInfo } from '../colours'
import type { Options, Simulation, SimulationOutcome, SimulationQuarter } from '../types'
import { HindcastNote, YIELD_CAVEAT } from './ImpactPage'

// "+1.2%" or "-4.5%", so a gain and a loss are easy to tell apart.
const signedPercent = (value: number) => `${value > 0 ? '+' : ''}${value.toFixed(1)}%`

const assumptionNames: Record<string, string> = {
  farmers: 'Farmers simulated',
  pump_share: 'Pump share',
  switch_share: 'Switch share',
  irrigation_gain: 'Irrigation gain (points)',
}

interface Props {
  options: Options
  province: string // '' means nothing chosen yet
  crop: string
  year: number | null // null means the live forecast
  irrigation: boolean
  switching: boolean
  assumptions: Pick<SimulationInput, 'pump_share' | 'switch_share' | 'irrigation_gain'>
}

function SimulationPage({ options, province, crop, year, irrigation, switching, assumptions }: Props) {
  // '' means the live forecast or the chosen year, otherwise a replay_events key. Local: it changes only the simulation.
  const [event, setEvent] = useState('')
  // Each result remembers the inputs it was run for, so an old result never shows as current.
  const [result, setResult] = useState<{ choice: string; simulation?: Simulation; error?: string } | null>(null)

  const chosen = province !== '' && crop !== ''
  // A replay sends no year (the back end refuses both), so changing the year does not rerun a replay.
  const sentYear = event === '' ? year : null
  const choice = JSON.stringify([province, crop, sentYear, irrigation, switching, assumptions, event])
  const current = result?.choice === choice ? result : null

  useEffect(() => {
    if (!chosen) return
    // A run takes about 1.5 seconds and each change starts one; the flag only stops old results from showing.
    let ignore = false
    getSimulation({
      province, crop, irrigation, switching, ...assumptions,
      year: sentYear ?? undefined,
      event: event || undefined,
    })
      .then((simulation) => { if (!ignore) setResult({ choice, simulation }) })
      .catch((caught: Error) => { if (!ignore) setResult({ choice, error: caught.message }) })
    return () => { ignore = true }
  }, [chosen, choice, province, crop, sentYear, irrigation, switching, assumptions, event])

  return (
    <div className="space-y-6">
      <section className="rounded-lg bg-white p-6 shadow-sm">
        <label className="flex flex-col text-sm text-gray-500">
          Scenario
          <select
            value={event}
            onChange={(change) => setEvent(change.target.value)}
            className="mt-1 w-64 rounded border px-3 py-2 text-base text-gray-900"
          >
            <option value="">Live forecast or chosen year</option>
            {options.replay_events.map((replay) => (
              <option key={replay.key} value={replay.key}>Replay: {replay.label}</option>
            ))}
          </select>
        </label>
      </section>

      {!chosen && <p>Choose a province and crop.</p>}
      {chosen && !current && <p>Running the simulation (this takes a few seconds)...</p>}
      {current?.error && (isYearLimit(current.error)
        ? <p className="text-gray-500">{current.error}</p>
        : <p className="text-red-600">Could not run the simulation: {current.error}</p>)}
      {current?.simulation && <SimulationResults simulation={current.simulation} year={year} />}
    </div>
  )
}

export function SimulationResults({ simulation, year }: { simulation: Simulation; year: number | null }) {
  return (
    <div className="space-y-6">
      <section className="rounded-lg bg-white p-6 shadow-sm">
        <p className="font-medium">
          What-if under stated assumptions: these numbers show what would happen to yields if the assumptions listed
          below hold. They are not a forecast.
        </p>
        <p className="mt-1 text-sm text-gray-500">{YIELD_CAVEAT}</p>
      </section>
      {simulation.mode === 'replay' && (
        <section role="note" className="rounded-lg border-2 border-amber-400 bg-amber-50 p-6">
          <h2 className="text-xl font-semibold">Replay: {simulation.event}</h2>
          <p className="mt-2 font-medium text-amber-900">{simulation.replay_note}</p>
          <p className="mt-2 text-amber-900">The year input does not apply to the replay.</p>
        </section>
      )}
      {simulation.mode === 'hindcast' && (
        <HindcastNote year={year} training={simulation.training}>
          <p className="mt-2 text-sm font-medium text-amber-900">
            This simulation is only partly a hindcast: the crop gaps and the +3.6 irrigation gain come from all years
            (1997-2026).
          </p>
        </HindcastNote>
      )}
      {simulation.irrigated_share !== null && (
        <p>Share of {simulation.province} palay farmland that is irrigated: {(simulation.irrigated_share * 100).toFixed(1)}%</p>
      )}
      {simulation.quarters.map((quarter) => <QuarterResult key={quarter.quarter} quarter={quarter} />)}
      <section className="rounded-lg bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold">Assumptions</h2>
        <ul className="mt-2 list-disc pl-6">
          {simulation.assumptions.map((item) => (
            <li key={item.name}>
              {assumptionNames[item.name] ?? item.name}: {item.value} ({item.note})
            </li>
          ))}
        </ul>
        <p className="mt-4 font-medium">{simulation.disclaimer}</p>
      </section>
    </div>
  )
}

function QuarterResult({ quarter }: { quarter: SimulationQuarter }) {
  return (
    <section className="rounded-lg bg-white p-6 shadow-sm">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        {quarter.quarter}
        <span className="inline-block h-4 w-4 rounded-full" style={{ backgroundColor: colourInfo[quarter.colour].hex }} />
        <span className="text-sm font-normal text-gray-500">
          Province rainfall: {quarter.rain_pct.toFixed(1)}% of normal
        </span>
      </h2>
      {quarter.without && quarter.with && (
        <div className="mt-3 grid gap-6 md:grid-cols-2">
          <Outcome title="Without policies" outcome={quarter.without} />
          <Outcome title="With policies" outcome={quarter.with}>
            <p className="mt-2 text-sm text-gray-500">
              Pumps given: {quarter.with.pumps_given}. Farmers switched: {quarter.with.switched}.
            </p>
          </Outcome>
        </div>
      )}
      {/* When enough_data is false the back end sends no outcomes, and the notes say why. */}
      {quarter.notes.length > 0 && (
        <ul className="mt-3 list-disc pl-6 text-sm text-gray-600">
          {quarter.notes.map((note) => <li key={note}>{note}</li>)}
        </ul>
      )}
    </section>
  )
}

function Outcome({ title, outcome, children }: { title: string; outcome: SimulationOutcome; children?: ReactNode }) {
  return (
    <div>
      <h3 className="font-medium">{title}</h3>
      <p className="text-sm text-gray-500">What-if result</p>
      <p className="text-2xl font-semibold">{signedPercent(outcome.avg_yield_change_pct)} average yield</p>
      <table className="mt-2 w-full text-left text-sm">
        <thead className="border-b text-gray-500">
          <tr>
            <th className="py-1">Group</th>
            <th>Farmers</th>
            <th>Yield change</th>
            <th>Yield (t/ha)</th>
          </tr>
        </thead>
        <tbody>
          {outcome.groups.map((group) => (
            <tr key={group.group} className="border-b last:border-0">
              <td className="py-1">{group.group}</td>
              <td>{group.farmers}</td>
              <td>{signedPercent(group.yield_change_pct)}</td>
              <td>{group.yield_t_per_ha === null ? '-' : group.yield_t_per_ha.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {children}
    </div>
  )
}

export default SimulationPage

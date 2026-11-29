import { useEffect, useState, type ReactNode } from 'react'
import { getImpact } from '../api'
import { colourInfo } from '../colours'
import DrynessMap from '../components/DrynessMap'
import ModeLabel from '../components/ModeLabel'
import type { Impact, ImpactQuarter, Training } from '../types'

// "+1.2%" or "-4.5%", so a gain and a loss are easy to tell apart.
const signedPercent = (value: number) => `${value > 0 ? '+' : ''}${value.toFixed(1)}%`

// Shown once per section with yield numbers (specs/yield-honesty.md). Update the years if the hindcast years change.
export const YIELD_CAVEAT =
  'Low confidence: in tests on 2002-2025, this yield model was not better than assuming no change (0%).'

interface Props {
  province: string // '' means nothing chosen yet
  crop: string
  year: number | null // null means the live forecast
}

function ImpactPage({ province, crop, year }: Props) {
  // Each result remembers which choice it belongs to. A result for an older choice is not shown,
  // so the page shows "Loading" after a change without having to clear anything.
  const [result, setResult] = useState<{ choice: string; impact?: Impact; error?: string } | null>(null)
  const chosen = province !== '' && crop !== ''
  const choice = `${province}|${crop}|${year}`
  const current = result?.choice === choice ? result : null

  useEffect(() => {
    if (!chosen) return
    // The flag stops an older, slower response from overwriting the result for a newer choice.
    let ignore = false
    getImpact(province, crop, year)
      .then((impact) => { if (!ignore) setResult({ choice, impact }) })
      .catch((caught: Error) => { if (!ignore) setResult({ choice, error: caught.message }) })
    return () => { ignore = true }
  }, [chosen, choice, province, crop, year])

  const impact = current?.impact
  const error = current?.error

  return (
    <div className="space-y-6">
      {!chosen && <p>Choose a province and crop.</p>}
      {chosen && error && <p className="text-red-600">Could not load the impact: {error}</p>}
      {chosen && !error && !impact && <p>Loading impact...</p>}
      {chosen && impact?.mode === 'hindcast' && <HindcastNote year={year} training={impact.training} />}
      {chosen && impact && (
        <>
          <ModeLabel label={impact.mode_label} />
          {impact.mode === 'historical_average' && (
            <p className="text-sm text-gray-500">
              Rain is the average of past El Niño quarters, not a forecast for {year}. The normal yield is the newest
              trend in the crop data, not the trend for {year}.
            </p>
          )}
          <div className="grid gap-6 sm:grid-cols-2">
            {impact.quarters.map((quarter) => <QuarterCard key={quarter.quarter} quarter={quarter} />)}
          </div>
          <p className="text-sm text-gray-500">{YIELD_CAVEAT}</p>
        </>
      )}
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
    <section className="rounded-lg bg-white p-6 shadow-sm">
      <h3 className="text-lg font-semibold">Hindcast for {year}</h3>
      {training && (
        <p className="mt-2 text-sm text-gray-500">
          The rain and yield models for {year} were trained only on data up to {training.trained_up_to} (rain{' '}
          {training.rain_years}, yield {training.yield_years}: {training.yield_training_years} years).
        </p>
      )}
      {children}
      <details className="mt-2">
        <summary className="cursor-pointer text-sm text-gray-500">More details</summary>
        <p className="mt-1 text-sm text-gray-500">
          The model types were chosen using 2009-2016 data, so hindcasts up to 2016 are not perfectly clean.
        </p>
      </details>
    </section>
  )
}

export function QuarterCard({ quarter }: { quarter: ImpactQuarter }) {
  const colour = colourInfo[quarter.colour]
  return (
    <section className="rounded-lg bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold">{quarter.quarter}</h2>
      <p className="mt-3 flex items-center gap-2">
        <span className="inline-block h-4 w-4 rounded-full" style={{ backgroundColor: colour.hex }} />
        {colour.label}
      </p>
      <p className="mt-1">Province rainfall: {quarter.rain_pct.toFixed(1)}% of normal</p>
      {quarter.rain_low !== null && quarter.rain_high !== null && (
        <p className="text-sm text-gray-500">
          Range {quarter.rain_low.toFixed(1)}% to {quarter.rain_high.toFixed(1)}% (from the ONI forecast range)
        </p>
      )}
      {/* When enough_data is true the back end always fills the three yield fields, hence the `!`. */}
      {quarter.enough_data ? (
        <>
          <p className="mt-3 text-sm text-gray-500">Province estimate</p>
          <p className="text-2xl font-semibold">{signedPercent(quarter.yield_change_pct!)} yield</p>
          <p className="text-gray-500">
            Normal {quarter.normal_yield_t_per_ha!.toFixed(2)} t/ha, predicted{' '}
            {quarter.predicted_yield_t_per_ha!.toFixed(2)} t/ha
          </p>
        </>
      ) : (
        <p className="mt-3 text-gray-500">Not enough data to predict the yield for this crop here.</p>
      )}
    </section>
  )
}

export default ImpactPage

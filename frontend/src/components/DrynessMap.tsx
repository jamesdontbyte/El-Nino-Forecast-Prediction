import { geoJSON, type PathOptions } from 'leaflet'
import { useEffect, useMemo, useState } from 'react'
import { GeoJSON, MapContainer, TileLayer, useMap } from 'react-leaflet'
import { getCropland, getMap, getMunicipalMap, getMunicipalShapes, getShapes } from '../api'
import { colourInfo } from '../colours'
import type {
  Colour, Cropland, MapQuarter, MapResponse, MapShape, MapViewName, MunicipalMap, MunicipalRow, MunicipalShapes, Shapes,
} from '../types'
import ModeLabel from './ModeLabel'
import { ChartCard } from './ChartCard'
import CroplandLayer from './CroplandLayer'
import MunicipalLayer from './MunicipalLayer'

const viewNames: Record<MapViewName, string> = {
  prediction: 'Prediction (province value)',
  normal: 'Normal year',
  el_nino_2015_16: 'El Niño 2015-16',
  el_nino_2023_24: 'El Niño 2023-24',
}

const countryCenter: [number, number] = [12.5, 122]
const countryZoom = 5

// Zooms to the chosen province, or back to the whole country when none is chosen.
// Sits outside the keyed <GeoJSON>, so changing quarter or view does not re-zoom.
function ZoomToProvince({ province, quarters, shapes }: { province: string; quarters: MapQuarter[]; shapes: Shapes }) {
  const map = useMap()
  useEffect(() => {
    // Merged provinces (Maguindanao, Davao del Sur) have 2 shapes, so collect every code with this name.
    const codes = new Set(
      quarters[0].views.prediction.shapes.filter((shape) => shape.province === province).map((shape) => shape.map_psgc),
    )
    const chosen = shapes.features.filter((feature) => codes.has(feature.properties.map_psgc))
    if (chosen.length === 0) map.setView(countryCenter, countryZoom)
    else map.fitBounds(geoJSON(chosen).getBounds())
  }, [map, province, quarters, shapes])
  return null
}

// The past-event views; in a hindcast they show what really happened in the shown quarter.
const pastEventViews: MapViewName[] = ['el_nino_2015_16', 'el_nino_2023_24']

// The chosen province (a crop province name, '' if none) gets a thick outline.
// ImpactPage renders it with key={year}, so a new year also resets the chosen quarter, view and municipal data.
function DrynessMap({ province, year }: { province: string; year: number | null }) {
  const [data, setData] = useState<(MapResponse & { shapes: Shapes }) | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [quarterIndex, setQuarterIndex] = useState(0)
  const [view, setView] = useState<MapViewName>('prediction')
  const [municipalShapes, setMunicipalShapes] = useState<MunicipalShapes | null>(null)
  const [municipalMap, setMunicipalMap] = useState<MunicipalMap | null>(null)
  const [municipalError, setMunicipalError] = useState<string | null>(null)
  const [cropland, setCropland] = useState<Cropland | null>(null)
  const [croplandFailed, setCroplandFailed] = useState(false)

  useEffect(() => {
    let ignore = false // see App.tsx: stops a cancelled effect run from setting state
    Promise.all([getMap(year), getShapes()])
      .then(([map, shapes]) => { if (!ignore) setData({ ...map, shapes }) })
      .catch((caught: Error) => { if (!ignore) setError(caught.message) })
    return () => { ignore = true }
  }, [year])

  const quarterLabel = data?.quarters[quarterIndex].quarter

  // The municipal shapes (about 620 KB) download once per page load (kept in api.ts).
  useEffect(() => {
    let ignore = false
    getMunicipalShapes()
      .then((shapes) => { if (!ignore) setMunicipalShapes(shapes) })
      .catch((caught: Error) => { if (!ignore) setMunicipalError(caught.message) })
    return () => { ignore = true }
  }, [])

  // The farmland mask (about 135 KB) downloads once per page load (kept in api.ts).
  useEffect(() => {
    let ignore = false
    getCropland()
      .then((mask) => { if (!ignore) setCropland(mask) })
      .catch(() => { if (!ignore) setCroplandFailed(true) })
    return () => { ignore = true }
  }, [])

  // The colours (about 11 KB) load on every quarter or view change.
  useEffect(() => {
    if (!quarterLabel) return
    let ignore = false
    getMunicipalMap(quarterLabel, view, year)
      .then((map) => { if (!ignore) { setMunicipalMap(map); setMunicipalError(null) } })
      .catch((caught: Error) => { if (!ignore) setMunicipalError(caught.message) })
    return () => { ignore = true }
  }, [quarterLabel, view, year])

  // Stable between renders, so the municipal layer only recolours when new rows arrive.
  const municipalRows = useMemo(
    () => new Map<string, MunicipalRow>((municipalMap?.municipalities ?? []).map((row) => [row.adm3_psgc, row])),
    [municipalMap],
  )
  const provinceNames = useMemo(
    () => new Map((data?.shapes.features ?? []).map((feature) => [feature.properties.map_psgc, feature.properties.name])),
    [data],
  )

  if (error || !data)
    return <ChartCard title="Dryness map" error={error ?? undefined} errorPrefix="Could not load the map" loading skeletonClassName="h-[500px]" />

  const isHindcast = data.mode === 'hindcast'

  const quarter = data.quarters[quarterIndex]
  // The province shapes carry only map_psgc and name; the crop province name comes from /api/map by the same code.
  const byCode = new Map<string, MapShape>(quarter.views.prediction.shapes.map((shape) => [shape.map_psgc, shape]))

  // Province borders over the municipal layer: outline only, and not interactive, so hovering
  // still reaches the municipality underneath.
  const outlineFor = (code: string): PathOptions => {
    const chosen = province !== '' && byCode.get(code)?.province === province
    return { fill: false, color: chosen ? '#111827' : '#4b5563', weight: chosen ? 3 : 1 }
  }

  // The colours on screen match the controls only once the matching rows have arrived.
  const municipalReady = municipalMap?.quarter === quarter.quarter && municipalMap.view === view
  const croplandDrawn = municipalShapes !== null && cropland !== null

  return (
    <section className="rounded-xl bg-muted/60 p-4 ring-1 ring-foreground/10">
      <h2 className="text-lg font-semibold">Dryness map</h2>
      <div className="mt-2"><ModeLabel label={data.mode_label} /></div>
      <div className="mt-3 flex flex-wrap gap-4">
        <label className="flex flex-col text-sm text-muted-foreground">
          Quarter
          <select
            value={quarterIndex}
            onChange={(event) => setQuarterIndex(Number(event.target.value))}
            className="mt-1 rounded-md border bg-background px-3 py-2 text-sm text-foreground"
          >
            {data.quarters.map((item, index) => <option key={item.quarter} value={index}>{item.quarter}</option>)}
          </select>
        </label>
        <label className="flex flex-col text-sm text-muted-foreground">
          View
          <select
            value={view}
            onChange={(event) => setView(event.target.value as MapViewName)}
            className="mt-1 rounded-md border bg-background px-3 py-2 text-sm text-foreground"
          >
            {(Object.keys(viewNames) as MapViewName[]).map((name) => {
              const viewYear = quarter.views[name].year
              return (
                // A past event with no year for this quarter has no data, so it cannot be picked.
                <option key={name} value={name} disabled={viewYear === null}>
                  {viewNames[name]}{' '}
                  {viewYear === null
                    ? '(no data for this quarter)'
                    : `(${viewYear}${isHindcast && pastEventViews.includes(name) ? ', observed' : ''})`}
                </option>
              )
            })}
          </select>
        </label>
      </div>

      {/* preferCanvas: draw every shape on one canvas instead of one SVG element each (faster with many shapes). */}
      <MapContainer center={countryCenter} zoom={countryZoom} preferCanvas scrollWheelZoom={false} className="mt-4 h-[500px] w-full rounded-lg">
        <ZoomToProvince province={province} quarters={data.quarters} shapes={data.shapes} />
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        />
        {municipalShapes && (
          <MunicipalLayer
            shapes={municipalShapes}
            rows={municipalRows}
            provinceNames={provinceNames}
            isPrediction={municipalMap?.view === 'prediction'}
            filled={!croplandDrawn}
          />
        )}
        {/* Mounted after the municipal shapes, because the canvas draws layers in the order they are added. */}
        {croplandDrawn && <CroplandLayer cropland={cropland} rows={municipalRows} />}
        {/* Drawn before the municipal shapes arrive, so the map is not empty while they load. The key
            changes when they (or the farmland mask) arrive, so the outlines are rebuilt on top of them. 88 shapes, so
            rebuilding on a province change is cheap; that moves the thick outline. */}
        <GeoJSON
          key={`outline|${province}|${municipalShapes ? 'over' : 'alone'}|${croplandDrawn ? 'cropland' : ''}`}
          data={data.shapes}
          interactive={false}
          style={(feature) => outlineFor(feature?.properties.map_psgc ?? '')}
        />
      </MapContainer>
      {!municipalError && (!municipalShapes || !municipalReady) && (
        <p className="mt-2 text-sm text-muted-foreground">
          {municipalShapes ? 'Loading municipal colours...' : 'Loading municipal map (1,642 municipalities)...'}
        </p>
      )}
      {municipalError && (
        <p className="mt-2 text-destructive">Could not load the municipal map: {municipalError}</p>
      )}
      {croplandFailed && (
        <p className="mt-2 text-sm text-muted-foreground">Farmland mask unavailable, so whole municipalities are coloured.</p>
      )}

      <div className="mt-3 flex flex-wrap gap-4 text-sm">
        {(Object.keys(colourInfo) as Colour[]).map((colour) => (
          <span key={colour} className="flex items-center gap-2">
            <span className="inline-block h-3 w-3 rounded-full" style={{ backgroundColor: colourInfo[colour].hex }} />
            {colourInfo[colour].label}
          </span>
        ))}
      </div>
      {view !== 'prediction' ? (
        <p className="mt-3 text-sm text-muted-foreground">
          Each municipality is coloured by its own observed rainfall in that quarter, against its 1989-2018
          normal. Municipal percentages can look very large in dry quarters where normal rain is tiny (for
          example 300% of a 5 mm normal). Kalayaan has no rainfall data and stays grey. Crop yield is only
          available per province, so it is a province estimate.
        </p>
      ) : (
        <p className="mt-3 text-sm text-muted-foreground">
          Each municipality shows its province&apos;s predicted rainfall. The prediction is per province, so all
          municipalities in a province share a colour.{' '}
          {data.mode === 'historical_average'
            ? 'It is the average of past El Niño quarters, not a forecast.'
            : 'The colours show only the central (most likely) forecast, not its uncertainty.'}
          {/* This caveat is about the live forecast's quarters, which the other modes do not show. */}
          {data.mode === 'forecast' && ' The 2027 Q1 red count is likely exaggerated: read it as "most provinces near or below the red line".'}
        </p>
      )}
      {croplandDrawn && (
        <p className="mt-3 text-sm text-muted-foreground">
          Coloured areas show annual cropland (ESA WorldCover 2021). Grey does not always mean no farming: coconut,
          banana and some flooded rice fields are mapped as other land and appear grey.
        </p>
      )}
    </section>
  )
}

export default DrynessMap

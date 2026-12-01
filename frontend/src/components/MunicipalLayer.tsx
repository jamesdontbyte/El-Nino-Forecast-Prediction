import type { GeoJSON as LeafletGeoJSON, PathOptions } from 'leaflet'
import { useEffect, useRef } from 'react'
import { GeoJSON } from 'react-leaflet'
import { colourInfo } from '../colours'
import type { MunicipalRow, MunicipalShapes } from '../types'

type Feature = MunicipalShapes['features'][number]
type Rows = Map<string, MunicipalRow> // by adm3_psgc

// Faint once the farmland mask is drawn on top. Still a fill (not fill: false), so the tooltip
// works over the whole municipality.
function styleFor(rows: Rows, filled: boolean, feature?: Feature): PathOptions {
  const row = feature && rows.get(feature.properties.adm3_psgc)
  return { fillColor: colourInfo[row?.colour ?? 'grey'].hex, fillOpacity: filled ? 0.7 : 0.2, color: '#ffffff', weight: 0.5 }
}

// 1,642 municipal shapes. Built once (no changing key); when new rows arrive, the colours are
// changed in place with setStyle, and the tooltips read the latest rows through a ref. Rebuilding
// 1,642 shapes and tooltips on every quarter or view change would be slow.
function MunicipalLayer({ shapes, rows, provinceNames, isPrediction, filled }: {
  shapes: MunicipalShapes
  rows: Rows // empty while the first colours load
  provinceNames: Map<string, string> // map_psgc -> province shape name, for the tooltip
  isPrediction: boolean // the rows hold the province's prediction, not the municipality's own rain
  filled: boolean // full fill while the farmland mask is not drawn (loading or failed)
}) {
  const layerRef = useRef<LeafletGeoJSON>(null)
  const rowsRef = useRef(rows)
  const isPredictionRef = useRef(isPrediction)
  const filledRef = useRef(filled)

  useEffect(() => {
    rowsRef.current = rows
    isPredictionRef.current = isPrediction
    filledRef.current = filled
    layerRef.current?.setStyle((feature) => styleFor(rows, filled, feature as Feature))
  }, [rows, isPrediction, filled])

  return (
    <GeoJSON
      ref={layerRef}
      data={shapes}
      style={(feature) => styleFor(rowsRef.current, filledRef.current, feature as Feature)}
      onEachFeature={(feature: Feature, layer) => {
        const { adm3_psgc, name, map_psgc } = feature.properties
        // A function, so the tooltip shows the current rows without being bound again.
        layer.bindTooltip(() => {
          const rain = rowsRef.current.get(adm3_psgc)?.rain_pct
          const rainText = rain == null
            ? 'no rainfall data'
            : `${isPredictionRef.current ? 'Province prediction: ' : ''}${rain.toFixed(1)}% of normal rain`
          return `${name} (${provinceNames.get(map_psgc) ?? ''}): ${rainText}`
        })
      }}
    />
  )
}

export default MunicipalLayer

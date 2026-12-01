import type { GeoJSON as LeafletGeoJSON, PathOptions } from 'leaflet'
import { useEffect, useRef } from 'react'
import { GeoJSON } from 'react-leaflet'
import { colourInfo } from '../colours'
import type { Cropland, MunicipalRow } from '../types'

type Feature = Cropland['features'][number]
type Rows = Map<string, MunicipalRow> // by adm3_psgc

// No stroke, so the rectangles do not draw a grid of borders.
function styleFor(rows: Rows, feature?: Feature): PathOptions {
  const row = feature && rows.get(feature.properties.adm3_psgc)
  return { fillColor: colourInfo[row?.colour ?? 'grey'].hex, fillOpacity: 0.7, stroke: false }
}

// The farmland squares of each municipality, in its municipality's colour. Built once and recoloured
// in place with setStyle, like MunicipalLayer. Not interactive, so hovering reaches the municipal
// tooltip underneath (on the canvas renderer Leaflet skips non-interactive layers).
function CroplandLayer({ cropland, rows }: { cropland: Cropland; rows: Rows }) {
  const layerRef = useRef<LeafletGeoJSON>(null)
  const rowsRef = useRef(rows)

  useEffect(() => {
    rowsRef.current = rows
    layerRef.current?.setStyle((feature) => styleFor(rows, feature as Feature))
  }, [rows])

  return (
    <GeoJSON
      ref={layerRef}
      data={cropland}
      interactive={false}
      style={(feature) => styleFor(rowsRef.current, feature as Feature)}
      attribution='Cropland: <a href="https://esa-worldcover.org">ESA WorldCover 2021</a> (contains modified Copernicus Sentinel data)'
    />
  )
}

export default CroplandLayer

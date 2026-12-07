// Heatmap: one fill layer of grid cells built once per trip. Each cell carries
// its 49 hourly level values as properties; the slider only swaps which
// property the paint expression reads. No data upload, no network.
import type { ExpressionSpecification, GeoJSONSource, Map } from 'maplibre-gl'

import type { HeatmapReady } from '../../../api/types'
import { levelColorMatch } from './expressions'

const SOURCE = 'heatmap'
const FILL = 'heatmap-fill'
const UNKNOWN = 'heatmap-unknown'
const HATCH = 'heatmap-hatch'
const UNKNOWN_VALUE = -1

function hatchImage(size = 8): { width: number; height: number; data: Uint8Array } {
  const data = new Uint8Array(size * size * 4)
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const on = (x + y) % size === 0
      const i = (y * size + x) * 4
      data.set(on ? [91, 102, 112, 150] : [0, 0, 0, 0], i)
    }
  }
  return { width: size, height: size, data }
}

const prop = (hour: number): ExpressionSpecification => ['get', `h${hour}`]

function fillColor(hour: number): ExpressionSpecification {
  return levelColorMatch(prop(hour), (_level, value) => value, 'rgba(0,0,0,0)')
}

function fillOpacity(hour: number): ExpressionSpecification {
  return ['match', prop(hour), 0, 0.12, UNKNOWN_VALUE, 0, 0.38]
}

export function add(map: Map, beforeId?: string): void {
  if (!map.hasImage(HATCH)) map.addImage(HATCH, hatchImage())
  map.addSource(SOURCE, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
  map.addLayer(
    {
      id: FILL,
      type: 'fill',
      source: SOURCE,
      paint: {
        'fill-color': fillColor(0),
        'fill-opacity': fillOpacity(0),
        'fill-antialias': false,
      },
    },
    beforeId,
  )
  map.addLayer(
    {
      id: UNKNOWN,
      type: 'fill',
      source: SOURCE,
      filter: ['==', prop(0), UNKNOWN_VALUE],
      paint: { 'fill-pattern': HATCH, 'fill-opacity': 0.6 },
    },
    beforeId,
  )
}

export function update(map: Map, heatmap: HeatmapReady | null, hour: number): void {
  const features = heatmap
    ? heatmap.points.map(([lng, lat], i) => {
        const half = heatmap.cell_size_degrees / 2
        const properties: Record<string, number> = {}
        heatmap.levels_by_hour.forEach((levels, h) => {
          const char = levels[i]
          properties[`h${h}`] = char === undefined || char === 'x' ? UNKNOWN_VALUE : Number(char)
        })
        return {
          type: 'Feature' as const,
          properties,
          geometry: {
            type: 'Polygon' as const,
            coordinates: [
              [
                [lng - half, lat - half],
                [lng + half, lat - half],
                [lng + half, lat + half],
                [lng - half, lat + half],
                [lng - half, lat - half],
              ],
            ],
          },
        }
      })
    : []
  map.getSource<GeoJSONSource>(SOURCE)?.setData({ type: 'FeatureCollection', features })
  setHour(map, hour)
}

export function setHour(map: Map, hour: number): void {
  if (!map.getLayer(FILL)) return
  map.setPaintProperty(FILL, 'fill-color', fillColor(hour))
  map.setPaintProperty(FILL, 'fill-opacity', fillOpacity(hour))
  map.setFilter(UNKNOWN, ['==', prop(hour), UNKNOWN_VALUE])
}

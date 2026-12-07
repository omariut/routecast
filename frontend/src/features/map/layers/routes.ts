// Route lines: one GeoJSON source of segment lines, coloured by level.
import type { ExpressionSpecification, GeoJSONSource, Map } from 'maplibre-gl'

import type { PlanResponse } from '../../../api/types'
import { UNKNOWN_COLOR } from '../../../lib/levels'
import { levelColorMatch } from './expressions'

const SOURCE = 'routes'
const ASPHALT = '#1f262b'
export const ROUTE_LINE_LAYERS = ['route-line', 'route-unknown']

const levelColor = levelColorMatch(['get', 'level'], (level) => level)

function isHighlight(id: string | null): ExpressionSpecification {
  return ['==', ['get', 'route'], id ?? '']
}

export function add(map: Map): void {
  map.addSource(SOURCE, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
  const layout = { 'line-join': 'round', 'line-cap': 'round' } as const
  map.addLayer({
    id: 'route-casing',
    type: 'line',
    source: SOURCE,
    layout,
    paint: { 'line-color': ASPHALT, 'line-width': 7 },
  })
  map.addLayer({
    id: 'route-line',
    type: 'line',
    source: SOURCE,
    layout,
    filter: ['!=', ['get', 'level'], 'UNKNOWN'],
    paint: { 'line-color': levelColor, 'line-width': 4 },
  })
  map.addLayer({
    id: 'route-unknown',
    type: 'line',
    source: SOURCE,
    layout: { 'line-join': 'round' },
    filter: ['==', ['get', 'level'], 'UNKNOWN'],
    paint: { 'line-color': UNKNOWN_COLOR, 'line-width': 4, 'line-dasharray': [1.2, 1] },
  })
}

export function update(map: Map, plan: PlanResponse | null): void {
  const features = (plan?.routes ?? []).flatMap((route) =>
    route.segments.map((segment) => ({
      type: 'Feature' as const,
      properties: { route: route.id, level: segment.level ?? 'UNKNOWN' },
      geometry: { type: 'LineString' as const, coordinates: segment.geometry },
    })),
  )
  map.getSource<GeoJSONSource>(SOURCE)?.setData({ type: 'FeatureCollection', features })
}

/** Emphasise one route (selected, else recommended); others stay visible but quieter. */
export function setHighlight(map: Map, routeId: string | null): void {
  const hi = isHighlight(routeId)
  const sortKey: ExpressionSpecification = ['case', hi, 1, 0]
  const opacity: ExpressionSpecification | number = routeId === null ? 1 : ['case', hi, 1, 0.55]
  map.setPaintProperty('route-casing', 'line-width', ['case', hi, 10, 7])
  map.setPaintProperty('route-casing', 'line-opacity', opacity)
  for (const id of ROUTE_LINE_LAYERS) {
    map.setPaintProperty(id, 'line-width', ['case', hi, 6, 4])
    map.setPaintProperty(id, 'line-opacity', opacity)
    map.setLayoutProperty(id, 'line-sort-key', sortKey)
  }
  map.setLayoutProperty('route-casing', 'line-sort-key', sortKey)
}
